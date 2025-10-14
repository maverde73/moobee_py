from __future__ import annotations
from typing import Any, Dict, List, Optional, Iterable, Tuple, Union
import asyncio
import pandas as pd
from sqlmodel import SQLModel
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import select, update
from db.context import DBContext
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.core.AI_batchclass import BatchTaskLocal
from AI.prompts import prompt_hyde_query_skills

from AI.config.decorator import inject_llm_models



# Models
from db.models import (
    Skills, ExtendedDescriptionsSkills, ExtendedTechSkillsRolesDescriptionsFull, Roles
)

# ====== MODELS (come da tue definizioni) ======

# ---------------------------------------------------------
# 1) UTIL: generazione NameKnown_Skill & Synonyms_Skill via BatchTaskLocal
# ---------------------------------------------------------
async def _generate_synonyms_and_known_name(
    to_insert: List[Dict[str, Any]],
    *,
    llm_syn: Any,
    prompt_more_professional_nodesc: str,
    TechSkillSynonyms: Any,
    sem_syn150: Any,
    batch_size: int = 150,
) -> List[Dict[str, Any]]:
    """
    Input: [{"Skill": "...", "Extended_Description": "..."}]
    Output: [{"Skill": s, "Extended_Description": ed, "NameKnown_Skill": nk, "Synonyms_Skill": [...]}]
    """
    if not to_insert:
        return []

    # BatchTaskLocal aspetta una colonna 'Skill' come input e produce:
    #   "technology" -> Skill
    #   "most_known_version" -> NameKnown_Skill
    #   "synonyms" -> Synonyms_Skill
    syn_skill_chain = AsyncSimpleChain(
        llm=llm_syn,
        prompt_str=prompt_more_professional_nodesc,
        pydantic_class=TechSkillSynonyms,
        semaphore=sem_syn150,
    )
    task_syn_skill = BatchTaskLocal(
        chain=syn_skill_chain,
        input_cols=["Skill"],
        rename_map={
            "technology": "Skill",
            "most_known_version": "NameKnown_Skill",
            "synonyms": "Synonyms_Skill",
        },
        mapping={"Skill": "technology"},
        batch_size=batch_size,
        lower_all=False,
        distinct=True,
        extra_cols=["Extended_Description"]
    )
    # preserviamo Extended_Description attraverso extra_cols
    payload = [{"Skill": r.get("Skill", ""), "Extended_Description": r.get("Extended_Description", "")}
               for r in to_insert if r.get("Skill")]
    out = await task_syn_skill.run(payload )

    # normalizza Synonyms_Skill a lista di stringhe/None
    for r in out:
        syns = r.get("Synonyms_Skill")
        if syns is None:
            r["Synonyms_Skill"] = []
        elif not isinstance(syns, list):
            r["Synonyms_Skill"] = [syns]
    return out


async def generate_extended_descriptions_for_skills(
    rows: Iterable[Union[Dict[str, Any], Any]],
    *,
    llm_desc: Any,
    desc_prompt: str,
    batch_size: int = 50,
) -> Dict[int, str]:
    """
    Genera Extended_Description per un insieme di skill.
    `rows` può contenere oggetti con attributi `.id` e `.Skill` (SQLAlchemy Row)
    oppure dict con chiavi 'id' e 'Skill'.

    Ritorna: {id_skill: "Extended_Description"}
    """
    # normalizza input in payload [{id, Skill}, ...]
    payload: List[Dict[str, Any]] = []
    for r in rows:
        if isinstance(r, dict):
            sid = int(r["id"])
            sname = r["Skill"]
        else:
            sid = int(getattr(r, "id"))
            sname = getattr(r, "Skill")
        payload.append({"id": sid, "Skill": sname})

    if not payload:
        return {}

    desc_chain = AsyncSimpleChain(llm=llm_desc, prompt_str=desc_prompt, outputstructured=False)
    task_desc = BatchTaskLocal(
        chain=desc_chain,
        input_cols=["Skill"],
        mapping={"Skill": "technology"},
        rename_map={"technology": "Skill", "content": "Extended_Description"},
        batch_size=batch_size,
        lower_all=False,
        extra_cols=["id"],
    )
    out = await task_desc.run(payload)
    return {int(r["id"]): (r.get("Extended_Description") or "") for r in out}

# ---------------------------------------------------------
# 2) WRITE: insert in public.skills (ritorna mapping Skill->id e righe arricchite)
# ---------------------------------------------------------
def _insert_skills(
    enriched_records: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    enriched_records: [{"Skill", "Extended_Description", "NameKnown_Skill", "Synonyms_Skill"}]
    Scrive in public.skills: id autoincrement, Skill, NameKnown_Skill, Synonyms_Skill
    Ritorna:
      - rows_inserted: record con in più l'id assegnato
      - skill2id: mappa {Skill: id}
    """
    if not enriched_records:
        return [], {}

    rows = []
    for r in enriched_records:
        rows.append({
            "Skill": r.get("Skill"),
            "NameKnown_Skill": r.get("NameKnown_Skill"),
            "Synonyms_Skill": r.get("Synonyms_Skill"),
        })

    rows_inserted = []
    skill2id: Dict[str, int] = {}
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = Skills.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            # insert ... returning id, Skill
            result = conn.execute(
                tbl.insert().returning(tbl.c.id, tbl.c.Skill),
                rows
            )
            returned = result.fetchall()
            # ricomponi rows_inserted con id
            # NB: l'ordine di "returned" è quello di insert; facciamo zip.
            for base, (id_val, skill_val) in zip(rows, returned):
                full = dict(base)
                full["id"] = int(id_val)
                rows_inserted.append(full)
                skill2id[str(skill_val)] = int(id_val)

    return rows_inserted, skill2id


# ---------------------------------------------------------
# 3) UPSERT: extended_descriptions_skills (stesso id della tabella Skills)
#     - INSERT se non esiste
#     - altrimenti UPDATE SOLO di Extended_Description
# ---------------------------------------------------------
def _upsert_extended_descriptions(
    rows_inserted: List[Dict[str, Any]],
) -> int:
    """
    rows_inserted: [{"id", "Skill", "Extended_Description", "NameKnown_Skill", "Synonyms_Skill"}]
    Esegue UPSERT su public.extended_descriptions_skills
    """
    if not rows_inserted:
        return 0

    payload = []
    for r in rows_inserted:
        if r.get("id") is None:
            continue
        payload.append({
            "id": int(r["id"]),
            "Skill": r.get("Skill"),
            "Extended_Description": r.get("Extended_Description") or "",
        })
    if not payload:
        return 0

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedDescriptionsSkills.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            # upsert by unique PK id
            stmt = pg_insert(tbl).values(payload)
            stmt = stmt.on_conflict_do_update(
                index_elements=[tbl.c.id],
                set_={"Extended_Description": stmt.excluded.Extended_Description},
            )
            conn.execute(stmt)
            affected = len(payload)
    return affected

# --- NEW: helper per inserire (skill × ruoli) usando un mapping per-skill ---
def _insert_skill_role_matrix_by_map(
    rows_inserted: List[Dict[str, Any]],
    *,
    roles_map: Dict[str, List[int]],
    include_extended_description: bool = True,
) -> int:
    """
    rows_inserted: [{"id","Skill","NameKnown_Skill","Synonyms_Skill","Extended_Description"}, ...]
    roles_map: { "Skill": [id_role, id_role, ...], ... }  (prodotto dalla torneo-top50%)
    Inserisce in extended_tech_skills_roles_descriptions_full una riga per ogni (skill × id_role) del mapping.
    """
    if not rows_inserted:
        return 0

    # raccogli TUTTI gli id_role che useremo per fare un'unica SELECT dei nomi
    wanted_role_ids: set[int] = set()
    for s in rows_inserted:
        skill_name = s.get("Skill")
        if not skill_name:
            continue
        for rid in roles_map.get(skill_name, []):
            if rid is not None:
                wanted_role_ids.add(int(rid))
    if not wanted_role_ids:
        return 0

    # carica (id_role -> Role) in una sola query
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        roles_tbl = Roles.__table__
        roles_tbl.schema = db.schema
        with db.engine.begin() as conn:
            rows = conn.execute(
                select(roles_tbl.c.id, roles_tbl.c.Role).where(roles_tbl.c.id.in_(list(wanted_role_ids)))
            ).fetchall()
    role_name_by_id = {int(r[0]): str(r[1]) for r in rows}

    # costruisci payload
    payload = []
    for s in rows_inserted:
        sid = int(s["id"])
        sname = s.get("Skill")
        nk = s.get("NameKnown_Skill")
        syns = s.get("Synonyms_Skill")
        extd = (s.get("Extended_Description") or "") if include_extended_description else None
        for rid in roles_map.get(sname, []):
            rname = role_name_by_id.get(int(rid))
            if rname is None:
                continue
            payload.append({
                "id_skill": sid,
                "id_role": int(rid),
                "Skill": sname,
                "Role": rname,
                "NameKnown_Skill": nk,
                "Synonyms_Skill": syns,
                "Extended_Description": extd,
            })

    if not payload:
        return 0

    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedTechSkillsRolesDescriptionsFull.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            conn.execute(tbl.insert(), payload)
    return len(payload)

# ---------------------------------------------------------
# 4) INSERT: extended_tech_skills_roles_descriptions_full
#     - se roles_ids è None → carica tutti i ruoli (id, Role)
#     - crea una riga per ognuna delle coppie (new_skill_id × role_id)
# ---------------------------------------------------------
def _insert_skill_role_matrix(
    rows_inserted: List[Dict[str, Any]],
    *,
    roles_ids: Optional[List[int]] = None,
    include_extended_description: bool = True,
) -> int:
    """
    rows_inserted: output di _insert_skills, con id/Skill/NameKnown_Skill/Synonyms_Skill/Extended_Description.
    Se roles_ids è None, usa TUTTI i ruoli presenti in public.roles.
    Popola: id_skill, id_role, Skill, Role, NameKnown_Skill, Synonyms_Skill, Extended_Description (opzionale).
    """
    if not rows_inserted:
        return 0

    # 1) carica i ruoli target
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        roles_tbl = Roles.__table__
        roles_tbl.schema = db.schema
        with db.engine.begin() as conn:
            if roles_ids:
                q = select(roles_tbl.c.id, roles_tbl.c.Role).where(roles_tbl.c.id.in_(roles_ids))
            else:
                q = select(roles_tbl.c.id, roles_tbl.c.Role)
            roles_res = conn.execute(q).fetchall()
    if not roles_res:
        return 0

    role_rows = [{"id_role": int(r[0]), "Role": str(r[1])} for r in roles_res]

    # 2) costruisci cartesian product (skill × role)
    payload = []
    for s in rows_inserted:
        sid = int(s["id"])
        sname = s.get("Skill")
        nk = s.get("NameKnown_Skill")
        syns = s.get("Synonyms_Skill")
        extd = (s.get("Extended_Description") or "") if include_extended_description else None

        for rr in role_rows:
            payload.append({
                "id_skill": sid,
                "id_role": rr["id_role"],
                "Skill": sname,
                "Role": rr["Role"],
                "NameKnown_Skill": nk,
                "Synonyms_Skill": syns,
                "Extended_Description": extd,
                # i restanti campi opzionali li lasciamo None
            })

    if not payload:
        return 0

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedTechSkillsRolesDescriptionsFull.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            conn.execute(tbl.insert(), payload)
            affected = len(payload)
    return affected

def _core_upsert_desc_and_link_roles(
    rows_inserted: List[Dict[str, Any]],
    *,
    roles_map: Optional[Dict[str, List[int]]] = None,   # {Skill: [id_role,...]}
    roles_ids: Optional[List[int]] = None,               # fallback (stessa lista per tutte)
    include_extended_description_in_full: bool = True,
) -> Dict[str, Any]:
    """
    Input: rows_inserted = [{"id", "Skill", "Extended_Description", ...}, ...]
    1) UPSERT extended_descriptions_skills
    2) INSERT in extended_tech_skills_roles_descriptions_full usando:
       - roles_map (per-skill) se presente
       - altrimenti roles_ids (stessa lista per tutte) o TUTTI i ruoli
    Ritorna conteggi.
    """
    if not rows_inserted:
        return {"updated_ext_descriptions": 0, "inserted_skill_role_links": 0}

    # 1) UPSERT descrizioni
    upd = _upsert_extended_descriptions(rows_inserted)

    # 2) Link skill×roles
    if roles_map is not None:
        link_count = _insert_skill_role_matrix_by_map(
            rows_inserted,
            roles_map=roles_map,
            include_extended_description=include_extended_description_in_full,
        )
    else:
        link_count = _insert_skill_role_matrix(
            rows_inserted,
            roles_ids=roles_ids,  # None => tutti i ruoli
            include_extended_description=include_extended_description_in_full,
        )

    return {
        "updated_ext_descriptions": upd,
        "inserted_skill_role_links": link_count,
    }

# ---------------------------------------------------------
# 5) FUNZIONI PRINCIPALI: ingestion end-to-end
# ---------------------------------------------------------
@inject_llm_models
async def ingest_new_skills(
    to_insert: List[Dict[str, Any]],
    *,
    # sinonimi/known name
    generate_synonyms: bool = True,
    llm_syn: Any = None,
    prompt_more_professional_nodesc: Optional[str] = None,
    TechSkillSynonyms: Any = None,
    sem_syn150: Any = None,
    synonyms_batch_size: int = 150,
    # mapping ruoli
    roles_map: Optional[Dict[str, List[int]]] = None,
    roles_ids: Optional[List[int]] = None,
    include_extended_description_in_full: bool = True,
    **kwargs
) -> Dict[str, Any]:
    if not to_insert:
        return {
            "inserted_skills": [], "n_skills": 0,
            "updated_ext_descriptions": 0, "inserted_skill_role_links": 0,
        }

    # 1) sinonimi/known (opzionale) → enriched
    if generate_synonyms:
        if not all([llm_syn, prompt_more_professional_nodesc, TechSkillSynonyms is not None]):
            raise ValueError("Per generate_synonyms=True devi passare llm_syn, prompt_more_professional_nodesc e TechSkillSynonyms.")
        enriched = await _generate_synonyms_and_known_name(
            to_insert,
            llm_syn=llm_syn,
            prompt_more_professional_nodesc=prompt_more_professional_nodesc,
            TechSkillSynonyms=TechSkillSynonyms,
            sem_syn150=sem_syn150,
            batch_size=synonyms_batch_size,
        )
    else:
        enriched = [{
            "Skill": r.get("Skill"),
            "Extended_Description": r.get("Extended_Description") or "",
            "NameKnown_Skill": None, "Synonyms_Skill": [],
        } for r in to_insert]

    # 2) INSERT in skills → ids
    rows_inserted, skill2id = _insert_skills(enriched)

    # 2.b) copia Extended_Description nell’array finale
    for r, base in zip(rows_inserted, enriched):
        r["Extended_Description"] = base.get("Extended_Description") or ""

    # 3) core unificato
    core_res = _core_upsert_desc_and_link_roles(
        rows_inserted,
        roles_map=roles_map,
        roles_ids=roles_ids,
        include_extended_description_in_full=include_extended_description_in_full,
    )

    return {
        "inserted_skills": rows_inserted,
        "n_skills": len(rows_inserted),
        **core_res,
        "skill2id": skill2id,
    }


@inject_llm_models
async def augment_and_ingest_existing_skills(
    skill_ids: List[int],
    *,
    # --- GENERAZIONE known/synonyms (stessa semantica di ingest_new_skills)
    generate_synonyms: bool = False,                 # <-- disattivo di default
    llm_syn: Any = None,
    prompt_more_professional_nodesc: Optional[str] = None,
    TechSkillSynonyms: Any = None,
    sem_syn150: Any = None,
    synonyms_batch_size: int = 150,

    # --- DESCRIZIONI ---
    extended_description_by_id: Optional[Dict[int, str]] = None,
    generate_description_if_missing: bool = False,
    llm_desc: Any = None,
    desc_prompt: str = prompt_hyde_query_skills,

    # --- RUOLI ---
    roles_map_by_id: Optional[Dict[int, List[int]]] = None,  # {id_skill: [id_role,...]}
    roles_ids: Optional[List[int]] = None,                   # stessa lista per tutte
    include_extended_description_in_full: bool = True,
    **kwargs
) -> Dict[str, Any]:
    """
    Per ciascun id esistente:
      (opz) genera NameKnown_Skill e Synonyms_Skill via LLM e LI AGGIORNA in 'skills' (no insert)
      genera/usa Extended_Description e fa upsert in 'extended_descriptions_skills'
      inserisce link in 'extended_tech_skills_roles_descriptions_full' usando roles_map_by_id o roles_ids
    """
    if not skill_ids:
        return {"count": 0, "updated_ext_descriptions": 0, "inserted_skill_role_links": 0, "updated_known_synonyms": 0}

    # 1) carica (id, Skill)
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        skills_tbl = Skills.__table__
        skills_tbl.schema = db.schema
        with db.engine.begin() as conn:
            rows = conn.execute(
                select(skills_tbl.c.id, skills_tbl.c.Skill)
                .where(skills_tbl.c.id.in_(skill_ids))
            ).fetchall()
    if not rows:
        return {"count": 0, "updated_ext_descriptions": 0, "inserted_skill_role_links": 0, "updated_known_synonyms": 0}

    # 2) (OPZIONALE) Genera NameKnown_Skill + Synonyms_Skill e aggiorna SOLO questi campi in 'skills'
    updated_known_synonyms = 0
    if generate_synonyms:
        if not all([llm_syn, prompt_more_professional_nodesc, TechSkillSynonyms is not None]):
            raise ValueError("generate_synonyms=True richiede llm_syn, prompt_more_professional_nodesc e TechSkillSynonyms.")

        # payload per la chain (usa SOLO il nome Skill)
        to_enrich = [{"Skill": r.Skill} for r in rows]

        # stessa funzione usata in ingest_new_skills (riusa il tuo helper privato)
        enriched = await _generate_synonyms_and_known_name(
            to_enrich,
            llm_syn=llm_syn,
            prompt_more_professional_nodesc=prompt_more_professional_nodesc,
            TechSkillSynonyms=TechSkillSynonyms,
            sem_syn150=sem_syn150,
            batch_size=synonyms_batch_size,
        )
        # mappa Skill -> (known, syns)
        by_skill = {
            e["Skill"]: (
                e.get("NameKnown_Skill"),
                e.get("Synonyms_Skill") or []
            ) for e in enriched if e.get("Skill")
        }

        # UPDATE batch (senza merge: sovrascrive NameKnown_Skill e Synonyms_Skill)
        with DBContext(ensure_schema=True, ensure_tables=True) as db:
            skills_tbl = Skills.__table__
            skills_tbl.schema = db.schema
            with db.engine.begin() as conn:
                for r in rows:
                    sname = r.Skill
                    if sname in by_skill:
                        known, syns = by_skill[sname]
                        conn.execute(
                            update(skills_tbl)
                            .where(skills_tbl.c.id == int(r.id))
                            .values(NameKnown_Skill=known, Synonyms_Skill=syns)
                        )
                        updated_known_synonyms += 1

    # 3) Prepara le descrizioni (riuso helper estratto)
    #    - se extended_description_by_id ha il valore, usa quello
    #    - altrimenti, se richiesto, genera via LLM
    rows_inserted: List[Dict[str, Any]] = []  # [{id, Skill, Extended_Description}]
    gen_by_id: Dict[int, str] = {}
    if generate_description_if_missing:
        if not llm_desc:
            raise ValueError("Per generare descrizioni serve llm_desc.")
        # genera solo per quelli non presenti in extended_description_by_id o vuoti
        if extended_description_by_id:
            missing_rows = [
                r for r in rows
                if int(r.id) not in extended_description_by_id
                or not (extended_description_by_id[int(r.id)] or "").strip()
            ]
        else:
            missing_rows = list(rows)
        if missing_rows:
            gen_by_id = await generate_extended_descriptions_for_skills(
                missing_rows, llm_desc=llm_desc, desc_prompt=desc_prompt, batch_size=50
            )

    for r in rows:
        sid = int(r.id)
        if extended_description_by_id and sid in extended_description_by_id:
            desc = extended_description_by_id[sid] or ""
        elif generate_description_if_missing:
            desc = gen_by_id.get(sid, "") or ""
        else:
            desc = ""
        rows_inserted.append({"id": sid, "Skill": r.Skill, "Extended_Description": desc})

    # 4) Adatta roles_map_by_id -> roles_map {Skill: [id_role,...]}
    roles_map: Optional[Dict[str, List[int]]] = None
    if roles_map_by_id is not None:
        roles_map = {ri["Skill"]: roles_map_by_id.get(ri["id"], []) for ri in rows_inserted}

    # 5) Core unificato: upsert descrizioni + insert matrice skill×ruoli
    core_res = _core_upsert_desc_and_link_roles(
        rows_inserted,
        roles_map=roles_map,
        roles_ids=roles_ids,
        include_extended_description_in_full=include_extended_description_in_full,
    )

    return {
        "count": len(rows_inserted),
        "updated_known_synonyms": updated_known_synonyms,
        **core_res,
    }



from AI.add_skills.decorators import with_scored_roles_for_new_skills,with_scored_roles_for_existing_skills
from AI.config.config_chain import llm_tournament





@with_scored_roles_for_new_skills(llm_score=llm_tournament, top_percent=0.5)
async def ingest_new_skills_with_scoring(to_insert: List[Dict[str, Any]], **kwargs):
    return await ingest_new_skills(to_insert, **kwargs)


@with_scored_roles_for_existing_skills(llm_score=llm_tournament, top_percent=0.5)
async def augment_existing_with_scoring(skill_ids: List[int], **kwargs):
    return await augment_and_ingest_existing_skills(skill_ids, **kwargs)



