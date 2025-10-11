# readers.py
from __future__ import annotations
from typing import Any, Dict, Optional,Tuple
import pandas as pd

from sqlmodel import Session, select
from sqlalchemy import  func, cast, Text
from sqlalchemy.dialects.postgresql import ARRAY, TEXT
from sqlalchemy.engine import Engine
from db.context import DBContext
from db.utils import inject_settings
from db.models import Roles, SkillsSubRolesValue, SubRoles, Skills,RoleSubRole ,ExtendedTechSkillsRolesDescriptionsFull 


# ===================== Loader master (con id) =====================
@inject_settings
def load_master_roles_df_pandas_id(
    *, engine: Engine | None = None, schema: str | None = None, subrole: bool = False
) -> pd.DataFrame:
    """
    Carica il master Roles/SubRoles includendo l'id.
    Ritorna colonne:
      - per roles:     [id, Role, NameKnown_Role, Synonyms_Role]
      - per sub_roles: [id, Sub_Role, NameKnown_Sub_Role, Synonyms_Sub_Role]
    """
    table = "sub_roles" if subrole else "roles"
    df = pd.read_sql_table(table, con=engine, schema=schema)

    key = "Sub_Role" if subrole else "Role"
    known = f"NameKnown_{key}"
    syns = f"Synonyms_{key}"

    # tipizzazione "object" per stringhe
    for col in (key, known):
        if col in df.columns:
            df[col] = df[col].astype("object")

    # normalizza array sinonimi in lista (None -> [], NaN -> None-preservato)
    def _normalize_arr(x):
        if x is None:
            return []
        if isinstance(x, list):
            return [v if pd.notna(v) else None for v in x]
        return [x]

    if syns in df.columns:
        df[syns] = df[syns].apply(_normalize_arr)
    else:
        df[syns] = [[] for _ in range(len(df))]

    expected = {"id", key, known, syns}
    missing = expected.difference(df.columns)
    if missing:
        raise RuntimeError(f"Colonne mancanti in '{table}': {missing} (presenti: {list(df.columns)})")

    return df[["id", key, known, syns]]


def _load_all_roles() -> List[Tuple[int, str]]:
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = Roles.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            rows = conn.execute(select(tbl.c.id, tbl.c.Role)).fetchall()
    # [(id_role, Role), ...]
    return [(int(r[0]), str(r[1])) for r in rows]


@inject_settings
def load_master_skills_df_pandas_id(*, engine: Engine | None = None, schema: str | None = None) -> pd.DataFrame:
    df = pd.read_sql_table("skills", con=engine, schema=schema)
    for col in ("Skill", "NameKnown_Skill"):
        if col in df.columns:
            df[col] = df[col].astype("object")

    def _normalize_syns(x):
        if x is None:
            return []
        if isinstance(x, list):
            return [v if pd.notna(v) else None for v in x]
        return [x]

    if "Synonyms_Skill" in df.columns:
        df["Synonyms_Skill"] = df["Synonyms_Skill"].apply(_normalize_syns)

    expected = {"id", "Skill", "NameKnown_Skill", "Synonyms_Skill"}
    missing = expected.difference(df.columns)
    if missing:
        raise RuntimeError(f"Mancano colonne: {missing} (presenti: {list(df.columns)})")

    return df[["id", "Skill", "NameKnown_Skill", "Synonyms_Skill"]]


# ---------- PANDAS ----------
@inject_settings
def load_role_subrole_df_pandas(
    *,
    engine: Engine | None = None,
    schema: str | None = None,
    drop_nulls: bool = False,
    group_by_role: bool = False,
    include_names: bool = True,   # se True, fa join con roles/sub_roles per avere Role/Sub_Role
) -> pd.DataFrame:
    """
    Carica la tabella role_sub_role (schema a ID) e opzionalmente risolve i nomi
    da roles/sub_roles.

    Ritorno:
      - se include_names=False e group_by_role=False:
          colonne: ["id_role", "id_sub_role"]
      - se include_names=True e group_by_role=False:
          colonne: ["id_role", "Role", "id_sub_role", "Sub_Role"]
      - se group_by_role=True:
          se include_names=False:
              ["id_role", "sub_roles"]   con lista di id_sub_role unici (escludendo None)
          se include_names=True:
              ["id_role", "Role", "Sub_Roles"] con lista di dict {"id_sub_role", "Sub_Role"}
    """
    # role_sub_role: id_role (NOT NULL), id_sub_role (NULLABLE)
    rsr = pd.read_sql_table("role_sub_role", con=engine, schema=schema)

    # normalizza dtypes base
    for c in ("id_role", "id_sub_role"):
        if c in rsr.columns:
            rsr[c] = rsr[c].astype("Int64")  # nullable integer pandas

    if include_names:
        # carica master roles e sub_roles per risolvere i nomi
        roles = pd.read_sql_table("roles", con=engine, schema=schema)[["id", "Role"]].rename(columns={"id": "id_role"})
        sub_roles = pd.read_sql_table("sub_roles", con=engine, schema=schema)[["id", "Sub_Role"]].rename(columns={"id": "id_sub_role"})

        # join left per aggiungere i nomi (Sub_Role può essere NULL)
        rsr = rsr.merge(roles, on="id_role", how="left")
        rsr = rsr.merge(sub_roles, on="id_sub_role", how="left")

        # garantisci dtype object per stringhe
        for c in ("Role", "Sub_Role"):
            if c in rsr.columns:
                rsr[c] = rsr[c].astype("object")

    # opzionale: rimuovi righe con id mancanti
    if drop_nulls:
        # id_sub_role è nullable by design: se vuoi eliminare anche quelle righe metti entrambe
        rsr = rsr[rsr["id_role"].notna() & rsr["id_sub_role"].notna()]

    if group_by_role:
        if include_names:
            # aggrego in lista di dict (id + nome) per chiarezza
            tmp = rsr[["id_role", "Role", "id_sub_role", "Sub_Role"]].copy()
            # escludo sub_role null per la lista
            tmp_non_null = tmp[tmp["id_sub_role"].notna()].copy()
            agg = (
                tmp_non_null
                .drop_duplicates(subset=["id_role", "id_sub_role"])
                .groupby(["id_role", "Role"], as_index=False)
                .apply(lambda g: [
                    {"id_sub_role": int(v_id), "Sub_Role": str(v_name) if v_name is not None else None}
                    for v_id, v_name in zip(g["id_sub_role"], g["Sub_Role"])
                ])
                .reset_index()
            )
            agg = agg.rename(columns={0: "Sub_Roles"})
            return agg[["id_role", "Role", "Sub_Roles"]]
        else:
            # solo ID: lista di id_sub_role unici (senza null)
            tmp = rsr[["id_role", "id_sub_role"]].copy()
            tmp = tmp[tmp["id_sub_role"].notna()]
            agg = (
                tmp.drop_duplicates(subset=["id_role", "id_sub_role"])
                   .groupby("id_role", as_index=False)["id_sub_role"]
                   .agg(lambda s: [int(v) for v in s.dropna().unique().tolist()])
            )
            return agg.rename(columns={"id_sub_role": "sub_roles"})

    # caso non raggruppato
    if include_names:
        cols = ["id_role", "Role", "id_sub_role", "Sub_Role"]
        present = [c for c in cols if c in rsr.columns]
        return rsr[present].copy()

    return rsr[["id_role", "id_sub_role"]].copy()
@inject_settings
def get_role_by_subrole_id(
    id_sub_role: int,
    *,
    engine: Engine,
    schema: str = "public"
) -> Optional[Dict[str, Any]]:
    """
    Dato id_sub_role, restituisce il dict {"id_role": ..., "Role": ...}
    oppure None se non trovato.
    """
    # carico il mapping con nomi inclusi
    df = load_role_subrole_df_pandas(engine=engine, schema=schema, include_names=True, group_by_role=False)

    # filtro il sub_role richiesto
    row = df.loc[df["id_sub_role"] == id_sub_role]

    if row.empty:
        return None

    r = row.iloc[0]
    return {
        "id_role": int(r["id_role"]) if pd.notna(r["id_role"]) else None,
        "Role": r["Role"],
    }
#----------OLD---------------------------------

@inject_settings
def load_role_subrole_df_pandas_old(
    *,
    engine: Engine | None = None,
    schema: str | None = None,
    drop_nulls: bool = False,
    group_by_role: bool = False,
) -> pd.DataFrame:
    """
    Versione Pandas (read_sql_table) con stesso comportamento della SQLModel.
    """
    df = pd.read_sql_table("role_sub_role", con=engine, schema=schema)

    # garantisci dtype object per consentire None
    for c in ("Role", "Sub_Role"):
        if c in df.columns:
            df[c] = df[c].astype("object")

    if drop_nulls:
        df = df[df["Role"].notna() & df["Sub_Role"].notna()]

    if group_by_role:
        agg = (
            df.dropna(subset=["Role"])
              .groupby("Role", as_index=False)["Sub_Role"]
              .agg(lambda s: [v for v in s.dropna().unique().tolist()])
        )
        return agg.rename(columns={"Sub_Role": "Sub_Roles"})

    return df[["Role", "Sub_Role"]]


@inject_settings
def load_master_skills_df_pandas_old(*, engine: Engine | None = None, schema: str | None = None) -> pd.DataFrame:
    df = pd.read_sql_table("skills", con=engine, schema=schema)
    for col in ("Skill", "NameKnown_Skill"):
        if col in df.columns:
            df[col] = df[col].astype("object")

    def _normalize_syns(x):
        
        if x is None:
            return []
        if isinstance(x, list):
            return [v if pd.notna(v) else None for v in x]
        return [x]

    if "Synonyms_Skill" in df.columns:
        df["Synonyms_Skill"] = df["Synonyms_Skill"].apply(_normalize_syns)

    expected = {"Skill", "NameKnown_Skill", "Synonyms_Skill"}
    missing = expected.difference(df.columns)
    if missing:
        raise RuntimeError(f"Mancano colonne: {missing} (presenti: {list(df.columns)})")

    return df[["Skill", "NameKnown_Skill", "Synonyms_Skill"]]

@inject_settings
def load_master_skills_df_sqlmodel_old(*, engine: Engine | None = None, schema: str | None = None) -> pd.DataFrame:
    Skills.__table__.schema = schema
    with Session(engine) as s:
        stmt = select(
            cast(Skills.Skill, Text).label("Skill"),
            cast(Skills.NameKnown_Skill, Text).label("NameKnown_Skill"),
            func.coalesce(Skills.Synonyms_Skill, cast([], ARRAY(TEXT))).label("Synonyms_Skill"),
        )
        rows = s.exec(stmt).all()
    if not rows:
        return pd.DataFrame(columns=["Skill", "NameKnown_Skill", "Synonyms_Skill"])
    return pd.DataFrame(rows, columns=["Skill", "NameKnown_Skill", "Synonyms_Skill"])

@inject_settings
def load_role_subrole_df_sqlmodel_old(
    *,
    engine: Engine | None = None,
    schema: str | None = None,
    drop_nulls: bool = False,
    group_by_role: bool = False,
) -> pd.DataFrame:
    """
    Carica role_sub_role in DataFrame.
    - drop_nulls=True → esclude righe con Role NULL o Sub_Role NULL
    - group_by_role=True → ritorna una riga per Role con lista di Sub_Role
    """
    RoleSubRole.__table__.schema = schema

    with Session(engine) as s:
        stmt = select(
            cast(RoleSubRole.Role, Text).label("Role"),
            cast(RoleSubRole.Sub_Role, Text).label("Sub_Role"),
        )
        if drop_nulls:
            stmt = stmt.where(RoleSubRole.Role.isnot(None)).where(RoleSubRole.Sub_Role.isnot(None))

        rows = s.exec(stmt).all()

    if not rows:
        return pd.DataFrame(columns=["Role", "Sub_Role"])

    df = pd.DataFrame(rows, columns=["Role", "Sub_Role"]).astype({"Role": "object", "Sub_Role": "object"})

    if group_by_role:
        # aggrega sub-ruoli in lista (esclude None nella lista)
        agg = (
            df.dropna(subset=["Role"])
              .groupby("Role", as_index=False)["Sub_Role"]
              .agg(lambda s: [v for v in s.dropna().unique().tolist()])
        )
        return agg.rename(columns={"Sub_Role": "Sub_Roles"})

    return df

@inject_settings
def get_skill_roles_mapping_sqlmodel(engine: Engine | None = None, schema: str | None = None,) -> list[dict]:
    # adatta al tuo path
    ExtendedTechSkillsRolesDescriptionsFull.__table__.schema = schema

    with Session(engine) as s:
        stmt = (
            select(
                ExtendedTechSkillsRolesDescriptionsFull.Skill,
                func.array_agg(func.distinct(ExtendedTechSkillsRolesDescriptionsFull.Role)).label("roles"),
            )
            .where(ExtendedTechSkillsRolesDescriptionsFull.Skill.isnot(None))
            .where(ExtendedTechSkillsRolesDescriptionsFull.Role.isnot(None))
            .group_by(ExtendedTechSkillsRolesDescriptionsFull.Skill)
        )
        rows = s.exec(stmt).all()

    return [{"skill": r[0], "roles": r[1]} for r in rows]

@inject_settings
def get_role_skills_mapping_sqlmodel(
    engine: Engine | None = None,
    schema: str | None = None,
) -> list[dict]:
    # Adatta lo schema
    ExtendedTechSkillsRolesDescriptionsFull.__table__.schema = schema

    with Session(engine) as s:
        stmt = (
            select(
                ExtendedTechSkillsRolesDescriptionsFull.Role,
                func.array_agg(func.distinct(ExtendedTechSkillsRolesDescriptionsFull.Skill)).label("skills"),
            )
            .where(ExtendedTechSkillsRolesDescriptionsFull.Role.isnot(None))
            .where(ExtendedTechSkillsRolesDescriptionsFull.Skill.isnot(None))
            .group_by(ExtendedTechSkillsRolesDescriptionsFull.Role)
        )
        rows = s.exec(stmt).all()

    # Costruiamo il dizionario Role -> Skills
    return [{"role": r[0], "skills": r[1]} for r in rows]

from typing import Optional, List
from sqlmodel import SQLModel, Field, Session, select
from sqlalchemy import Column, Float, Text, UniqueConstraint, ForeignKey, func
from sqlalchemy.engine import Engine

# --- Funzione: Skill -> [Roles] (usa Sub_Role come "role") ---
@inject_settings
def get_skill_subroles_mapping_sqlmodel(
    engine: Engine | None = None,
    schema: str | None = None,
) -> list[dict]:
    # Imposta lo schema dinamicamente se passato
    if schema:
        Skills.__table__.schema = schema
        SubRoles.__table__.schema = schema
        SkillsSubRolesValue.__table__.schema = schema

    with Session(engine) as s:
        stmt = (
            select(
                Skills.Skill,
                func.array_agg(func.distinct(SubRoles.Sub_Role)).label("roles"),
            )
            .join(SkillsSubRolesValue, Skills.id == SkillsSubRolesValue.id_skill)
            .join(SubRoles, SubRoles.id == SkillsSubRolesValue.id_sub_role)
            .where(Skills.Skill.isnot(None))
            .where(SubRoles.Sub_Role.isnot(None))
            .group_by(Skills.Skill)
            .order_by(Skills.Skill)
        )
        rows = s.exec(stmt).all()

    # Output: [{"skill": "<skill_name>", "roles": ["<sub_role_1>", ...]}, ...]
    return [{"skill": r[0], "roles": r[1] or []} for r in rows]


# --- Funzione: Role -> [Skills] (usa Sub_Role come "role") ---
@inject_settings
def get_subrole_skills_mapping_sqlmodel(
    engine: Engine | None = None,
    schema: str | None = None,
) -> list[dict]:
    # Imposta lo schema dinamicamente se passato
    if schema:
        Skills.__table__.schema = schema
        SubRoles.__table__.schema = schema
        SkillsSubRolesValue.__table__.schema = schema

    with Session(engine) as s:
        stmt = (
            select(
                SubRoles.Sub_Role,
                func.array_agg(func.distinct(Skills.Skill)).label("skills"),
            )
            .join(SkillsSubRolesValue, SubRoles.id == SkillsSubRolesValue.id_sub_role)
            .join(Skills, Skills.id == SkillsSubRolesValue.id_skill)
            .where(SubRoles.Sub_Role.isnot(None))
            .where(Skills.Skill.isnot(None))
            .group_by(SubRoles.Sub_Role)
            .order_by(SubRoles.Sub_Role)
        )
        rows = s.exec(stmt).all()

    # Output: [{"role": "<sub_role_name>", "skills": ["<skill_1>", ...]}, ...]
    return [{"role": r[0], "skills": r[1] or []} for r in rows]





@inject_settings
def load_master_roles_df_sqlmodel_old(*, engine: Engine | None = None, schema: str | None = None,
                                  subrole: bool = False) -> pd.DataFrame:
    (SubRoles if subrole else Roles).__table__.schema = schema
    with Session(engine) as s:
        if subrole:
            stmt = select(
                cast(SubRoles.Sub_Role, Text).label("Sub_Role"),
                cast(SubRoles.NameKnown_Sub_Role, Text).label("NameKnown_Sub_Role"),
                func.coalesce(SubRoles.Synonyms_Sub_Role, cast([], ARRAY(TEXT))).label("Synonyms_Sub_Role"),
            )
        else:
            stmt = select(
                cast(Roles.Role, Text).label("Role"),
                cast(Roles.NameKnown_Role, Text).label("NameKnown_Role"),
                func.coalesce(Roles.Synonyms_Role, cast([], ARRAY(TEXT))).label("Synonyms_Role"),
            )
        rows = s.exec(stmt).all()
    if not rows:
        return pd.DataFrame()
    cols = rows[0]._fields if hasattr(rows[0], "_fields") else None
    return pd.DataFrame(rows, columns=cols)



@inject_settings
def load_master_roles_df_pandas_old(*, engine: Engine | None = None, schema: str | None = None,
                                subrole: bool = False) -> pd.DataFrame:
    table = "sub_roles" if subrole else "roles"
    df = pd.read_sql_table(table, con=engine, schema=schema)

    key = "Sub_Role" if subrole else "Role"
    for col in (key, f"NameKnown_{key}"):
        if col in df.columns:
            df[col] = df[col].astype("object")

    def _normalize_arr(x):
       
        if x is None:
            return []
        if isinstance(x, list):
            return [v if pd.notna(v) else None for v in x]
        return [x]

    arr_col = f"Synonyms_{key}"
    if arr_col in df.columns:
        df[arr_col] = df[arr_col].apply(_normalize_arr)

    return df[[key, f"NameKnown_{key}", arr_col]]

