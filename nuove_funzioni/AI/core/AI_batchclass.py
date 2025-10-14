import asyncio, warnings
from typing import Dict, Any, Optional


from AI.core.AI_core_chat import AsyncSimpleChain





import asyncio
from typing import Any, Dict, Iterable, Optional, List
import asyncio
from typing import Any, Dict, Optional, List


class BatchTaskLocal:
    """
    Esegue una AsyncSimpleChain (o compatibile) su una lista di dizionari in batch.

    Parametri
    ---------
    chain : Any
        Oggetto awaitable con firma: await chain(input_dict) -> dict
        (es. AsyncSimpleChain).
    input_cols : list[str]
        Chiavi da leggere dai record per costruire l'input del prompt (ordine = variabili del prompt).
    rename_map : dict[str, str]
        Mappa "output_key => nuovo_nome" per rinominare le chiavi nel risultato.
    batch_size : int
        Numero di chiamate parallele in ogni batch (default 50).
    distinct : bool
        Se True deduplica gli input sulla combinazione di input_cols (default True).
        Ritorna quindi un risultato per ogni combinazione unica.
    mapping : dict[str, str] | None
        Mappa "nome_input_col => nome_variabile_prompt".
        Esempio: {"Skill": "technology"}.
    lower_all : bool
        Se True, converte in minuscolo tutte le stringhe nei risultati finali (default True).
    sleep_between_batches_s : float
        Pausa tra batch (default 0.1).
    extra_cols : list[str] | None
        Chiavi prese dai record ORIGINALI e attaccate all'output finale (non entrano nel prompt).
        Utile per riportare sempre "id", "trace_id", ecc.

    Note
    ----
    - `distinct=True` produce un output con meno righe se ci sono duplicati sugli input_cols.
    - Le `extra_cols` non influiscono sul prompt: servono solo per arricchire il risultato.
    """

    def __init__(
        self,
        *,
        chain: Any,
        input_cols: List[str],
        rename_map: Dict[str, str],
        batch_size: int = 50,
        distinct: bool = True,
        mapping: Optional[Dict[str, Any]] = None,
        lower_all: bool = True,
        sleep_between_batches_s: float = 0.1,
        extra_cols: Optional[List[str]] = None,
    ):
        self.chain = chain
        self.input_cols = input_cols
        self.rename_map = rename_map
        self.batch_size = batch_size
        self.distinct = distinct
        self.mapping = mapping or {}
        self.lower_all = lower_all
        self.sleep_between_batches_s = sleep_between_batches_s
        self.extra_cols = extra_cols or []

    # --------------- public API -----------------
    def set_mapping(self, mapping: Dict[str, Any]):
        """Aggiorna la mappa input->variabili prompt."""
        self.mapping = mapping

    def _clone_kwargs(self) -> dict:
        """Utile se devi ricreare un runner identico."""
        return {
            "chain": self.chain,
            "input_cols": self.input_cols,
            "rename_map": self.rename_map,
            "batch_size": self.batch_size,
            "distinct": self.distinct,
            "mapping": self.mapping,
            "lower_all": self.lower_all,
            "sleep_between_batches_s": self.sleep_between_batches_s,
            "extra_cols": self.extra_cols,
        }

    async def run(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Esegue il job asincrono su una lista di dict e ritorna una lista di dict
        con eventuali chiavi rinominate, stringhe normalizzate e colonne extra appese.
        """
        # --- validazioni base ---
        if not isinstance(records, list):
            raise TypeError("`records` deve essere una lista di dizionari.")
        for idx, r in enumerate(records):
            if not isinstance(r, dict):
                raise TypeError(f"Elemento in posizione {idx} non è un dict.")
            for col in self.input_cols:
                if col not in r:
                    raise KeyError(f"Chiave mancante '{col}' nel record {idx}: {r}")

        # --- 1) dedup opzionale sugli input_cols ---
        if self.distinct:
            seen = set()

            def _key(rec: Dict[str, Any]):
                return tuple(rec.get(c) for c in self.input_cols)

            workset: List[Dict[str, Any]] = []
            for rec in records:
                k = _key(rec)
                if k not in seen:
                    seen.add(k)
                    workset.append(rec)
        else:
            workset = records

        # --- 2) costruzione input_dict per la chain (applica mapping) ---
        def _make_input_dict(rec: Dict[str, Any]) -> Dict[str, Any]:
            prompt_keys = [self.mapping.get(c, c) for c in self.input_cols]
            values = [rec.get(c) for c in self.input_cols]
            return {k: v for k, v in zip(prompt_keys, values)}

        input_payloads = [_make_input_dict(r) for r in workset]

        # --- 3) esecuzione in batch ---
        results: List[Dict[str, Any]] = []
        for i in range(0, len(input_payloads), self.batch_size):
            batch_inputs = input_payloads[i : i + self.batch_size]
            tasks = [self.chain(inp) for inp in batch_inputs]
            batch_res = await asyncio.gather(*tasks)
            results.extend(batch_res)
            if self.sleep_between_batches_s:
                await asyncio.sleep(self.sleep_between_batches_s)

        # --- 4) post-processing: rename + lower + append extra_cols ---
        processed: List[Dict[str, Any]] = []
        for rec, res in zip(workset, results):
            # rinomina chiavi in output
            renamed = self._apply_rename_map(res, self.rename_map)
            # normalizza le stringhe (dopo la rinomina)
            if self.lower_all:
                renamed = self._lower_all_strings(renamed)
            # aggiunge colonne extra dal record originale
            for col in self.extra_cols:
                if col in rec:
                    renamed[col] = rec[col]
            processed.append(renamed)

        return processed

    # --------------- helpers -----------------
    @staticmethod
    def _apply_rename_map(d: Dict[str, Any], rename_map: Dict[str, str]) -> Dict[str, Any]:
        out = dict(d)
        for old, new in rename_map.items():
            if old in out and new != old:
                out[new] = out.pop(old)
        return out

    @classmethod
    def _lower_all_strings(cls, obj: Any) -> Any:
        if isinstance(obj, str):
            return obj.lower()
        if isinstance(obj, list):
            return [cls._lower_all_strings(x) for x in obj]
        if isinstance(obj, dict):
            return {k: cls._lower_all_strings(v) for k, v in obj.items()}
        return obj

'''
class BatchTaskLocal:
    """
    Esegue una AsyncSimpleChain su una lista di dizionari in batch.

    Parameters
    ----------
    chain : AsyncSimpleChain
        Catena già configurata (prompt, parser, semaforo, …).
    input_cols : list[str]
        Chiavi dei dizionari da usare come input (ordine = variabili del prompt).
    rename_map : dict[str, str]
        Mappa "output_key => nuovo_nome" per rinominare le chiavi nel risultato.
    batch_size : int
        Numero di chiamate parallele per batch.
    distinct : bool
        Se True deduplica gli input sulla combinazione di input_cols.
    mapping : dict[str, str] | None
        Mappa "nome_input_col => nome_variabile_prompt".
        Es: {"Skill": "technology"}.
    lower_all : bool
        Se True, converte in minuscolo tutte le stringhe nei risultati.
    sleep_between_batches_s : float
        Pausa tra batch per throttling (default 0.1).
    """
    def __init__(
        self,
        *,
        chain: AsyncSimpleChain,
        input_cols: List[str],
        rename_map: Dict[str, str],
        batch_size: int = 50,
        distinct: bool = True,
        mapping: Optional[Dict[str, Any]] = None,
        lower_all: bool = True,
        sleep_between_batches_s: float = 0.1,
    ):
        self.chain = chain
        self.input_cols = input_cols
        self.rename_map = rename_map
        self.batch_size = batch_size
        self.distinct = distinct
        self.mapping = mapping or {}
        self.lower_all = lower_all
        self.sleep_between_batches_s = sleep_between_batches_s

    # --------------- public API -----------------
    def set_mapping(self, mapping: Dict[str, Any]):
        self.mapping = mapping

    def _clone_kwargs(self) -> dict:
        return {
            "chain": self.chain,
            "input_cols": self.input_cols,
            "rename_map": self.rename_map,
            "batch_size": self.batch_size,
            "distinct": self.distinct,
            "mapping": self.mapping,
            "lower_all": self.lower_all,
            "sleep_between_batches_s": self.sleep_between_batches_s,
        }

    async def run(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Esegue il job asincrono su una lista di dict e ritorna una lista di dict
        con eventuali chiavi rinominate e stringhe normalizzate.
        Deduplica opzionalmente gli input (come .distinct() su Spark).
        """
        if not isinstance(records, list):
            raise TypeError("`records` deve essere una lista di dizionari.")
        for idx, r in enumerate(records):
            if not isinstance(r, dict):
                raise TypeError(f"Elemento in posizione {idx} non è un dict.")
            for col in self.input_cols:
                if col not in r:
                    raise KeyError(f"Chiave mancante '{col}' nel record {idx}: {r}")

        # 1) dedup sugli input (se richiesto)
        if self.distinct:
            seen = set()
            def _key(rec):
                # tuple di valori (in ordine di input_cols) per dedup
                return tuple(rec.get(c) for c in self.input_cols)
            unique_records = []
            for rec in records:
                k = _key(rec)
                if k not in seen:
                    seen.add(k)
                    unique_records.append(rec)
            workset = unique_records
        else:
            workset = records

        # 2) costruzione input_dict per la chain
        #    (valori presi dalle input_cols originali, chiavi mappate se mapping presente)
        def _make_input_dict(rec: Dict[str, Any]) -> Dict[str, Any]:
            prompt_keys = [self.mapping.get(c, c) for c in self.input_cols]
            values = [rec.get(c) for c in self.input_cols]
            return {k: v for k, v in zip(prompt_keys, values)}

        input_payloads = [_make_input_dict(r) for r in workset]

        # 3) esecuzione in batch
        results: List[Dict[str, Any]] = []
        for i in range(0, len(input_payloads), self.batch_size):
            batch_inputs = input_payloads[i : i + self.batch_size]
            tasks = [self.chain(inp) for inp in batch_inputs]
            batch_res = await asyncio.gather(*tasks)
            results.extend(batch_res)
            if self.sleep_between_batches_s:
                await asyncio.sleep(self.sleep_between_batches_s)

        # 4) post-processing: rename chiavi ed eventuale lower-case dei valori stringa
        processed = []
        for res in results:
            renamed = self._apply_rename_map(res, self.rename_map)
            if self.lower_all:
                renamed = self._lower_all_strings(renamed)
            processed.append(renamed)

        return processed

    # --------------- helpers -----------------
    @staticmethod
    def _apply_rename_map(d: Dict[str, Any], rename_map: Dict[str, str]) -> Dict[str, Any]:
        out = dict(d)
        for old, new in rename_map.items():
            if old in out and new != old:
                out[new] = out.pop(old)
        return out

    @classmethod
    def _lower_all_strings(cls, obj: Any) -> Any:
        if isinstance(obj, str):
            return obj.lower()
        if isinstance(obj, list):
            return [cls._lower_all_strings(x) for x in obj]
        if isinstance(obj, dict):
            return {k: cls._lower_all_strings(v) for k, v in obj.items()}
        return obj
'''

    
    
# # Esempio input records
# records = [
#     {"Skill": "Kubernetes"},
#     {"Skill": "Python"},
#     {"Skill": "Kubernetes"},  # duplicato -> sarà deduplicato se distinct=True
# ]

# # 1) Descrizioni tecnologia (output testo in "content")
# desc_chain = AsyncSimpleChain(
#     llm=llm_desc,
#     prompt_str=prompt_extended_description,
#     outputstructured=False,
#     semaphore=sem_desc,
# )
# task_skill_desc_local = BatchTaskLocal(
#     chain=desc_chain,
#     input_cols=["Skill"],
#     mapping={"Skill": "technology"},
#     rename_map={"technology": "Skill", "content": "Extended_Description"},
#     batch_size=150,
#     lower_all=False,
# )
# results_desc = await task_skill_desc_local.run(records)
# # results_desc -> List[dict] con chiavi ["Skill", "Extended_Description", ...eventuali error...]

# # 2) Descrizioni ruolo (parametrico su col_name)
# col_name = "Role"
# role_desc_chain = AsyncSimpleChain(
#     llm=llm_desc,
#     prompt_str=prompt_extended_description_roles,
#     outputstructured=False,
#     semaphore=sem_desc,
# )
# task_role_desc_local = BatchTaskLocal(
#     chain=role_desc_chain,
#     input_cols=[col_name],
#     mapping={col_name: "tech_role"},
#     rename_map={"tech_role": col_name, "content": f"Extended_Description_{col_name}"},
#     batch_size=150,
#     lower_all=False,
# )
# role_records = [{"Role": "Data Engineer"}, {"Role": "AI Engineer"}]
# results_role_desc = await task_role_desc_local.run(role_records)

# # 3) Sinonimi role (output strutturato Pydantic)
# syn_role_chain = AsyncSimpleChain(
#     llm=llm_syn,
#     prompt_str=prompt_add_role_synonyms,
#     pydantic_class=TechRoleSynonyms,
#     semaphore=sem_syn50,
# )
# task_syn_role_local = BatchTaskLocal(
#     chain=syn_role_chain,
#     input_cols=[col_name],
#     mapping={col_name: "tech_role"},
#     rename_map={
#         "tech_role": col_name,
#         "most_known_version": f"Nameknown_{col_name}",
#         "synonyms": f"Synonyms_{col_name}",
#     },
#     batch_size=50,
#     lower_all=False,
# )
# results_syn_role = await task_syn_role_local.run(role_records)

# # 4) Sinonimi skill (output strutturato Pydantic)
# syn_skill_chain = AsyncSimpleChain(
#     llm=llm_syn,
#     prompt_str=prompt_more_professional_nodesc,
#     pydantic_class=TechSkillSynonyms,
#     semaphore=sem_syn150,
# )
# task_syn_skill_local = BatchTaskLocal(
#     chain=syn_skill_chain,
#     input_cols=["Skill"],
#     mapping={"Skill": "technology"},
#     rename_map={
#         "technology": "Skill",
#         "most_known_version": "Nameknown_Skill",
#         "synonyms": "Synonyms_Skill",
#     },
#     batch_size=150,
#     lower_all=False,
# )
# results_syn_skill = await task_syn_skill_local.run(records)