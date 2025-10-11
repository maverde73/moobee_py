
from __future__ import annotations
import warnings
import asyncio
from dataclasses import dataclass, field
from math import prod, log, exp
from statistics import median, mean
import json
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Iterable, Union, Literal

from pydantic import BaseModel, Field, model_validator, field_validator

from langchain.prompts import   PromptTemplate




from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.exceptions import OutputParserException






ExtraSpec = Union[Dict[str, Any], Callable[[Dict[str, Any]], Dict[str, Any]]]

def _merge(base: Dict[str, Any], extra: Dict[str, Any], *, overwrite: bool) -> Dict[str, Any]:
    if not extra:
        return base
    if overwrite:
        return {**base, **extra}
    merged = dict(base)
    for k, v in extra.items():
        if k not in merged:
            merged[k] = v
    return merged

@dataclass
class AsyncSimpleChainWithExtra:
    """
    Wrapper per AsyncSimpleChain che aggiunge chiavi extra all'output.
    Interfaccia identica: si chiama con await wrapper(input_dict).
    """
    base: Any
    extras: ExtraSpec
    overwrite: bool = False

    async def __call__(self, input_dict: Dict[str, Any]) -> Dict[str, Any]:
        result = await self.base(input_dict)
        if not isinstance(result, dict):
            return result
        if callable(self.extras):
            computed = self.extras(input_dict)
            if not isinstance(computed, dict):
                raise TypeError("extras callable must return a dict")
            return _merge(result, computed, overwrite=self.overwrite)
        if not isinstance(self.extras, dict):
            raise TypeError("extras must be a dict or a callable returning a dict")
        return _merge(result, self.extras, overwrite=self.overwrite)

    def __getattr__(self, name: str):
        return getattr(self.base, name)

def wrap_with_extra(chain: Any, extras: ExtraSpec, *, overwrite: bool = False) -> AsyncSimpleChainWithExtra:
    return AsyncSimpleChainWithExtra(base=chain, extras=extras, overwrite=overwrite)



class AsyncSimpleChain:
    """
    Wrapper OOP del vecchio simple_chain.
    Istanziala una volta e ri‑usala in tutto il codice.

    Parameters
    ----------
    llm : 
        Modello llm da invocare.
    prompt_str : str
        Prompt “grezzo” (con eventuali {placeholder}).
    parser : PydanticOutputParser | None
        Parser esplicito (facoltativo se già passi `pydantic_class`).
    pydantic_class : BaseModel | None
        Classe Pydantic per l'output strutturato. Se None l'output sarà testuale.
    semaphore : asyncio.Semaphore | None
        Permette il throttling concorrente (ri‑usa lo stesso oggetto in tutte
        le istanze se vuoi condividere il limite).
    outputstructured : bool
        True  => ritorna `.dict()` del modello / parser
        False => ritorna risposta testuale (content)
    """

    def __init__(
        self,
        *,
        llm: Any,
        prompt_str: str,
        parser: Optional[PydanticOutputParser] = None,
        pydantic_class: Optional[type[BaseModel]] = None,
        semaphore: Optional[asyncio.Semaphore] = None,
        outputstructured: bool = True,
        template_format: str = "f-string"  # default to f-string format
    ):
        self.llm = llm
        self.prompt_str = prompt_str
        self.parser = parser
        self.pydantic_class = pydantic_class
        self.outputstructured = outputstructured
        # se non viene passato, creo un semaforo “privato” con 1 sola permit
        self._sem = semaphore or asyncio.Semaphore(1)
        self.template_format = template_format

    # ------------------------------------------------------------------ #
    # API di convenienza: la classe si può invocare come una funzione     #
    # ------------------------------------------------------------------ #
    def render_prompt(self, input_dict: Dict[str, Any]) -> str:
    # ricostruisce il PromptTemplate coerente con _build_chain
        partial = {}
        if self.outputstructured and self.parser:
            partial["format_instructions"] = self.parser.get_format_instructions()

        prompt_template = PromptTemplate(
            template=self.prompt_str,
            input_variables=list(input_dict.keys()),
            partial_variables=partial,
            template_format=self.template_format,
        )
        return prompt_template.format(**input_dict)
    async def __call__(self, input_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Esegue la chain in modalità async e ritorna il dict unificato
        (input + output/parsing/error).

        Usage:
        >>> chain = AsyncSimpleChain(llm=llm, prompt_str=tpl, ...)
        >>> await chain({"technology": "Python"})
        """
        async with self._sem:
            try:
                chain = self._build_chain(list(input_dict.keys()))
                response = await chain.ainvoke(input_dict)

                if self.outputstructured:
                    # Pydantic -> dict()
                    return {**input_dict, **response.dict()}
                else:
                    # Messaggio testo -> estraggo .content
                    return {**input_dict, "content": response.content}

            except OutputParserException as e:
                return {
                    **input_dict,
                    "error": "output_parser_error",
                    "error_message": str(e),
                    "error_cause": str(e.__cause__) if e.__cause__ else None,
                }
            except Exception as e:
                return {
                    **input_dict,
                    "error": "generic_error",
                    "error_message": str(e),
                }

    # ------------------------------------------------------------------ #
    # helpers privati                                                    #
    # ------------------------------------------------------------------ #
    def _build_chain(self, input_vars: Iterable[str]):
        """
        Costruisce (o ricostruisce) la chain on‑the‑fly.
        Ricrea l'esatta logica che avevi nella funzione originale.
        """
        if self.outputstructured:
            if self.parser and self.pydantic_class:
                prompt_template = PromptTemplate(
                    template=self.prompt_str,
                    input_variables=list(input_vars),
                    partial_variables={
                        "format_instructions": self.parser.get_format_instructions()
                    },
                    template_format=self.template_format
                )
                return prompt_template | self.llm | self.parser

            elif self.pydantic_class and not self.parser:
                prompt_template = PromptTemplate.from_template(self.prompt_str, template_format=self.template_format)
                structured_llm = self.llm.with_structured_output(self.pydantic_class)
                return prompt_template | structured_llm

            else:
                raise ValueError(
                    "Provide `parser`+`pydantic_class` oppure almeno `pydantic_class`."
                )
        else:
            if self.parser or self.pydantic_class:
                warnings.warn(
                    "`parser` e `pydantic_class` sono ignorati quando outputstructured=False"
                )
            prompt_template = PromptTemplate.from_template(self.prompt_str, template_format=self.template_format)
            return prompt_template | self.llm


# --------------------------------------------------------------- #
# Usa la tua AsyncSimpleChain così com'è (NON modificarla)
# --------------------------------------------------------------- #
# from your_module import AsyncSimpleChain


def chunked(seq: Iterable[Any], n: int) -> List[List[Any]]:
    seq = list(seq)
    return [seq[i:i+n] for i in range(0, len(seq), n)]


class Strategy(Enum):
    TOP1_SCORE        = "top1_score"
    TOPK_SCORE        = "topk_score"
    SCORE_THRESHOLD   = "score_threshold"
    YES_ALL           = "yes_all"
    YES_OR_WINNING    = "yes_or_winning"
    WINNING_ONLY      = "winning_only"


class TournamentChain:
    """
    Torneo a round: ogni batch è UNA singola invocazione LLM con:
      - target (singolo)
      - candidates (lista serializzata in JSON)

    L'LLM restituisce un output Pydantic (score o yes/no) + reasoning.
    La classe decide i vincitori per round secondo la strategy.

    NOVITÀ: puoi eseguire i batch di un round IN PARALLELO.
    """

    # ------------------------- Pydantic models ------------------------- #
    


    @dataclass
    class BatchSnapshot:
        candidates: list[str]
        scores: dict[str, float]  # candidate -> score assegnato nel batch
        winners: list[str]        # vincitori selezionati da _select_winners

    @dataclass
    class RoundSnapshot:
        batches: list[TournamentChain.BatchSnapshot] = field(default_factory=list)
        
    class CandidateScore(BaseModel):
        candidate: str
        score: float = Field(ge=0.0, le=1.0, description="Relevance score between 0 and 1")

        # candidate -> string
        @field_validator("candidate", mode="before")
        @classmethod
        def _coerce_candidate(cls, v: Any) -> str:
            return v if isinstance(v, str) else str(v)

        # score -> float in [0, 1], accetta % e stringhe
        @field_validator("score", mode="before")
        @classmethod
        def _coerce_score(cls, v: Any) -> float:
            if v is None:
                return 0.0
            if isinstance(v, bool):
                return 1.0 if v else 0.0
            if isinstance(v, (int, float)):
                f = float(v)
            elif isinstance(v, str):
                s = v.strip().lower()
                if s.endswith("%"):
                    s = s[:-1].strip()
                    f = float(s) / 100.0
                else:
                    f = float(s)
                    # se >1 e ≤100 interpreto come percentuale
                    if f > 1.0 and f <= 100.0:
                        f = f / 100.0
            else:
                # fallback: prova rappresentazione stringa
                f = float(str(v))

            # clamp a [0,1]
            if f < 0.0: f = 0.0
            if f > 1.0: f = 1.0
            return f

    class BatchScoreOutput(BaseModel):
        reasoning: str = Field(
            description="Short explanation of general criteria used to score this batch."
        )
        results: List[TournamentChain.CandidateScore] = Field(
            default_factory=list,
            description="List of candidate-score pairs, one per candidate in the batch"
        )

        # Accetta results come dict, lista di tuple, o lista di dict con chiavi alternative
        @model_validator(mode="before")
        @classmethod
        def _coerce_results(cls, data: Any) -> Any:
            if not isinstance(data, dict):
                return data

            res = data.get("results", None)
            # fallback su chiavi alternative comuni
            if res is None:
                for alt in ("scores", "items", "output", "result"):
                    if alt in data:
                        res = data[alt]
                        break

            if res is None:
                data["results"] = []
                return data

            # dict {candidate: score} -> list[{candidate, score}]
            if isinstance(res, dict):
                data = dict(data)
                data["results"] = [{"candidate": k, "score": v} for k, v in res.items()]
                return data

            # list[...] -> normalizza
            if isinstance(res, list):
                norm = []
                for item in res:
                    if isinstance(item, dict):
                        cand = item.get("candidate") or item.get("name") or item.get("role")
                        sc   = item.get("score") or item.get("relevance") or item.get("confidence") or item.get("probability")
                        if cand is None and "candidate" not in item:
                            # ultimo tentativo: se il dict ha una sola chiave {<cand>: <score>}
                            if len(item) == 1:
                                k, v = next(iter(item.items()))
                                cand, sc = k, v
                        norm.append({"candidate": cand, "score": sc})
                    elif isinstance(item, (list, tuple)) and len(item) == 2:
                        cand, sc = item
                        norm.append({"candidate": cand, "score": sc})
                    else:
                        # formati atipici: prova a convertirli a stringa candidate con score=0
                        norm.append({"candidate": str(item), "score": 0.0})
                data = dict(data)
                data["results"] = norm
                return data

            # qualunque altro tipo: forza lista vuota
            data["results"] = []
            return data

    class CandidateDecision(BaseModel):
        candidate: str
        decision: Literal["yes", "no"]

        @field_validator("decision", mode="before")
        @classmethod
        def _norm_decision(cls, v):
            if isinstance(v, str):
                vv = v.strip().lower()
                if vv in ("y", "yes", "true", "1"): return "yes"
                if vv in ("n", "no", "false", "0"): return "no"
            return v

    class BatchDecisionOutput(BaseModel):
        reasoning: str = Field(
            description="Short explanation of the criteria used for yes/no decisions (and the winner)."
        )
        decisions: List[TournamentChain.CandidateDecision] = Field(default_factory=list)
        winning_candidate: Optional[str] = Field(
            default=None,
            description="Single best candidate if required by the prompt"
        )

        # accetta anche dict {"cand":"yes/no"} e converte in lista
        @model_validator(mode="before")
        @classmethod
        def _coerce_decisions_dict_to_list(cls, data):
            if isinstance(data, dict):
                dec = data.get("decisions")
                if isinstance(dec, dict):
                    data = dict(data)
                    data["decisions"] = [
                        {"candidate": k, "decision": v} for k, v in dec.items()
                    ]
            return data

    # <<<<<<<<<< NEW: versione senza winning_candidate >>>>>>>>>>
    class BatchDecisionOutputNoWinning(BaseModel):
        reasoning: str = Field(
            description="Short explanation of the criteria used for yes/no decisions."
        )
        decisions: List[TournamentChain.CandidateDecision] = Field(default_factory=list)

        @model_validator(mode="before")
        @classmethod
        def _coerce_decisions_dict_to_list(cls, data):
            if isinstance(data, dict):
                dec = data.get("decisions")
                if isinstance(dec, dict):
                    data = dict(data)
                    data["decisions"] = [
                        {"candidate": k, "decision": v} for k, v in dec.items()
                    ]
            return data
    # ------------------------------------------------------------------ #
    def __init__(self,
        *,
        llm: Any,
        prompt_batch: str,
        mode: Literal["score", "yesno"],
        target_key: str = "target",
        candidates_key: str = "candidates",
        strategy: Union[Strategy, str] = Strategy.TOP1_SCORE,
        top_k: int = 1,
        threshold: Optional[float] = None,
        custom_selector: Optional[Callable[[Dict[str, Any]], List[str]]] = None,
        batch_size: int = 8,
        semaphore: Optional[asyncio.Semaphore] = None,
        keep_reasonings: bool = False,
        max_parallel_batches: int = 150,
        batch_semaphore: Optional[asyncio.Semaphore] = None,
        stop_on_all_no: bool = True,
        template_format: str = "f-string",
        debug: bool = True,
        debug_sample_n: int = 3,
        # <<<<<< NEW >>>>>>
        with_winner: bool = True,
        rescale_between_rounds: bool = False,
        invert_factors: bool = True,             # se True inverte i moltiplicatori
        rescale_clamp: tuple[float,float] = (0.0, 1.0),
        rescale_beta: float = 0.5,
        rescale_edge_agg: str = "product",
        rescale_group_agg: str = "gmean",
        rescale_level_normalize: bool = True,
        rescale_score_floor: float = 0.1,
        rescale_score_ceiling: float = 1,
        rescale_log_cap: float = 0.7,
        rescale_factor_cap: tuple[float, float] = (0.5, 2.0),
        rescale_apply_scope: Literal["losers","all"] = "all"
    ):
        # Salvo per clone
        self._llm = llm
        self._prompt_batch = prompt_batch
        self._sem = semaphore or asyncio.Semaphore(1)

        self.mode = mode
        self.t_key = target_key
        self.c_key = candidates_key
        self.batch_size = batch_size
        self.keep_reasonings = keep_reasonings
        self.reasonings: List[str] = []

        # Strategy
        if isinstance(strategy, str):
            strategy = Strategy(strategy)
        self.strategy = strategy
        self.top_k = top_k
        self.threshold = threshold
        self.custom_selector = custom_selector
        self.stop_on_all_no = stop_on_all_no
        self.template_format = template_format
        self.debug = debug
        self.debug_sample_n = debug_sample_n
        self.with_winner = with_winner
        self.rescale_between_rounds=rescale_between_rounds
        self.invert_factors = invert_factors            
        self.rescale_clamp= rescale_clamp
        self.rescale_beta=rescale_beta
        self.rescale_edge_agg=rescale_edge_agg
        self.rescale_group_agg=rescale_group_agg
        self.rescale_level_normalize=rescale_level_normalize
        self.rescale_score_floor = rescale_score_floor
        self.rescale_score_ceiling = rescale_score_ceiling
        self.rescale_log_cap = rescale_log_cap
        self.rescale_factor_cap = rescale_factor_cap
        self.rescale_apply_scope = rescale_apply_scope

        if not (0.0 <= self.rescale_score_floor <= self.rescale_score_ceiling <= 1.0):
            raise ValueError("rescale_score_floor/ceiling must satisfy 0 ≤ floor ≤ ceiling ≤ 1.")



        self._rounds: list[TournamentChain.RoundSnapshot] = []
        self._current_round: TournamentChain.RoundSnapshot | None = None
        self._global_scores: dict[str, float] = {}  # score “corrente” per candidato (aggiornato con riscalatura)
        




        # Output model
        if mode == "score":
            self.OutputModel = TournamentChain.BatchScoreOutput
        elif mode == "yesno":
            self.OutputModel = (
                TournamentChain.BatchDecisionOutput
                if self.with_winner
                else TournamentChain.BatchDecisionOutputNoWinning
            )
        else:
            raise ValueError("mode must be 'score' or 'yesno'.")

        parser = PydanticOutputParser(pydantic_object=self.OutputModel)

        # Chain interna
        self.chain = AsyncSimpleChain(
            llm=llm,
            prompt_str=prompt_batch,
            parser=parser,
            pydantic_class=self.OutputModel,
            outputstructured=True,
            semaphore=self._sem,
            template_format=self.template_format
        )

        # ----------- NEW: semaforo per la concorrenza tra batch ----------- #
        self.max_parallel_batches = max_parallel_batches
        self._batch_sem = batch_semaphore or asyncio.Semaphore(max_parallel_batches)

    # --- helper: clamp
    def _clamp(self, x: float) -> float:
        lo, hi = self.rescale_clamp
        return max(lo, min(hi, x))

    # --- helper: registra batch nel round corrente
    def _start_new_round(self):
        self._current_round = TournamentChain.RoundSnapshot()
        self._rounds.append(self._current_round)

    def _record_batch(self, candidates: list[str], batch_out: dict, winners: list[str]):
        scores = {}
        if self.mode == "score" and "results" in batch_out:
            for item in batch_out["results"]:
                c = item["candidate"]
                s = float(item["score"])
                scores[c] = s
                # inizializza global score alla prima apparizione
                self._global_scores.setdefault(c, s)
                # self._global_scores[c] = s
        snap = TournamentChain.BatchSnapshot(candidates=list(candidates), scores=scores, winners=list(winners))
        assert self._current_round is not None
        self._current_round.batches.append(snap)
        
    def _rescale_after_round_no_multi_hop(self, round_idx: int):
        if not self.rescale_between_rounds or self.mode != "score" or round_idx == 0:
            return

        prev_round = self._rounds[round_idx - 1]
        curr_round = self._rounds[round_idx]

        # mappa candidate -> indice parent-batch nel round precedente
        owner = {}
        for bi, b in enumerate(prev_round.batches):
            for c in b.candidates:
                owner[c] = bi

        # punteggi correnti del round
        curr_scores = {}
        for cb in curr_round.batches:
            for c, s in cb.scores.items():
                curr_scores[c] = float(s)

        eps = 1e-6
        # beta (0..1) = damping; alpha = 2*beta per matchare il caso a 2 gruppi (alpha=2 => r e 1/r)
        beta = getattr(self, "rescale_beta", 1.0)
        alpha = 2.0 * beta
        edge_agg = getattr(self, "rescale_edge_agg", "product")        # "product" | "geomean"
        group_agg = getattr(self, "rescale_group_agg", "gmean")         # "gmean" | "median" | "mean"


        def agg(vals):
            vals = [max(eps, curr_scores[v]) for v in vals if v in curr_scores]
            if not vals:
                return 1.0
            if group_agg == "median":
                return median(vals)
            if group_agg == "mean":
                return mean(vals)
            # default: geometric mean
            return prod(vals) ** (1.0 / len(vals))

        # raccogli contributi per parent (uno per ogni child dove compare)
        per_parent_edges = {i: [] for i in range(len(prev_round.batches))}

        for cb in curr_round.batches:
            # gruppi per parent-batch
            groups = {}
            for c in cb.scores.keys():
                bi = owner.get(c)
                if bi is None:
                    continue
                groups.setdefault(bi, []).append(c)

            if len(groups) <= 1:
                # fan-in 0/1: nessun confronto locale utile
                continue

            # forze locali per parent
            S = {i: agg(cands) for i, cands in groups.items()}
            # riferimento locale del child (GM sui parent che confluiscono)
            R = prod(S.values()) ** (1.0 / len(S))

            for i, Si in S.items():
                if self.invert_factors:
                    m = (max(eps, Si) / max(eps, R)) ** alpha
                else:
                    m = (max(eps, R) / max(eps, Si)) ** alpha
                per_parent_edges[i].append(m)

        # aggrega i contributi per parent
        acc = {}
        for i, ms in per_parent_edges.items():
            if not ms:
                continue
            if edge_agg == "geomean":
                acc[i] = (prod(ms)) ** (1.0 / len(ms))
            else:  # "product"
                acc[i] = prod(ms)
        # 🔧 NORMALIZZAZIONE DI LIVELLO (opzionale, guidata da flag)
        if self.rescale_level_normalize and acc:
            _eps = 1e-6
            ref = (prod(max(_eps, f) for f in acc.values())) ** (1.0 / len(acc))
            if ref > 0:
                for k in list(acc.keys()):
                    acc[k] /= ref
 
        # applica ai candidati del parent-batch precedente (scope configurabile)
        for bi, b in enumerate(prev_round.batches):
            f = acc.get(bi, 1.0)
            if abs(f - 1.0) < 1e-12:
                continue

            if getattr(self, "rescale_apply_scope", "losers") == "all":
                targets = list(b.candidates)
            else:
                winners_set = set(b.winners)
                targets = [c for c in b.candidates if c not in winners_set]

            for c in targets:
                old = self._global_scores.get(c, b.scores.get(c, 0.0))
                self._global_scores[c] = self._clamp(old * f)

        
    def _rescale_after_round(self, round_idx: int):
        if not self.rescale_between_rounds or self.mode != "score":
            raise ValueError(
                "Rescaling per round può essere usato solo con `rescale_between_rounds=True` e `mode='score'`."
            )
        if round_idx == 0:
            return

        prev_round = self._rounds[round_idx - 1]
        curr_round = self._rounds[round_idx]

        owner = {}
        for bi, b in enumerate(prev_round.batches):
            for c in b.candidates:
                owner[c] = bi

        curr_scores = {}
        for cb in curr_round.batches:
            for c, s in cb.scores.items():
                curr_scores[c] = float(s)

        eps = 1e-9
        beta = self.rescale_beta
        edge_agg = self.rescale_edge_agg  # "product" | "geomean"
        group_agg = self.rescale_group_agg   # "gmean" | "median" | "mean"
        L = self.rescale_log_cap                 # float o None
        fcap = self.rescale_factor_cap      # (fmin, fmax) o None
        floor = self.rescale_score_floor
        ceil = self.rescale_score_ceiling

        def squash(x):
            # porta gli score nel range [floor, ceil] per evitare 0/1 duri
            return max(floor, min(ceil, x))

        def agg(vals):
            vals = [squash(curr_scores[v]) for v in vals if v in curr_scores]
            if not vals:
                return 1.0
            if group_agg == "median":
                return median(vals)
            if group_agg == "mean":
                return mean(vals)
            # gmean
            return prod(vals) ** (1.0 / len(vals))

        per_parent_edges = {i: [] for i in range(len(prev_round.batches))}

        for cb in curr_round.batches:
            groups = {}
            for c in cb.scores.keys():
                bi = owner.get(c)
                if bi is None:
                    continue
                groups.setdefault(bi, []).append(c)

            if len(groups) <= 1:
                continue

            S = {i: agg(cands) for i, cands in groups.items()}
            keys = list(S.keys())

            for i in keys:
                others = [S[j] for j in keys if j != i]
                other_gm = prod(others) ** (1.0 / max(1, len(others)))

                # log-rapporto (stabile) + cap
                lr = log(max(eps, S[i])) - log(max(eps, other_gm))
                if L is not None:
                    if lr > L: lr = L
                    elif lr < -L: lr = -L

                # m = exp(± beta * lr)
                m = exp(beta * ( lr if self.invert_factors else -lr ))
                per_parent_edges[i].append(m)

        # aggregazione per parent nel round
        acc = {}
        for i, ms in per_parent_edges.items():
            if not ms:
                continue
            a = (prod(ms)) ** (1.0/len(ms)) if edge_agg == "geomean" else prod(ms)
            # per-round cap del fattore aggregato
            if fcap:
                fmin, fmax = fcap
                a = max(fmin, min(fmax, a))
            acc[i] = a

        # normalizzazione di livello (mantiene neutralità globale)
        if self.rescale_level_normalize and acc:
            ref = (prod(max(eps, f) for f in acc.values())) ** (1.0 / len(acc))
            if ref > 0:
                for k in list(acc.keys()):
                    acc[k] /= ref

        for bi, b in enumerate(prev_round.batches):
            f = acc.get(bi, 1.0)
            if abs(f - 1.0) < 1e-12:
                continue

            if getattr(self, "rescale_apply_scope", "losers") == "all":
                targets = list(b.candidates)
            else:
                winners_set = set(b.winners)
                targets = [c for c in b.candidates if c not in winners_set]

            for c in targets:
                old = self._global_scores.get(c, b.scores.get(c, 0.0))
                self._global_scores[c] = self._clamp(old * f)

    def get_rescaled_scores(self, *, as_list: bool = True, desc: bool = True):
        d = dict(self._global_scores)
        if not as_list:
            return d
        return sorted(d.items(), key=lambda kv: kv[1], reverse=desc)
    # ----------------------------- PUBLIC API ----------------------------- #
    async def run(
        self,
        *,
        target: str,
        candidates: List[str],
        batch_size_override: Optional[int] = None
    ) -> List[str]:
        bs = batch_size_override or self.batch_size
        # (opzionale) hardening sulla policy
        if bs <= 0:
            warnings.warn(f"batch_size={bs} non valido; imposto a 1.", RuntimeWarning)
            bs = 1

        round_num = 1
        current = candidates

        # === GUARD-RAIL: nessun candidato in ingresso ===
        if not current:
            print("🚫 Nessun candidato fornito: termino il torneo senza vincitori.")
            return []
       
        self._rounds.clear()
        self._global_scores.clear()

        while len(current) > bs:
            if self.rescale_between_rounds:
        
                self._start_new_round()

            print(f"🏁 ROUND {round_num} – candidati: {len(current)}")
            batches = chunked(current, bs)

            tasks = [
                self._eval_batch(target=target, batch=batch, idx=idx, tot=len(batches))
                for idx, batch in enumerate(batches, 1)
            ]
            batch_winners_lists = await asyncio.gather(*tasks)

            # === GUARD-RAIL: tutti NO in questo round? ===
            if self.mode == "yesno" and self.stop_on_all_no:
                if all(len(winners) == 0 for winners in batch_winners_lists):
                    print("🚫 Tutti NO in questo round: termino il torneo senza vincitori.")
                    return []

            # flatten
            current = [cand for sub in batch_winners_lists for cand in sub]

            # ulteriore guard-rail
            if not current:
                print("🚫 Nessun vincitore dopo il round: termino il torneo.")
                
                return []
            
            if self.rescale_between_rounds:
                try:
                    self._rescale_after_round(len(self._rounds)-1)
                except Exception as _e:
                    if getattr(self, "debug", False):
                        print(f"[DBG] _rescale_after_round failed: {_e}")

            round_num += 1

        # === GUARD-RAIL PRIMA DEL FINALE: nessun candidato rimasto ===
        if not current:
            print("🚫 Nessun candidato da valutare nel round finale: termino.")
            return []
        if self.rescale_between_rounds:
            self._start_new_round() 
        # Round finale (<= bs)
        print(f"🏆 ROUND FINALE – candidati: {len(current)}")
        final_winners = await self._eval_batch(target=target, batch=current, idx=1, tot=1)
        if self.rescale_between_rounds:
            try:
                self._rescale_after_round(len(self._rounds) - 1)
            except Exception as _e:
                if getattr(self, "debug", False):
                    print(f"[DBG] _rescale_after_round(final) failed: {_e}")
        # === GUARD-RAIL: anche il finale è tutto NO? ===
        if self.mode == "yesno" and self.stop_on_all_no and not final_winners:
            print("🚫 Tutti NO nel round finale: nessun vincitore.")
            return []

        print(f"✅ TORNEO FINITO – vincitori: {final_winners}")
        return final_winners

    __call__ = run  # alias

    def _clone_kwargs(self) -> dict:
        """
        Kwargs per ricreare la stessa TournamentChain (factory-friendly).
        """
        return dict(
            llm=self._llm,
            prompt_batch=self._prompt_batch,
            mode=self.mode,
            target_key=self.t_key,
            candidates_key=self.c_key,
            strategy=self.strategy,
            top_k=self.top_k,
            threshold=self.threshold,
            custom_selector=self.custom_selector,
            batch_size=self.batch_size,
            semaphore=self._sem,
            keep_reasonings=self.keep_reasonings,
            max_parallel_batches=self.max_parallel_batches,
            batch_semaphore=self._batch_sem,
            stop_on_all_no=self.stop_on_all_no,
            template_format=self.template_format,
            debug=self.debug,
            debug_sample_n=self.debug_sample_n,
            with_winner=self.with_winner,
            rescale_between_rounds=self.rescale_between_rounds,
            invert_factors=self.invert_factors,
            rescale_clamp=self.rescale_clamp,
            rescale_beta=self.rescale_beta,
            rescale_edge_agg=self.rescale_edge_agg,
            rescale_group_agg=self.rescale_group_agg,
            rescale_level_normalize=self.rescale_level_normalize,
            rescale_score_floor=self.rescale_score_floor,
            rescale_score_ceiling=self.rescale_score_ceiling,
            rescale_log_cap=self.rescale_log_cap,
            rescale_factor_cap=self.rescale_factor_cap,
            rescale_apply_scope=self.rescale_apply_scope,
        )

    # --------------------------- PRIVATE METHODS --------------------------- #
    async def _eval_batch_old(self, *, target: str, batch: List[str], idx: int, tot: int) -> List[str]:
        if not batch:
            return []
        async with self._batch_sem:
            print(f"  • Batch {idx}/{tot} size={len(batch)} (in parallel)")
            payload = {
                self.t_key: target,
                self.c_key: json.dumps(batch, ensure_ascii=False),
            }
            batch_out: Dict[str, Any] = await self.chain(payload)

            if self.keep_reasonings and "reasoning" in batch_out:
                self.reasonings.append(batch_out["reasoning"])

            return self._select_winners(batch_out)
    def _dbg_preview(self, seq, n=3, maxchars=80):
        sample = []
        for s in seq[:n]:
            s = s if isinstance(s, str) else repr(s)
            sample.append(s if len(s) <= maxchars else s[:maxchars] + "…")
        return sample

    async def _eval_batch(self, *, target: str, batch: List[str], idx: int, tot: int) -> List[str]:
        """
        Valuta un singolo batch (con semaforo di batch) e ritorna la lista dei vincitori.
        Con debug attivo, stampa target/candidati e il prompt renderizzato.
        """
        if not batch:
            return []

        async with self._batch_sem:
            print(f"  • Batch {idx}/{tot} size={len(batch)} (in parallel)")

            payload = {
                self.t_key: target,
                self.c_key: json.dumps(batch, ensure_ascii=False),
                # se nel prompt hai anche {{ candidates_count }}, passa anche questo:
                # "candidates_count": len(batch),
            }

            # ---- DEBUG PRIMA DELLA CHIAMATA ----
            if getattr(self, "debug", False):
                print(f"[DBG][batch {idx}/{tot}] mode={self.mode} target={target!r} "
                    f"n_cand={len(batch)} sample={self._dbg_preview(batch, getattr(self, 'debug_sample_n', 3))}")
                try:
                    rendered = self.chain.render_prompt(payload)
                    print("[DBG] rendered prompt (first 800 chars):")
                    print(rendered[:800] + ("…" if len(rendered) > 800 else ""))
                except Exception as _e:
                    print(f"[DBG] render_prompt failed: {_e}")

            # ---- CHIAMATA + RETRY LEGGERO SE PARSE/MISSING RESULTS ----
            for attempt in range(2):  # 1 retry
                batch_out: Dict[str, Any] = await self.chain(payload)

                parser_failed = bool(batch_out.get("error"))
                missing_results = (self.mode == "score" and "results" not in batch_out)

                if not parser_failed and not missing_results:
                    # ok
                    if self.keep_reasonings and "reasoning" in batch_out:
                        self.reasonings.append(batch_out["reasoning"])
                    # return self._select_winners(batch_out)
                    winners=self._select_winners(batch_out)
                    if self.rescale_between_rounds:
                        # registra lo snapshot del batch nel round corrente
                        try:
                            self._record_batch(batch, batch_out, winners)
                        except Exception as _e:
                            if getattr(self, "debug", False):
                                print(f"[DBG] _record_batch failed: {_e}")
                    return winners

                # ---- DEBUG SU ERRORE/MANCANZA ----
                if getattr(self, "debug", False):
                    print(f"[DBG][batch {idx}/{tot}] parser_failed={parser_failed} "
                        f"missing_results={missing_results} keys={list(batch_out.keys())} "
                        f"err={batch_out.get('error')} msg={batch_out.get('error_message')}")
                    # (ri)prova a stampare il prompt renderizzato per diagnosi
                    try:
                        rendered = self.chain.render_prompt(payload)
                        print("[DBG] rendered prompt (first 1200 chars):")
                        print(rendered[:1200] + ("…" if len(rendered) > 1200 else ""))
                    except Exception as _e:
                        print(f"[DBG] render_prompt failed on error path: {_e}")

                if attempt == 0:
                    warnings.warn(
                        f"[Tournament] Retry batch {idx}/{tot} (parser_failed={parser_failed}, "
                        f"missing_results={missing_results})",
                        RuntimeWarning
                    )
                    await asyncio.sleep(0.2)
                    continue

                # dopo il retry: considera il batch senza vincitori
                return []

            # (non dovresti arrivare qui)
            return []

    def _select_winners(self, batch_out: Dict[str, Any]) -> List[str]:
        if self.custom_selector:
            return self.custom_selector(batch_out)
        if self.mode == "score":
                try:
                    if self.strategy == Strategy.TOP1_SCORE:
                        res = self._pick_topk(batch_out, 1)
                    elif self.strategy == Strategy.TOPK_SCORE:
                        res = self._pick_topk(batch_out, self.top_k)
                    elif self.strategy == Strategy.SCORE_THRESHOLD:
                        if self.threshold is None:
                            warnings.warn("Imposta `threshold` per SCORE_THRESHOLD.", RuntimeWarning)
                            res = []
                        else:
                            res = self._pick_threshold(batch_out, self.threshold)
                    else:
                        raise ValueError(f"Strategia {self.strategy} non compatibile con mode 'score'.")
                except Exception as e:
                    if self.debug:
                        print(f"[DBG] score selection error: {type(e).__name__}: {e}. Coerce to [].")
                    res = []

                # normalizza e filtra eventuali None/non-string
                if not isinstance(res, list):
                    if self.debug:
                        print(f"[DBG] _select_winners (score) returned non-list {type(res).__name__}; coercing to [].")
                    return []
                return [x for x in res if isinstance(x, str) and x]
        else:  # mode == "yesno"
            # Compatibilità strategie quando non è previsto il vincitore
            if not self.with_winner:
                if self.strategy == Strategy.YES_ALL:
                    return self._pick_yes_all(batch_out)
                elif self.strategy == Strategy.YES_OR_WINNING:
                    warnings.warn(
                        "with_winner=False: YES_OR_WINNING degradato a YES_ALL.",
                        RuntimeWarning
                    )
                    return self._pick_yes_all(batch_out)
                elif self.strategy == Strategy.WINNING_ONLY:
                    warnings.warn(
                        "with_winner=False: WINNING_ONLY non applicabile. Restituisco [].",
                        RuntimeWarning
                    )
                    return []
                else:
                    raise ValueError(f"Strategia {self.strategy} non compatibile con mode 'yesno'.")

            # caso standard (with_winner=True)
            if self.strategy == Strategy.YES_ALL:
                return self._pick_yes_all(batch_out)
            elif self.strategy == Strategy.YES_OR_WINNING:
                yes = self._pick_yes_all(batch_out)
                return yes if yes else self._pick_winning_only(batch_out)
            elif self.strategy == Strategy.WINNING_ONLY:
                return self._pick_winning_only(batch_out)
            else:
                raise ValueError(f"Strategia {self.strategy} non compatibile con mode 'yesno'.")

    # --------------- score helpers --------------- #
    def _get_scores(self, batch_out: Dict[str, Any]) -> List[Dict[str, Any]]:
        if "results" not in batch_out:
            raise KeyError("Output non contiene 'results' per mode 'score'.")
        return batch_out["results"]

    def _pick_topk(self, batch_out: Dict[str, Any], k: int) -> List[str]:
        scores = self._get_scores(batch_out)
        ordered = sorted(scores, key=lambda x: x["score"], reverse=True)
        return [d["candidate"] for d in ordered[:k]]

    def _pick_threshold(self, batch_out: Dict[str, Any], thr: float) -> List[str]:
        scores = self._get_scores(batch_out)
        return [d["candidate"] for d in scores if d["score"] >= thr]

    # --------------- yes/no helpers --------------- #
    def _get_decisions(self, batch_out: Dict[str, Any]) -> List[Dict[str, Any]]:
        dec = batch_out.get("decisions")
        if dec is None:
            warnings.warn(
                "Output LLM per mode 'yesno' senza 'decisions'; tratto come lista vuota (tutti 'no').",
                RuntimeWarning
            )
            return []
        return dec

    def _pick_yes_all(self, batch_out: Dict[str, Any]) -> List[str]:
        dec = self._get_decisions(batch_out)
        return [d["candidate"] for d in dec if d["decision"] == "yes"]

    def _pick_winning_only(self, batch_out: Dict[str, Any]) -> List[str]:
        winner = batch_out.get("winning_candidate")
        return [winner] if winner else []