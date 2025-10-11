"""
Scoring endpoints for skill-role evaluation
"""
from fastapi import APIRouter, HTTPException, Header
import asyncio
import time
from datetime import datetime
import json
import logging
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.models.requests import (
    ScoringRequest,
    BatchTournamentRequest,
    TournamentTarget
)
from api.models.responses import (
    ScoringResponse,
    ScoreItem,
    BatchTournamentResponse,
    TournamentResult
)

# Import existing Python classes
from scripts.scoring_jobs import (
    SkillRelevanceScorer,
    ScoringJobConfig,
    cfg_skill_roles_value,
    cfg_role_skills_grading
)
from AI.core.AI_multitournament import MultiTournamentRunner
from AI.core.AI_core_chat import TournamentChain, Strategy
from chains.config_chain import llm_tournament, sem_async_chain_tournament
from db.context import DBContext

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/calculate", response_model=ScoringResponse)
async def calculate_scoring(
    request: ScoringRequest,
    x_request_id: str = Header(..., alias="X-Request-ID")
):
    """
    Calculate skill-role scoring using AI tournaments.

    This endpoint:
    1. Runs AI tournament scoring for skill-role combinations
    2. Uses cached results when available
    3. Returns scores without writing to database

    **IMPORTANT**: READONLY database access only.

    Args:
        request: Scoring request with skill and role IDs
        x_request_id: Request tracking ID

    Returns:
        ScoringResponse: Calculated scores

    Raises:
        HTTPException: On scoring failure
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting scoring for tenant {request.tenant_id}")

        # Determine configuration based on scoring type
        if request.scoring_type == "skill_to_role":
            config = cfg_skill_roles_value
            score_type = "value"
        else:
            config = cfg_role_skills_grading
            score_type = "grading"

        # Create scorer instance
        scorer = SkillRelevanceScorer(
            cfg=config,
            llm_tournament=llm_tournament,
            sem_async_chain_tournament=sem_async_chain_tournament,
            force_rerun=not request.use_cache
        )

        # Run scoring (will use cache if available and requested)
        updated_count = await scorer.run()

        # Load results from cache file
        scores_data = {}
        from_cache = False

        try:
            with open(config.out_json, 'r') as f:
                scores_data = json.load(f)
                from_cache = request.use_cache and updated_count == 0
        except FileNotFoundError:
            logger.warning(f"[{x_request_id}] Cache file not found: {config.out_json}")
        except json.JSONDecodeError:
            logger.warning(f"[{x_request_id}] Invalid cache file: {config.out_json}")

        # Filter and format results
        scores = []

        for skill_id in request.skill_ids:
            for role_id in request.role_ids:
                # Create keys based on actual data structure
                # This is simplified - actual implementation would match real structure
                skill_key = str(skill_id)
                role_key = str(role_id)

                # Look for score in data
                score_value = 0.0

                if skill_key in scores_data:
                    if isinstance(scores_data[skill_key], dict) and role_key in scores_data[skill_key]:
                        score_value = scores_data[skill_key][role_key]

                # Only include non-zero scores
                if score_value > 0:
                    scores.append(ScoreItem(
                        skill_id=skill_id,
                        skill_name=f"Skill_{skill_id}",  # Would fetch real name from DB
                        role_id=role_id,
                        role_name=f"Role_{role_id}",  # Would fetch real name from DB
                        score=score_value,
                        score_type=score_type,
                        confidence=0.9
                    ))

        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] Scoring completed in {processing_time}ms")

        return ScoringResponse(
            request_id=x_request_id,
            scores=scores,
            total_combinations=len(request.skill_ids) * len(request.role_ids),
            from_cache=from_cache,
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"[{x_request_id}] Scoring error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Scoring calculation failed: {str(e)}"
        )


@router.post("/batch-tournament", response_model=BatchTournamentResponse)
async def run_batch_tournament(
    request: BatchTournamentRequest,
    x_request_id: str = Header(..., alias="X-Request-ID")
):
    """
    Run multiple AI tournaments in parallel.

    This endpoint:
    1. Executes multiple tournament evaluations concurrently
    2. Returns winners and scores for each target
    3. No database writes

    Args:
        request: Batch tournament request
        x_request_id: Request tracking ID

    Returns:
        BatchTournamentResponse: Tournament results

    Raises:
        HTTPException: On tournament failure
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting batch tournament for {len(request.targets)} targets")

        # Prepare candidates mapping
        candidates_by_target = {
            target.target_name: target.candidates
            for target in request.targets
        }

        # Create tournament factory
        def tournament_factory():
            return TournamentChain(
                llm=llm_tournament,
                prompt_batch="Evaluate the relevance of each candidate for: {target}",
                mode=request.tournament_mode,
                strategy=Strategy.TOP1_SCORE,
                batch_size=request.batch_size,
                semaphore=sem_async_chain_tournament,
                max_parallel_batches=6,
                batch_semaphore=asyncio.Semaphore(10),
                debug=True,
                debug_sample_n=3,
                rescale_between_rounds=True
            )

        # Create multi-runner
        runner = MultiTournamentRunner(
            tournament_factory=tournament_factory,
            parallel_targets=request.parallel_targets,
            keep_full_outputs=True,
            batch_size_policy=request.batch_size,
            include_metrics=True
        )

        # Execute tournaments
        outputs = await runner.run_per_target(
            candidates_by_target=candidates_by_target
        )

        # Process results
        results = []
        successful = 0
        failed = 0

        for output in outputs:
            target_name = output["target"]
            target = next(
                (t for t in request.targets if t.target_name == target_name),
                None
            )

            if target:
                winners = output.get("winners", [])
                scores_dict = output.get("scores_dict", {})

                if winners:
                    successful += 1
                else:
                    failed += 1

                results.append(TournamentResult(
                    target_id=target.target_id,
                    target_name=target_name,
                    winners=winners,
                    scores=scores_dict,
                    stopped_all_no=output.get("stopped_all_no", False),
                    rounds_executed=len(output.get("reasonings", []))
                ))

        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] Batch tournament completed in {processing_time}ms")

        return BatchTournamentResponse(
            request_id=x_request_id,
            results=results,
            total_targets=len(request.targets),
            successful_tournaments=successful,
            failed_tournaments=failed,
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"[{x_request_id}] Batch tournament error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Batch tournament failed: {str(e)}"
        )