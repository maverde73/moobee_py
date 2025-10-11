# models.py
from __future__ import annotations
from typing import Optional, List, Iterable, Type
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, Float, ForeignKey, Text, UniqueConstraint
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

    id: int = Field(default=None, primary_key=True)
    Skill: str = Field(sa_column=Column(Text, nullable=False))
    NameKnown_Skill: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    Synonyms_Skill: Optional[List[Optional[str]]] = Field(default=None, sa_column=Column(ARRAY(TEXT), nullable=True))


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

    id: int = Field(default=None, primary_key=True)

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
    Grading: Optional[float] = Field(default=None, sa_column=Column(int, nullable=True))

    

from typing import Optional
from sqlmodel import SQLModel, Field, UniqueConstraint
from sqlalchemy import Column, ForeignKey, Float
class SkillsSubRolesGrading(SQLModel, table=True):
    __tablename__ = "skills_sub_roles_grading"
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

    Grading: Optional[float] = Field(default=None, sa_column=Column(int, nullable=True))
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