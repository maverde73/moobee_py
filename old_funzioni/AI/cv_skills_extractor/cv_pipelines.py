
from __future__ import annotations
import asyncio


from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel
# tuoi moduli
from skills_extractor import SkillsExtractor as _SkillsExtractor  # async, chunk-aware  :contentReference[oaicite:4]{index=4}
           # schema pydantic per l'estrazione  :contentReference[oaicite:5]{index=5}
from AI.core.AI_core_chat import AsyncSimpleChain                          # wrapper chain async  :contentReference[oaicite:6]{index=6}
from AI.core.AI_batchclass import BatchTaskLocal                           # batch locale come usato in cv_processor.py  :contentReference[oaicite:7]{index=7}
from AI.core.AI_vector_query import VectorQueryChain                       # HYDE + vector + extract  :contentReference[oaicite:8]{index=8}
# tuoi prompt  :contentReference[oaicite:9]{index=9}

# NB: match_skills è nel tuo skills_utils.py (Spark/PySpark)
from db.skills_roles.matching import match_skills_id # -> (present, missing, matches_df)  :contentReference[oaicite:10]{index=10}
from db.skills_roles.matching import match_role
from db.skills_roles.reader import get_role_by_subrole_id
from typing import Any, Dict, List, Optional, Tuple, Iterable, Literal

# tuoi moduli
from skills_extractor import SkillsExtractor as _SkillsExtractor
from pydantic_models import ExtractionData, ExtractResultRag, SkillType, SeniorityAssessment,ExtractResultRagRole # assicurati il path

from prompts import prompt_template_general_english, prompt_extended_description, prompt_extract_rag_skills,\
    prompt_extract_seniority_and_others,prompt_extended_description_roles,prompt_extract_rag_roles
 # -> (present, missing, matches_df)
# class CVSkillsPipeline:
#     """
#     Orchestratore end-to-end:
#       1) Estrae skill dal CV con pydantic model ExtractionData.
#       2) Deduplica per skill_name.
#       3) Matcha le skill contro la master table (skills_utils.match_skills).
#       4) Enrich delle skill mancanti con Extended_Description (BatchTaskLocal).
#       5) VectorQueryChain.extract sulle descrizioni per suggerire skill simili.

#     Parametri LLM/Prompt sono iniettati per restare flessibili.
#     """

#     def __init__(
#         self,
#         *,
#         # LLM per estrazione, descrizioni, vector query (possono coincidere)
#         llm_extract: Any,
#         llm_desc: Any,
#         llm_vector: Any,
#         # Vector Search wiring
#         vs_endpoint_name: str,
#         vs_index_fullname: str,
#         # Prompt (default ai tuoi)
#         prompt_skills: str = prompt_template_general_english,
#         prompt_desc: str = prompt_extended_description,
#         # prompt per VectorQueryChain (HYDE e EXTRACT)
#         prompt_hyde: str = "Write an hypothetical technical paragraph about:\n{query}",
#         prompt_extract: Optional[str] = "Given the user query and a JSON array of candidate identifiers in {context}, extract the top-5 canonical skills that best match the query.",
#         # Opzioni
#         lang_hint: str = "it",
#         extractor_concurrency: int = 6,
#         desc_batch_size: int = 150,
#         vector_k: int = 5,
#         # Parser Pydantic opzionale per l'estrazione da VectorQueryChain (se vuoi output strutturato)
#         vector_parser: Optional[PydanticOutputParser] = None,
#         vector_pydantic_class: Optional[type] = None,
#     ) -> None:
#         self.llm_extract = llm_extract
#         self.llm_desc = llm_desc
#         self.llm_vector = llm_vector

#         self.vs_endpoint_name = vs_endpoint_name
#         self.vs_index_fullname = vs_index_fullname

#         self.prompt_skills = prompt_skills
#         self.prompt_desc = prompt_desc
#         self.prompt_hyde = prompt_hyde
#         self.prompt_extract = prompt_extract

#         self.lang_hint = lang_hint
#         self.extractor_concurrency = extractor_concurrency
#         self.desc_batch_size = desc_batch_size
#         self.vector_k = vector_k

#         self.vector_parser = vector_parser
#         self.vector_pydantic_class = vector_pydantic_class

#     # ----------------------------- PUBLIC API ----------------------------- #

#     async def run(self, cv_text: str) -> Dict[str, Any]:
#         """
#         Ritorna:
#         {
#           "extracted_skills": [ {skill_name, skill_type, skill_synonyms}, ... ]  # deduplicati
#           "match": {"present": [...], "missing": [...], "matches_df": <Spark DF o None> }
#           "enrichment": [ {skill_name, Extended_Description}, ... ]
#           "vector_suggestions": [ {skill_name, suggestions: <dict|pydantic>}, ... ]
#         }
#         """
#         # 1) Estrazione skill strutturata (pydantic ExtractionData)
#         extracted = await self._extract_and_dedup(cv_text)

#         # 2) Match contro master (Spark)
#         present, missing, matches_df = await self._match_skills(extracted)

#         # 3) Enrichment delle sole missing
#         enriched = await self._enrich_missing([m["skill_name"] for m in missing])

#         # 4) Vector suggestions in PARALLELO sulle descrizioni
#         vqs = await self._vector_suggest(enriched)

#         return {
#             "extracted_skills": extracted,
#             "match": {
#                 "present": present,
#                 "missing": missing,
#                 "matches_df": matches_df,  # può essere grande; gestiscilo a valle
#             },
#             "enrichment": enriched,
#             "vector_suggestions": vqs,
#         }

#     def run_sync(self, cv_text: str) -> Dict[str, Any]:
#         """Wrapper sync comodo per script."""
#         return asyncio.run(self.run(cv_text))

#     # ---------------------------- IMPLEMENTATION --------------------------- #

#     async def _extract_and_dedup(self, cv_text: str) -> List[Dict[str, Any]]:
#         parser = PydanticOutputParser(pydantic_object=ExtractionData)
#         extractor = _SkillsExtractor(
#             llm=self.llm_extract,
#             prompt_str=self.prompt_skills,
#             pydantic_class=ExtractionData,
#             parser=parser,
#             use_punctuation_model=True,
#             concurrency=self.extractor_concurrency,
#             # volendo: punct_model_kwargs={"model": "..."}
#         )
#         chunks = await extractor.process(cv_text, extra_inputs={"language": self.lang_hint})

#         # Flatten + dedup per skill_name (case-insensitive) unendo i sinonimi
#         seen = {}
#         for ch in chunks:
#             for s in (ch.get("skills") or []):
#                 name = (s.get("skill_name") or "").strip()
#                 if not name:
#                     continue
#                 key = name.casefold()
#                 syns = list(dict.fromkeys((s.get("skill_synonyms") or [])))  # unique preserving order
#                 if key not in seen:
#                     seen[key] = {
#                         "skill_name": name,
#                         "skill_type": s.get("skill_type"),
#                         "skill_synonyms": syns,
#                     }
#                 else:
#                     # merge sinonimi
#                     prev = seen[key]["skill_synonyms"] or []
#                     seen[key]["skill_synonyms"] = list(dict.fromkeys(prev + syns))

#         return list(seen.values())

#     async def _match_skills(
#         self, extracted: List[Dict[str, Any]]
#     ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Any]:
#         skills_input = [
#             {
#                 "skill_name": s["skill_name"],
#                 "skill_synonyms": s.get("skill_synonyms") or [],
#             }
#             for s in extracted
#         ]
#         present, missing, matches_df = match_skills(skills_input)  # Spark DF come terzo ritorno  :contentReference[oaicite:11]{index=11}
#         return present, missing, matches_df

#     async def _enrich_missing(self, missing_names: List[str]) -> List[Dict[str, Any]]:
#         if not missing_names:
#             return []

#         # chain testuale per descrizioni tecniche (usa prompt_extended_description)
#         desc_chain = AsyncSimpleChain(
#             llm=self.llm_desc,
#             prompt_str=self.prompt_desc,
#             outputstructured=False,
#         )

#         # BatchTaskLocal come in cv_processor (mapping e rename identici)
#         task = BatchTaskLocal(
#             chain=desc_chain,
#             input_cols=["skill_name"],
#             mapping={"skill_name": "technology"},
#             rename_map={"technology": "skill_name", "content": "Extended_Description"},
#             batch_size=self.desc_batch_size,
#             distinct=True,
#             lower_all=False,
#         )
#         flat_records = [{"skill_name": n} for n in missing_names]
#         results = await task.run(flat_records)  # -> list[{"skill_name","Extended_Description"}]  :contentReference[oaicite:12]{index=12}
#         return results

#     async def _vector_suggest(
#         self, enriched: List[Dict[str, Any]]
#     ) -> List[Dict[str, Any]]:
#         if not enriched:
#             return []

#         vqc = VectorQueryChain(
#             llm=self.llm_vector,
#             prompt_hyde=self.prompt_hyde,
#             prompt_extract=self.prompt_extract,  # se None, salta la fase di extract
#             vs_endpoint_name=self.vs_endpoint_name,
#             vs_index_fullname=self.vs_index_fullname,
#             k=self.vector_k,
#             parser_extraction=self.vector_parser,
#             pydantic_class_extraction=self.vector_pydantic_class,
#             context_key="context",  # aderente all'implementazione  :contentReference[oaicite:13]{index=13}
#         )

#         async def _one(e: Dict[str, Any]) -> Dict[str, Any]:
#             q = e.get("Extended_Description") or e.get("content") or ""
#             if not q:
#                 return {"skill_name": e.get("skill_name"), "suggestions": None}
#             out = await vqc.extract(
#                 item_id=e.get("skill_name", ""),          # àncora canonica
#                 query=q,                             # Extended_Description dalla enrich
#                 use_hyde=False                       # niente HYDE qui
#             )  # HYDE → vector → extract  :contentReference[oaicite:14]{index=14}
#             return {"skill_name": e.get("skill_name"), "suggestions": out}

#         return await asyncio.gather(*[_one(e) for e in enriched])

# # wiring (esempio; riusa i tuoi client Databricks / semafori)
# from databricks_langchain import ChatDatabricks

# llm = ChatDatabricks(endpoint="my-endpoint")  # stesso per tutti, se vuoi
# pipe = CVSkillsPipeline(
#     llm_extract=llm,
#     llm_desc=llm,
#     llm_vector=llm,
#     vs_endpoint_name="my-vs-endpoint",
#     vs_index_fullname="cat.schema.index_name",
#     vector_k=5,
# )

# cv_text = """Ciao sono Flavio. Lavoro con Python, Node.js e ASP.NET. Ottima conoscenza di team working e comunicazione."""
# result = pipe.run_sync(cv_text)

# # result["match"]["present"], result["match"]["missing"], result["enrichment"], result["vector_suggestions"]


# cv_skill_pipeline.py
from dataclasses import dataclass

# opzionale: enum se preferisci
WhichType = Literal["both", "role", "skills"]
OrderType = Tuple[Literal["role", "skills"], Literal["role", "skills"]]

@dataclass
class AnalysisCV:
    """
    Orchestratore dei due pipeline:
      - ExtractRoleSeniority.run(cv_text)  -> dict
      - CVSkillsPipeline.run(cv_text)     -> dict

    Parametri principali di run():
      - which: "both" | "role" | "skills"
      - parallel: se True e which == "both" esegue in parallelo, altrimenti sequenziale
      - order: ordine per l’esecuzione sequenziale ("role","skills") o viceversa
      - timeout: timeout globale (in secondi) sull’esecuzione complessiva
    """
    llm_role: Any
    llm_extract: Any
    llm_desc: Any
    llm_vector: Any
    vs_endpoint_name: str
    vs_index_fullname: str

    # istanze interne create al primo uso
    _role_pipe: Optional[ExtractRoleSeniority] = None
    _skills_pipe: Optional[CVSkillsPipeline] = None

    def _ensure_pipes(self) -> None:
        if self._role_pipe is None:
            self._role_pipe = ExtractRoleSeniority(
                llm_role=self.llm_role,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                vs_endpoint_name=self.vs_endpoint_name,
                vs_index_fullname=self.vs_index_fullname,
            )
        if self._skills_pipe is None:
            self._skills_pipe = CVSkillsPipeline(
                llm_extract=self.llm_extract,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                vs_endpoint_name=self.vs_endpoint_name,
                vs_index_fullname=self.vs_index_fullname,
            )

    async def _run_role(self, cv_text: str) -> Dict[str, Any]:
        self._ensure_pipes()
        assert self._role_pipe is not None
        out = await self._role_pipe.run(cv_text)
        return {"role": out}

    async def _run_skills(self, cv_text: str) -> Dict[str, Any]:
        self._ensure_pipes()
        assert self._skills_pipe is not None
        out = await self._skills_pipe.run(cv_text)
        return {"skills": out}

    async def run(
        self,
        cv_text: str,
        *,
        which: WhichType = "both",
        parallel: bool = True,
        order: OrderType = ("role", "skills"),
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Ritorna un dict con possibili chiavi: {"role": ..., "skills": ...}
        In caso di eccezioni, ritorna anche {"errors": {...}} con dettagli.
        """
        self._ensure_pipes()

        async def _run_both_parallel() -> Dict[str, Any]:
            # creiamo task separati per poter cancellare l'altro in caso di failure
            task_role = asyncio.create_task(self._run_role(cv_text))
            task_skills = asyncio.create_task(self._run_skills(cv_text))
            tasks = {task_role: "role", task_skills: "skills"}
            results: Dict[str, Any] = {}
            errors: Dict[str, str] = {}

            try:
                done, pending = await asyncio.wait(tasks.keys(), return_when=asyncio.ALL_COMPLETED)
                for t in done:
                    name = tasks[t]
                    try:
                        res = t.result()
                        results.update(res)
                    except Exception as e:  # noqa: BLE001
                        errors[name] = repr(e)
                # se qualcosa è rimasto pending (non dovrebbe con ALL_COMPLETED), cancelliamo
                for p in pending:
                    p.cancel()
            finally:
                # cleanup: assicurati di cancellare task ancora vivi
                for t in tasks:
                    if not t.done():
                        t.cancel()
            if errors:
                results["errors"] = errors
            return results

        async def _run_both_sequential() -> Dict[str, Any]:
            results: Dict[str, Any] = {}
            errors: Dict[str, str] = {}
            for step in order:
                try:
                    if step == "role":
                        results.update(await self._run_role(cv_text))
                    else:
                        results.update(await self._run_skills(cv_text))
                except Exception as e:  # noqa: BLE001
                    errors[step] = repr(e)
                    # prosegui con l'altro step anche se uno fallisce
            if errors:
                results["errors"] = errors
            return results

        async def _inner() -> Dict[str, Any]:
            if which == "role":
                return await self._run_role(cv_text)
            elif which == "skills":
                return await self._run_skills(cv_text)
            else:
                if parallel:
                    return await _run_both_parallel()
                return await _run_both_sequential()

        if timeout is not None:
            try:
                return await asyncio.wait_for(_inner(), timeout=timeout)
            except asyncio.TimeoutError:
                return {"errors": {"global": f"Timed out after {timeout} seconds"}}
        else:
            return await _inner()

    def run_sync(
        self,
        cv_text: str,
        *,
        which: WhichType = "both",
        parallel: bool = True,
        order: OrderType = ("role", "skills"),
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        return asyncio.run(
            self.run(
                cv_text,
                which=which,
                parallel=parallel,
                order=order,
                timeout=timeout,
            )
        )

# ----------------------------- Esempi d’uso -----------------------------
# analysis = AnalysisCV(
#     llm_role=llm_role, llm_extract=llm_extract, llm_desc=llm_desc, llm_vector=llm_vector,
#     vs_endpoint_name="my-endpoint", vs_index_fullname="schema.index",
# )
#
# # 1) Entrambi in parallelo (default)
# out = await analysis.run(cv_text)
#
# # 2) Solo role
# out = await analysis.run(cv_text, which="role")
#
# # 3) Solo skills
# out = await analysis.run(cv_text, which="skills")
#
# # 4) Entrambi ma sequenziale (prima skills, poi role)
# out = await analysis.run(cv_text, which="both", parallel=False, order=("skills","role"))
#
# # 5) Con timeout globale
# out = await analysis.run(cv_text, timeout=60.0)
class ExtractRoleSeniority:
    def __init__(
        self,
        *,

        llm_role:Any,
        llm_desc: Any,
        llm_vector: Any,
        collection_name: str,
        id_key:str="id",
        entity_key:Optional[str],
        metadata_keys:Optional[List[str]],
        vector_k:int = 5,
        vector_pydantic_class:Optional[type[BaseModel]] = ExtractResultRagRole,
        prompt_role_seniority:str = prompt_extract_seniority_and_others,
        prompt_extendend_role:str=prompt_extended_description_roles,
        prompt_extract:str=prompt_extract_rag_roles):
        
        self.llm_role=llm_role
        self.llm_desc = llm_desc
        self.llm_vector = llm_vector
        self.collection_name=collection_name
        self.id_key=id_key
        self.entity_key=entity_key
        self.metadata_keys=metadata_keys
        self.vector_k=vector_k

        self.vector_pydantic_class=vector_pydantic_class

        self.prompt_role_seniority= prompt_role_seniority
        self.prompt_extendend_role=prompt_extendend_role
        self.prompt_extract=prompt_extract
    
    @property
    def entity_name(self):
        if self.entity_key:
            return self.entity_key
        else:
            if not self.metadata_keys:
                raise ValueError(f"Errore in {self.__class__.__name__}, mancano gli argomenti self.entity_key e self.metadata_keys")
            elif len(self.metadata_keys)>1:
                raise  ValueError(f"Errore in {self.__class__.__name__}. Senza entity_key la lunghezza massima di  metadata_keys é 1")
            else:
                return self.metadata_keys[0]
            
    async def _enrich_missing(self, role_dict:Dict[str, Any]):

        desc_chain = AsyncSimpleChain(
            llm=self.llm_desc,
            prompt_str=self.prompt_extendend_role,
            outputstructured=False,
        )
        extended_content = await desc_chain({"tech_role":role_dict["role"]})

        return extended_content["content"]
    
    async def _vector_suggest(
        self, enriched: Dict[str,Any]
    ):
        vqc = VectorQueryChain(
            llm=self.llm_vector,
            prompt_extract=self.prompt_extract,  # deve produrre ExtractResultRag
            collection_name=self.collection_name,
            id_key=self.id_key,
            metadata_keys=self.metadata_keys,
            entity_key=self.entity_key,
            k=self.vector_k,
            pydantic_class_extraction=self.vector_pydantic_class,
            context_key="context",
            flag_hyde=False,  # niente HYDE
        )

        async def _one(e: Dict[str, Any]) -> Dict[str, Any]:
            rname = e.get("role")
            rdesc= e.get("Extended_Description",None)
            
            if not rdesc:
                raise ValueError("Extended description is not present")
            result,identifiers = await vqc.extract(item=rname, query=rdesc, use_hyde=False)
            control= (self._same_ci(result["matched_role"], identifier[self.entity_name]) for identifier in identifiers)
            
            if result["matched_role"] is None or not any(control):
                out={
                    "role":rname,
                    "id_role": None,
                    "id_sub_role":None,
                    "matched_role": None,
                    "matched_sub_role": None
                }
            else:
                for identifier, e in zip(identifier,control):
                    if e:
                        father=get_role_by_subrole_id(identifier[self.id_key])
                        out={
                            "role":rname,
                            "id_role": father["id_role"],
                            "id_sub_role":identifier[self.id_key],
                            "matched_role": father["Role"],
                            "matched_sub_role":  identifier[self.entity_name]
                        }
            return out
        return await _one(enriched)
    
    async def _match(self,role:str)->Optional[Dict[str,Any]]:
        
        match_s = match_role(role,subrole=True)
        if not match_s:
            match_r=match_role(role,subrole=False)
            if not match_r:
                return None
            else:
                return {
                "role":role,
                "id_role": match_r["matched_id"],
                "id_sub_role":None,
                "matched_role": match_r["matched_role"],
                "matched_sub_role": None}
        else:
            father=get_role_by_subrole_id(match_s["matched_id"])
            return {
                "role":role,
                "id_role": father["id_role"],
                "id_sub_role":match_s["matched_id"],
                "matched_role": father["Role"],
                "matched_sub_role": match_s["matched_role"]}
        
    async def _run_match(self,role_seniority_dict) :
        
        if not role_seniority_dict["subtrack"]:
            flag=False
            match=self._match(role_seniority_dict["role"])

        else:
            flag=True
            match=self._match(role_seniority_dict["subtrack"])
        if match:
            match["track"]=role_seniority_dict["track"]
        
            match["free_role"]=role_seniority_dict["role"]
            return match
        else:
            if flag:
                aux_dict = {
                    "role": role_seniority_dict["subtrack"]
                }
            else:
                 aux_dict = {
                    "role": role_seniority_dict["role"]
                }
            aux_dict["Extended_Description"] = await self._enrich_missing(aux_dict)
            
            rag_result = await self._vector_suggest(aux_dict)
            rag_result["track"]=role_seniority_dict["track"]
        
            rag_result["free_role"]=role_seniority_dict["role"]
            return rag_result

            

                    
    
    async def run(self, cv_text):

        
        analysis_role_seniority_chain = AsyncSimpleChain(
            llm=self.llm_role,
            prompt_str=self.prompt_role_seniority,
            pydantic_class=SeniorityAssessment,
            outputstructured=True,
        )
        role_seniority_dict=await analysis_role_seniority_chain({"text":cv_text})

        result_matching=self._run_match(role_seniority_dict)
        result_matching["seniority"]=role_seniority_dict["seniority"]
        result_matching["grade"]=role_seniority_dict["grade"]
    

    @staticmethod
    def _norm(s: Optional[str]) -> str:
        return (s or "").strip()

    def _same_ci(self, a: Optional[str], b: Optional[str]) -> bool:
        return self._norm(a).casefold() == self._norm(b).casefold()



            






class CVSkillsPipeline:
    """
    Orchestratore end-to-end con filtro dinamico per skill_type.

    Flow:
      1) Estrae skill dal CV (ExtractionData) + dedup su skill_name.
      2) Split per tipo:
         - filtered: skill con tipo in `skill_types_filter` (di default Conceptual/Technical).
         - other: tutte le altre (ritornate ma NON processate).
      3) Match (solo filtered) contro il master (ritorna SOLO present, con skill_type aggiunto).
      4) Enrich (solo missing delle filtered) -> Extended_Description (mantiene skill_type).
      5) VectorQueryChain.extract(use_hyde=False) sulle missing filtrate:
         - rag_matched: skill_name == target AND matched_skill != None (riporta anche skill_type)
         - not_matched: tutti gli altri (riporta anche skill_type)

    Output (schema sintetico):
    {
      "extracted_skills": [...],   # tutte dedup (con skill_type)
      "other": [...],              # estratte con skill_type NON filtrato (non processate)
      "match": {
        "present": [...],          # SOLO matchate nel master (con skill_type),
        "matches_df": <Spark DF>
      },
      "enrichment": [...],         # arricchite per le missing (con skill_type)
      "rag": {
        "rag_matched": [...],      # con skill_type
        "not_matched": [...]       # con skill_type
      }
    }
    """

    def __init__(
        self,
        *,
        llm_extract: Any,
        llm_desc: Any,
        llm_vector: Any,
        collection_name: str,
        id_key:str="id",
        entity_key:Optional[str],
        metadata_keys:Optional[List[str]],
        prompt_skills: str = prompt_template_general_english,
        prompt_desc:  Optional[str] = prompt_extended_description,
        prompt_hyde:  Optional[str] = None,
        prompt_extract: Optional[str] = prompt_extract_rag_skills,  # deve produrre ExtractResultRag
        extractor_concurrency: int = 6,
        desc_batch_size: int = 150,
        vector_k: int = 5,
        vector_pydantic_class:Optional[type[BaseModel]] = ExtractResultRag,
        # Filtro dinamico per i tipi da processare
        skill_types_filter: Optional[Iterable[SkillType]] = (
            SkillType.CONCEPTUAL_TECHNICAL_SKILL,
            SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,
        ),
    ) -> None:
        self.llm_extract = llm_extract
        self.llm_desc = llm_desc
        self.llm_vector = llm_vector

        self.collection_name= collection_name
        self.id_key=id_key
        self.entity_key=entity_key
        self.metadata_keys=metadata_keys

        self.prompt_skills = prompt_skills
        self.prompt_desc = prompt_desc
        self.prompt_hyde = prompt_hyde
        self.prompt_extract = prompt_extract

        
        self.extractor_concurrency = extractor_concurrency
        self.desc_batch_size = desc_batch_size
        self.vector_k = vector_k

     
        self.vector_pydantic_class = vector_pydantic_class

        self.skill_types_filter = tuple(skill_types_filter) if skill_types_filter is not None else None

    @property
    def entity_name(self):
        if self.entity_key:
            return self.entity_key
        else:
            if not self.metadata_keys:
                raise ValueError(f"Errore in {self.__class__.__name__}, mancano gli argomenti self.entity_key e self.metadata_keys")
            elif len(self.metadata_keys)>1:
                raise  ValueError(f"Errore in {self.__class__.__name__}. Senza entity_key la lunghezza massima di  metadata_keys é 1")
            else:
                return self.metadata_keys[0]




    # ----------------------------- PUBLIC API ----------------------------- #

    async def run(self, cv_text: str) -> Dict[str, Any]:
     
        # 1) Estrazione + dedup
        extracted = await self._extract_and_dedup(cv_text)


        # Lookup per tipo: name(casefold) -> skill_type
        type_by_name = {e["skill_name"].casefold(): e.get("skill_type") for e in extracted}

        # 2) Split per tipo (dinamico)
        filtered, other = self._split_by_type(extracted)

        # 3) Match SOLO sulle filtered
        matching_results = await self._match_skills(filtered)

        # 3b) Arricchisci con skill_type (dal lookup)
        matched_results_enriched_type = []
        for item in  matching_results:
            stype = type_by_name.get((item["skill_name"] or "").casefold())
            item2 = dict(item)
            item2["skill_type"] = stype
            matched_results_enriched_type.append(item2)
        
        missing=[]
        matched=[]
        for item in matching_results:
            if not item.get("matched_skill") or item.get(self.id_key):
                missing.append(item)
            else:
                matched.append(item)


        # 4) Enrich SOLO per le missing filtered (aggiungi skill_type)

        missing_names = [m["skill_name"] for m in missing]
        enriched = await self._enrich_missing(missing_names)
        for rec in enriched:
            rec["skill_type"] = type_by_name.get((rec["skill_name"] or "").casefold())

        # 5) Vector suggestions SOLO sulle missing filtered (use_hyde=False)
        vqs = await self._vector_suggest(enriched)

        
        missing_rag=[]
        matched_rag=[]
        for item in vqs:
            if not item.get("matched_skill") or item.get("matched_id"):
                missing_rag.append(item)
            else:
                matched_rag.append(item)


        return {
            "extracted_skills":matched+matched_rag,  # tutte, dedup
            "other": other,                 # non processate perché tipo non filtrato
            "not_found":missing_rag,
            "enriched": missing
        }

    def run_sync(self, cv_text: str) -> Dict[str, Any]:
        return asyncio.run(self.run(cv_text))

    # ---------------------------- IMPLEMENTATION --------------------------- #

    async def _extract_and_dedup(self, cv_text: str) -> List[Dict[str, Any]]:
        parser = PydanticOutputParser(pydantic_object=ExtractionData)
        extractor = _SkillsExtractor(
            llm=self.llm_extract,
            prompt_str=self.prompt_skills,
            pydantic_class=ExtractionData,
            parser=parser,
            use_punctuation_model=True,
            concurrency=self.extractor_concurrency,
        )
        chunks = await extractor.process(cv_text)

        # Flatten + dedup per skill_name (case-insensitive), merge sinonimi, preserva skill_type
        seen: Dict[str, Dict[str, Any]] = {}
        for ch in chunks:
            for s in (ch.get("skills") or []):
                name = (s.get("skill_name") or "").strip()
                if not name:
                    continue
                key = name.casefold()
                syns = list(dict.fromkeys((s.get("skill_synonyms") or [])))
                if key not in seen:
                    seen[key] = {
                        "skill_name": name,
                        "skill_type": s.get("skill_type"),
                        "skill_synonyms": syns,
                    }
                else:
                    prev = seen[key]["skill_synonyms"] or []
                    seen[key]["skill_synonyms"] = list(dict.fromkeys(prev + syns))
        return list(seen.values())

    def _split_by_type(self, extracted: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Ritorna (filtered, other) secondo self.skill_types_filter (se None -> niente filtro, tutto filtered)."""
        if not self.skill_types_filter:
            return extracted, []
        allowed = {t for t in self.skill_types_filter}
        filtered, other = [], []
        for e in extracted:
            if e.get("skill_type") in allowed:
                filtered.append(e)
            else:
                other.append(e)
        return filtered, other

    async def _match_skills(
        self, extracted_filtered: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Any]:
        skills_input = [
            {"skill_name": s["skill_name"], "skill_synonyms": s.get("skill_synonyms") or []}
            for s in extracted_filtered
        ]
        out = match_skills_id(skills_input)
        
        for e in out:
            id_v = e.pop("matched_id")
            e[self.id_key]=id_v

        return out 

    async def _enrich_missing(self, missing_names: List[str]) -> List[Dict[str, Any]]:
        if not missing_names:
            return []
        desc_chain = AsyncSimpleChain(
            llm=self.llm_desc,
            prompt_str=self.prompt_desc,
            outputstructured=False,
        )
        task = BatchTaskLocal(
            chain=desc_chain,
            input_cols=["skill_name"],
            mapping={"skill_name": "technology"},
            rename_map={"technology": "skill_name", "content": "Extended_Description"},
            batch_size=self.desc_batch_size,
            distinct=True,
            lower_all=False,
        )
        flat_records = [{"skill_name": n} for n in missing_names]
        results = await task.run(flat_records)
        return results  # [{"skill_name","Extended_Description"}]

    async def _vector_suggest(
        self, enriched: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Input: enriched (solo missing filtrate), ogni item con {"skill_name","Extended_Description", "skill_type"}
        Output: [{"skill_name": ..., "skill_type": ..., "suggestions": ExtractResultRag | None}, ...]
        """
        if not enriched:
            return []
        
        
        vqc = VectorQueryChain(
            llm=self.llm_vector,
            prompt_extract=self.prompt_extract,  # deve produrre ExtractResultRag
            collection_name=self.collection_name,
            id_key=self.id_key,
            metadata_keys=self.metadata_keys,
            entity_key=self.entity_key,
            k=self.vector_k,
            pydantic_class_extraction=self.vector_pydantic_class,
            context_key="context",
            flag_hyde=False,  # niente HYDE
        )

        async def _one(e: Dict[str, Any]) -> Dict[str, Any]:
            sname = e.get("skill_name", "")
            stype = e.get("skill_type")
            q = e.get("Extended_Description") or e.get("content") or ""
            if not q:
                raise ValueError(f"errore in _one {self.__class__._vector_suggest.__name__}")
            result,identifiers = await vqc.extract(item=sname, query=q, use_hyde=False)
            control= (self._same_ci(result["matched_skill"], identifier[self.entity_name]) for identifier in identifiers)
            if result["matched_skill"] is None or not any(control):
                out={
                    "skill_name": sname,
                    "skill_type": stype,
                    "matched_skill": None,
                    f"{self.id_key}": None
                }
            else:
                for identifier,e in zip(identifiers,control):
                    if e:
                        out={
                            "skill_name": sname,
                            "skill_type": stype,
                            "matched_skill": result["matched_skill"],
                            f"{self.id_key}": identifier[self.id_key]
                        }




            return out

        return await asyncio.gather(*[_one(e) for e in enriched])


    @staticmethod
    def _norm(s: Optional[str]) -> str:
        return (s or "").strip()

    def _same_ci(self, a: Optional[str], b: Optional[str]) -> bool:
        return self._norm(a).casefold() == self._norm(b).casefold()

   





# esempio utilizzo
# pipe = CVSkillsPipeline(
#     llm_extract=llm, llm_desc=llm, llm_vector=llm,
#     vs_endpoint_name="my-endpoint",
#     vs_index_fullname="cat.schema.index",
#     skill_types_filter=(  # dinamico
#         SkillType.CONCEPTUAL_TECHNICAL_SKILL,
#         SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,
#     ),
#     prompt_extract=prompt_extract_al_tuo_schema,
#     vector_parser=PydanticOutputParser(pydantic_object=ExtractResultRag),
# )





