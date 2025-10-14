
# ---- Config per i 4 job ------------------------------------------------
import asyncio
from AI.scoring.scoring_job import ScoringJobConfig,build_role_skills_map,build_skill_roles_map,transpose_role_skill_to_skill_role,SkillRelevanceScorer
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
    from AI.config.config_chain import llm_tournament, sem_async_chain_tournament
    asyncio.run(run_all_jobs(llm_tournament, sem_async_chain_tournament))
