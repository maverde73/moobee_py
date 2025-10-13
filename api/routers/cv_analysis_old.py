"""
CV Analysis endpoint for skill and role extraction
"""
from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import asyncio
import time
from datetime import datetime
import logging
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.models.requests import CVAnalysisRequest
from api.models.responses import CVAnalysisResponse, ExtractedSkill, SeniorityInfo

# Import existing Python classes
from AI.cv_skills_extractor.skills_extractor import SkillsExtractor
from AI.cv_skills_extractor.pydantic_models import (
    ExtractionData,
    SeniorityAssessment,
    SkillType
)
from AI.cv_skills_extractor.prompts import (
    prompt_template_general_english,
    prompt_extract_seniority_and_others
)
from AI.core.AI_core_chat import AsyncSimpleChain
from db.skills_roles.matching import match_skills_id
from db.context import DBContext
from chains.config_chain import llm_desc

router = APIRouter()
logger = logging.getLogger(__name__)


async def extract_skills(cv_text: str, language: str = "en") -> list:
    """
    Extract skills from CV text using SkillsExtractor
    """
    try:
        # Initialize extractor with appropriate prompt
        prompt = prompt_template_general_english if language == "en" else prompt_template_general_english

        extractor = SkillsExtractor(
            llm=llm_desc,
            prompt_str=prompt,
            pydantic_class=ExtractionData,
            use_punctuation_model=True,
            max_chars=2000,
            concurrency=4
        )

        # Extract skills
        result = await extractor.extract(cv_text)

        if result and hasattr(result, 'skills'):
            return result.skills
        return []

    except Exception as e:
        logger.error(f"Skill extraction failed: {str(e)}")
        return []


async def extract_seniority(cv_text: str) -> Optional[SeniorityAssessment]:
    """
    Extract seniority information from CV text
    """
    try:
        # Create seniority assessment chain
        seniority_chain = AsyncSimpleChain(
            llm=llm_desc,
            prompt_str=prompt_extract_seniority_and_others,
            pydantic_class=SeniorityAssessment,
            outputstructured=True
        )

        # Extract seniority
        result = await seniority_chain({"text": cv_text})

        if result and not result.get("error"):
            # Return as SeniorityAssessment object
            return SeniorityAssessment(**{
                k: v for k, v in result.items()
                if k in SeniorityAssessment.__fields__
            })
        return None

    except Exception as e:
        logger.error(f"Seniority extraction failed: {str(e)}")
        return None


def match_skills_with_database(skill_names: list) -> tuple:
    """
    Match extracted skills with database (READONLY)
    Returns: (matched_skills, missing_skills, skill_ids)
    """
    try:
        with DBContext(ensure_schema=True, ensure_tables=False):
            # Use the matching function from the existing codebase
            present_ids, missing_names, matches_df = match_skills_id(skill_names)

            # Convert to dict for easier lookup
            skill_id_map = {}
            if present_ids:
                for i, skill_name in enumerate(skill_names):
                    if skill_name not in missing_names:
                        # Simple mapping - in production would be more sophisticated
                        skill_id_map[skill_name] = i + 1  # Placeholder ID

            return skill_id_map, missing_names

    except Exception as e:
        logger.error(f"Skill matching failed: {str(e)}")
        return {}, skill_names


@router.post("/analyze", response_model=CVAnalysisResponse)
async def analyze_cv(
    request: CVAnalysisRequest,
    x_request_id: str = Header(..., alias="X-Request-ID", description="Request tracking ID")
):
    """
    Analyze CV to extract skills and seniority information.

    This endpoint:
    1. Extracts skills and competencies from CV text
    2. Assesses seniority level and role
    3. Matches skills against the database (READONLY)
    4. Returns structured JSON for BE_nodejs to save

    **IMPORTANT**: This endpoint does NOT write to the database.
    All database writes are handled by BE_nodejs.

    Args:
        request: CV analysis request with text and parameters
        x_request_id: Request tracking ID from header

    Returns:
        CVAnalysisResponse: Complete analysis results

    Raises:
        HTTPException: On analysis failure
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting CV analysis for tenant {request.tenant_id}")

        # Parallel extraction tasks
        tasks = []

        # Task 1: Extract skills if requested
        if request.extract_skills:
            tasks.append(extract_skills(request.cv_text, request.language))
        else:
            tasks.append(asyncio.create_task(asyncio.sleep(0)))  # Placeholder

        # Task 2: Extract seniority if requested
        if request.extract_seniority:
            tasks.append(extract_seniority(request.cv_text))
        else:
            tasks.append(asyncio.create_task(asyncio.sleep(0)))  # Placeholder

        # Execute tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process skills results
        skills_extracted = []
        matched_count = 0

        if request.extract_skills and not isinstance(results[0], Exception):
            skills_data = results[0] if results[0] else []

            # Extract skill names for matching
            skill_names = [s.skill_name for s in skills_data if hasattr(s, 'skill_name')]

            # Match with database
            skill_id_map, missing_skills = match_skills_with_database(skill_names)

            # Build response skills
            for skill in skills_data:
                if hasattr(skill, 'skill_name'):
                    matched = skill.skill_name not in missing_skills
                    if matched:
                        matched_count += 1

                    skills_extracted.append(ExtractedSkill(
                        skill_name=skill.skill_name,
                        skill_type=str(skill.skill_type) if hasattr(skill, 'skill_type') else "Unknown",
                        skill_synonyms=skill.skill_synonyms if hasattr(skill, 'skill_synonyms') else [],
                        confidence=0.95,  # Default high confidence
                        matched_in_db=matched,
                        skill_id=skill_id_map.get(skill.skill_name)
                    ))

        # Process seniority results
        seniority_info = None

        if request.extract_seniority and not isinstance(results[1], Exception):
            seniority_data = results[1]

            if seniority_data:
                seniority_info = SeniorityInfo(
                    role=seniority_data.role if hasattr(seniority_data, 'role') else "Unknown",
                    track=str(seniority_data.track) if hasattr(seniority_data, 'track') else "Unknown",
                    subtrack=seniority_data.subtrack if hasattr(seniority_data, 'subtrack') else None,
                    seniority=str(seniority_data.seniority) if hasattr(seniority_data, 'seniority') else "Unknown",
                    grade=str(seniority_data.grade) if hasattr(seniority_data, 'grade') else None,
                    years_experience=seniority_data.relevant_years if hasattr(seniority_data, 'relevant_years') else 0,
                    reasoning=seniority_data.reasoning if hasattr(seniority_data, 'reasoning') else ""
                )

        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] CV analysis completed in {processing_time}ms")

        # Return complete response
        return CVAnalysisResponse(
            request_id=x_request_id,
            employee_id=request.employee_id,
            seniority_info=seniority_info,
            skills=skills_extracted,
            total_skills_found=len(skills_extracted),
            matched_skills_count=matched_count,
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"[{x_request_id}] CV analysis error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"CV analysis failed: {str(e)}"
        )