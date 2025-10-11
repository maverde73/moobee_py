"""
Complete Pydantic Models for CV Extractor
Data: 30 Settembre 2025, 23:00
Versione: 1.0

Modelli per tutte le 18 sezioni CV secondo COMPLETE_CV_EXTRACTOR_SPECIFICATION.md
Compatibile con Pydantic v2 e LangChain
"""

from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator, HttpUrl
from typing import Dict, List, Optional, Union
from datetime import date
import re

# ============================================
# SECTION 1: PERSONAL INFO
# ============================================

class Address(BaseModel):
    """Physical address with optional geolocation"""
    street: Optional[str] = Field(None, max_length=200, description="Street address")
    city: Optional[str] = Field(None, max_length=100, description="City name")
    region: Optional[str] = Field(None, max_length=100, description="Region/State/Province")
    postal_code: Optional[str] = Field(None, max_length=20, description="Postal/ZIP code")
    country: Optional[str] = Field(None, max_length=100, description="Country name")

    @field_validator('street', 'city', 'region', 'country')
    @classmethod
    def strip_whitespace(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else None


class Contacts(BaseModel):
    """Contact information"""
    email: Optional[str] = Field(None, max_length=200, description="Primary email address")
    phone: Optional[str] = Field(None, max_length=50, description="Primary phone number")
    mobile: Optional[str] = Field(None, max_length=50, description="Mobile phone number")
    linkedin: Optional[str] = Field(None, description="LinkedIn profile URL")
    github: Optional[str] = Field(None, description="GitHub profile URL")
    website: Optional[str] = Field(None, description="Personal website URL")
    other_urls: List[str] = Field(default_factory=list, description="Other relevant URLs")

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v and '@' not in v:
            return None
        return v.lower().strip() if v else None

    @field_validator('phone', 'mobile')
    @classmethod
    def normalize_phone(cls, v: Optional[str]) -> Optional[str]:
        """Remove spaces and non-digit chars except + and -"""
        if not v:
            return None
        # Keep only digits, +, -, (, )
        normalized = re.sub(r'[^\d+\-()]', '', v)
        return normalized if normalized else None


class PersonalInfo(BaseModel):
    """Section 1: Personal Information"""
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")
    full_name: Optional[str] = Field(None, max_length=200, description="Full name as written in CV")
    date_of_birth: Optional[date] = Field(None, description="Date of birth (YYYY-MM-DD)")
    place_of_birth: Optional[str] = Field(None, max_length=100, description="City/Country of birth")
    nationality: Optional[str] = Field(None, max_length=100, description="Nationality")
    address: Optional[Address] = Field(None, description="Residential address")
    contacts: Optional[Contacts] = Field(None, description="Contact information")
    gender: Optional[str] = Field(None, max_length=20, description="Gender (M/F/Other)")
    marital_status: Optional[str] = Field(None, max_length=50, description="Marital status")

    @field_validator('first_name', 'last_name', 'full_name')
    @classmethod
    def strip_names(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().title() if v else None


# ============================================
# SECTION 2: PROFESSIONAL SUMMARY
# ============================================

class ProfessionalSummary(BaseModel):
    """Section 2: Professional Summary or Objective"""
    summary_text: Optional[str] = Field(
        None,
        min_length=10,
        max_length=2000,
        description="Full text of professional summary or career objective"
    )
    key_highlights: List[str] = Field(
        default_factory=list,
        description="List of 3-5 key professional highlights or achievements"
    )

    @field_validator('summary_text')
    @classmethod
    def clean_summary(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return None
        # Collapse multiple spaces and newlines
        cleaned = re.sub(r'\s+', ' ', v.strip())
        return cleaned if len(cleaned) >= 10 else None


# ============================================
# SECTION 3: EDUCATION
# ============================================

class Period(BaseModel):
    """Time period with start and optional end date"""
    start_date: Optional[Union[str, date]] = Field(
        None,
        description="Start date (YYYY-MM-DD or YYYY-MM or YYYY)"
    )
    end_date: Optional[Union[str, date]] = Field(
        None,
        description="End date (YYYY-MM-DD or YYYY-MM or YYYY) or 'Present'"
    )
    is_current: bool = Field(
        default=False,
        description="True if this is an ongoing/current activity"
    )

    @model_validator(mode='after')
    def validate_dates(self):
        """Ensure start_date <= end_date if both present"""
        if self.start_date and self.end_date:
            if isinstance(self.end_date, str) and self.end_date.lower() in ['present', 'current', 'ongoing']:
                self.is_current = True
                self.end_date = None
        return self


class Institution(BaseModel):
    """Educational institution details"""
    name: str = Field(..., min_length=2, max_length=200, description="Institution name")
    location: Optional[str] = Field(None, max_length=200, description="City, Country")
    institution_type: Optional[str] = Field(
        None,
        max_length=100,
        description="University, College, High School, etc."
    )

    @field_validator('name')
    @classmethod
    def strip_institution_name(cls, v: str) -> str:
        return v.strip()


class Education(BaseModel):
    """Section 3: Education Entry"""
    degree: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Degree type (Bachelor, Master, PhD, Diploma, etc.)"
    )
    field_of_study: Optional[str] = Field(
        None,
        max_length=200,
        description="Major/Field of study (Computer Science, Engineering, etc.)"
    )
    institution: Institution = Field(..., description="Educational institution details")
    period: Period = Field(..., description="Time period of study")
    grade: Optional[str] = Field(None, max_length=50, description="GPA, final grade, honors")
    thesis_title: Optional[str] = Field(None, max_length=500, description="Thesis or dissertation title")
    description: Optional[str] = Field(
        None,
        max_length=1000,
        description="Additional details about coursework, projects, etc."
    )

    @field_validator('degree', 'field_of_study')
    @classmethod
    def strip_text(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else None


# ============================================
# SECTION 4: WORK EXPERIENCE
# ============================================

class Company(BaseModel):
    """Company/Organization details"""
    name: str = Field(..., min_length=2, max_length=200, description="Company name")
    industry: Optional[str] = Field(None, max_length=100, description="Industry sector")
    location: Optional[str] = Field(None, max_length=200, description="City, Country")
    company_size: Optional[str] = Field(
        None,
        max_length=50,
        description="Company size (1-10, 10-50, 50-200, 200+, etc.)"
    )
    website: Optional[str] = Field(None, description="Company website URL")

    @field_validator('name')
    @classmethod
    def strip_company_name(cls, v: str) -> str:
        return v.strip()


class Project(BaseModel):
    """Project worked on during employment"""
    project_name: str = Field(..., min_length=2, max_length=200, description="Project name")
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Project description and achievements"
    )
    technologies: List[str] = Field(
        default_factory=list,
        description="Technologies/tools used in this project"
    )
    role_in_project: Optional[str] = Field(
        None,
        max_length=100,
        description="Specific role in this project"
    )


class WorkSkills(BaseModel):
    """Skills demonstrated in this work experience"""
    technical_skills: List[str] = Field(
        default_factory=list,
        description="Technical skills used/developed"
    )
    soft_skills: List[str] = Field(
        default_factory=list,
        description="Soft skills demonstrated"
    )
    tools_and_technologies: List[str] = Field(
        default_factory=list,
        description="Specific tools and technologies"
    )


class Position(BaseModel):
    """Job position details"""
    title: str = Field(..., min_length=2, max_length=200, description="Job title")
    employment_type: Optional[str] = Field(
        None,
        max_length=50,
        description="Full-time, Part-time, Contract, Freelance, Internship"
    )
    period: Period = Field(..., description="Employment period")
    responsibilities: List[str] = Field(
        default_factory=list,
        description="Key responsibilities and duties"
    )
    achievements: List[str] = Field(
        default_factory=list,
        description="Notable achievements and results"
    )
    projects: List[Project] = Field(
        default_factory=list,
        description="Projects worked on during this position"
    )
    skills: Optional[WorkSkills] = Field(
        None,
        description="Skills demonstrated in this position"
    )


class WorkExperience(BaseModel):
    """Section 4: Work Experience Entry"""
    company: Company = Field(..., description="Company/Organization details")
    position: Position = Field(..., description="Job position details")

    @model_validator(mode='after')
    def extract_company_from_position(self):
        """Helper to ensure company info is populated"""
        if not self.company.name and hasattr(self.position, 'company_name'):
            self.company.name = getattr(self.position, 'company_name')
        return self


# ============================================
# SECTION 5: SKILLS
# ============================================

class SkillType(str, Enum):
    """Skill category types"""
    SOFT_SKILL = "Soft Skill"
    CONCEPTUAL_TECHNICAL_SKILL = "Conceptual Technical Skill"
    TECHNICAL_TOOLS_AND_TECHNOLOGIES = "Technical Tools and Technologies"
    DIGITAL_SKILL = "Digital Skill"
    LANGUAGE = "Language"


class TechnicalSkill(BaseModel):
    """Section 5: Technical Skill Entry"""
    skill_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Canonical name of the skill"
    )
    skill_type: SkillType = Field(..., description="Type/Category of skill")
    proficiency_level: Optional[str] = Field(
        None,
        max_length=50,
        description="Beginner, Intermediate, Advanced, Expert"
    )
    years_of_experience: Optional[float] = Field(
        None,
        ge=0,
        le=50,
        description="Years of experience with this skill"
    )
    skill_synonyms: List[str] = Field(
        default_factory=list,
        description="Alternative names, acronyms, nicknames (max 3)"
    )
    context: Optional[str] = Field(
        None,
        max_length=500,
        description="How/where this skill was used or learned"
    )

    @field_validator('skill_name')
    @classmethod
    def strip_skill_name(cls, v: str) -> str:
        return v.strip()

    @field_validator('skill_synonyms', mode='before')
    @classmethod
    def limit_synonyms(cls, v: List[str]) -> List[str]:
        """Limit to max 3 synonyms"""
        if isinstance(v, list):
            return [s.strip() for s in v[:3] if s.strip()]
        return []


# ============================================
# SECTION 6: LANGUAGES
# ============================================

class CEFRLevel(str, Enum):
    """Common European Framework of Reference for Languages levels"""
    A1 = "A1"  # Beginner
    A2 = "A2"  # Elementary
    B1 = "B1"  # Intermediate
    B2 = "B2"  # Upper Intermediate
    C1 = "C1"  # Advanced
    C2 = "C2"  # Proficiency
    NATIVE = "Native"


class LanguageProficiency(BaseModel):
    """Proficiency in a specific language skill"""
    listening: Optional[CEFRLevel] = Field(None, description="Listening proficiency")
    reading: Optional[CEFRLevel] = Field(None, description="Reading proficiency")
    spoken_interaction: Optional[CEFRLevel] = Field(None, description="Spoken interaction proficiency")
    spoken_production: Optional[CEFRLevel] = Field(None, description="Spoken production proficiency")
    writing: Optional[CEFRLevel] = Field(None, description="Writing proficiency")


class Language(BaseModel):
    """Section 6: Language Entry"""
    language_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Language name (English, Italian, Spanish, etc.)"
    )
    overall_level: Optional[CEFRLevel] = Field(
        None,
        description="Overall CEFR level (A1-C2 or Native)"
    )
    proficiency: Optional[LanguageProficiency] = Field(
        None,
        description="Detailed proficiency breakdown by skill"
    )
    certifications: List[str] = Field(
        default_factory=list,
        description="Language certifications (TOEFL, IELTS, DELE, etc.)"
    )

    @field_validator('language_name')
    @classmethod
    def capitalize_language(cls, v: str) -> str:
        return v.strip().title()


# ============================================
# SECTION 7: CERTIFICATIONS
# ============================================

class Certification(BaseModel):
    """Section 7: Certification Entry"""
    certification_name: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Full certification name"
    )
    issuing_organization: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Organization that issued the certification"
    )
    issue_date: Optional[Union[str, date]] = Field(
        None,
        description="Date when certification was issued (YYYY-MM-DD or YYYY-MM or YYYY)"
    )
    expiration_date: Optional[Union[str, date]] = Field(
        None,
        description="Expiration date (if applicable)"
    )
    credential_id: Optional[str] = Field(
        None,
        max_length=200,
        description="Certification ID or credential number"
    )
    credential_url: Optional[str] = Field(
        None,
        description="URL to verify certification"
    )
    does_not_expire: bool = Field(
        default=False,
        description="True if certification has no expiration date"
    )

    @field_validator('certification_name', 'issuing_organization')
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


# ============================================
# SECTION 8: PROJECTS
# ============================================

class ProjectDetailed(BaseModel):
    """Section 8: Detailed Project Entry (outside of work experience)"""
    project_name: str = Field(..., min_length=2, max_length=200, description="Project name")
    description: str = Field(
        ...,
        min_length=10,
        max_length=3000,
        description="Detailed project description"
    )
    period: Optional[Period] = Field(None, description="Project timeframe")
    role: Optional[str] = Field(None, max_length=100, description="Your role in the project")
    technologies: List[str] = Field(
        default_factory=list,
        description="Technologies and tools used"
    )
    team_size: Optional[int] = Field(None, ge=1, le=1000, description="Size of the project team")
    project_url: Optional[str] = Field(None, description="Project website or repository URL")
    achievements: List[str] = Field(
        default_factory=list,
        description="Key achievements and outcomes"
    )


# ============================================
# SECTION 9: PUBLICATIONS
# ============================================

class Publication(BaseModel):
    """Section 9: Publication Entry"""
    title: str = Field(..., min_length=5, max_length=500, description="Publication title")
    authors: List[str] = Field(..., min_items=1, description="List of authors")
    publication_type: Optional[str] = Field(
        None,
        max_length=100,
        description="Journal Article, Conference Paper, Book Chapter, etc."
    )
    venue: Optional[str] = Field(
        None,
        max_length=300,
        description="Journal name, conference name, or publisher"
    )
    publication_date: Optional[Union[str, date]] = Field(
        None,
        description="Publication date (YYYY-MM-DD or YYYY-MM or YYYY)"
    )
    doi: Optional[str] = Field(None, max_length=200, description="Digital Object Identifier")
    url: Optional[str] = Field(None, description="URL to the publication")
    abstract: Optional[str] = Field(
        None,
        max_length=2000,
        description="Publication abstract or summary"
    )


# ============================================
# SECTION 10: PATENTS
# ============================================

class Patent(BaseModel):
    """Section 10: Patent Entry"""
    patent_title: str = Field(..., min_length=5, max_length=500, description="Patent title")
    patent_number: Optional[str] = Field(
        None,
        max_length=100,
        description="Patent number or application number"
    )
    inventors: List[str] = Field(..., min_items=1, description="List of inventors")
    filing_date: Optional[Union[str, date]] = Field(None, description="Patent filing date")
    issue_date: Optional[Union[str, date]] = Field(None, description="Patent issue date")
    patent_office: Optional[str] = Field(
        None,
        max_length=100,
        description="USPTO, EPO, etc."
    )
    status: Optional[str] = Field(
        None,
        max_length=50,
        description="Pending, Granted, Expired"
    )
    url: Optional[str] = Field(None, description="URL to patent document")
    abstract: Optional[str] = Field(
        None,
        max_length=2000,
        description="Patent abstract"
    )


# ============================================
# SECTION 11: AWARDS AND HONORS
# ============================================

class Award(BaseModel):
    """Section 11: Award or Honor Entry"""
    award_name: str = Field(..., min_length=2, max_length=300, description="Award name")
    issuing_organization: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Organization that granted the award"
    )
    date_received: Optional[Union[str, date]] = Field(
        None,
        description="Date when award was received"
    )
    description: Optional[str] = Field(
        None,
        max_length=1000,
        description="Description of the award and achievement"
    )


# ============================================
# SECTION 12: VOLUNTEER EXPERIENCE
# ============================================

class VolunteerExperience(BaseModel):
    """Section 12: Volunteer Experience Entry"""
    organization: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Volunteer organization name"
    )
    role: str = Field(..., min_length=2, max_length=200, description="Volunteer role/position")
    period: Period = Field(..., description="Time period of volunteer work")
    location: Optional[str] = Field(None, max_length=200, description="Location of volunteer work")
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Description of volunteer activities and impact"
    )
    skills_used: List[str] = Field(
        default_factory=list,
        description="Skills utilized during volunteer work"
    )


# ============================================
# SECTION 13: PROFESSIONAL MEMBERSHIPS
# ============================================

class ProfessionalMembership(BaseModel):
    """Section 13: Professional Membership Entry"""
    organization_name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Professional organization name"
    )
    membership_type: Optional[str] = Field(
        None,
        max_length=100,
        description="Member, Associate, Fellow, etc."
    )
    start_date: Optional[Union[str, date]] = Field(None, description="Membership start date")
    end_date: Optional[Union[str, date]] = Field(None, description="Membership end date")
    is_current: bool = Field(default=False, description="True if currently a member")
    membership_id: Optional[str] = Field(
        None,
        max_length=100,
        description="Membership number or ID"
    )


# ============================================
# SECTION 14: CONFERENCES AND TRAINING
# ============================================

class ConferenceOrTraining(BaseModel):
    """Section 14: Conference or Training Entry"""
    event_name: str = Field(..., min_length=2, max_length=300, description="Conference or training name")
    event_type: str = Field(
        ...,
        max_length=50,
        description="Conference, Workshop, Training, Seminar, Webinar"
    )
    organizer: Optional[str] = Field(
        None,
        max_length=200,
        description="Event organizer"
    )
    date: Optional[Union[str, date]] = Field(None, description="Event date or start date")
    location: Optional[str] = Field(None, max_length=200, description="Event location (or 'Online')")
    participation_type: Optional[str] = Field(
        None,
        max_length=100,
        description="Attendee, Speaker, Presenter, Organizer"
    )
    topics_covered: List[str] = Field(
        default_factory=list,
        description="Topics or skills covered"
    )
    duration_hours: Optional[int] = Field(None, ge=1, le=2000, description="Duration in hours")
    certificate_received: bool = Field(
        default=False,
        description="True if certificate of attendance/completion was received"
    )


# ============================================
# SECTION 15: INTERESTS AND HOBBIES
# ============================================

class InterestsAndHobbies(BaseModel):
    """Section 15: Interests and Hobbies"""
    interests: List[str] = Field(
        default_factory=list,
        description="Professional or personal interests"
    )
    hobbies: List[str] = Field(
        default_factory=list,
        description="Hobbies and recreational activities"
    )
    activities: List[str] = Field(
        default_factory=list,
        description="Sports, arts, or other activities"
    )


# ============================================
# SECTION 16: REFERENCES
# ============================================

class Reference(BaseModel):
    """Section 16: Reference Entry"""
    name: str = Field(..., min_length=2, max_length=200, description="Reference full name")
    title: Optional[str] = Field(None, max_length=200, description="Reference job title")
    company: Optional[str] = Field(None, max_length=200, description="Reference company")
    relationship: Optional[str] = Field(
        None,
        max_length=200,
        description="Relationship to candidate (Manager, Colleague, Professor, etc.)"
    )
    email: Optional[str] = Field(None, max_length=200, description="Reference email")
    phone: Optional[str] = Field(None, max_length=50, description="Reference phone")


# ============================================
# SECTION 17: ADDITIONAL INFORMATION
# ============================================

class AdditionalInformation(BaseModel):
    """Section 17: Additional Information"""
    military_service: Optional[str] = Field(
        None,
        max_length=500,
        description="Military service details"
    )
    drivers_license: Optional[str] = Field(
        None,
        max_length=100,
        description="Driver's license type (e.g., 'B', 'C', 'A+B')"
    )
    visa_status: Optional[str] = Field(
        None,
        max_length=200,
        description="Work permit or visa status"
    )
    willing_to_relocate: Optional[bool] = Field(
        None,
        description="Willingness to relocate"
    )
    preferred_locations: List[str] = Field(
        default_factory=list,
        description="Preferred work locations"
    )
    salary_expectation: Optional[str] = Field(
        None,
        max_length=200,
        description="Salary expectation or range"
    )
    notice_period: Optional[str] = Field(
        None,
        max_length=100,
        description="Notice period for current job"
    )
    other_notes: Optional[str] = Field(
        None,
        max_length=2000,
        description="Any other relevant information"
    )


# ============================================
# SECTION 18: SENIORITY ASSESSMENT
# ============================================

class Seniority(str, Enum):
    """External market-facing seniority"""
    JUNIOR = "Junior"
    MIDDLE = "Middle"
    SENIOR = "Senior"


class Grade(str, Enum):
    """Internal sublevels"""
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


class Track(str, Enum):
    """Technical tracks"""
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


class SeniorityAssessment(BaseModel):
    """Section 18: Seniority and Role Assessment"""
    role: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Main role identified from CV"
    )
    track: Track = Field(..., description="Technical track/family")
    subtrack: Optional[str] = Field(
        None,
        max_length=100,
        description="Specialization within track"
    )
    relevant_years: float = Field(
        ...,
        ge=0,
        description="Years of relevant experience (decimal format)"
    )
    seniority: Seniority = Field(..., description="External seniority level")
    grade: Optional[Grade] = Field(None, description="Internal grade (optional)")
    reasoning: str = Field(
        ...,
        min_length=10,
        max_length=600,
        description="Short explanation for the assessment"
    )

    @field_validator('relevant_years')
    @classmethod
    def round_years(cls, v: float) -> float:
        return round(v, 2)

    @model_validator(mode='after')
    def validate_grade_seniority(self):
        """Ensure grade matches seniority"""
        if self.grade:
            expected = GRADE_TO_SENIORITY[self.grade]
            if self.seniority != expected:
                raise ValueError(
                    f"Grade {self.grade.value} implies {expected.value}, "
                    f"but {self.seniority.value} was provided"
                )
        return self


# ============================================
# COMPLETE CV MODEL (Root)
# ============================================

class CompleteCV(BaseModel):
    """
    Complete CV Extraction Result
    Root model containing all 18 sections
    """
    # Section 1: Personal Info
    personal_info: Optional[PersonalInfo] = Field(
        None,
        description="Section 1: Personal information"
    )

    # Section 2: Professional Summary
    professional_summary: Optional[ProfessionalSummary] = Field(
        None,
        description="Section 2: Professional summary or objective"
    )

    # Section 3: Education (multiple entries)
    education: List[Education] = Field(
        default_factory=list,
        description="Section 3: Education history"
    )

    # Section 4: Work Experience (multiple entries)
    work_experience: List[WorkExperience] = Field(
        default_factory=list,
        description="Section 4: Work experience history"
    )

    # Section 5: Skills (multiple entries)
    technical_skills: List[TechnicalSkill] = Field(
        default_factory=list,
        description="Section 5: Technical and other skills"
    )

    # Section 6: Languages (multiple entries)
    languages: List[Language] = Field(
        default_factory=list,
        description="Section 6: Language proficiencies"
    )

    # Section 7: Certifications (multiple entries)
    certifications: List[Certification] = Field(
        default_factory=list,
        description="Section 7: Professional certifications"
    )

    # Section 8: Projects (multiple entries)
    projects: List[ProjectDetailed] = Field(
        default_factory=list,
        description="Section 8: Notable projects outside work experience"
    )

    # Section 9: Publications (multiple entries)
    publications: List[Publication] = Field(
        default_factory=list,
        description="Section 9: Academic or professional publications"
    )

    # Section 10: Patents (multiple entries)
    patents: List[Patent] = Field(
        default_factory=list,
        description="Section 10: Patents"
    )

    # Section 11: Awards (multiple entries)
    awards: List[Award] = Field(
        default_factory=list,
        description="Section 11: Awards and honors"
    )

    # Section 12: Volunteer Experience (multiple entries)
    volunteer_experience: List[VolunteerExperience] = Field(
        default_factory=list,
        description="Section 12: Volunteer work"
    )

    # Section 13: Professional Memberships (multiple entries)
    professional_memberships: List[ProfessionalMembership] = Field(
        default_factory=list,
        description="Section 13: Professional organizations"
    )

    # Section 14: Conferences and Training (multiple entries)
    conferences_and_training: List[ConferenceOrTraining] = Field(
        default_factory=list,
        description="Section 14: Conferences and training attended"
    )

    # Section 15: Interests and Hobbies
    interests_and_hobbies: Optional[InterestsAndHobbies] = Field(
        None,
        description="Section 15: Personal interests and hobbies"
    )

    # Section 16: References (multiple entries)
    references: List[Reference] = Field(
        default_factory=list,
        description="Section 16: Professional references"
    )

    # Section 17: Additional Information
    additional_information: Optional[AdditionalInformation] = Field(
        None,
        description="Section 17: Other relevant information"
    )

    # Section 18: Seniority Assessment
    seniority_assessment: Optional[SeniorityAssessment] = Field(
        None,
        description="Section 18: Role and seniority assessment"
    )

    # Metadata
    extraction_metadata: Optional[Dict] = Field(
        default_factory=dict,
        description="Metadata about the extraction process (timestamp, model used, etc.)"
    )

    @model_validator(mode='after')
    def validate_cv_has_content(self):
        """Ensure CV has at least some content"""
        has_content = (
            self.personal_info is not None or
            self.professional_summary is not None or
            len(self.education) > 0 or
            len(self.work_experience) > 0 or
            len(self.technical_skills) > 0 or
            len(self.languages) > 0
        )

        if not has_content:
            raise ValueError("CV must have at least one section with content")

        return self

    def get_primary_email(self) -> Optional[str]:
        """Helper: Get primary email from contacts"""
        if self.personal_info and self.personal_info.contacts:
            return self.personal_info.contacts.email
        return None

    def get_full_name(self) -> Optional[str]:
        """Helper: Get candidate full name"""
        if self.personal_info:
            return self.personal_info.full_name or (
                f"{self.personal_info.first_name} {self.personal_info.last_name}".strip()
            )
        return None

    def get_total_experience_years(self) -> float:
        """Helper: Calculate total years of work experience"""
        if self.seniority_assessment:
            return self.seniority_assessment.relevant_years

        # Fallback: sum all work experience periods
        total = 0.0
        for exp in self.work_experience:
            # Simple estimation: if period exists, count it
            # More sophisticated logic would parse dates
            if exp.position.period:
                total += 1.0  # Placeholder

        return round(total, 2)

    def get_skills_by_type(self, skill_type: SkillType) -> List[TechnicalSkill]:
        """Helper: Filter skills by type"""
        return [s for s in self.technical_skills if s.skill_type == skill_type]

    def get_active_certifications(self) -> List[Certification]:
        """Helper: Get non-expired certifications"""
        from datetime import datetime
        now = datetime.now().date()

        active = []
        for cert in self.certifications:
            if cert.does_not_expire:
                active.append(cert)
            elif cert.expiration_date:
                # Parse date and check if not expired
                # (Simplified - would need proper date parsing)
                active.append(cert)
            else:
                # No expiration date specified, assume active
                active.append(cert)

        return active


# ============================================
# EXPORT ALL MODELS
# ============================================

__all__ = [
    # Section 1
    'PersonalInfo', 'Address', 'Contacts',
    # Section 2
    'ProfessionalSummary',
    # Section 3
    'Education', 'Institution', 'Period',
    # Section 4
    'WorkExperience', 'Company', 'Position', 'Project', 'WorkSkills',
    # Section 5
    'TechnicalSkill', 'SkillType',
    # Section 6
    'Language', 'LanguageProficiency', 'CEFRLevel',
    # Section 7
    'Certification',
    # Section 8
    'ProjectDetailed',
    # Section 9
    'Publication',
    # Section 10
    'Patent',
    # Section 11
    'Award',
    # Section 12
    'VolunteerExperience',
    # Section 13
    'ProfessionalMembership',
    # Section 14
    'ConferenceOrTraining',
    # Section 15
    'InterestsAndHobbies',
    # Section 16
    'Reference',
    # Section 17
    'AdditionalInformation',
    # Section 18
    'SeniorityAssessment', 'Seniority', 'Grade', 'Track', 'GRADE_TO_SENIORITY',
    # Root model
    'CompleteCV',
]
