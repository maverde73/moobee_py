# models.py
from __future__ import annotations
from typing import Optional, List, Iterable, Type
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, Float, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, TEXT

# ↓↓↓ modelli (tutti con id PK surrogate) ↓↓↓
class Roles(SQLModel, table=True):
    __tablename__ = "roles"
    __table_args__ = {"schema": "public"}

    id: int = Field(default=None, primary_key=True)
    Role: str = Field(sa_column=Column(Text, nullable=False))
    NameKnown_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))


class ExtendedDescriptionsRoles(SQLModel, table=True):
    __tablename__ = "extended_descriptions_roles"
    __table_args__ = {"schema": "public"}

    # PK = anche FK verso roles.id
    id: int = Field(
        sa_column=Column(
            ForeignKey("roles.id", ondelete="CASCADE", onupdate="CASCADE"),
            primary_key=True
        )
    )
    Role: str = Field(sa_column=Column(Text, nullable=False))  # ridondanza voluta
    Extended_Description_Role: str = Field(sa_column=Column(Text, nullable=False))

class SubRoles(SQLModel, table=True):
    __tablename__ = "sub_roles"
    __table_args__ = {"schema": "public"}

    id: int = Field(default=None, primary_key=True)
    Sub_Role: str = Field(sa_column=Column(Text, nullable=False))
    NameKnown_Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Sub_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))


class ExtendedDescriptionsSubRoles(SQLModel, table=True):
    __tablename__ = "extended_descriptions_sub_roles"
    __table_args__ = {"schema": "public"}

    # PK = anche FK verso sub_roles.id
    id: int = Field(
        sa_column=Column(
            ForeignKey("sub_roles.id", ondelete="CASCADE", onupdate="CASCADE"),
            primary_key=True
        )
    )
    Sub_Role: str = Field(sa_column=Column(Text, nullable=False))  # ridondanza voluta
    Extended_Description_Sub_Role: str = Field(sa_column=Column(Text, nullable=False))


class RoleSubRole(SQLModel, table=True):
    __tablename__ = "role_sub_role"
    __table_args__ = (
        UniqueConstraint("id_role", "id_sub_role", name="uq_role_sub_role"),
        {"schema": "public"},
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    id_role: int = Field(
        sa_column=Column(ForeignKey("roles.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False, index=True)
    )

    id_sub_role: int = Field(
        sa_column=Column(ForeignKey("sub_roles.id", ondelete="CASCADE",onupdate="CASCADE"), nullable=True, index=True)
    )
    



class Skills(SQLModel, table=True):
    __tablename__ = "skills"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, primary_key=True, autoincrement=True)
    )
    Skill: str = Field(sa_column=Column(Text, nullable=False))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(
        default=None,
        sa_column=Column(ARRAY(Text), nullable=True)
    )
class ExtendedDescriptionsSkills(SQLModel, table=True):
    __tablename__ = "extended_descriptions_skills"
    __table_args__ = {"schema": "public"}

    # PK condivisa con Skills
    id: int = Field(
        sa_column=Column(
            ForeignKey("skills.id", ondelete="CASCADE", onupdate="CASCADE"),
            primary_key=True,
        )
    )

    Skill: str = Field(sa_column=Column(Text, nullable=False))  # ridondanza voluta
    Extended_Description: str = Field(sa_column=Column(Text, nullable=False))
    
class ExtendedTechSkillsRolesDescriptionsFull(SQLModel, table=True):
    __tablename__ = "extended_tech_skills_roles_descriptions_full"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, primary_key=True, autoincrement=True)
    )

    # Foreign key verso Skills
    id_skill: int = Field(
        sa_column=Column(
            ForeignKey("skills.id", ondelete="CASCADE", onupdate="CASCADE"),
            nullable=False,   # obbligatorio
            index=True,
        )
    )

    # Foreign key verso Roles
    id_role: int = Field(
        sa_column=Column(
            ForeignKey("roles.id", ondelete="CASCADE", onupdate="CASCADE"),
            nullable=False,   # obbligatorio
            index=True,
        )
    )

    # Campi ridondati
    Skill: str = Field(sa_column=Column(Text, nullable=False))
    Role: str = Field(sa_column=Column(Text, nullable=False))

    # Altri campi informativi
    Description_Code: Optional[int] = Field(default=None)
    Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Hot_Technology: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    In_Demand: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    NameKnown_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    Extended_Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Extended_Description_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    # Nuovo campo
    Value: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))
    Grading: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))

    

from typing import Optional
from sqlmodel import SQLModel, Field, UniqueConstraint
from sqlalchemy import Column, ForeignKey, Float


    
class SkillsSubRolesValue(SQLModel, table=True):
    __tablename__ = "skills_sub_roles_value"
    __table_args__ = (
        # una sola riga per coppia (skill, sub_role)
        UniqueConstraint("id_skill", "id_sub_role", name="uq_skill_subrole"),
        {"schema": "public"},
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    id_skill: int = Field(
        sa_column=Column(
            ForeignKey("public.skills.id", ondelete="CASCADE", onupdate="CASCADE"),
            nullable=False,
            index=True,
        )
    )

    id_sub_role: int = Field(
        sa_column=Column(
            ForeignKey("public.sub_roles.id", ondelete="CASCADE", onupdate="CASCADE"),
            nullable=False,
            index=True,
        )
    )

    Value: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))
    Grading: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))
'''
per la creazione di skills_sub_roles_value
INSERT INTO public.skills_sub_roles_value (id_skill, id_sub_role, value)
SELECT DISTINCT
  e.id_skill,
  rs.id_sub_role,
  NULL::DOUBLE PRECISION AS value   -- i valori li inserirai/aggiornerai dopo
FROM public.extended_tech_skills_roles_descriptions_full e
JOIN public.role_sub_role rs
  ON rs.id_role = e.id_role
WHERE rs.id_sub_role IS NOT NULL
ON CONFLICT (id_skill, id_sub_role) DO NOTHING;
'''








# ↓↓↓ utility: applica lo schema desiderato a tutti i modelli ↓↓↓
def apply_schema(schema: str, models: Iterable[Type[SQLModel]] | None = None) -> None:
    """
    Cambia lo schema (__table__.schema) dei modelli passati.
    Se models è None, li applica a tutte le classi in questo modulo.
    """
    if models is None:
        models = (Roles, SubRoles, Skills, ExtendedDescriptionsRoles,
                  ExtendedDescriptionsSkills, RoleSubRole, ExtendedTechSkillsRolesDescriptionsFull)
    for m in models:
        # forza lo schema sul Table già costruito
        m.__table__.schema = schema

from sqlalchemy import text
from sqlalchemy.engine import Engine

from db.utils import inject_settings

@inject_settings
def migrate_ext_full_add_ids(
    engine: Engine,
    schema: str = "public",
    use_unaccent: bool = False,   # se True usa unaccent() nel match (richiede estensione)
    dry_run: bool = False,        # se True fa solo il report senza toccare schema
):
    """
    Migra public.extended_tech_skills_roles_descriptions_full per introdurre:
      - id_skill, id_role (NOT NULL)
      - indici
      - FK (ON DELETE CASCADE, ON UPDATE CASCADE)

    Strategia:
      1) ADD COLUMN (nullable per il backfill)
      2) Backfill da skills/roles (match normalizzato)
      3) Verifica che non restino NULL
      4) SET NOT NULL
      5) Indici + FK CASCADE
    """

    tbl = f'{schema}.extended_tech_skills_roles_descriptions_full'
    skills = f'{schema}.skills'
    roles = f'{schema}.roles'

    # Costruisci espressioni di confronto (con o senza unaccent)
    def norm(expr: str) -> str:
        base = f"lower(trim({expr}))"
        return f"unaccent({base})" if use_unaccent else base

    with engine.begin() as conn:
        # (Opzionale) Estensione unaccent
        if use_unaccent:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent;"))

        # 1) Aggiungi colonne se non esistono (temporaneamente nullable per backfill)
        if not dry_run:
            conn.execute(text(f"""
                ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS id_skill INTEGER;
            """))
            conn.execute(text(f"""
                ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS id_role INTEGER;
            """))

        # 2) Backfill id_skill
        match_skill_sql = f"""
            UPDATE {tbl} e
            SET id_skill = s.id
            FROM {skills} s
            WHERE
                e.id_skill IS NULL
                AND {norm('e."Skill"')} <> ''
                AND {norm('e."Skill"')} = {norm('s."Skill"')};
        """
        # 3) Backfill id_role
        match_role_sql = f"""
            UPDATE {tbl} e
            SET id_role = r.id
            FROM {roles} r
            WHERE
                e.id_role IS NULL
                AND {norm('e."Role"')} <> ''
                AND {norm('e."Role"')} = {norm('r."Role"')};
        """

        if not dry_run:
            conn.execute(text(match_skill_sql))
            conn.execute(text(match_role_sql))

        # 4) Report di copertura
        report = conn.execute(text(f"""
            SELECT
              COUNT(*)::bigint AS total,
              COUNT(id_skill)::bigint AS have_skill,
              COUNT(id_role)::bigint  AS have_role,
              SUM((id_skill IS NULL)::int)::bigint AS missing_skill,
              SUM((id_role IS NULL)::int)::bigint  AS missing_role
            FROM {tbl};
        """)).mappings().first()

        print("== Report migrazione ==")
        print(f"Totale righe:           {report['total']}")
        print(f"Con id_skill:           {report['have_skill']} (missing: {report['missing_skill']})")
        print(f"Con id_role:            {report['have_role']}  (missing: {report['missing_role']})")

        if dry_run:
            print("Dry-run attivo: nessuna modifica strutturale applicata.")
            return

        # 5) Blocco se non è tutto matchato
        if report["missing_skill"] > 0 or report["missing_role"] > 0:
            raise RuntimeError(
                "Backfill incompleto: ci sono righe senza id_skill e/o id_role. "
                "Correggi i dati o amplia le regole di matching prima di imporre NOT NULL."
            )

        # 6) Imporre NOT NULL
        conn.execute(text(f"""
            ALTER TABLE {tbl}
            ALTER COLUMN id_skill SET NOT NULL,
            ALTER COLUMN id_role  SET NOT NULL;
        """))

        # 7) Crea indici (se non esistono)
        conn.execute(text(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind = 'i' AND c.relname = 'ix_ext_full_id_skill' AND n.nspname = :schema
            ) THEN
                EXECUTE 'CREATE INDEX ix_ext_full_id_skill ON {tbl}(id_skill)';
            END IF;
        END $$;
        """), {"schema": schema})

        conn.execute(text(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind = 'i' AND c.relname = 'ix_ext_full_id_role' AND n.nspname = :schema
            ) THEN
                EXECUTE 'CREATE INDEX ix_ext_full_id_role ON {tbl}(id_role)';
            END IF;
        END $$;
        """), {"schema": schema})

        # 8) Aggiungi FK con ON DELETE CASCADE / ON UPDATE CASCADE
        conn.execute(text(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.table_constraints
                WHERE constraint_schema = :schema
                  AND table_name = 'extended_tech_skills_roles_descriptions_full'
                  AND constraint_name = 'fk_ext_full_skill'
            ) THEN
                EXECUTE 'ALTER TABLE {tbl}
                         ADD CONSTRAINT fk_ext_full_skill
                         FOREIGN KEY (id_skill)
                         REFERENCES {skills}(id)
                         ON DELETE CASCADE
                         ON UPDATE CASCADE';
            END IF;
        END $$;
        """), {"schema": schema})

        conn.execute(text(f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.table_constraints
                WHERE constraint_schema = :schema
                  AND table_name = 'extended_tech_skills_roles_descriptions_full'
                  AND constraint_name = 'fk_ext_full_role'
            ) THEN
                EXECUTE 'ALTER TABLE {tbl}
                         ADD CONSTRAINT fk_ext_full_role
                         FOREIGN KEY (id_role)
                         REFERENCES {roles}(id)
                         ON DELETE CASCADE
                         ON UPDATE CASCADE';
            END IF;
        END $$;
        """), {"schema": schema})

        print("Migrazione completata ✅ (NOT NULL + FK CASCADE impostati).")

'''
prima di applicare la funzione bisogna cambiare gli schema:
-- extended_descriptions_roles.id → roles.id
ALTER TABLE public.extended_descriptions_roles
ADD CONSTRAINT fk_extended_roles_id
FOREIGN KEY (id) REFERENCES public.roles (id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- extended_descriptions_sub_roles.id → sub_roles.id
ALTER TABLE public.extended_descriptions_sub_roles
ADD CONSTRAINT fk_extended_sub_roles_id
FOREIGN KEY (id) REFERENCES public.sub_roles (id)
ON DELETE CASCADE
ON UPDATE CASCADE;

ora eseguire la funzione per extended_tech_skills_roles_descriptions_full

Cosa resta da fare (obbligatorio = ✅ / opzionale = 🟡)

✅ Verifiche post-migrazione

-- 1) nessun NULL rimasto (la funzione dovrebbe già aver bloccato se presenti)
SELECT
  SUM((id_skill IS NULL)::int) AS missing_skill,
  SUM((id_role  IS NULL)::int) AS missing_role
FROM public.extended_tech_skills_roles_descriptions_full;

-- 2) coerenza base: i riferimenti puntano a righe esistenti
SELECT COUNT(*) AS fk_violations
FROM public.extended_tech_skills_roles_descriptions_full e
LEFT JOIN public.skills s ON s.id = e.id_skill
LEFT JOIN public.roles  r ON r.id = e.id_role
WHERE s.id IS NULL OR r.id IS NULL;


🟡 Indici consigliati (se non li hai già creati nella funzione)

CREATE INDEX IF NOT EXISTS ix_ext_full_id_skill ON public.extended_tech_skills_roles_descriptions_full(id_skill);
CREATE INDEX IF NOT EXISTS ix_ext_full_id_role  ON public.extended_tech_skills_roles_descriptions_full(id_role);
CREATE INDEX IF NOT EXISTS ix_ext_full_skill_role ON public.extended_tech_skills_roles_descriptions_full(id_skill, id_role);


🟡 (Se vuoi prevenire duplicati): vincolo di unicità per coppie skill/role (con o senza Description_Code, a tua scelta):

-- Un solo record per coppia (id_skill, id_role)
CREATE UNIQUE INDEX IF NOT EXISTS uq_ext_full_skill_role
ON public.extended_tech_skills_roles_descriptions_full(id_skill, id_role);

-- Oppure, se puoi avere più descrizioni per coppia distinguendole con Description_Code:
-- (a) una sola riga senza code per coppia
CREATE UNIQUE INDEX IF NOT EXISTS uq_ext_full_skill_role_nullcode
ON public.extended_tech_skills_roles_descriptions_full(id_skill, id_role)
WHERE Description_Code IS NULL;

-- (b) nessun duplicato quando Description_Code è valorizzato
CREATE UNIQUE INDEX IF NOT EXISTS uq_ext_full_skill_role_code
ON public.extended_tech_skills_roles_descriptions_full(id_skill, id_role, Description_Code)
WHERE Description_Code IS NOT NULL;


🟡 Allineamento ridondanze (se vuoi che i testi Skill/Role nella tabella “full” rispecchino i master)

-- Aggiorna i testi ridondati dalla master Skills
UPDATE public.extended_tech_skills_roles_descriptions_full e
SET "Skill" = s."Skill",
    "NameKnown_Skill" = s."NameKnown_Skill",
    "Synonyms_Skill" = s."Synonyms_Skill"
FROM public.skills s
WHERE e.id_skill = s.id;

-- Aggiorna i testi ridondati dalla master Roles
UPDATE public.extended_tech_skills_roles_descriptions_full e
SET "Role" = r."Role",
    "NameKnown_Role" = r."NameKnown_Role",
    "Synonyms_Role" = r."Synonyms_Role"
FROM public.roles r
WHERE e.id_role = r.id;
'''

'''

class ExtendedTechSkillsRolesDescriptionsFull_nullable(SQLModel, table=True):
    __tablename__ = "extended_tech_skills_roles_descriptions_full"
    __table_args__ = {"schema": "public"}

    id: int = Field(default=None, primary_key=True)

    # Foreign key verso Skills
    id_skill: Optional[int] = Field(
        sa_column=Column(
            ForeignKey("skills.id", ondelete="SET NULL", onupdate="CASCADE"),
            nullable=True,
            index=True,
        )
    )

    # Foreign key verso Roles
    id_role: Optional[int] = Field(
        sa_column=Column(
            ForeignKey("roles.id", ondelete="SET NULL", onupdate="CASCADE"),
            nullable=True,
            index=True,
        )
    )

    # Campi ridondati
    Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    # Altri campi informativi
    Description_Code: Optional[int] = Field(default=None)
    Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Hot_Technology: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    In_Demand: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    NameKnown_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    Extended_Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Extended_Description_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    # NEW
    Value: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))
vecchi schema

class Roles(SQLModel, table=True):
    __tablename__ = "roles"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))

class SubRoles(SQLModel, table=True):
    __tablename__ = "sub_roles"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Sub_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))

class ExtendedDescriptionsRoles(SQLModel, table=True):
    __tablename__ = "extended_descriptions_roles"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Extended_Description_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))


class ExtendedDescriptionsSubRoles(SQLModel, table=True):
    __tablename__ = "extended_descriptions_sub_roles"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Extended_Description_Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

class Skills(SQLModel, table=True):
    __tablename__ = "skills"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))

class ExtendedDescriptionsSkills(SQLModel, table=True):
    __tablename__ = "extended_descriptions_skills"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Extended_Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

class RoleSubRole(SQLModel, table=True):
    __tablename__ = "role_sub_role"
    __table_args__ = {"schema": "public"}

    id: Optional[int] = Field(default=None, primary_key=True)
    Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Sub_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))



class ExtendedTechSkillsRolesDescriptionsFull(SQLModel, table=True):
    __tablename__ = "extended_tech_skills_roles_descriptions_full"
    __table_args__ = {"schema": "public"}  # verrà sovrascritto da apply_schema()

    id: Optional[int] = Field(default=None, primary_key=True)
    Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Description_Code: Optional[int] = Field(default=None)
    Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Hot_Technology: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    In_Demand: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    NameKnown_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Role: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))
    Extended_Description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Extended_Description_Role: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    # NEW
    Value: Optional[float] = Field(default=None, sa_column=Column(Float, nullable=True))

    '''