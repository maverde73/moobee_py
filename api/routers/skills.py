"""
Skills enrichment endpoints
"""
from fastapi import APIRouter, HTTPException, Header
import asyncio
import time
from datetime import datetime
import logging
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.models.requests import SkillEnrichmentRequest
from api.models.responses import SkillEnrichmentResponse, EnrichedSkill

# Import existing Python classes
from AI.core.AI_batchclass import BatchTaskLocal
from AI.prompts import prompt_extended_description, prompt_add_role_synonyms
from db.skills_roles.matching import match_skills_id
from db.skills_roles.reader import load_master_skills_df_pandas_id
from db.context import DBContext
from chains.config_chain import llm_desc, sem_desc

router = APIRouter()
logger = logging.getLogger(__name__)


async def get_skill_descriptions(skills: list) -> dict:
    """
    Generate extended descriptions for skills using batch processing
    """
    try:
        batch_processor = BatchTaskLocal(
            llm=llm_desc,
            prompt_template=prompt_extended_description,
            batch_size=10,
            semaphore=sem_desc,
            outputstructured=False,
            debug=True
        )

        # Process batch
        descriptions = await batch_processor.process_batch(
            items=skills,
            input_key="technology"
        )

        return descriptions

    except Exception as e:
        logger.error(f"Description generation failed: {str(e)}")
        return {}


async def get_skill_synonyms(skills: list) -> dict:
    """
    Generate synonyms for skills
    """
    try:
        batch_processor = BatchTaskLocal(
            llm=llm_desc,
            prompt_template=prompt_add_role_synonyms,  # Can adapt for skills
            batch_size=10,
            semaphore=sem_desc,
            outputstructured=False,
            debug=False
        )

        # Process batch
        synonyms = await batch_processor.process_batch(
            items=skills,
            input_key="tech_role"  # Adapt key as needed
        )

        return synonyms

    except Exception as e:
        logger.error(f"Synonym generation failed: {str(e)}")
        return {}


def check_skills_in_database(skill_names: list) -> dict:
    """
    Check which skills exist in database (READONLY)
    Returns mapping of skill names to database info
    """
    try:
        with DBContext(ensure_schema=True, ensure_tables=False):
            # Get master skills dataframe
            skills_df = load_master_skills_df_pandas_id()

            # Create mapping
            skill_info = {}

            for skill_name in skill_names:
                # Check if skill exists (case-insensitive)
                matching_rows = skills_df[
                    skills_df['Skill'].str.lower() == skill_name.lower()
                ]

                if not matching_rows.empty:
                    row = matching_rows.iloc[0]
                    skill_info[skill_name] = {
                        'found': True,
                        'id': int(row['id']),
                        'canonical_name': row['NameKnown_Skill'] or row['Skill'],
                        'db_synonyms': row.get('Synonyms_Skill', [])
                    }
                else:
                    skill_info[skill_name] = {
                        'found': False,
                        'id': None,
                        'canonical_name': skill_name,
                        'db_synonyms': []
                    }

            return skill_info

    except Exception as e:
        logger.error(f"Database check failed: {str(e)}")
        # Return default not found for all
        return {
            skill: {
                'found': False,
                'id': None,
                'canonical_name': skill,
                'db_synonyms': []
            }
            for skill in skill_names
        }


@router.post("/enrich", response_model=SkillEnrichmentResponse)
async def enrich_skills(
    request: SkillEnrichmentRequest,
    x_request_id: str = Header(..., alias="X-Request-ID")
):
    """
    Enrich skills with metadata, descriptions, and synonyms.

    This endpoint:
    1. Checks skills against database (READONLY)
    2. Generates extended descriptions if requested
    3. Generates synonyms if requested
    4. Returns enriched skill data

    **IMPORTANT**: No database writes, only reads.

    Args:
        request: Skill enrichment request
        x_request_id: Request tracking ID

    Returns:
        SkillEnrichmentResponse: Enriched skills

    Raises:
        HTTPException: On enrichment failure
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting skill enrichment for {len(request.skills)} skills")

        # Check skills in database
        skill_db_info = check_skills_in_database(request.skills)

        # Prepare async tasks
        tasks = []

        # Task 1: Generate descriptions if requested
        if request.include_descriptions:
            tasks.append(get_skill_descriptions(request.skills))
        else:
            tasks.append(asyncio.create_task(asyncio.sleep(0)))

        # Task 2: Generate synonyms if requested
        if request.include_synonyms:
            tasks.append(get_skill_synonyms(request.skills))
        else:
            tasks.append(asyncio.create_task(asyncio.sleep(0)))

        # Execute tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        descriptions = results[0] if not isinstance(results[0], Exception) else {}
        synonyms_data = results[1] if not isinstance(results[1], Exception) else {}

        # Build enriched skills
        enriched_skills = []

        for skill in request.skills:
            db_info = skill_db_info.get(skill, {})

            # Combine generated synonyms with DB synonyms
            all_synonyms = db_info.get('db_synonyms', [])

            if request.include_synonyms and skill in synonyms_data:
                # Parse synonym response (may need processing)
                generated_syns = synonyms_data[skill]
                if isinstance(generated_syns, str):
                    # Extract synonyms from text response
                    # Simple extraction - in production would be more sophisticated
                    import re
                    matches = re.findall(r'"([^"]+)"', generated_syns)
                    all_synonyms.extend(matches[:3])  # Limit to 3

            # Get description
            description = None
            if request.include_descriptions and skill in descriptions:
                description = descriptions[skill]
                if isinstance(description, dict) and 'content' in description:
                    description = description['content']

            enriched_skills.append(EnrichedSkill(
                skill_name=skill,
                canonical_name=db_info.get('canonical_name', skill),
                synonyms=list(set(all_synonyms)),  # Deduplicate
                extended_description=description,
                skill_type=None,  # Would be determined by classification
                found_in_db=db_info.get('found', False)
            ))

        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] Skill enrichment completed in {processing_time}ms")

        return SkillEnrichmentResponse(
            request_id=x_request_id,
            enriched_skills=enriched_skills,
            total_processed=len(enriched_skills),
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"[{x_request_id}] Skill enrichment error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Skill enrichment failed: {str(e)}"
        )