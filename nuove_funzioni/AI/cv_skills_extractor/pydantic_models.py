from enum import Enum
from pydantic import BaseModel, Field,field_validator, model_validator
from typing import Dict, List, Optional, Set
import re

class SkillType(Enum):
    SOFT_SKILL = "Soft Skill"
    CONCEPTUAL_TECHNICAL_SKILL = "Conceptual Technical Skill"
    TECHNICAL_TOOLS_AND_TECHNOLOGIES = "Technical Tools and Technologies"
    DIGITAL_SKILL = "Digital Skill"
    LANGUAGE = "Language"

    def __str__(self) -> str:
        return self.value

# mapping tollerante da stringhe libere all'enum
_SKILLTYPE_ALIASES = {
    "softskill": SkillType.SOFT_SKILL,
    "soft skill": SkillType.SOFT_SKILL,
    "soft-skills": SkillType.SOFT_SKILL,
    "soft skills": SkillType.SOFT_SKILL,

    "conceptual technical skill": SkillType.CONCEPTUAL_TECHNICAL_SKILL,
    "conceptual": SkillType.CONCEPTUAL_TECHNICAL_SKILL,

    "technical tools and technologies": SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,
    "technical": SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,
    "tools": SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,
    "technologies": SkillType.TECHNICAL_TOOLS_AND_TECHNOLOGIES,

    "digital skill": SkillType.DIGITAL_SKILL,
    "digital": SkillType.DIGITAL_SKILL,

    "language": SkillType.LANGUAGE,
    "languages": SkillType.LANGUAGE,
}

_ws_re = re.compile(r"\s+")


class SkillExtractor(BaseModel):
    """Extract skill, knowledge, and abilities from a text, such as soft skills,
    conceptual technical skills, technical tools and technologies, digital skills, and languages.
    """

    skill_name: str = Field(
        ...,
        description="Canonical name of the skill (e.g., Object-Oriented Programming, Python, ReactJS, Teamwork, English)."
    )

    skill_type: SkillType = Field(
        ...,
        description="Type of the skill: Soft Skill, Conceptual Technical Skill, Technical Tools and Technologies, Digital Skill, or Language."
    )

    skill_synonyms: List[str] = Field(
        default_factory=list,
        description=(
            "List a maximum of 3 informal names, nicknames, common synonyms, acronyms, or abbreviations "
            "for this skill, considering how it is referred to in casual conversations, industry jargon, or a job interview.\n\n"
            "Ensure the names reflect real-world informal usage, not just technical synonyms. "
            "Always return this field (use [] if no synonyms are found)."
        )
    )

    # normalizza skill_type accettando alias testuali
    @field_validator("skill_type", mode="before")
    @classmethod
    def normalize_skill_type(cls, v):
        if isinstance(v, SkillType):
            return v
        if isinstance(v, str):
            key = _ws_re.sub(" ", v.strip().lower())
            if key in _SKILLTYPE_ALIASES:
                return _SKILLTYPE_ALIASES[key]
        raise ValueError(f"Unrecognized skill_type: {v!r}")

class ExtractionData(BaseModel):
    """
    Extracted information about key skills and knowledge.
    - If no skills are found → skills = [].
    - If skills are present → every skill must have skill_name, skill_type, skill_synonyms.
    """
    skills: List[SkillExtractor] = Field(
        default_factory=list,
        description="List of extracted skills. If no skills are found, return an empty list []."
    )

    @model_validator(mode="before")
    @classmethod
    def ensure_skills_list(cls, data):
        """Guarantee that 'skills' is always a list (never None or 'none')."""
        if not isinstance(data, dict):
            return data
        raw = data.get("skills", [])
        # Se viene restituito None → []
        if raw is None:
            data["skills"] = []
        # Se viene restituito come stringa 'none' (in varie maiuscolature) → []
        elif isinstance(raw, str) and raw.strip().lower() == "none":
            data["skills"] = []
        return data

class ExtractResultRagRole(BaseModel):
    """
    Expected JSON schema:

    {
      "matched_role": "<one candidate copied verbatim from CANDIDATES or null>"
    }
    """

    matched_role: Optional[str] = Field(
        None,
        description="One candidate copied verbatim from CANDIDATES, or null if none match."
    )

    @field_validator("matched_role", mode="before")
    @classmethod
    def normalize_null(cls, v):
        """
        Normalizza valori testuali 'null', 'none', 'n/a', '' → None.
        """
        if v is None:
            return None
        if isinstance(v, str) and v.strip().lower() in {"null", "none", "n/a", ""}:
            return None
        return v

class ExtractResultRag(BaseModel):
    """
    Expected JSON schema:

    {
      "matched_skill": "<one candidate copied verbatim from CANDIDATES or null>"
    }
    """
    matched_skill: Optional[str] = Field(
        None,
        description="One candidate copied verbatim from CANDIDATES, or null if none match."
    )

    @field_validator("matched_skill", mode="before")
    @classmethod
    def normalize_null(cls, v):
        """
        Normalizza valori testuali 'null', 'none', 'n/a', '' → None.
        """
        if v is None:
            return None
        if isinstance(v, str) and v.strip().lower() in {"null", "none", "n/a", ""}:
            return None
        return v
 
# --- Enums esistenti ---
class Seniority(str, Enum):
    """External market-facing seniority."""
    JUNIOR = "Junior"
    MIDDLE = "Middle"
    SENIOR = "Senior"


class Grade(str, Enum):
    """Internal sublevels while keeping external Junior/Middle/Senior."""
    J1 = "J1"
    J2 = "J2"
    M1 = "M1"
    M2 = "M2"
    S1 = "S1"
    S2 = "S2"


GRADE_TO_SENIORITY = {
    Grade.J1: Seniority.JUNIOR,
    Grade.J2: Seniority.JUNIOR,
    Grade.M1: Seniority.MIDDLE,
    Grade.M2: Seniority.MIDDLE,
    Grade.S1: Seniority.SENIOR,
    Grade.S2: Seniority.SENIOR,
}

# --- Nuovo: Track Enum ---
class Track(str, Enum):
    FRONTEND = "Frontend"
    BACKEND = "Backend"
    MOBILE = "Mobile"
    DATA_ENGINEERING = "Data Engineering"
    DATA_SCIENCE_ANALYTICS_RESEARCH = "Data Science / Analytics / Research"
    ML_AI_ENGINEERING = "ML/AI Engineering"
    SECURITY_GRC = "Security (Blue/Red/DFIR & GRC)"
    DEVOPS_SRE_CLOUD = "DevOps / SRE / Cloud"
    QA_TEST_VALIDATION = "QA / Test / Validation"
    EMBEDDED_ROBOTICS_HARDWARE = "Embedded / Robotics / Hardware"
    IT_GOV_AUDIT_CONSULTING_BA_PM = "IT Governance / Audit / Consulting / BA / PM"
    UX_PRODUCT_DESIGN_RESEARCH = "UX / Product Design & Research"

# --- Nuovo: catalogo subtrack ammessi per ogni Track ---
TRACK_TO_SUBTRACKS: Dict[Track, Set[str]] = {
    Track.FRONTEND: {
        "Frontend Developer", "UI Developer", "Web Developer", "User Interface Designer"
    },
    Track.BACKEND: {
        "Backend Developer", "Cloud Software Developer", "Integration Engineer",
        "Software Architect", "Blockchain Engineer", "IoT Developer (cloud-side)",
        "Distributed Systems"
    },
    Track.MOBILE: {
        "Mobile Application Developer", "Industrial Mobile Devices Developer"
    },
    Track.DATA_ENGINEERING: {
        "Data Engineer", "Database Administrator", "Data Warehousing Specialist",
        "Database Designer", "Database Developer", "Database Integrator",
        "Data Warehouse Designer", "Business Intelligence Analyst",
        "Data Quality Specialist"
    },
    Track.DATA_SCIENCE_ANALYTICS_RESEARCH: {
        "Data Scientist", "Statistician", "Biostatistician",
        "Operations Research Analyst", "Bioinformatics Scientist",
        "Remote Sensing Scientist", "GIS Technologist",
        "Knowledge Engineer", "ICT Research Consultant"
    },
    Track.ML_AI_ENGINEERING: {
        "AI Engineer", "ML Engineer", "Computer Vision Engineer", "MLOps Engineer"
    },
    Track.SECURITY_GRC: {
        "Information Security Analyst", "Penetration Tester", "Digital Forensics Analyst",
        "Cyber Incident Responder", "Security Engineer", "Embedded Systems Security Engineer",
        "Security Manager", "Cybersecurity Risk Manager", "Chief ICT Security Officer",
        "Cloud Identity Manager (IAM)", "ICT Security Administrator"
    },
    Track.DEVOPS_SRE_CLOUD: {
        "Cloud DevOps Engineer", "Cloud Engineer", "ICT Resilience Manager",
        "ICT Disaster Recovery Analyst", "ICT Capacity Planner",
        "ICT Change & Configuration Manager", "ICT System Architect",
        "Cloud Architect", "ICT System Developer", "ICT System Administrator",
        "System Configurator", "ICT Network Engineer",
        "Telecommunications Engineering Specialist", "Web Administrator",
        "Computer Network Support Specialist", "SRE"
    },
    Track.QA_TEST_VALIDATION: {
        "Software QA Analyst", "Tester", "Usability Tester", "System Tester",
        "Integration Tester", "Games Tester", "Accessibility Tester",
        "Test Analyst", "Validation Engineer", "Quality Control Analyst",
        "ICT QA Manager"
    },
    Track.EMBEDDED_ROBOTICS_HARDWARE: {
        "Embedded Systems Software Developer", "Embedded System Designer",
        "Computer Hardware Engineer", "Mechatronics Engineer",
        "Microsystems/Nanosystems Engineer", "Photonics Engineer",
        "Fuel Cell Engineer", "RFID Specialist", "Robotics Engineer",
        "Robotics Technician", "CNC Tool Programmer",
        "IoT Developer (edge/firmware)"
    },
    Track.IT_GOV_AUDIT_CONSULTING_BA_PM: {
        "IT Auditor", "ICT Audit Manager", "ICT Business Analysis Manager",
        "ICT Consultant", "ICT Business Analyst", "Green ICT Consultant",
        "SEO Expert", "Web Content Manager", "Enterprise Architect",
        "ICT Application Configurator", "ICT System Integration Consultant",
        "ICT System Analyst", "IT Project Manager", "Software Analyst", "Data Analyst"
    },
    Track.UX_PRODUCT_DESIGN_RESEARCH: {
        "UX Analyst", "User Experience Analyst", "Video Game Designer",
        "Product Designer", "UX Researcher"
    },
}

# --- Normalizzazione semplice per subtrack ---
def _norm(s: str) -> str:
    # trim + collapse spaces
    s = " ".join(s.strip().split())
    return s

# Per lookup case-insensitive
TRACK_TO_SUBTRACKS_NORM: Dict[Track, Dict[str, str]] = {
    t: {st.lower(): st for st in sts} for t, sts in TRACK_TO_SUBTRACKS.items()
}

max_reasoning_lenght=600
class SeniorityAssessment(BaseModel):


    """
    Compact technical seniority assessment for a CV.
    Fields: role, track, subtrack (optional), relevant_years,
            seniority (external Enum), grade (optional internal Enum), reasoning.
    """

    # --- Nuovi campi ---
    track: Track = Field(
        ...,
        description="Macro family derived from roles/activities (e.g., 'Backend', 'Data Engineering').",
    )
    subtrack: Optional[str] = Field(
        None,
        min_length=2,
        max_length=100,
        description="Specialization within the track (validated against allowed values for that track).",
    )

    # --- Campi esistenti ---
    role: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description=(
            "Human-friendly label of the main role surfaced from the CV "
            "(e.g., 'Backend Developer', 'Data Scientist', 'DevOps Engineer')."
        ),
    )
    relevant_years: float = Field(
        ...,
        ge=0,
        description=(
            "Years of experience in decimal format. "
            "Do not double-count overlapping periods; use conservative estimates when dates are vague."
        ),
    )
    seniority: Seniority = Field(
        ...,
        description=(
            "Final classification (Junior, Middle, Senior) determined by specific thresholds "
            "and any qualitative signals observed in the CV."
        ),
    )
    grade: Optional[Grade] = Field(
        None,
        description="Internal sublevel: J1/J2 (Junior), M1/M2 (Middle), S1/S2 (Senior).",
    )
    reasoning: str = Field(
        ...,
        min_length=10,
        max_length=max_reasoning_lenght,
        description="Short explanation (2–4 sentences)",
    )

    @field_validator("reasoning",mode="before")
    @classmethod
    def truncate_reasoning(cls,v):
        
        if isinstance(v, str):
            return v[:max_reasoning_lenght]
        return v
    # --- Validators leggeri ---
    @field_validator("role", "reasoning", "subtrack")
    @classmethod
    def _strip_and_collapse_whitespace(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        return " ".join(str(v).strip().split())

    @field_validator("relevant_years")
    @classmethod
    def _round_years(cls, v: float) -> float:
        return round(float(v), 2)

    @model_validator(mode="after")
    def _grade_aligns_with_seniority(self):
        if self.grade is not None:
            expected = GRADE_TO_SENIORITY[self.grade]
            if self.seniority != expected:
                raise ValueError(
                    f"Inconsistent grade/seniority: grade {self.grade.value} implies "
                    f"'{expected.value}', but '{self.seniority.value}' was provided."
                )
        return self

    @model_validator(mode="after")
    def _subtrack_matches_track(self):
        """
        Se subtrack è fornito, deve appartenere alla lista consentita del track selezionato.
        La validazione è case-insensitive ma viene ripristinata la forma canonica.
        Se non è valido, il subtrack viene impostato a None invece di sollevare un errore.
        """
        if self.subtrack:
            print("subtrack e' presente")
            st_norm = _norm(self.subtrack).lower()
            allowed = TRACK_TO_SUBTRACKS_NORM.get(self.track, {})
            if st_norm in allowed:
                # Reimposta alla forma canonica (capitalization/spacing standard)
                self.subtrack = allowed[st_norm]
            else:
                # Subtrack non valido → reset a None
                self.subtrack = None
        else:
            print("subtrack non e' presente")
        return self

    # --- Helper comodo (non è un validator) ---
    def allowed_subtracks(self) -> List[str]:
        """Restituisce la lista dei subtrack ammessi per il track selezionato."""
        return sorted(TRACK_TO_SUBTRACKS[self.track])


'''
class Seniority(str, Enum):
    """External market-facing seniority."""
    JUNIOR = "Junior"
    MIDDLE = "Middle"
    SENIOR = "Senior"


class Grade(str, Enum):
    """Internal sublevels while keeping external Junior/Middle/Senior."""
    J1 = "J1"
    J2 = "J2"
    M1 = "M1"
    M2 = "M2"
    S1 = "S1"
    S2 = "S2"


# Mapping grade -> external seniority (used for validation)
GRADE_TO_SENIORITY = {
    Grade.J1: Seniority.JUNIOR,
    Grade.J2: Seniority.JUNIOR,
    Grade.M1: Seniority.MIDDLE,
    Grade.M2: Seniority.MIDDLE,
    Grade.S1: Seniority.SENIOR,
    Grade.S2: Seniority.SENIOR,
}


class SeniorityAssessment(BaseModel):
    """
    Compact technical seniority assessment for a CV.
    Fields: role, relevant_years,
            seniority (external Enum), grade (optional internal Enum), reasoning.
    """

    role: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description=(
            "Human-friendly label of the main role surfaced from the CV "
            "(e.g., 'Backend Developer', 'Data Scientist', 'DevOps Engineer')."
        ),
    )
    relevant_years: float = Field(
        ...,
        ge=0,
        description=(
            "Years of experience in decimal format. "
            "Do not double-count overlapping periods; use conservative estimates when dates are vague."
        ),
    )
    # External label (market-facing)
    seniority: Seniority = Field(
        ...,
        description=(
            "Final classification (Junior, Middle, Senior) determined by specific thresholds "
            "and any qualitative signals observed in the CV."
        ),
    )
    # Internal sublevel (optional, but if provided must match 'seniority')
    grade: Optional[Grade] = Field(
        None,
        description="Internal sublevel: J1/J2 (Junior), M1/M2 (Middle), S1/S2 (Senior).",
    )
    reasoning: str = Field(
        ...,
        min_length=10,
        max_length=600,
        description=(
            "Short explanation (2–4 sentences)"
        ),
    )

    # --- Light validators ---
    @field_validator("role", "reasoning")
    @classmethod
    def _strip_and_collapse_whitespace(cls, v: str) -> str:
        # Trim ends and collapse multiple internal spaces
        return " ".join(str(v).strip().split())

   

    @field_validator("relevant_years")
    @classmethod
    def _round_years(cls, v: float) -> float:
        # Round to 2 decimals for consistent serialization
        return round(float(v), 2)

    @model_validator(mode="after")
    def _grade_aligns_with_seniority(self):
        # If 'grade' is set, it must be consistent with the external 'seniority'
        if self.grade is not None:
            expected = GRADE_TO_SENIORITY[self.grade]
            if self.seniority != expected:
                raise ValueError(
                    f"Inconsistent grade/seniority: grade {self.grade.value} implies "
                    f"'{expected.value}', but '{self.seniority.value}' was provided."
                )
        return self
'''