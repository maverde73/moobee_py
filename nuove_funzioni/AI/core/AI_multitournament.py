from __future__ import annotations
import asyncio
from typing import List, Dict, Any, Callable, Optional, Iterable, Union

from AI.core.AI_core_chat import TournamentChain
class MultiTournamentRunner:
    """
    Lancia molte TournamentChain, una per target.

    Parameters
    ----------
    tournament_factory : Callable[[], TournamentChain]
        Funzione che crea una NUOVA istanza di TournamentChain (clonata dal template).
    parallel_targets : int
        Numero massimo di tournament eseguiti in parallelo.
    keep_full_outputs : bool
        Se True, salva anche i reasoning di ogni tournament in output.
    batch_size_policy : int | dict[str, int] | callable
        Come decidere il batch_size per ogni target.
        - int => valore fisso
        - dict => mappa {target: batch_size}
        - callable(target: str, candidates: List[str]) -> int
    propagate_stop_on_all_no : Optional[bool]
        Se non None, forza il flag `stop_on_all_no` nelle TournamentChain create.
    include_metrics : bool
        Se True, include metriche/telemetria della chain (se disponibili) e un flag `stopped_all_no`.
    """

    def __init__(
        self,
        *,
        tournament_factory: Callable[[], TournamentChain],
        parallel_targets: int = 10,
        keep_full_outputs: bool = False,
        batch_size_policy: Union[int, Dict[str, int], Callable[[str, List[str]], int]] = 8,
        propagate_stop_on_all_no: Optional[bool] = None,  # <--- NEW
        include_metrics: bool = False,                     # <--- NEW
    ):
        self.tournament_factory = tournament_factory
        self.parallel_targets = parallel_targets
        self.keep_full_outputs = keep_full_outputs
        self.batch_size_policy = batch_size_policy
        self.propagate_stop_on_all_no = propagate_stop_on_all_no
        self.include_metrics = include_metrics

    # ------------------- public API ------------------- #
    async def run_shared(
        self, *, targets: List[str], candidates: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Stessa lista di candidati per tutti i target.
        """
        sem = asyncio.Semaphore(self.parallel_targets)

        async def _one(t: str) -> Dict[str, Any]:
            async with sem:
                tour = self.tournament_factory()

                # forza il guard-rail se richiesto
                if self.propagate_stop_on_all_no is not None and hasattr(tour, "stop_on_all_no"):
                    tour.stop_on_all_no = self.propagate_stop_on_all_no

                bs = self._resolve_bs(t, candidates, default_bs=getattr(tour, "batch_size", 8))
                winners = await tour.run(target=t, candidates=candidates, batch_size_override=bs)

                out: Dict[str, Any] = {"target": t, "winners": winners}

                if self.keep_full_outputs:
                    out["reasonings"] = getattr(tour, "reasonings", [])

                if self.include_metrics:
                    # best-effort: leggi telemetria se presente
                    telemetry = getattr(tour, "_telemetry", None)
                    if telemetry is not None:
                        out["metrics"] = telemetry
                        out["stopped_all_no"] = bool(
                            telemetry.get("rounds_all_no", 0) > 0 or telemetry.get("final_all_no", 0) > 0
                        )
                    else:
                        # fallback: se yes/no e winners vuoti, probabile early stop per tutti NO
                        mode = getattr(tour, "mode", None)
                        out["stopped_all_no"] = (mode == "yesno" and len(winners) == 0)
                scores_sorted = []
                scores_dict = {}
                if hasattr(tour, "get_rescaled_scores"):
                    scores_sorted = tour.get_rescaled_scores() or []
                    scores_dict   = tour.get_rescaled_scores(as_list=False) or {}
                out["scores_sorted"] = scores_sorted
                out["scores_dict"]   = scores_dict

                return out

        return await asyncio.gather(*[_one(t) for t in targets])

    async def run_per_target(
        self,
        *,
        candidates_by_target: Union[Dict[str, List[str]], Iterable[tuple[str, List[str]]]]
    ) -> List[Dict[str, Any]]:
        """
        Lista di candidati diversa per ciascun target.
        Puoi passare:
          - dict {target: [candidati]}
          - iterable di tuple [(target, [candidati]), ...]
        """
        sem = asyncio.Semaphore(self.parallel_targets)

        if isinstance(candidates_by_target, dict):
            items = list(candidates_by_target.items())
        else:
            items = list(candidates_by_target)

        async def _one(t: str, cands: List[str]) -> Dict[str, Any]:
            async with sem:
                tour = self.tournament_factory()

                # forza il guard-rail se richiesto
                if self.propagate_stop_on_all_no is not None and hasattr(tour, "stop_on_all_no"):
                    tour.stop_on_all_no = self.propagate_stop_on_all_no

                bs = self._resolve_bs(t, cands, default_bs=getattr(tour, "batch_size", 8))
                winners = await tour.run(target=t, candidates=cands, batch_size_override=bs)

                out: Dict[str, Any] = {"target": t, "winners": winners}

                if self.keep_full_outputs:
                    out["reasonings"] = getattr(tour, "reasonings", [])

                if self.include_metrics:
                    telemetry = getattr(tour, "_telemetry", None)
                    if telemetry is not None:
                        out["metrics"] = telemetry
                        out["stopped_all_no"] = bool(
                            telemetry.get("rounds_all_no", 0) > 0 or telemetry.get("final_all_no", 0) > 0
                        )
                    else:
                        mode = getattr(tour, "mode", None)
                        out["stopped_all_no"] = (mode == "yesno" and len(winners) == 0)
                scores_sorted = []
                scores_dict = {}
                if hasattr(tour, "get_rescaled_scores"):
                    scores_sorted = tour.get_rescaled_scores() or []
                    scores_dict   = tour.get_rescaled_scores(as_list=False) or {}
                out["scores_sorted"] = scores_sorted
                out["scores_dict"]   = scores_dict

                return out

        return await asyncio.gather(*[_one(t, c) for t, c in items])

    # ------------------- private helpers ------------------- #
    def _resolve_bs(self, target: str, candidates: List[str], default_bs: int = 8) -> int:
        """
        Determina il batch_size per target+candidati secondo la policy,
        usando come default il batch_size della chain (se passato).
        """
        p = self.batch_size_policy
        if isinstance(p, int):
            return p
        if isinstance(p, dict):
            return int(p.get(target, default_bs))
        # callable
        return int(p(target, candidates))