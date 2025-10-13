# db/skills_roles/write_values.py
from typing import Any, Dict, Iterable, Tuple, List
import pandas as pd
from sqlalchemy import text
from db.context import DBContext  # oppure usa get_engine/get_settings

# db/skills_roles/write_values.py
from typing import Any, Dict, Iterable, Tuple, List, Optional
import pandas as pd
from sqlalchemy import text
from db.context import DBContext  # oppure usa get_engine/get_settings

def _mapping_to_df(
    mapping: Any,
    *,
    skill_key: str = "Skill",
    role_key: str = "Role",
    metric_key: Optional[str] = None,  # es. "Value" o "Grading"; se None, prova ad auto-detect
) -> pd.DataFrame:
    """
    Normalizza l'oggetto Python in un DataFrame con colonne canonicali: Skill, Role, Metric
    """
    print("[_mapping_to_df] START")
    print(f"[_mapping_to_df] type(mapping)={type(mapping)}  metric_key={metric_key!r}  "
          f"skill_key={skill_key!r}  role_key={role_key!r}")

    rows: List[Tuple[str, str, float]] = []

    # helper per prendere una chiave con fallback case-insensitive
    def _get_ci(d: Dict[str, Any], key: str) -> Any:
        lk = key.lower()
        m = {str(k).lower(): v for k, v in d.items()}
        if lk not in m:
            raise KeyError(f"Missing key '{key}' in item: available={list(d.keys())}")
        return m[lk]

    if isinstance(mapping, dict):
        print(f"[_mapping_to_df] Detected nested dict with {len(mapping)} outer keys")
        # dict annidato: {skill: {role: metric}}
        for skill, roles in mapping.items():
            if isinstance(roles, dict):
                for role, val in roles.items():
                    try:
                        rows.append((str(skill), str(role), float(val)))
                    except Exception as e:
                        print(f"[_mapping_to_df][WARN] Cannot cast metric for ({skill!r}, {role!r}) val={val!r}: {e}")
            else:
                raise ValueError("Se passi un dict, il valore deve essere un dict {role: metric}.")
    elif isinstance(mapping, Iterable):
        print("[_mapping_to_df] Detected iterable")
        for idx, item in enumerate(mapping):
            if isinstance(item, tuple) and len(item) == 3:
                # assumiamo (skill, role, metric)
                skill, role, val = item
                try:
                    rows.append((str(skill), str(role), float(val)))
                except Exception as e:
                    print(f"[_mapping_to_df][WARN] idx={idx} cannot cast tuple metric {val!r}: {e}")
            elif isinstance(item, dict):
                # supporto case-insensitive + auto-detect metrica
                m = {str(k).lower(): v for k, v in item.items()}

                # skill/role possono essere invertiti: usa i parametri espliciti
                s = _get_ci(item, skill_key)
                r = _get_ci(item, role_key)

                # metric: priorità -> param metric_key -> 'Value' -> 'Grading'
                metric_field_candidates = []
                if metric_key:
                    metric_field_candidates.append(metric_key)
                metric_field_candidates.extend(["Value", "Grading"])

                found_key = None
                found_val = None
                for cand in metric_field_candidates:
                    lc = cand.lower()
                    if lc in m:
                        found_key = cand
                        found_val = m[lc]
                        break

                if found_val is None:
                    print(f"[_mapping_to_df][ERROR] Missing metric key. Tried {metric_field_candidates}. "
                          f"Available keys: {list(item.keys())}")
                    raise KeyError(
                        f"Missing metric key. Tried: {metric_field_candidates}. "
                        f"Available keys: {list(item.keys())}"
                    )
                else:
                    if metric_key is None:
                        print(f"[_mapping_to_df] Auto-detected metric field: {found_key!r} for item idx={idx}")
                    try:
                        rows.append((str(s), str(r), float(found_val)))
                    except Exception as e:
                        print(f"[_mapping_to_df][WARN] idx={idx} cannot cast metric {found_val!r}: {e}")
            else:
                raise ValueError("Elemento non riconosciuto; usa tuple (skill, role, metric) o dict con chiavi.")
    else:
        raise ValueError("mapping deve essere dict o Iterable.")

    df = pd.DataFrame(rows, columns=["Skill", "Role", "Metric"])
    print(f"[_mapping_to_df] Built dataframe shape={df.shape}")
    if not df.empty:
        print(f"[_mapping_to_df] head(5):\n{df.head(5)}")

    # normalizza
    df["Skill"] = df["Skill"].astype("object")
    df["Role"]  = df["Role"].astype("object")
    df["Metric"] = pd.to_numeric(df["Metric"], errors="coerce")

    null_before = len(df)
    df = df.dropna(subset=["Skill", "Role"])
    print(f"[_mapping_to_df] Dropped NaN Skill/Role: {null_before - len(df)} rows")
    print("[_mapping_to_df] END")
    return df

def update_metric_for_skill_role(
    mapping: Any,
    *,
    target_column: str = "Value",   # oppure "Grading"
    insert_missing: bool = False
) -> int:
    """
    Aggiorna la colonna target_column ("Value" o "Grading") sulla tabella
    public.extended_tech_skills_roles_descriptions_full per ogni coppia (Skill, Role) nel mapping.

    Ritorna il numero di righe della temp table (non le righe effettivamente toccate).
    """
    print("[update_metric_for_skill_role] START")
    print(f"[update_metric_for_skill_role] target_column={target_column} insert_missing={insert_missing}")
    if target_column not in {"Value", "Grading"}:
        raise ValueError("target_column deve essere 'Value' o 'Grading'.")

    # Se prevedi input eterogenei, NON specificare metric_key per permettere auto-detect Value/Grading.
    df = _mapping_to_df(mapping, metric_key=target_column)
    if df.empty:
        print("[update_metric_for_skill_role][WARN] Input dataframe is EMPTY. Nothing to do.")
        return 0

    print(f"[update_metric_for_skill_role] DF shape={df.shape}")
    print(f"[update_metric_for_skill_role] DF sample:\n{df.head(5)}")

    with DBContext(ensure_schema=True, ensure_tables=False) as db:
        schema = db.schema
        base_table = "extended_tech_skills_roles_descriptions_full"
        temp_table = "_etsrdf_metric_tmp"

        with db.engine.begin() as conn:
            print(f'[update_metric_for_skill_role] Dropping temp table "{schema}"."{temp_table}" if exists')
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{temp_table}";')
            print(f'[update_metric_for_skill_role] Creating temp table "{schema}"."{temp_table}"')
            conn.exec_driver_sql(f'''
                CREATE TABLE "{schema}"."{temp_table}" (
                    "Skill"  TEXT,
                    "Role"   TEXT,
                    "Metric" DOUBLE PRECISION
                );
            ''')

        # carica i dati
        print("[update_metric_for_skill_role] Loading DF into temp table via to_sql(...)")
        df.to_sql(
            name=temp_table,
            con=db.engine,
            schema=schema,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=10_000,
        )

        with db.engine.begin() as conn:
            # Conteggio righe temp
            tmp_count = conn.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{temp_table}";')).scalar_one()
            print(f"[update_metric_for_skill_role] Temp rows loaded: {tmp_count}")

            # Unmatched count
            unmatched_count = conn.execute(text(f'''
                SELECT COUNT(*) 
                FROM "{schema}"."{temp_table}" src
                LEFT JOIN "{schema}"."{base_table}" tgt
                  ON tgt."Skill" = src."Skill" AND tgt."Role" = src."Role"
                WHERE tgt.id IS NULL;
            ''')).scalar_one()
            print(f"[update_metric_for_skill_role] Unmatched rows (by Skill/Role): {unmatched_count}")

            # Print sample unmatched rows (prime 25)
            if unmatched_count:
                rows = conn.execute(text(f'''
                    SELECT src."Skill", src."Role", src."Metric"
                    FROM "{schema}"."{temp_table}" src
                    LEFT JOIN "{schema}"."{base_table}" tgt
                      ON tgt."Skill" = src."Skill" AND tgt."Role" = src."Role"
                    WHERE tgt.id IS NULL
                    LIMIT 25;
                ''')).fetchall()
                print("[update_metric_for_skill_role] Unmatched sample (up to 25):")
                for skill, role, metric in rows:
                    print("  -", repr(skill), "|", repr(role), "|", metric)

            # UPDATE con RETURNING per contare le righe impattate
            print(f'[update_metric_for_skill_role] Running UPDATE ... SET "{target_column}" = src."Metric"')
            updated_count = conn.execute(text(f'''
                WITH upd AS (
                    UPDATE "{schema}"."{base_table}" AS tgt
                    SET "{target_column}" = src."Metric"
                    FROM "{schema}"."{temp_table}" AS src
                    WHERE tgt."Skill" = src."Skill"
                      AND tgt."Role"  = src."Role"
                    RETURNING 1
                ) SELECT COUNT(*) FROM upd;
            ''')).scalar_one()
            print(f"[update_metric_for_skill_role] Rows UPDATED: {updated_count}")

            inserted_count = 0
            if insert_missing:
                print(f'[update_metric_for_skill_role] Running INSERT for missing pairs into "{target_column}"')
                inserted_count = conn.execute(text(f'''
                    WITH ins AS (
                        INSERT INTO "{schema}"."{base_table}" ("Skill","Role","{target_column}")
                        SELECT src."Skill", src."Role", src."Metric"
                        FROM "{schema}"."{temp_table}" AS src
                        LEFT JOIN "{schema}"."{base_table}" AS tgt
                          ON tgt."Skill" = src."Skill" AND tgt."Role" = src."Role"
                        WHERE tgt.id IS NULL
                        RETURNING 1
                    )
                    SELECT COUNT(*) FROM ins;
                ''')).scalar_one()
                print(f"[update_metric_for_skill_role] Rows INSERTED (new pairs): {inserted_count}")

            print(f'[update_metric_for_skill_role] Dropping temp table "{schema}"."{temp_table}"')
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{temp_table}";')

    if updated_count == 0 and tmp_count > 0 and not insert_missing:
        print("[update_metric_for_skill_role][HINT] Nessuna riga aggiornata. "
              "Possibile orientamento errato (role->skill?), valori non matching, o whitespace/case mismatch.")

    print("[update_metric_for_skill_role] END")
    return len(df)



# Wrapper compatibili col vecchio nome / nuova semantica
def update_value_for_skill_role(mapping: Any, *, insert_missing: bool = False) -> int:
    """Compatibilità: aggiorna la colonna Value."""
    return update_metric_for_skill_role(mapping, target_column="Value", insert_missing=insert_missing)

def update_grading_for_skill_role(mapping: Any, *, insert_missing: bool = False) -> int:
    """Nuovo: aggiorna la colonna Grading."""
    return update_metric_for_skill_role(mapping, target_column="Grading", insert_missing=insert_missing)

import pandas as pd
from typing import Any, Dict, List, Optional, Tuple, Iterable
from sqlalchemy import text
from sqlmodel import Session
# Presuppone _mapping_to_df già definita come da tuo snippet

def _mapping_to_df_subroles(
    mapping: Any,
    *,
    skill_key: str = "Skill",
    sub_role_key: str = "Sub_Role",
    metric_key: Optional[str] = None,  # "Value" o "Grading"; se None, auto-detect
) -> pd.DataFrame:
    """
    Wrapper su _mapping_to_df che usa 'Sub_Role' come colonna ruolo.
    Accetta gli stessi formati della funzione originale.
    """
    df = _mapping_to_df(
        mapping,
        skill_key=skill_key,
        role_key=sub_role_key,   # <-- differenza chiave
        metric_key=metric_key,
    )
    # Rinomina 'Role' -> 'Sub_Role' per chiarezza a valle
    df = df.rename(columns={"Role": "Sub_Role"})
    return df[["Skill", "Sub_Role", "Metric"]]


def update_metric_for_skill_subrole(
    mapping: Any,
    *,
    target_column: str = "Value",   # oppure "Grading"
    insert_missing: bool = False,
) -> int:
    """
    Aggiorna la colonna target_column ("Value" o "Grading") sulla tabella
    public.skills_sub_roles_value per ogni coppia (Skill, Sub_Role) nel mapping.

    - insert_missing=False: aggiorna SOLO coppie esistenti
    - insert_missing=True: inserisce le coppie mancanti (id_skill, id_sub_role, target_column)

    Ritorna il numero di righe caricate nella temp table (len(df)).
    """
    if target_column not in {"Value", "Grading"}:
        raise ValueError("target_column deve essere 'Value' o 'Grading'.")

    # Normalizza input -> DataFrame con colonne: Skill | Sub_Role | Metric
    df = _mapping_to_df_subroles(mapping, metric_key=target_column)
    if df.empty:
        return 0

    with DBContext(ensure_schema=True, ensure_tables=False) as db:
        schema = db.schema
        base_table = "skills_sub_roles_value"
        tmp_raw = "_ssv_metric_raw_tmp"
        tmp_resolved = "_ssv_metric_resolved_tmp"

        with db.engine.begin() as conn:
            # Pulisci eventuali residui e crea staging raw
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{tmp_raw}";')
            conn.exec_driver_sql(f'''
                CREATE TABLE "{schema}"."{tmp_raw}" (
                    "Skill"     TEXT,
                    "Sub_Role"  TEXT,
                    "Metric"    DOUBLE PRECISION
                );
            ''')

        # Carica i dati normalizzati
        df.to_sql(
            name=tmp_raw,
            con=db.engine,
            schema=schema,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=10_000,
        )

        with db.engine.begin() as conn:
            # Risolvi nomi -> id (LEFT JOIN per intercettare unmatched)
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{tmp_resolved}";')
            conn.execute(text(f'''
                CREATE TABLE "{schema}"."{tmp_resolved}" AS
                SELECT
                    sk.id  AS id_skill,
                    sr.id  AS id_sub_role,
                    r."Metric"
                FROM "{schema}"."{tmp_raw}" r
                LEFT JOIN "{schema}"."skills"     sk ON sk."Skill"     = r."Skill"
                LEFT JOIN "{schema}"."sub_roles"  sr ON sr."Sub_Role"  = r."Sub_Role";
            '''))

            # (Opzionale) puoi controllare quante righe non sono state risolte
            # unmatched = conn.execute(text(f'''
            #     SELECT COUNT(*) FROM "{schema}"."{tmp_resolved}"
            #     WHERE id_skill IS NULL OR id_sub_role IS NULL;
            # ''')).scalar_one()

            # Aggiorna solo le coppie già esistenti
            conn.execute(text(f'''
                UPDATE "{schema}"."{base_table}" AS tgt
                SET "{target_column}" = res."Metric"
                FROM "{schema}"."{tmp_resolved}" AS res
                WHERE res.id_skill    IS NOT NULL
                  AND res.id_sub_role IS NOT NULL
                  AND tgt.id_skill    = res.id_skill
                  AND tgt.id_sub_role = res.id_sub_role;
            '''))

            if insert_missing:
                # Inserisci le coppie mancanti; evita conflitti sulla unique (id_skill, id_sub_role)
                conn.execute(text(f'''
                    INSERT INTO "{schema}"."{base_table}" (id_skill, id_sub_role, "{target_column}")
                    SELECT res.id_skill, res.id_sub_role, res."Metric"
                    FROM "{schema}"."{tmp_resolved}" res
                    LEFT JOIN "{schema}"."{base_table}" tgt
                      ON tgt.id_skill = res.id_skill AND tgt.id_sub_role = res.id_sub_role
                    WHERE res.id_skill IS NOT NULL
                      AND res.id_sub_role IS NOT NULL
                      AND tgt.id IS NULL;
                '''))

            # Cleanup
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{tmp_resolved}";')
            conn.exec_driver_sql(f'DROP TABLE IF EXISTS "{schema}"."{tmp_raw}";')

    return len(df)


# Wrapper compatibili/espliciti
def update_value_for_skill_subrole(mapping: Any, *, insert_missing: bool = False) -> int:
    """Aggiorna la colonna Value su public.skills_sub_roles_value."""
    return update_metric_for_skill_subrole(mapping, target_column="Value", insert_missing=insert_missing)

def update_grading_for_skill_subrole(mapping: Any, *, insert_missing: bool = False) -> int:
    """Aggiorna la colonna Grading su public.skills_sub_roles_value."""
    return update_metric_for_skill_subrole(mapping, target_column="Grading", insert_missing=insert_missing)
