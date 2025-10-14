from __future__ import annotations
from typing import Callable, Dict, Literal, Any
import asyncio
import dataclasses

from db.context import DBContext
from db.skills_roles.reader import load_master_skills_df_pandas_id, load_master_roles_df_pandas_id
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.core.AI_batchclass import BatchTaskLocal
from AI.prompts import prompt_hyde_query_skills, prompt_hyde_query_roles
from pandas_utils import df_to_records, update_skill_descriptions_only, update_role_descriptions_only, update_subrole_descriptions_only

# ---------------------------------------------------------------------
# Config per i 3 “tipi” supportati
# ---------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class EntityConfig:
    loader: Callable[..., Any]
    loader_kwargs: Dict[str, Any]
    prompt: str
    name_col: str
    desc_col: str
    rename_map: Dict[str, str]
    mapping: Dict[str, str]
    update_fn: Callable[[list], int]
    label: str

def get_entity_config(entity: Literal["skills", "roles", "subroles"]) -> EntityConfig:
    if entity == "skills":
        return EntityConfig(
            loader=load_master_skills_df_pandas_id,
            loader_kwargs={},
            prompt=prompt_hyde_query_skills,
            name_col="Skill",
            desc_col="Extended_Description",
            rename_map={"technology": "Skill", "content": "Extended_Description"},
            mapping={"Skill": "technology"},
            update_fn=update_skill_descriptions_only,
            label="Skills",
        )
    if entity == "roles":
        return EntityConfig(
            loader=load_master_roles_df_pandas_id,
            loader_kwargs={},  # roles
            prompt=prompt_hyde_query_roles,
            name_col="Role",
            desc_col="Extended_Description_Role",
            rename_map={"tech_role": "Role", "content": "Extended_Description_Role"},
            mapping={"Role": "tech_role"},
            update_fn=update_role_descriptions_only,
            label="Roles",
        )
    if entity == "subroles":
        return EntityConfig(
            loader=load_master_roles_df_pandas_id,
            loader_kwargs={"subrole": True},  # subroles
            prompt=prompt_hyde_query_roles,
            name_col="Sub_Role",
            desc_col="Extended_Description_Sub_Role",
            rename_map={"tech_role": "Sub_Role", "content": "Extended_Description_Sub_Role"},
            mapping={"Sub_Role": "tech_role"},
            update_fn=update_subrole_descriptions_only,
            label="SubRoles",
        )
    raise ValueError('entity must be one of: "skills" | "roles" | "subroles"')


# ---------------------------------------------------------------------
# Classe unificata
# ---------------------------------------------------------------------
from AI.config.decorator import inject_llm_models
class HydeGeneratorUpdater:
    @inject_llm_models
    def __init__(self, llm_desc:Any, sem_desc:asyncio.Semaphore,entity: Literal["skills", "roles", "subroles"], batch_size: int = 150,**kwargs):
        self.cfg = get_entity_config(entity)
        self.batch_size = batch_size
        self.llm_desc=llm_desc
        self.sem_desc=sem_desc
        # prepara la chain LLM
        self.chain = AsyncSimpleChain(
            llm=self.llm_desc,
            prompt_str=self.cfg.prompt,
            outputstructured=False,
            semaphore=self.sem_desc,
        )

    async def generate_records(self) -> list[dict]:
        with DBContext(ensure_schema=True, ensure_tables=True) as db:
            df = self.cfg.loader(**self.cfg.loader_kwargs)
        payload = df_to_records(df)  # id + nome colonna
        task = BatchTaskLocal(
            chain=self.chain,
            input_cols=[self.cfg.name_col],
            rename_map=self.cfg.rename_map,
            batch_size=self.batch_size,
            mapping=self.cfg.mapping,
            lower_all=False,
            extra_cols=["id"],
        )
        return await task.run(payload)

    def update_only(self, records: list[dict]) -> int:
        return self.cfg.update_fn(records)

    async def run(self) -> int:
        records = await self.generate_records()
        n = self.update_only(records)
        print(f"Updated {n} {self.cfg.label} descriptions (update_only).")
        return n
