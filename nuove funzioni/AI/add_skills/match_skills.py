from __future__ import annotations
import asyncio, logging, json, time
from typing import Any, Dict, Iterable, List, Optional, Sequence
from pydantic import BaseModel
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.core.AI_batchclass import BatchTaskLocal
from AI.core.AI_vector_query import VectorQueryChain
from AI.cv_skills_extractor.pydantic_models import ExtractResultRag
from AI.cv_skills_extractor.prompts import  prompt_extract_rag_skills
from db.skills_roles.matching import match_skills_id  # rispetta: skill_name, matched_skill, matched_id
from AI.prompts import prompt_hyde_query_skills
from AI.add_skills.utils import _listify, _norm, _same_ci
# --- logging utils (opzionali) ---
logger = logging.getLogger("skills.add")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

def _json(x, maxlen=500):
    try:
        s = json.dumps(x, ensure_ascii=False)
        return s if len(s) <= maxlen else s[:maxlen] + "…"
    except Exception:
        return str(x)

def _sample(seq: Sequence, k: int = 5):
    seq = list(seq)[:k]
    return seq

class _Timer:
    def __init__(self, label: str):
        self.label = label
        self.t0 = None
    def __enter__(self):
        self.t0 = time.perf_counter()
    def __exit__(self, *_):
        dt = (time.perf_counter() - self.t0) * 1000
        logger.info(f"{self.label} in {dt:.1f} ms")



def _extract_synonyms(record: Dict[str, Any]) -> List[str]:
    for k in ("Synonyms_Skill", "Skunonums_skill", "synonyms"):
        if k in record:
            return [v for v in _listify(record.get(k)) if isinstance(v, str) and _norm(v)]
    return []

from AI.config.decorator import inject_llm_models

@inject_llm_models
async def look_for_skills(
    skills: Iterable[str],
    *,
    # === NEW: abilita/disabilita RAG ===
    do_rag: bool = True,

    # === opzionale: genera sinonimi prima del match ===
    generate_synonyms: bool = False,
    llm_syn: Any = None,
    prompt_more_professional_nodesc: Optional[str] = None,
    TechSkillSynonyms:Optional[BaseModel] = None,
    sem_syn150: Any = None,

    # === LLM & Vector wiring ===
    llm_desc: Any = None,
    llm_vector: Any = None,
    collection_name: str = "",
    embeddings: Any = None,

    # === Master keys ===
    canonical_key: str = "Skill",
    id_key: str = "id",

    # === Prompt & RAG ===
    prompt_desc: str = prompt_hyde_query_skills,
    prompt_extract: str = prompt_extract_rag_skills,
    vector_k: int = 5,

    # === Batch & policy ===
    desc_batch_size: int = 150,
    require_exact_rag_match: bool = True,

    # === Log ===
    verbose: bool = True,
    **kwargs
) -> Dict[str, Any]:
    """
    Output:
      - already_present: [{skill_name, matched_skill, matched_id}]
      - resolved_by_rag: [{skill_name, matched_skill, matched_id}]   (vuoto se do_rag=False)
      - to_insert:       [{Skill, Extended_Description}]
    """
    # 0) dedup input
    with _Timer("dedup"):
        seen: Dict[str, Dict[str, Any]] = {}
        # NB: convertiamo a lista per poter loggare length senza consumare l'iterable
        skills_list = list(skills)
        for raw in skills_list:
            name = _norm(raw)
            if not name:
                continue
            k = name.casefold()
            if k not in seen:
                seen[k] = {"skill_name": name, "skill_synonyms": []}
        input_records = list(seen.values())

    if verbose:
        logger.info(f"Input raw: {len(skills_list)} | Unici: {len(input_records)}")
        logger.debug(f"Esempi input: {_sample([r['skill_name'] for r in input_records], 5)}")

    if not input_records:
        return {"already_present": [], "resolved_by_rag": [], "to_insert": []}

    # 0.b) opzionale generazione sinonimi prima del match
    if generate_synonyms:
        if not all([llm_syn, prompt_more_professional_nodesc, TechSkillSynonyms is not None]):
            raise ValueError("generate_synonyms=True richiede llm_syn, prompt_more_professional_nodesc e TechSkillSynonyms.")
        syn_chain = AsyncSimpleChain(
            llm=llm_syn,
            prompt_str=prompt_more_professional_nodesc,
            pydantic_class=TechSkillSynonyms,
            semaphore=sem_syn150,
        )
        task_syn = BatchTaskLocal(
            chain=syn_chain,
            input_cols=["skill_name"],
            rename_map={"technology": "skill_name", "most_known_version": "NameKnown_Skill", "synonyms": "Synonyms_Skill"},
            mapping={"skill_name": "technology"},
            batch_size=150,
        )
        with _Timer("generate_synonyms"):
            syn_out = await task_syn.run(input_records)
        input_for_match = []
        for r in syn_out:
            syns = _extract_synonyms(r)
            input_for_match.append({"skill_name": r["skill_name"], "skill_synonyms": syns})
        if verbose:
            logger.info("Sinonimi generati per il match")
            logger.debug(_json(_sample(input_for_match, 5)))
    else:
        input_for_match = input_records

    # 1) match
    with _Timer("match_skills_id"):
        matched_rows = match_skills_id(input_for_match)

    already_present: List[Dict[str, Any]] = []
    missing_for_enrich: List[Dict[str, Any]] = []
    for row in matched_rows:
        if row.get("matched_id") is not None:
            already_present.append({
                "skill_name": row["skill_name"],
                "matched_skill": row["matched_skill"],
                "matched_id": row["matched_id"],
            })
        else:
            if _norm(row.get("skill_name")):
                missing_for_enrich.append({"skill_name": row["skill_name"]})

    if verbose:
        logger.info(f"Match → trovati: {len(already_present)} | mancanti: {len(missing_for_enrich)}")
        logger.debug("Esempi matched: " + _json(_sample(already_present, 5)))
        logger.debug("Esempi missing: " + _json(_sample([m['skill_name'] for m in missing_for_enrich], 5)))

    # 2) enrichment
    enriched: List[Dict[str, Any]] = []
    if missing_for_enrich:
        if not llm_desc:
            raise ValueError("llm_desc è richiesto per l'enrichment.")
        desc_chain = AsyncSimpleChain(llm=llm_desc, prompt_str=prompt_desc, outputstructured=False)
        task = BatchTaskLocal(
            chain=desc_chain,
            input_cols=["skill_name"],
            mapping={"skill_name": "technology"},
            rename_map={"technology": "skill_name", "content": "Extended_Description"},
            batch_size=desc_batch_size,
            distinct=True,
            lower_all=False,
        )
        flat = [{"skill_name": r["skill_name"]} for r in missing_for_enrich]
        with _Timer("enrichment"):
            enriched = await task.run(flat)
        if verbose:
            logger.info(f"Enrichment → arricchite: {len(enriched)} (batch={desc_batch_size})")
            logger.debug("Esempi enrichment: " + _json(_sample(
                [{"skill_name": e["skill_name"], "Extended_Description": (e.get("Extended_Description") or "")[:160] + "…"} for e in enriched], 3)))

    # 3) RAG (opzionale con do_rag)
    resolved_by_rag: List[Dict[str, Any]] = []
    still_missing_names: List[str] = []

    if do_rag and enriched:
        if not all([llm_vector, collection_name, embeddings]):
            raise ValueError("Per il RAG servono llm_vector, collection_name, embeddings.")
        vqc = VectorQueryChain(
            llm=llm_vector,
            prompt_extract=prompt_extract,
            collection_name=collection_name,
            embeddings=embeddings,
            id_key=id_key,
            metadata_keys=[canonical_key],
            entity_key=canonical_key,
            k=vector_k,
            pydantic_class_extraction=ExtractResultRag,
            context_key="context",
            flag_hyde=False,
        )

        async def _one(e: Dict[str, Any]) -> Dict[str, Any]:
            sname = e.get("skill_name", "")
            q = e.get("Extended_Description") or ""
            if not q:
                return {"skill_name": sname, "rag": None, "identifiers": None}
            result, identifiers = await vqc.extract(item=sname, query=q, use_hyde=False)
                    
            if verbose:
                logger.info(f"Skill to find: {sname} , Identifiers: {identifiers} ")
                
            return {"skill_name": sname, "rag": result, "identifiers": identifiers}

        with _Timer("RAG extract"):
            rag_out = await asyncio.gather(*(_one(e) for e in enriched))

        chosen = 0
        for rec in rag_out:
            rag = rec["rag"] or {}
            identifiers = rec.get("identifiers") or []
            target = _norm(rag.get("matched_skill"))
            if not target or not identifiers:
                still_missing_names.append(rec["skill_name"])
                continue
            checks = [_same_ci(target, _norm(ident.get(canonical_key))) for ident in identifiers]
            if require_exact_rag_match and not any(checks):
                still_missing_names.append(rec["skill_name"])
                continue
            chosen_ident = None
            for ident, ok in zip(identifiers, checks):
                if ok:
                    chosen_ident = ident
                    break
            if chosen_ident and chosen_ident.get(id_key) is not None:
                resolved_by_rag.append({
                    "skill_name": rec["skill_name"],
                    "matched_skill": target,
                    "matched_id": chosen_ident[id_key],
                })
                chosen += 1
            else:
                still_missing_names.append(rec["skill_name"])

        if verbose:
            logger.info(f"RAG → items: {len(enriched)} | scelti: {chosen} | unresolved: {len(still_missing_names)}")
    else:
        # RAG disattivato o niente enriched: tutto ciò che è enriched va in to_insert
        still_missing_names = [e["skill_name"] for e in enriched]
        if verbose and not do_rag:
            logger.info("RAG disattivato (do_rag=False): salto retrieve/extract e mando le mancanti direttamente a to_insert.")

    # 4) to_insert
    enrich_map = {e["skill_name"].casefold(): e for e in enriched}
    to_insert: List[Dict[str, Any]] = []
    for name in still_missing_names:
        ek = name.casefold()
        e = enrich_map.get(ek, {})
        to_insert.append({
            canonical_key: e.get("skill_name") or name,                   # "Skill"
            "Extended_Description": e.get("Extended_Description", ""),
        })

    if verbose:
        logger.info(f"Output → already_present: {len(already_present)} | resolved_by_rag: {len(resolved_by_rag)} | to_insert: {len(to_insert)}")
        logger.debug("Esempi to_insert: " + _json(_sample(to_insert, 5)))

    return {
        "already_present": already_present,
        "resolved_by_rag": resolved_by_rag,
        "to_insert": to_insert,
    }


def look_for_skills_sync(*args, **kwargs) -> Dict[str, Any]:
    try:
        return asyncio.run(look_for_skills(*args, **kwargs))
    except RuntimeError:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(look_for_skills(*args, **kwargs))
