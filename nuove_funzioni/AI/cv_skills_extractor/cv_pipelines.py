
from __future__ import annotations
import asyncio


from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel
from typing import Any, Dict, List, Optional, Tuple, Iterable, Literal
from dataclasses import dataclass

# Import from AI modules
from AI.cv_skills_extractor.skills_extractor import SkillsExtractor as _SkillsExtractor
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.core.AI_batchclass import BatchTaskLocal
from AI.core.AI_vector_query import VectorQueryChain

# Import pydantic models
from AI.cv_skills_extractor.pydantic_models import (
    ExtractionData,
    ExtractResultRag,
    SkillType,
    SeniorityAssessment,
    ExtractResultRagRole
)

# Import prompts
from AI.cv_skills_extractor.prompts import (
    prompt_template_general_english,
    prompt_extended_description,
    prompt_extract_rag_skills,
    prompt_extract_seniority_and_others,
    prompt_extended_description_roles,
    prompt_extract_rag_roles
)

# Import database utilities
from db.skills_roles.matching import match_skills_id, match_role
from db.skills_roles.reader import get_role_by_subrole_id
 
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
      - order: ordine per l'esecuzione sequenziale ("role","skills") o viceversa
      - timeout: timeout globale (in secondi) sull'esecuzione complessiva

    Token Tracking:
      - total_tokens: numero totale di token usati
      - total_cost: costo totale in USD
      - token_breakdown: dettaglio token per step
    """
    llm_role: Any
    llm_extract: Any
    llm_desc: Any
    llm_vector: Any
    embeddings: Any  # OpenAI embeddings model for vector search
    vs_endpoint_name: str
    vs_index_fullname: str

    # istanze interne create al primo uso
    _role_pipe: Optional[ExtractRoleSeniority] = None
    _skills_pipe: Optional[CVSkillsPipeline] = None

    # Token tracking attributes
    total_tokens: int = 0
    total_cost: float = 0.0
    token_breakdown: Dict[str, Dict[str, Any]] = None

    # Model pricing (per 1K tokens) - Updated October 2025
    model_pricing: Dict[str, Dict[str, float]] = None

    def __post_init__(self):
        """Initialize token tracking attributes"""
        if self.token_breakdown is None:
            self.token_breakdown = {}
        if self.model_pricing is None:
            self.model_pricing = {
                "gpt-4o": {
                    "input": 0.0025 / 1000,   # $0.0025 per 1K input tokens
                    "output": 0.010 / 1000    # $0.010 per 1K output tokens
                },
                "gpt-4": {
                    "input": 0.03 / 1000,
                    "output": 0.06 / 1000
                },
                "gpt-4o-mini": {
                    "input": 0.00015 / 1000,
                    "output": 0.0006 / 1000
                },
                "gpt-3.5-turbo": {
                    "input": 0.0005 / 1000,
                    "output": 0.0015 / 1000
                }
            }

    def _track_tokens(self, step_name: str, usage_data: Dict[str, Any], model: str = "gpt-4") -> None:
        """
        Track token usage from LLM response

        Args:
            step_name: Nome dello step (es. "skills_extraction", "role_classification")
            usage_data: Dizionario con prompt_tokens, completion_tokens, total_tokens
            model: Nome del modello usato
        """
        if not usage_data:
            return

        prompt_tokens = usage_data.get("prompt_tokens", 0)
        completion_tokens = usage_data.get("completion_tokens", 0)
        total_tokens = usage_data.get("total_tokens", prompt_tokens + completion_tokens)

        # Get pricing for model
        pricing = self.model_pricing.get(model, self.model_pricing["gpt-4"])

        # Calculate cost
        cost = (prompt_tokens * pricing["input"]) + (completion_tokens * pricing["output"])

        # Store breakdown
        self.token_breakdown[step_name] = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "cost": round(cost, 6),
            "model": model
        }

        # Update totals
        self.total_tokens += total_tokens
        self.total_cost += cost

        print(f"[Token Tracking] {step_name}: {total_tokens} tokens, ${cost:.6f} ({model})")

    def get_token_summary(self) -> Dict[str, Any]:
        """
        Get complete token tracking summary

        Returns:
            Dictionary with llm_tokens_used, extraction_cost, model_used, token_breakdown
        """
        # Determine most used model
        models_used = [step["model"] for step in self.token_breakdown.values()]
        most_used_model = max(set(models_used), key=models_used.count) if models_used else "gpt-4"

        return {
            "llm_tokens_used": self.total_tokens,
            "extraction_cost": round(self.total_cost, 6),
            "model_used": most_used_model,
            "token_breakdown": self.token_breakdown
        }

    def reset_token_tracking(self) -> None:
        """Reset token tracking for new analysis"""
        self.total_tokens = 0
        self.total_cost = 0.0
        self.token_breakdown = {}

    def _ensure_pipes(self) -> None:
        if self._role_pipe is None:
            self._role_pipe = ExtractRoleSeniority(
                llm_role=self.llm_role,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                embeddings=self.embeddings,
                collection_name="role_sub_role_vs",
                entity_key="sub_role",
                metadata_keys=["sub_role"],
                id_key="id_sub_role"
            )
        if self._skills_pipe is None:
            self._skills_pipe = CVSkillsPipeline(
                llm_extract=self.llm_extract,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                embeddings=self.embeddings,
                collection_name="extended_descriptions_skills",
                entity_key="Skill",
                metadata_keys=["Skill"],
                id_key="id"
            )

    async def _run_role(self, cv_text: str) -> Dict[str, Any]:
        import logging
        logger = logging.getLogger(__name__)

        logger.info("[ANALYSIS CV DEBUG] ========== _run_role started ==========")
        self._ensure_pipes()
        assert self._role_pipe is not None
        out = await self._role_pipe.run(cv_text)

        logger.info(f"[ANALYSIS CV DEBUG] Role pipeline output type: {type(out)}")
        logger.info(f"[ANALYSIS CV DEBUG] Role pipeline output keys: {out.keys() if isinstance(out, dict) else 'NOT A DICT'}")
        logger.info(f"[ANALYSIS CV DEBUG] Role pipeline output: {out}")

        result = {"role": out}
        logger.info(f"[ANALYSIS CV DEBUG] ✅ _run_role returning: {result}")
        return result

    async def _run_skills(self, cv_text: str) -> Dict[str, Any]:
        import logging
        logger = logging.getLogger(__name__)

        logger.info("[ANALYSIS CV DEBUG] ========== _run_skills started ==========")
        self._ensure_pipes()
        assert self._skills_pipe is not None
        out = await self._skills_pipe.run(cv_text)

        logger.info(f"[ANALYSIS CV DEBUG] Skills pipeline output type: {type(out)}")
        logger.info(f"[ANALYSIS CV DEBUG] Skills pipeline output keys: {out.keys() if isinstance(out, dict) else 'NOT A DICT'}")
        if isinstance(out, dict):
            logger.info(f"[ANALYSIS CV DEBUG] Skills['extracted_skills'] count: {len(out.get('extracted_skills', []))}")
            logger.info(f"[ANALYSIS CV DEBUG] Skills['not_found'] count: {len(out.get('not_found', []))}")

        result = {"skills": out}
        logger.info(f"[ANALYSIS CV DEBUG] ✅ _run_skills returning with 'skills' key")
        return result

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
        Ritorna un dict con possibili chiavi: {"role": ..., "skills": ..., "tokens_used": ...}
        In caso di eccezioni, ritorna anche {"errors": {...}} con dettagli.

        Token tracking is automatically included in the response.
        """
        # Reset token tracking for this analysis
        self.reset_token_tracking()

        self._ensure_pipes()

        async def _run_both_parallel() -> Dict[str, Any]:
            import logging
            logger = logging.getLogger(__name__)

            logger.info("[ANALYSIS CV DEBUG] ========== Starting parallel execution ==========")
            # creiamo task separati per poter cancellare l'altro in caso di failure
            task_role = asyncio.create_task(self._run_role(cv_text))
            task_skills = asyncio.create_task(self._run_skills(cv_text))
            tasks = {task_role: "role", task_skills: "skills"}
            results: Dict[str, Any] = {}
            errors: Dict[str, str] = {}

            try:
                done, pending = await asyncio.wait(tasks.keys(), return_when=asyncio.ALL_COMPLETED)
                logger.info(f"[ANALYSIS CV DEBUG] Tasks completed: {len(done)} done, {len(pending)} pending")

                for t in done:
                    name = tasks[t]
                    logger.info(f"[ANALYSIS CV DEBUG] Processing result for task: {name}")
                    try:
                        res = t.result()
                        logger.info(f"[ANALYSIS CV DEBUG] Task '{name}' result type: {type(res)}")
                        logger.info(f"[ANALYSIS CV DEBUG] Task '{name}' result keys: {res.keys() if isinstance(res, dict) else 'NOT A DICT'}")
                        results.update(res)
                        logger.info(f"[ANALYSIS CV DEBUG] ✅ Task '{name}' succeeded")
                    except Exception as e:  # noqa: BLE001
                        logger.error(f"[ANALYSIS CV DEBUG] ❌ Task '{name}' failed: {repr(e)}")
                        errors[name] = repr(e)

                # se qualcosa è rimasto pending (non dovrebbe con ALL_COMPLETED), cancelliamo
                for p in pending:
                    p.cancel()
            finally:
                # cleanup: assicurati di cancellare task ancora vivi
                for t in tasks:
                    if not t.done():
                        t.cancel()

            logger.info(f"[ANALYSIS CV DEBUG] Parallel execution complete. Results keys: {results.keys()}")
            logger.info(f"[ANALYSIS CV DEBUG] Errors: {errors}")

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
            import logging
            logger = logging.getLogger(__name__)

            logger.info(f"[ANALYSIS CV DEBUG] ========== Starting _inner() with which='{which}', parallel={parallel} ==========")

            if which == "role":
                result = await self._run_role(cv_text)
            elif which == "skills":
                result = await self._run_skills(cv_text)
            else:
                if parallel:
                    result = await _run_both_parallel()
                else:
                    result = await _run_both_sequential()

            logger.info(f"[ANALYSIS CV DEBUG] Before adding token tracking - result type: {type(result)}")
            logger.info(f"[ANALYSIS CV DEBUG] Before adding token tracking - result keys: {result.keys() if isinstance(result, dict) else 'NOT A DICT'}")

            # Check for 'role' and 'skills' keys
            if isinstance(result, dict):
                has_role = "role" in result
                has_skills = "skills" in result
                has_errors = "errors" in result
                logger.info(f"[ANALYSIS CV DEBUG] Result structure check:")
                logger.info(f"[ANALYSIS CV DEBUG]   - 'role' key present: {has_role}")
                logger.info(f"[ANALYSIS CV DEBUG]   - 'skills' key present: {has_skills}")
                logger.info(f"[ANALYSIS CV DEBUG]   - 'errors' key present: {has_errors}")

                if has_role:
                    logger.info(f"[ANALYSIS CV DEBUG]   - result['role'] type: {type(result['role'])}")
                    if isinstance(result['role'], dict):
                        logger.info(f"[ANALYSIS CV DEBUG]   - result['role'] keys: {result['role'].keys()}")
                else:
                    logger.error(f"[ANALYSIS CV DEBUG]   ❌ 'role' key MISSING in result!")

                if has_skills:
                    logger.info(f"[ANALYSIS CV DEBUG]   - result['skills'] type: {type(result['skills'])}")
                    if isinstance(result['skills'], dict):
                        logger.info(f"[ANALYSIS CV DEBUG]   - result['skills'] keys: {result['skills'].keys()}")
                else:
                    logger.error(f"[ANALYSIS CV DEBUG]   ❌ 'skills' key MISSING in result!")

                if has_errors:
                    logger.error(f"[ANALYSIS CV DEBUG]   - Errors present: {result['errors']}")

            # Add token tracking summary to result
            result["tokens_used"] = self.total_tokens
            result["extraction_cost"] = round(self.total_cost, 6)
            result["token_breakdown"] = self.token_breakdown

            logger.info(f"[ANALYSIS CV DEBUG] ✅ Final result keys after token tracking: {result.keys()}")
            logger.info(f"[ANALYSIS CV DEBUG] ✅ Returning result from _inner()")

            return result

        if timeout is not None:
            try:
                return await asyncio.wait_for(_inner(), timeout=timeout)
            except asyncio.TimeoutError:
                return {
                    "errors": {"global": f"Timed out after {timeout} seconds"},
                    "tokens_used": self.total_tokens,
                    "extraction_cost": round(self.total_cost, 6)
                }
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
        embeddings: Any,  # CRITICAL: Embeddings for Qdrant vector search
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
        self.embeddings = embeddings  # Store embeddings for VectorQueryChain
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
            embeddings=self.embeddings,  # CRITICAL: Pass embeddings for vector search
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

            # Convert generator to list to allow multiple iterations
            control_list = [self._same_ci(result["matched_role"], identifier[self.entity_name]) for identifier in identifiers]

            if result["matched_role"] is None or not any(control_list):
                out={
                    "role":rname,
                    "id_role": None,
                    "id_sub_role":None,
                    "matched_role": None,
                    "matched_sub_role": None
                }
            else:
                # Find first matching identifier
                for identifier, is_match in zip(identifiers, control_list):
                    if is_match:
                        father=get_role_by_subrole_id(identifier[self.id_key])
                        out={
                            "role":rname,
                            "id_role": father["id_role"],
                            "id_sub_role":identifier[self.id_key],
                            "matched_role": father["Role"],
                            "matched_sub_role":  identifier[self.entity_name]
                        }
                        break  # Exit after first match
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
        import logging
        logger = logging.getLogger(__name__)

        logger.info(f"[ROLE MATCH DEBUG] ========== Starting _run_match ==========")
        logger.info(f"[ROLE MATCH DEBUG] Input role_seniority_dict type: {type(role_seniority_dict)}")
        logger.info(f"[ROLE MATCH DEBUG] Input role_seniority_dict keys: {role_seniority_dict.keys() if isinstance(role_seniority_dict, dict) else 'NOT A DICT'}")
        logger.info(f"[ROLE MATCH DEBUG] role_seniority_dict content: {role_seniority_dict}")

        # Check for 'subtrack' key safely
        subtrack_value = role_seniority_dict.get("subtrack")
        logger.info(f"[ROLE MATCH DEBUG] subtrack value: {subtrack_value} (empty: {not subtrack_value})")

        if not subtrack_value:
            flag = False
            role_to_match = role_seniority_dict["role"]
            logger.info(f"[ROLE MATCH DEBUG] No subtrack - using role: '{role_to_match}'")
            match = await self._match(role_to_match)
        else:
            flag = True
            role_to_match = subtrack_value
            logger.info(f"[ROLE MATCH DEBUG] Subtrack exists - using subtrack: '{role_to_match}'")
            match = await self._match(role_to_match)

        logger.info(f"[ROLE MATCH DEBUG] Match result type: {type(match)}")
        logger.info(f"[ROLE MATCH DEBUG] Match result: {match}")

        if match:
            logger.info(f"[ROLE MATCH DEBUG] ✅ Direct match found!")
            match["track"] = role_seniority_dict["track"]
            match["free_role"] = role_seniority_dict["role"]
            logger.info(f"[ROLE MATCH DEBUG] Final match result: {match}")
            return match
        else:
            logger.info(f"[ROLE MATCH DEBUG] ❌ No direct match - trying RAG/vector search...")
            if flag:
                aux_dict = {
                    "role": role_seniority_dict["subtrack"]
                }
                logger.info(f"[ROLE MATCH DEBUG] Using subtrack for RAG: '{role_seniority_dict['subtrack']}'")
            else:
                aux_dict = {
                    "role": role_seniority_dict["role"]
                }
                logger.info(f"[ROLE MATCH DEBUG] Using role for RAG: '{role_seniority_dict['role']}'")

            logger.info(f"[ROLE MATCH DEBUG] Calling _enrich_missing for role...")
            aux_dict["Extended_Description"] = await self._enrich_missing(aux_dict)
            logger.info(f"[ROLE MATCH DEBUG] Extended_Description length: {len(aux_dict.get('Extended_Description', ''))} chars")

            logger.info(f"[ROLE MATCH DEBUG] Calling _vector_suggest for role...")
            rag_result = await self._vector_suggest(aux_dict)
            logger.info(f"[ROLE MATCH DEBUG] RAG result type: {type(rag_result)}")
            logger.info(f"[ROLE MATCH DEBUG] RAG result keys: {rag_result.keys() if isinstance(rag_result, dict) else 'NOT A DICT'}")
            logger.info(f"[ROLE MATCH DEBUG] RAG result: {rag_result}")

            rag_result["track"] = role_seniority_dict["track"]
            rag_result["free_role"] = role_seniority_dict["role"]

            logger.info(f"[ROLE MATCH DEBUG] ✅ Final RAG result: {rag_result}")
            return rag_result

            

                    
    
    async def run(self, cv_text):

        
        analysis_role_seniority_chain = AsyncSimpleChain(
            llm=self.llm_role,
            prompt_str=self.prompt_role_seniority,
            pydantic_class=SeniorityAssessment,
            outputstructured=True,
        )
        role_seniority_dict=await analysis_role_seniority_chain({"text":cv_text})

        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"🔧 DEBUG: About to call _run_match with await - cv_pipelines.py:514")
        result_matching = await self._run_match(role_seniority_dict)
        logger.info(f"🔧 DEBUG: _run_match completed successfully")
        result_matching["seniority"]=role_seniority_dict["seniority"]
        result_matching["grade"]=role_seniority_dict["grade"]

        return result_matching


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
        embeddings: Any,  # CRITICAL: Embeddings for Qdrant vector search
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
        self.embeddings = embeddings  # Store embeddings for VectorQueryChain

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
        import logging
        logger = logging.getLogger(__name__)

        # 1) Estrazione + dedup
        extracted = await self._extract_and_dedup(cv_text)


        # Lookup per tipo: name(casefold) -> skill_type
        type_by_name = {e["skill_name"].casefold(): e.get("skill_type") for e in extracted}

        # 2) Split per tipo (dinamico)
        filtered, other = self._split_by_type(extracted)

        # 3) Match SOLO sulle filtered
        matching_results = await self._match_skills(filtered)
        logger.info(f"📊 Skills matching completed: {len(matching_results)} skills processed")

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
            # If matched_skill is present AND id exists, it's matched
            if item.get("matched_skill") and item.get(self.id_key):
                matched.append(item)
            else:
                missing.append(item)

        logger.info(f"✅ Matched skills (from DB): {len(matched)}")
        logger.info(f"❌ Missing skills (not in DB): {len(missing)}")
        if matched:
            logger.info(f"   Matched examples: {[m['skill_name'] for m in matched[:5]]}")
        if missing:
            logger.info(f"   Missing examples: {[m['skill_name'] for m in missing[:5]]}")


        # 4) Enrich SOLO per le missing filtered (aggiungi skill_type)

        missing_names = [m["skill_name"] for m in missing]
        logger.info(f"🔧 Enriching {len(missing_names)} missing skills with Extended_Description...")
        enriched = await self._enrich_missing(missing_names)
        logger.info(f"📝 Enrichment completed: {len(enriched)} skills enriched")
        for rec in enriched:
            rec["skill_type"] = type_by_name.get((rec["skill_name"] or "").casefold())

        # 5) Vector suggestions SOLO sulle missing filtered (use_hyde=False)
        logger.info(f"🔍 Running Qdrant vector search on {len(enriched)} enriched skills...")
        vqs = await self._vector_suggest(enriched)
        logger.info(f"🎯 Vector search completed: {len(vqs)} suggestions returned")

        
        missing_rag=[]
        matched_rag=[]
        for item in vqs:
            # If matched_skill is present AND id exists, it's matched
            if item.get("matched_skill") and item.get(self.id_key):
                matched_rag.append(item)
            else:
                missing_rag.append(item)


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
        import logging
        logger = logging.getLogger(__name__)

        # NOTE: No parser needed - SkillsExtractor uses outputstructured=True internally
        extractor = _SkillsExtractor(
            llm=self.llm_extract,
            prompt_str=self.prompt_skills,
            pydantic_class=ExtractionData,
            use_punctuation_model=True,
            concurrency=self.extractor_concurrency,
        )
        chunks = await extractor.process(cv_text)

        logger.info(f"🔍 Skills extractor returned {len(chunks)} chunks")
        for i, chunk in enumerate(chunks[:3]):  # Log first 3 chunks
            logger.info(f"  Chunk {i}: {chunk.keys() if isinstance(chunk, dict) else type(chunk)}")
            if isinstance(chunk, dict):
                # Check for errors first
                if chunk.get("error"):
                    logger.error(f"    ❌ ERROR in chunk {i}: {chunk.get('error_message', 'Unknown error')}")
                    logger.error(f"       Cause: {chunk.get('error_cause', 'Unknown cause')}")
                skills_in_chunk = chunk.get("skills", [])
                logger.info(f"    Skills in chunk: {len(skills_in_chunk) if isinstance(skills_in_chunk, list) else 'not a list'}")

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
        import logging
        logger = logging.getLogger(__name__)

        if not enriched:
            logger.info("[VECTOR SEARCH DEBUG] No enriched skills to process")
            return []

        logger.info(f"[VECTOR SEARCH DEBUG] Starting vector search for {len(enriched)} skills")
        logger.info(f"[VECTOR SEARCH DEBUG] Collection: {self.collection_name}, k={self.vector_k}")

        vqc = VectorQueryChain(
            llm=self.llm_vector,
            prompt_extract=self.prompt_extract,  # deve produrre ExtractResultRag
            collection_name=self.collection_name,
            embeddings=self.embeddings,  # CRITICAL: Pass embeddings for vector search
            id_key=self.id_key,
            metadata_keys=self.metadata_keys,
            entity_key=self.entity_key,
            k=self.vector_k,
            pydantic_class_extraction=self.vector_pydantic_class,
            context_key="context",
            flag_hyde=False,  # niente HYDE
        )
        logger.info("[VECTOR SEARCH DEBUG] VectorQueryChain initialized successfully")

        async def _one(e: Dict[str, Any]) -> Dict[str, Any]:
            sname = e.get("skill_name", "")
            stype = e.get("skill_type")
            q = e.get("Extended_Description") or e.get("content") or ""

            logger.info(f"[VECTOR SEARCH DEBUG] Processing skill: '{sname}' (type: {stype})")
            logger.info(f"[VECTOR SEARCH DEBUG]   Query length: {len(q)} chars")

            if not q:
                logger.error(f"[VECTOR SEARCH DEBUG] ❌ Empty query for skill '{sname}'")
                raise ValueError(f"errore in _one {self.__class__._vector_suggest.__name__}")

            # Vector search call
            logger.info(f"[VECTOR SEARCH DEBUG]   Calling vqc.extract(item='{sname}', query=..., use_hyde=False)")
            result, identifiers = await vqc.extract(item=sname, query=q, use_hyde=False)

            # DEBUG: Log result structure
            logger.info(f"[VECTOR SEARCH DEBUG]   ✅ vqc.extract() returned successfully")
            logger.info(f"[VECTOR SEARCH DEBUG]   Result type: {type(result)}")
            logger.info(f"[VECTOR SEARCH DEBUG]   Result keys: {result.keys() if isinstance(result, dict) else 'NOT A DICT'}")
            logger.info(f"[VECTOR SEARCH DEBUG]   Result['matched_skill']: {result.get('matched_skill') if isinstance(result, dict) else 'N/A'}")

            # DEBUG: Log identifiers structure
            logger.info(f"[VECTOR SEARCH DEBUG]   Identifiers type: {type(identifiers)}")
            if isinstance(identifiers, (list, tuple)):
                logger.info(f"[VECTOR SEARCH DEBUG]   Identifiers count: {len(identifiers)}")
                if len(identifiers) > 0:
                    logger.info(f"[VECTOR SEARCH DEBUG]   First identifier type: {type(identifiers[0])}")
                    logger.info(f"[VECTOR SEARCH DEBUG]   First identifier keys: {identifiers[0].keys() if isinstance(identifiers[0], dict) else 'NOT A DICT'}")
                    logger.info(f"[VECTOR SEARCH DEBUG]   First identifier['{self.entity_name}']: {identifiers[0].get(self.entity_name) if isinstance(identifiers[0], dict) else 'N/A'}")
                else:
                    logger.warning(f"[VECTOR SEARCH DEBUG]   ⚠️ EMPTY identifiers list for skill '{sname}'")
            else:
                logger.error(f"[VECTOR SEARCH DEBUG]   ❌ Identifiers is not a list/tuple: {identifiers}")

            # Convert generator to list to check bounds
            try:
                control = [self._same_ci(result["matched_skill"], identifier[self.entity_name]) for identifier in identifiers]
                logger.info(f"[VECTOR SEARCH DEBUG]   Control checks: {control}")
            except KeyError as ke:
                logger.error(f"[VECTOR SEARCH DEBUG]   ❌ KeyError in control generation: {ke}")
                logger.error(f"[VECTOR SEARCH DEBUG]   Missing key: {ke.args[0] if ke.args else 'unknown'}")
                raise
            except IndexError as ie:
                logger.error(f"[VECTOR SEARCH DEBUG]   ❌ IndexError in control generation: {ie}")
                logger.error(f"[VECTOR SEARCH DEBUG]   Likely cause: identifiers list is empty or malformed")
                raise

            # Default: no match
            out = {
                "skill_name": sname,
                "skill_type": stype,
                "matched_skill": None,
                f"{self.id_key}": None
            }

            logger.info(f"[VECTOR SEARCH DEBUG]   Checking match conditions...")
            logger.info(f"[VECTOR SEARCH DEBUG]   result['matched_skill'] is None: {result.get('matched_skill') is None}")
            logger.info(f"[VECTOR SEARCH DEBUG]   any(control): {any(control) if control else 'control is empty'}")

            if result["matched_skill"] is None or not any(control):
                # Keep default no-match output
                logger.info(f"[VECTOR SEARCH DEBUG]   ❌ No match found for '{sname}'")
            else:
                # Find matching identifier
                logger.info(f"[VECTOR SEARCH DEBUG]   ✅ Match found! Searching for matching identifier...")
                for idx, (identifier, e) in enumerate(zip(identifiers, control)):
                    logger.info(f"[VECTOR SEARCH DEBUG]     Checking identifier {idx}: e={e}")
                    if e:
                        logger.info(f"[VECTOR SEARCH DEBUG]     ✅ Match confirmed at index {idx}")
                        logger.info(f"[VECTOR SEARCH DEBUG]     identifier['{self.id_key}']: {identifier.get(self.id_key)}")
                        out = {
                            "skill_name": sname,
                            "skill_type": stype,
                            "matched_skill": result["matched_skill"],
                            f"{self.id_key}": identifier[self.id_key]
                        }
                        break  # Take first match

            logger.info(f"[VECTOR SEARCH DEBUG]   Final output for '{sname}': {out}")
            return out

        logger.info(f"[VECTOR SEARCH DEBUG] Starting asyncio.gather for {len(enriched)} skills...")
        results = await asyncio.gather(*[_one(e) for e in enriched])
        logger.info(f"[VECTOR SEARCH DEBUG] ✅ All vector searches completed. Results count: {len(results)}")
        return results


    @staticmethod
    def _norm(s: Optional[str]) -> str:
        return (s or "").strip()

    def _same_ci(self, a: Optional[str], b: Optional[str]) -> bool:
        return self._norm(a).casefold() == self._norm(b).casefold()

   






