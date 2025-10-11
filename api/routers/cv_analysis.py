"""
CV Analysis endpoint using CVSkillsPipeline (production-ready)
Updated: 30 September 2025, 17:20
"""
from fastapi import APIRouter, HTTPException, Header
from typing import Optional, List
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

# Import CVSkillsPipeline (production-ready pipeline)
from AI.cv_skills_extractor.cv_pipelines import CVSkillsPipeline
from AI.cv_skills_extractor.pydantic_models import SeniorityAssessment
from AI.cv_skills_extractor.prompts import prompt_extract_seniority_and_others
from AI.core.AI_core_chat import AsyncSimpleChain
from AI.llm_factory import make_chat

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize CVSkillsPipeline (singleton instance)
pipeline = None

def get_pipeline():
    """Get or create CVSkillsPipeline singleton"""
    global pipeline
    if pipeline is None:
        try:
            pipeline = CVSkillsPipeline(
                llm_extract=make_chat("gpt-4o-mini", temperature=0.4),
                llm_desc=make_chat("gpt-4o-mini", temperature=0.4),
                llm_vector=make_chat("gpt-4o-mini", temperature=0.0),
                collection_name="extended_descriptions_skills",
                id_key="id",
                entity_key="Skill",
                metadata_keys=["NameKnown_Skill"],
                extractor_concurrency=6,
                desc_batch_size=150,
                vector_k=5
            )
            logger.info("✅ CVSkillsPipeline initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize CVSkillsPipeline: {e}")
            raise HTTPException(status_code=503, detail="Pipeline initialization failed")
    return pipeline


async def extract_roles_with_ai(cv_text: str) -> tuple:
    """
    Extract roles and seniority from CV using AI (SeniorityAssessment)
    Returns: (roles_list, seniority_info)
    """
    try:
        logger.debug("🤖 Extracting roles with AI...")

        # Create chain for seniority extraction
        seniority_chain = AsyncSimpleChain(
            llm=make_chat("gpt-4o-mini", temperature=0.3),
            prompt_str=prompt_extract_seniority_and_others,
            pydantic_class=SeniorityAssessment,
            outputstructured=True
        )

        # Extract information - use cv_text as key
        result = await seniority_chain({
            "cv_text": cv_text,
            "text": cv_text,  # For backward compatibility
            "J1,J2": "J1,J2",
            "M1,M2": "M1,M2",
            "S1,S2": "S1,S2",
            '"J1","J2","M1","M2","S1","S2"': '"J1","J2","M1","M2","S1","S2"'
        })

        if result and not result.get("error"):
            # Extract main role
            role = result.get("role", "Unknown")
            track = str(result.get("track", "Unknown"))
            subtrack = result.get("subtrack")
            seniority = str(result.get("seniority", "unknown")).lower()
            years = int(result.get("relevant_years", 0))
            reasoning = result.get("reasoning", "")

            seniority_info = SeniorityInfo(
                role=role,
                track=track,
                subtrack=subtrack,
                seniority=seniority,
                grade=None,  # Not extracted yet
                years_experience=years,
                reasoning=reasoning
            )

            logger.debug(f"✅ Extracted: Role={role}, Track={track}, Seniority={seniority}, Years={years}")
            return seniority_info
        else:
            logger.warning("⚠️ No result from AI")
            return SeniorityInfo(
                role="Unknown",
                track="Unknown",
                subtrack=None,
                seniority="unknown",
                grade=None,
                years_experience=0,
                reasoning=""
            )

    except Exception as e:
        logger.error(f"❌ Role extraction AI error: {e}")
        return SeniorityInfo(
            role="Unknown",
            track="Unknown",
            subtrack=None,
            seniority="unknown",
            grade=None,
            years_experience=0,
            reasoning=f"Error: {str(e)}"
        )


@router.post("/analyze", response_model=CVAnalysisResponse)
async def analyze_cv(
    request: CVAnalysisRequest,
    x_request_id: str = Header(..., alias="X-Request-ID", description="Request tracking ID")
):
    """
    Analyze CV to extract skills and seniority information using CVSkillsPipeline.

    This endpoint:
    1. Extracts skills and competencies from CV text using AI chunking
    2. Matches skills against database (1805 skills)
    3. Categorizes skills as matched (in DB) or transversal (not in DB)
    4. Assesses seniority level and role using AI
    5. Returns structured JSON for BE_nodejs to save

    **IMPORTANT**: This endpoint does NOT write to the database.
    All database writes are handled by BE_nodejs.

    Args:
        request: CV analysis request with text and parameters
        x_request_id: Request tracking ID from header

    Returns:
        CVAnalysisResponse: Complete analysis results with skills and seniority

    Raises:
        HTTPException: On analysis failure or timeout (10 min max)
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting CV analysis for tenant {request.tenant_id}")
        logger.info(f"[{x_request_id}] CV text length: {len(request.cv_text)} chars")

        # Get pipeline instance
        cv_pipeline = get_pipeline()

        # Run pipeline if skills extraction is requested
        extracted_skills = []
        transversal_skills = []
        matched_count = 0

        if request.extract_skills:
            logger.info(f"[{x_request_id}] Running CVSkillsPipeline...")

            # Run pipeline
            result = await cv_pipeline.run(request.cv_text)

            logger.debug(f"[{x_request_id}] Pipeline result keys: {result.keys()}")
            logger.debug(f"[{x_request_id}] Extracted skills: {len(result.get('extracted_skills', []))}")

            # Process extracted skills
            for skill in result.get("extracted_skills", []):
                # Check if skill matched in database
                is_matched = bool(skill.get("matched_skill") and skill.get("id"))

                skill_obj = ExtractedSkill(
                    skill_name=skill.get("skill_name", ""),
                    skill_type=skill.get("skill_type", "Unknown"),
                    skill_synonyms=[],  # Not used in this version
                    confidence=0.9 if is_matched else 0.7,
                    matched_in_db=is_matched,
                    skill_id=skill.get("id") if is_matched else None
                )

                if is_matched:
                    extracted_skills.append(skill_obj)
                    matched_count += 1
                else:
                    # Add to transversal skills (not in DB)
                    transversal_skills.append(skill_obj)

            # Add skills from "other" section (not matched in DB)
            for skill_name in result.get("other", []):
                if isinstance(skill_name, str):
                    skill_obj = ExtractedSkill(
                        skill_name=skill_name,
                        skill_type="Transversal",
                        skill_synonyms=[],
                        confidence=0.6,
                        matched_in_db=False,
                        skill_id=None
                    )
                    # Avoid duplicates
                    if not any(s.skill_name == skill_name for s in transversal_skills):
                        transversal_skills.append(skill_obj)

            # Add skills from "not_found" section
            for skill_name in result.get("not_found", []):
                if isinstance(skill_name, str):
                    skill_obj = ExtractedSkill(
                        skill_name=skill_name,
                        skill_type="Transversal",
                        skill_synonyms=[],
                        confidence=0.6,
                        matched_in_db=False,
                        skill_id=None
                    )
                    # Avoid duplicates
                    if not any(s.skill_name == skill_name for s in transversal_skills):
                        transversal_skills.append(skill_obj)

            logger.info(f"[{x_request_id}] Skills found: {len(extracted_skills)} matched, {len(transversal_skills)} transversal")

        # Extract seniority if requested
        seniority_info = None

        if request.extract_seniority:
            logger.info(f"[{x_request_id}] Extracting seniority with AI...")
            seniority_info = await extract_roles_with_ai(request.cv_text)

        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] CV analysis completed in {processing_time}ms")
        logger.info(f"[{x_request_id}] Results: {matched_count} skills matched, {len(transversal_skills)} transversal, seniority={seniority_info.seniority if seniority_info else 'N/A'}")

        # Combine skills for response (limit to avoid huge responses)
        all_skills = extracted_skills[:20] + transversal_skills[:10]

        # Return complete response
        return CVAnalysisResponse(
            request_id=x_request_id,
            employee_id=request.employee_id,
            seniority_info=seniority_info,
            skills=all_skills,
            total_skills_found=len(extracted_skills) + len(transversal_skills),
            matched_skills_count=matched_count,
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except asyncio.TimeoutError:
        logger.error(f"[{x_request_id}] CV analysis timeout after {time.time() - start_time:.1f}s")
        raise HTTPException(
            status_code=504,
            detail="CV analysis timed out - CV may be too long"
        )
    except Exception as e:
        logger.error(f"[{x_request_id}] CV analysis error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"CV analysis failed: {str(e)}"
        )