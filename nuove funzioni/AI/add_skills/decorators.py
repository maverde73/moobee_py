from functools import wraps
from typing import Any, Dict, List
from sqlalchemy import select
from AI.add_skills.select_roles_for_skill import score_roles_for_skills
from db.context import DBContext
from db.models import Skills

def with_scored_roles_for_new_skills(
    llm_score: Any,
    top_percent: float = 0.5,
    tournament_kwargs: Dict[str, Any] | None = None,
):
    """
    Decorator: estrae la lista delle Skill dal payload 'to_insert',
    calcola {Skill: [id_role...]} con torneo, e la passa come roles_map=...
    """
    def _decorator(func):
        @wraps(func)
        async def _wrapper(to_insert: List[Dict[str, Any]], *args, **kwargs):
            skills = [r.get("Skill") for r in to_insert if r.get("Skill")]
            roles_map = await score_roles_for_skills(
                skills,
                llm_score=llm_score,
                top_percent=top_percent,
                tournament_kwargs=tournament_kwargs,
            )
            kwargs["roles_map"] = roles_map
            print("map decorator: ",roles_map)
            return await func(to_insert, *args, **kwargs)
        return _wrapper
    return _decorator



def with_scored_roles_for_existing_skills(
    llm_score: Any,
    top_percent: float = 0.5,
    tournament_kwargs: Dict[str, Any] | None = None,
):
    """
    Decorator: prende skill_ids, carica i nomi Skill, calcola {Skill:[id_role]},
    poi rimappa in {id_skill:[id_role]} e lo passa come roles_map_by_id=...
    """
    def _decorator(func):
        @wraps(func)
        async def _wrapper(skill_ids: List[int], *args, **kwargs):
            # carica (id, Skill) dal DB
            with DBContext(ensure_schema=True, ensure_tables=True) as db:
                skills_tbl = Skills.__table__
                skills_tbl.schema = db.schema
                with db.engine.begin() as conn:
                    rows = conn.execute(
                        select(skills_tbl.c.id, skills_tbl.c.Skill)
                        .where(skills_tbl.c.id.in_(skill_ids))
                    ).fetchall()
            id2name = {int(r[0]): str(r[1]) for r in rows}
            names = list(id2name.values())
            # torneo
            roles_map_by_name = await score_roles_for_skills(
                names,
                llm_score=llm_score,
                top_percent=top_percent,
                tournament_kwargs=tournament_kwargs,
            )
            # rimappa a id_skill
            roles_map_by_id = {sid: roles_map_by_name.get(sname, []) for sid, sname in id2name.items()}
            kwargs["roles_map_by_id"] = roles_map_by_id
            print("map decorator: ",roles_map_by_id)
            return await func(skill_ids, *args, **kwargs)
        return _wrapper
    return _decorator
