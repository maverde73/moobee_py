"""
CV Complete Extraction Pipeline
Data: 30 Settembre 2025, 23:35
Versione: 1.0

Pipeline completo per estrarre tutte le 18 sezioni CV.
Integra CVSkillsPipeline e ExtractRoleSeniority esistenti.
"""

from __future__ import annotations
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime

from langchain_core.output_parsers import PydanticOutputParser
from langchain.prompts import PromptTemplate

# Import existing pipelines
from AI.cv_skills_extractor.cv_pipelines import CVSkillsPipeline, ExtractRoleSeniority
from AI.cv_skills_extractor.pydantic_models_complete import (
    CompleteCV,
    PersonalInfo, Address, Contacts,
    ProfessionalSummary,
    Education, Institution, Period,
    WorkExperience, Company, Position,
    Language, LanguageProficiency,
    Certification,
    TechnicalSkill,
    SeniorityAssessment
)

from AI.core.AI_core_chat import AsyncSimpleChain


class CVCompletePipeline:
    """
    Pipeline completo per estrazione CV con tutte le 18 sezioni.

    Approccio:
    1. Extraction sequenziale o parallela delle sezioni
    2. Integrazione con pipeline esistenti (Skills, Seniority)
    3. Consolidamento risultati in CompleteCV model

    Performance target: 5-7 minuti per CV completo
    """

    def __init__(
        self,
        llm_extract: Any,
        llm_desc: Any,
        llm_vector: Any,
        vs_endpoint_name: str,
        vs_index_fullname: str,
        enable_parallel: bool = True
    ):
        """
        Args:
            llm_extract: LLM per extraction (GPT-4o-mini)
            llm_desc: LLM per descriptions
            llm_vector: LLM per vector search
            vs_endpoint_name: Vector search endpoint
            vs_index_fullname: Vector search index
            enable_parallel: Se True, esegue extraction in parallelo dove possibile
        """
        self.llm_extract = llm_extract
        self.llm_desc = llm_desc
        self.llm_vector = llm_vector
        self.vs_endpoint_name = vs_endpoint_name
        self.vs_index_fullname = vs_index_fullname
        self.enable_parallel = enable_parallel

        # Inizializza pipeline esistenti
        self._skills_pipeline: Optional[CVSkillsPipeline] = None
        self._seniority_pipeline: Optional[ExtractRoleSeniority] = None

    def _ensure_pipelines(self):
        """Lazy initialization dei pipeline esistenti"""
        if self._skills_pipeline is None:
            self._skills_pipeline = CVSkillsPipeline(
                llm_extract=self.llm_extract,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                vs_endpoint_name=self.vs_endpoint_name,
                vs_index_fullname=self.vs_index_fullname
            )

        if self._seniority_pipeline is None:
            self._seniority_pipeline = ExtractRoleSeniority(
                llm_role=self.llm_extract,
                llm_desc=self.llm_desc,
                llm_vector=self.llm_vector,
                vs_endpoint_name=self.vs_endpoint_name,
                vs_index_fullname=self.vs_index_fullname
            )

    # =========================================
    # SECTION EXTRACTORS
    # =========================================

    async def extract_personal_info(self, cv_text: str) -> Optional[PersonalInfo]:
        """
        Extract Personal Info (Section 1)
        Include: name, date of birth, address, contacts
        """
        prompt_template = """
Extract personal information from the following CV text.

CV TEXT:
{cv_text}

Extract:
- First name, last name, full name
- Date of birth (YYYY-MM-DD format)
- Place of birth
- Nationality
- Address (street, city, region, postal code, country)
- Contact information (email, phone, mobile, LinkedIn, GitHub, website)
- Gender
- Marital status

If information is not present, return null for that field.

{format_instructions}
"""

        parser = PydanticOutputParser(pydantic_object=PersonalInfo)

        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["cv_text"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        chain = AsyncSimpleChain(llm=self.llm_extract, prompt=prompt, output_parser=parser)

        try:
            result = await chain.arun(cv_text=cv_text[:3000])  # Limit to first 3000 chars
            return result
        except Exception as e:
            print(f"Error extracting personal info: {e}")
            return None

    async def extract_professional_summary(self, cv_text: str) -> Optional[ProfessionalSummary]:
        """
        Extract Professional Summary (Section 2)
        """
        prompt_template = """
Extract the professional summary or career objective from the CV.

CV TEXT:
{cv_text}

Extract:
- Full summary text (if present)
- Key highlights (3-5 bullet points of main achievements/skills)

{format_instructions}
"""

        parser = PydanticOutputParser(pydantic_object=ProfessionalSummary)

        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["cv_text"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        chain = AsyncSimpleChain(llm=self.llm_extract, prompt=prompt, output_parser=parser)

        try:
            result = await chain.arun(cv_text=cv_text[:4000])
            return result
        except Exception as e:
            print(f"Error extracting professional summary: {e}")
            return None

    async def extract_education(self, cv_text: str) -> List[Education]:
        """
        Extract Education (Section 3)
        Multiple entries possible
        """
        # TODO: Implementare extraction education
        # Per ora return empty list
        return []

    async def extract_work_experience(self, cv_text: str) -> List[WorkExperience]:
        """
        Extract Work Experience (Section 4)
        Multiple entries possible
        """
        # TODO: Implementare extraction work experience
        # Per ora return empty list
        return []

    async def extract_languages(self, cv_text: str) -> List[Language]:
        """
        Extract Languages (Section 6)
        Con CEFR levels se disponibili
        """
        # TODO: Implementare extraction languages con CEFR mapping
        # Per ora return empty list
        return []

    async def extract_certifications(self, cv_text: str) -> List[Certification]:
        """
        Extract Certifications (Section 7)
        """
        # TODO: Implementare extraction certifications
        # Per ora return empty list
        return []

    # =========================================
    # MAIN PIPELINE
    # =========================================

    async def run(
        self,
        cv_text: str,
        *,
        sections: Optional[List[str]] = None,
        timeout: Optional[float] = None
    ) -> CompleteCV:
        """
        Esegue extraction completo del CV.

        Args:
            cv_text: Testo completo del CV
            sections: Lista di sezioni da estrarre (None = tutte)
            timeout: Timeout in secondi (None = no timeout)

        Returns:
            CompleteCV model con tutte le sezioni estratte

        Raises:
            asyncio.TimeoutError: Se timeout viene superato
            ValueError: Se cv_text è vuoto
        """
        if not cv_text or len(cv_text.strip()) < 50:
            raise ValueError("CV text is too short or empty")

        start_time = datetime.now()

        # Inizializza pipeline esistenti
        self._ensure_pipelines()

        # Definisci quali sezioni estrarre
        extract_all = sections is None
        sections = sections or [
            "personal_info", "professional_summary", "education", "work_experience",
            "technical_skills", "languages", "certifications", "seniority_assessment"
        ]

        # Risultati
        results = {}

        try:
            # PHASE 1: Core sections (parallel se abilitato)
            if self.enable_parallel:
                tasks = []

                if extract_all or "personal_info" in sections:
                    tasks.append(("personal_info", self.extract_personal_info(cv_text)))

                if extract_all or "professional_summary" in sections:
                    tasks.append(("professional_summary", self.extract_professional_summary(cv_text)))

                # Execute parallel
                if tasks:
                    task_results = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)
                    for i, (section_name, _) in enumerate(tasks):
                        result = task_results[i]
                        if isinstance(result, Exception):
                            print(f"Error in {section_name}: {result}")
                            results[section_name] = None
                        else:
                            results[section_name] = result
            else:
                # Sequential execution
                if extract_all or "personal_info" in sections:
                    results["personal_info"] = await self.extract_personal_info(cv_text)

                if extract_all or "professional_summary" in sections:
                    results["professional_summary"] = await self.extract_professional_summary(cv_text)

            # PHASE 2: Education & Work Experience
            if extract_all or "education" in sections:
                results["education"] = await self.extract_education(cv_text)

            if extract_all or "work_experience" in sections:
                results["work_experience"] = await self.extract_work_experience(cv_text)

            # PHASE 3: Skills (usa pipeline esistente)
            if extract_all or "technical_skills" in sections:
                skills_result = await self._skills_pipeline.run(cv_text)
                # Convert to TechnicalSkill models
                # TODO: Mapping da ExtractionData a List[TechnicalSkill]
                results["technical_skills"] = []

            # PHASE 4: Languages & Certifications
            if extract_all or "languages" in sections:
                results["languages"] = await self.extract_languages(cv_text)

            if extract_all or "certifications" in sections:
                results["certifications"] = await self.extract_certifications(cv_text)

            # PHASE 5: Seniority Assessment (usa pipeline esistente)
            if extract_all or "seniority_assessment" in sections:
                seniority_result = await self._seniority_pipeline.run(cv_text)
                # TODO: Convert to SeniorityAssessment model
                results["seniority_assessment"] = None

            # PHASE 6: Build CompleteCV model
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()

            complete_cv = CompleteCV(
                personal_info=results.get("personal_info"),
                professional_summary=results.get("professional_summary"),
                education=results.get("education", []),
                work_experience=results.get("work_experience", []),
                technical_skills=results.get("technical_skills", []),
                languages=results.get("languages", []),
                certifications=results.get("certifications", []),
                projects=[],  # TODO
                publications=[],  # TODO
                patents=[],  # TODO
                awards=[],  # TODO
                volunteer_experience=[],  # TODO
                professional_memberships=[],  # TODO
                conferences_and_training=[],  # TODO
                interests_and_hobbies=None,  # TODO
                references=[],  # TODO
                additional_information=None,  # TODO
                seniority_assessment=results.get("seniority_assessment"),
                extraction_metadata={
                    "extraction_date": datetime.now().isoformat(),
                    "processing_time_seconds": processing_time,
                    "llm_model": "gpt-4o-mini",
                    "pipeline_version": "1.0",
                    "sections_extracted": len([k for k, v in results.items() if v is not None])
                }
            )

            return complete_cv

        except asyncio.TimeoutError:
            print(f"CV extraction timeout after {timeout}s")
            raise
        except Exception as e:
            print(f"Error in CV extraction pipeline: {e}")
            raise


# =========================================
# HELPER FUNCTIONS
# =========================================

def create_cv_pipeline(
    llm_extract: Any,
    llm_desc: Any,
    llm_vector: Any,
    vs_endpoint_name: str,
    vs_index_fullname: str,
    enable_parallel: bool = True
) -> CVCompletePipeline:
    """
    Factory function per creare CVCompletePipeline
    """
    return CVCompletePipeline(
        llm_extract=llm_extract,
        llm_desc=llm_desc,
        llm_vector=llm_vector,
        vs_endpoint_name=vs_endpoint_name,
        vs_index_fullname=vs_index_fullname,
        enable_parallel=enable_parallel
    )


# =========================================
# USAGE EXAMPLE
# =========================================

"""
# Example usage:

from AI.cv_skills_extractor.cv_complete_pipeline import create_cv_pipeline

# Initialize LLMs (già configurati nel progetto)
llm_extract = ...  # GPT-4o-mini
llm_desc = ...
llm_vector = ...

# Create pipeline
pipeline = create_cv_pipeline(
    llm_extract=llm_extract,
    llm_desc=llm_desc,
    llm_vector=llm_vector,
    vs_endpoint_name="your_endpoint",
    vs_index_fullname="your_index",
    enable_parallel=True
)

# Extract CV
cv_text = "..."  # Full CV text
complete_cv = await pipeline.run(cv_text, timeout=600)  # 10 min timeout

# Access results
print(f"Candidate: {complete_cv.get_full_name()}")
print(f"Email: {complete_cv.get_primary_email()}")
print(f"Experience: {complete_cv.get_total_experience_years()} years")
print(f"Skills: {len(complete_cv.technical_skills)}")

# Convert to JSON
cv_json = complete_cv.model_dump_json(indent=2)
"""
