from __future__ import annotations
import asyncio
from typing import Any, Dict, List, Tuple
import math
from dataclasses import dataclass
from db.skills_roles.reader import _load_all_roles
from AI.core.AI_core_chat import TournamentChain 
from AI.core.AI_multitournament import MultiTournamentRunner

from AI.prompts import prompt_score_skill_role_classification

from AI.core.AI_core_chat import Strategy  # importa l'Enum dalla tua codebase
from AI.config.decorator import inject_llm_models
@dataclass
class ScoreTournamentConfig:
    prompt:str= prompt_score_skill_role_classification

    batch_size: int = 10
    parallel_targets: int = 100
    max_parallel_batches: int = 6
    batch_semaphore_size: int = 10
    strategy: Strategy = Strategy.TOP1_SCORE
    rescale_between_rounds: bool = True
    debug: bool = True
    debug_sample_n: int = 3
    
@inject_llm_models
async def score_roles_for_skills(
    skills: List[str],
    *,
    llm_tournament: Any,
    top_percent: float = 0.5,
    tournament_kwargs: Dict[str, Any] | None = None,
    **kwargs
) -> Dict[str, List[int]]:
    """
    Fa torneo per ciascuna skill contro TUTTI i ruoli del DB.
    Torna {Skill: [id_role ...]} limitando ai candidati nella top {top_percent}.
    """
    if not skills:
        return {}

    # 1) ruoli dal DB
    roles = _load_all_roles()  # [(id_role, Role)]
    if not roles:
        return {s: [] for s in skills}

    role_name_by_id = {rid: rname for rid, rname in roles}
    role_id_by_name = {rname: rid for rid, rname in roles}  # attenzione case-sensitive: tieni coerente

    # 2) build_map: {skill: [Role, Role, ...]} (gli stessi per tutte le skill)
    candidates_by_target: Dict[str, List[str]] = {s: [r for _, r in roles] for s in skills}
    cfg = ScoreTournamentConfig()

    # 3) Tournament (target=skill, candidates=roles)
    tc = TournamentChain(
        llm=llm_tournament,
        prompt_str=cfg.prompt,
        mode="score",
        strategy=cfg.strategy,
        batch_size=cfg.batch_size,
        max_parallel_batches=cfg.max_parallel_batches,
        batch_semaphore=asyncio.Semaphore(cfg.batch_semaphore_size),
        debug=cfg.debug,
        debug_sample_n=cfg.debug_sample_n,
        rescale_between_rounds=cfg.rescale_between_rounds,

        **(tournament_kwargs or {}),
    )
    runner = MultiTournamentRunner(tournament_factory=lambda: TournamentChain(**tc._clone_kwargs()),
        parallel_targets=cfg.parallel_targets,
        keep_full_outputs=True,
        batch_size_policy=8)

    # scores_mapping: {skill: {Role: score}}
    scores_mapping: Dict[str, Dict[str, float]] = await runner.run_per_target(candidates_by_target=candidates_by_target)

    # 4) filtro top% e mapping a id_role
    out: Dict[str, List[int]] = {}
    for skill, cand_scores in (scores_mapping or {}).items():
        pairs = list(cand_scores.items())  # [(Role, score), ...]
        top_names = _take_top_percent(pairs, top_percent=top_percent)
        # traduci Role -> id_role (mantieni solo quelli esistenti nel DB)
        out[skill] = [role_id_by_name[name] for name in top_names if name in role_id_by_name]

    return out

def _take_top_percent(items_scores: List[Tuple[str, float]], top_percent: float = 0.5) -> List[str]:
    """
    items_scores: [(candidate_name, score), ...]  (score alto = migliore)
    Ritorna i candidate_name nella top {top_percent} (es. 0.5 = top 50%).
    """
    if not items_scores:
        return []
    n = len(items_scores)
    k = max(1, math.ceil(n * top_percent))
    # ordina decrescente per score
    ranked = sorted(items_scores, key=lambda x: (x[1], x[0]), reverse=True)
    return [name for name, _ in ranked[:k]]