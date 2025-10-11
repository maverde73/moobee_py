import pandas as pd
from typing import List, Dict, Any
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from db.context import DBContext
from db.skills_roles.reader import load_master_skills_df_pandas_id
from db.models import ExtendedDescriptionsRoles, ExtendedDescriptionsSkills, ExtendedDescriptionsSubRoles
from db.utils import inject_settings

def df_to_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Converte un DataFrame pandas in lista di dizionari.
    - Chiavi = nomi delle colonne
    - Valori = valori delle celle
    - NaN/NA -> None
    """
    if df is None or df.empty:
        return []
    return df.where(pd.notna(df), None).to_dict(orient="records")


def records_to_df(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Converte una lista di dizionari in DataFrame pandas.
    - Chiavi dei dizionari diventano colonne
    - None resta None (pandas lo mostra come NaN)
    """
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records)


def _chunked(it, size: int):
    it = iter(it)
    while True:
        batch = []
        try:
            for _ in range(size):
                batch.append(next(it))
        except StopIteration:
            if batch:
                yield batch
            break
        yield batch

def update_skill_descriptions_only(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    SOLO UPDATE: aggiorna Extended_Description per gli id forniti.
    Non inserisce nuove righe. Non modifica 'Skill'.
    records: [{'id': 1, 'Skill': '...', 'Extended_Description': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    # teniamo solo le tre colonne, senza normalizzazioni
    for col in ["id", "Skill", "Extended_Description"]:
        if col not in df.columns:
            df[col] = None

    # id deve essere int; Extended_Description oggetto/None
    df = df[["id", "Extended_Description"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Extended_Description"] = df["Extended_Description"].astype("object")

    pairs = list(zip(df["id"].tolist(), df["Extended_Description"].tolist()))

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(pairs, batch_size):
                # Bulk UPDATE via VALUES (id, ext)
                values_sql = ",".join([f"({pid}, :desc_{i})" for i, (pid, _) in enumerate(batch)])
                params = {f"desc_{i}": desc for i, (_, desc) in enumerate(batch)}
                sql = text(f"""
                    UPDATE "{schema}"."extended_descriptions_skills" AS t
                    SET "Extended_Description" = v.ext
                    FROM (VALUES {values_sql}) AS v(id, ext)
                    WHERE t.id = v.id
                """)
                conn.execute(sql, params)
                affected += len(batch)
    return affected

def upsert_skill_descriptions(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    UPSERT su id:
    - INSERT se l'id non esiste (usa Skill e Extended_Description dal payload).
    - UPDATE SOLO di Extended_Description se l'id esiste (Skill NON viene toccata).
    records: [{'id': 1, 'Skill': '...', 'Extended_Description': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    for col in ["id", "Skill", "Extended_Description"]:
        if col not in df.columns:
            df[col] = None

    df = df[["id", "Skill", "Extended_Description"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Skill"] = df["Skill"].astype("object")
    df["Extended_Description"] = df["Extended_Description"].astype("object")

    rows = df.to_dict(orient="records")

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedDescriptionsSkills.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(rows, batch_size):
                stmt = pg_insert(tbl).values(batch)
                # On conflict, aggiorna SOLO Extended_Description
                stmt = stmt.on_conflict_do_update(
                    index_elements=[tbl.c.id],
                    set_={"Extended_Description": stmt.excluded.Extended_Description},
                )
                conn.execute(stmt)
                affected += len(batch)
    return affected



# ========================= SUB ROLES =========================

def update_subrole_descriptions_only(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    SOLO UPDATE per SubRoles: aggiorna Extended_Description_Sub_Role per gli id forniti.
    Non inserisce nuove righe. Non modifica 'Sub_Role'.
    records: [{'id': 1, 'Sub_Role': '...', 'Extended_Description_Sub_Role': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    for col in ["id", "Sub_Role", "Extended_Description_Sub_Role"]:
        if col not in df.columns:
            df[col] = None

    df = df[["id", "Extended_Description_Sub_Role"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Extended_Description_Sub_Role"] = df["Extended_Description_Sub_Role"].astype("object")

    pairs = list(zip(df["id"].tolist(), df["Extended_Description_Sub_Role"].tolist()))

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(pairs, batch_size):
                values_sql = ",".join([f"({pid}, :desc_{i})" for i, (pid, _) in enumerate(batch)])
                params = {f"desc_{i}": desc for i, (_, desc) in enumerate(batch)}
                sql = text(f"""
                    UPDATE "{schema}"."extended_descriptions_sub_roles" AS t
                    SET "Extended_Description_Sub_Role" = v.ext
                    FROM (VALUES {values_sql}) AS v(id, ext)
                    WHERE t.id = v.id
                """)
                conn.execute(sql, params)
                affected += len(batch)
    return affected


def upsert_subrole_descriptions(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    UPSERT su id per SubRoles:
    - INSERT se l'id non esiste (usa Sub_Role e Extended_Description_Sub_Role dal payload).
    - UPDATE SOLO di Extended_Description_Sub_Role se l'id esiste (Sub_Role NON viene toccato).
    records: [{'id': 1, 'Sub_Role': '...', 'Extended_Description_Sub_Role': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    for col in ["id", "Sub_Role", "Extended_Description_Sub_Role"]:
        if col not in df.columns:
            df[col] = None

    df = df[["id", "Sub_Role", "Extended_Description_Sub_Role"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Sub_Role"] = df["Sub_Role"].astype("object")
    df["Extended_Description_Sub_Role"] = df["Extended_Description_Sub_Role"].astype("object")

    rows = df.to_dict(orient="records")

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedDescriptionsSubRoles.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(rows, batch_size):
                stmt = pg_insert(tbl).values(batch)
                stmt = stmt.on_conflict_do_update(
                    index_elements=[tbl.c.id],
                    set_={"Extended_Description_Sub_Role": stmt.excluded.Extended_Description_Sub_Role},
                )
                conn.execute(stmt)
                affected += len(batch)
    return affected


# =========================== ROLES ===========================

def update_role_descriptions_only(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    SOLO UPDATE per Roles: aggiorna Extended_Description_Role per gli id forniti.
    Non inserisce nuove righe. Non modifica 'Role'.
    records: [{'id': 1, 'Role': '...', 'Extended_Description_Role': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    for col in ["id", "Role", "Extended_Description_Role"]:
        if col not in df.columns:
            df[col] = None

    df = df[["id", "Extended_Description_Role"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Extended_Description_Role"] = df["Extended_Description_Role"].astype("object")

    pairs = list(zip(df["id"].tolist(), df["Extended_Description_Role"].tolist()))

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(pairs, batch_size):
                values_sql = ",".join([f"({pid}, :desc_{i})" for i, (pid, _) in enumerate(batch)])
                params = {f"desc_{i}": desc for i, (_, desc) in enumerate(batch)}
                sql = text(f"""
                    UPDATE "{schema}"."extended_descriptions_roles" AS t
                    SET "Extended_Description_Role" = v.ext
                    FROM (VALUES {values_sql}) AS v(id, ext)
                    WHERE t.id = v.id
                """)
                conn.execute(sql, params)
                affected += len(batch)
    return affected


def upsert_role_descriptions(records: List[Dict[str, Any]], batch_size: int = 5000) -> int:
    """
    UPSERT su id per Roles:
    - INSERT se l'id non esiste (usa Role e Extended_Description_Role dal payload).
    - UPDATE SOLO di Extended_Description_Role se l'id esiste (Role NON viene toccato).
    records: [{'id': 1, 'Role': '...', 'Extended_Description_Role': '...'}, ...]
    """
    if not records:
        return 0

    df = pd.DataFrame(records)
    for col in ["id", "Role", "Extended_Description_Role"]:
        if col not in df.columns:
            df[col] = None

    df = df[["id", "Role", "Extended_Description_Role"]].copy()
    df = df[df["id"].notna()]
    if df.empty:
        return 0
    df["id"] = df["id"].astype(int)
    df["Role"] = df["Role"].astype("object")
    df["Extended_Description_Role"] = df["Extended_Description_Role"].astype("object")

    rows = df.to_dict(orient="records")

    affected = 0
    with DBContext(ensure_schema=True, ensure_tables=True) as db:
        tbl = ExtendedDescriptionsRoles.__table__
        tbl.schema = db.schema
        with db.engine.begin() as conn:
            for batch in _chunked(rows, batch_size):
                stmt = pg_insert(tbl).values(batch)
                stmt = stmt.on_conflict_do_update(
                    index_elements=[tbl.c.id],
                    set_={"Extended_Description_Role": stmt.excluded.Extended_Description_Role},
                )
                conn.execute(stmt)
                affected += len(batch)
    return affected