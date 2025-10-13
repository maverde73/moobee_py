from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass
import os
from typing import Any, Callable, Dict, List, Optional

from db.context import DBContext
from AI.core.AI_multitournament import MultiTournamentRunner
from AI.core.AI_core_chat import TournamentChain, Strategy

# ---- Tipi --------------------------------------------------------------

Fetcher = Callable[[], List[Dict[str, Any]]]
Builder = Callable[[List[Dict[str, Any]]], Dict[str, List[str]]]
Updater = Callable[..., int]  # es: updater(mapping: dict, insert_missing: bool=False) -> int
Transform = Callable[[Dict[str, Dict[str, float]]], Dict[str, Dict[str, float]]]
# ---- Helper: builder standard -----------------------------------------

def build_skill_roles_map(rows: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Input: [{'skill': 'Python','roles': ['Backend','Data Engineer']}, ...]"""
    return {r["skill"]: r["roles"] for r in rows}

def build_role_skills_map(rows: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Input: [{'role': 'Backend','skills': ['Python','Git']}, ...]"""
    return {r["role"]: r["skills"] for r in rows}

# ---- Trasposizione per job role->skills (Opzione 1) --------------------
def transpose_role_skill_to_skill_role(
    m: Dict[str, Dict[str, float]]
) -> Dict[str, Dict[str, float]]:
    """
    Converte {role: {skill: score}} -> {skill: {role: score}}
    Usata prima dell'updater quando la tabella target è (Skill, Role).
    Valori non numerici verranno propagati e gestiti dall'updater a valle (se fa cast).
    """
    out: Dict[str, Dict[str, float]] = {}
    for role, skills_dict in m.items():
        if not isinstance(skills_dict, dict):
            # Tolleranza minima: salta voci malformate
            continue
        for skill, val in skills_dict.items():
            out.setdefault(skill, {})[role] = val
    return out

# ---- Config e Runner rinominati ---------------------------------------

@dataclass
class ScoringJobConfig:
    name: str                                   # per logging / filename base
    fetch: Fetcher                              # funzione che legge dal DB e ritorna List[dict]
    build_map: Builder                          # produce {target: [candidates]}
    prompt: str                                 # prompt batch (skill->roles o role->skills)
    updater: Updater   # funzione di update (Value/Grading su role o subrole)
   
                            
    out_json: str           # path file JSON (persistenza risultati)
    pre_update_transform: Optional[Transform] = None  # <--- NEW: es. transpose_role_skill_to_skill_role
    insert_missing: bool = False                          
    use_cache: bool = True          # <--- se True, usa il JSON se già esiste ed è non vuoto
    # Parametri torneo
    batch_size: int = 10
    parallel_targets: int = 100
    max_parallel_batches: int = 6
    batch_semaphore_size: int = 10
    strategy: Strategy = Strategy.TOP1_SCORE
    rescale_between_rounds: bool = True
    debug: bool = True
    debug_sample_n: int = 3

class SkillRelevanceScorer:
    def __init__(
        self,
        cfg: ScoringJobConfig,
        *,
        llm_tournament,
        sem_async_chain_tournament: asyncio.Semaphore,
        force_rerun: bool = False,
    ):
        self.cfg = cfg
        self.force_rerun = force_rerun

        self.llm_tournament = llm_tournament
        self.sem = sem_async_chain_tournament

    @staticmethod
    def _save_json(obj: Any, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _load_json(path: str) -> Any:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    @staticmethod
    def _try_load_nonempty_mapping(path: str) -> Dict[str, Dict[str, float]] | None:
        """Ritorna il mapping se il file esiste ed è un dict non vuoto (≠ {}). Altrimenti None."""
        if not os.path.exists(path):
            return None
        try:
            data = SkillRelevanceScorer._load_json(path)
        except json.JSONDecodeError:
            return None
        if isinstance(data, dict) and len(data) > 0:
            return data
        return None

    async def run(self) -> int:
        # 0) Short-circuit: usa cache se presente e consentito
        if self.cfg.use_cache and not self.force_rerun:
            cached = self._try_load_nonempty_mapping(self.cfg.out_json)
            if cached is not None:
                mapping = cached
                if self.cfg.pre_update_transform is not None:
                    mapping = self.cfg.pre_update_transform(mapping) 
                # debug veloce
                try:
                    k = next(iter(mapping))
                    print("[cache] sample outer key:", k, "| inner keys:", list(mapping[k])[:3])
                except StopIteration:
                    print("[cache] mapping vuoto")
                return self.cfg.updater(mapping, insert_missing=self.cfg.insert_missing)

        # 1) fetch mapping rows dal DB
        with DBContext(ensure_schema=True, ensure_tables=True):
            rows = self.cfg.fetch()

        # 2) build dizionario {target: [candidates]}
        candidates_by_target = self.cfg.build_map(rows)

        # 3) setup torneo
        base_chain = TournamentChain(
            llm=self.llm_tournament,
            prompt_batch=self.cfg.prompt,
            mode="score",
            strategy=self.cfg.strategy,
            batch_size=self.cfg.batch_size,
            semaphore=self.sem,
            max_parallel_batches=self.cfg.max_parallel_batches,
            batch_semaphore=asyncio.Semaphore(self.cfg.batch_semaphore_size),
            debug=self.cfg.debug,
            debug_sample_n=self.cfg.debug_sample_n,
            rescale_between_rounds=self.cfg.rescale_between_rounds,
        )

        multi_runner_map = MultiTournamentRunner(
            tournament_factory=lambda: TournamentChain(**base_chain._clone_kwargs()),
            parallel_targets=self.cfg.parallel_targets,
            keep_full_outputs=True,
            batch_size_policy=8,
        )

        # 4) esecuzione
        outputs_per_target = await multi_runner_map.run_per_target(
            candidates_by_target=candidates_by_target
        )

        # 5) normalizza risultati: {target: {candidate: score}}
        scores_mapping = {d["target"]: d["scores_dict"] for d in outputs_per_target}

        # 6) persistenza
        self._save_json(scores_mapping, self.cfg.out_json)

        # 7) rilettura (opzionale, simula step esterni)
        scores_mapping = self._load_json(self.cfg.out_json)

        if self.cfg.pre_update_transform is not None:
            scores_mapping = self.cfg.pre_update_transform(scores_mapping)

        # 8) update DB (senza insert di default)
        updated_n = self.cfg.updater(scores_mapping, insert_missing=self.cfg.insert_missing)
        return updated_n

# ---- Config per i 4 job ------------------------------------------------

# 1) Skill -> Roles (Value)
from db.skills_roles.reader import get_skill_roles_mapping_sqlmodel
from db.skills_roles.add_values import update_value_for_skill_role
from AI.prompts import prompt_score_skill_relevance_new

cfg_skill_roles_value = ScoringJobConfig(
    name="skill_roles_value",
    fetch=get_skill_roles_mapping_sqlmodel,
    build_map=build_skill_roles_map,
    prompt=prompt_score_skill_relevance_new,      # skill -> roles
    updater=update_value_for_skill_role,          # aggiorna Value su Role mapping
    out_json="skill_roles_mapping.value.json",
    use_cache=True
)

# 2) Skill -> SubRoles (Value)
from db.skills_roles.reader import get_skill_subroles_mapping_sqlmodel
from db.skills_roles.add_values import update_value_for_skill_subrole

cfg_skill_subroles_value = ScoringJobConfig(
    name="skill_subroles_value",
    fetch=get_skill_subroles_mapping_sqlmodel,
    build_map=build_skill_roles_map,              # stessa struttura: {"skill": ..., "roles": [...]}
    prompt=prompt_score_skill_relevance_new,      # skill -> (sub)roles
    updater=update_value_for_skill_subrole,       # aggiorna Value su SubRole
    insert_missing=True,
    out_json="skill_subroles_mapping.value.json",
    use_cache=True
)

# 3) Role -> Skills (Grading)
from db.skills_roles.reader import get_role_skills_mapping_sqlmodel
from db.skills_roles.add_values import update_grading_for_skill_role
from AI.prompts import prompt_score_role_skill_relevance_new

cfg_role_skills_grading = ScoringJobConfig(
    name="role_skills_grading",
    fetch=get_role_skills_mapping_sqlmodel,
    build_map=build_role_skills_map,
    prompt=prompt_score_role_skill_relevance_new, # role -> skills
    updater=update_grading_for_skill_role,        # aggiorna Grading su Role mapping
    out_json="role_skills_mapping.grading.json",
    pre_update_transform=transpose_role_skill_to_skill_role,
    use_cache=True
)

# 4) SubRole -> Skills (Grading)
from db.skills_roles.reader import get_subrole_skills_mapping_sqlmodel
from db.skills_roles.add_values import update_grading_for_skill_subrole

cfg_subrole_skills_grading = ScoringJobConfig(
    name="subrole_skills_grading",
    fetch=get_subrole_skills_mapping_sqlmodel,
    build_map=build_role_skills_map,              # {"role": ..., "skills": [...]}
    prompt=prompt_score_role_skill_relevance_new, # subrole -> skills
    updater=update_grading_for_skill_subrole,     # aggiorna Grading su SubRole mapping
    insert_missing=True,
    out_json="subrole_skills_mapping.grading.json",
    pre_update_transform=transpose_role_skill_to_skill_role,
    use_cache=True
)

# ---- Entrypoint --------------------------------------------------------

async def run_all_jobs(llm_tournament, sem_async_chain_tournament):
    jobs = [
        cfg_skill_roles_value,
        cfg_skill_subroles_value,
        cfg_role_skills_grading,
        cfg_subrole_skills_grading,
    ]
    runners = [
        SkillRelevanceScorer(cfg=j, llm_tournament=llm_tournament, sem_async_chain_tournament=sem_async_chain_tournament)
        for j in jobs
    ]
    results = await asyncio.gather(*(r.run() for r in runners))
    return dict(zip([j.name for j in jobs], results))

if __name__ == "__main__":
    from chains.config_chain import llm_tournament, sem_async_chain_tournament
    asyncio.run(run_all_jobs(llm_tournament, sem_async_chain_tournament))
