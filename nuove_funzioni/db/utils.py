from functools import wraps
from sqlalchemy.engine import Engine
from db.settings import get_engine, get_settings

def inject_settings(func):
    """
    Se engine/schema non sono passati, li inietta da settings.
    Mantiene nome e docstring della funzione originale.
    """
    @wraps(func)
    def wrapper(*args, engine: Engine | None = None, schema: str | None = None, **kwargs):
        if engine is None:
            engine = get_engine()
        if schema is None:
            schema = get_settings().PG_SCHEMA
    
        return func(*args, engine=engine, schema=schema, **kwargs)
    return wrapper

def add_value_column_if_missing():
    s = get_settings()
    engine = get_engine()
    table = "extended_tech_skills_roles_descriptions_full"
    with engine.begin() as conn:
        conn.exec_driver_sql(f'CREATE SCHEMA IF NOT EXISTS "{s.PG_SCHEMA}";')
        conn.exec_driver_sql(f'''
            ALTER TABLE "{s.PG_SCHEMA}"."{table}"
            ADD COLUMN IF NOT EXISTS "Value" DOUBLE PRECISION;
        ''')
        # (opzionale ma consigliato) indice per velocizzare i join su (Skill, Role)
        conn.exec_driver_sql(f'''
            CREATE INDEX IF NOT EXISTS ix_{table}_skill_role
            ON "{s.PG_SCHEMA}"."{table}" ("Skill", "Role");
        ''')
        # (opzionale) vincolo di unicità se ogni coppia deve essere unica
        # conn.exec_driver_sql(f'''
        #     ALTER TABLE "{s.PG_SCHEMA}"."{table}"
        #     ADD CONSTRAINT uq_{table}_skill_role UNIQUE ("Skill","Role");
        # ''')


        