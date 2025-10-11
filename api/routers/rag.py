"""
RAG (Retrieval-Augmented Generation) and Vector Search endpoints
"""
from fastapi import APIRouter, HTTPException, Header
import asyncio
import time
from datetime import datetime
import logging
import sys
import os
from typing import Dict, List, Any

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.models.requests import VectorSearchRequest
from api.models.responses import VectorSearchResponse, VectorMatch

# Import existing Python classes
try:
    from AI.core.AI_vector_query import VectorQueryChain
    from AI.Rag.settings import get_settings as get_rag_settings
except ImportError:
    logger.warning("Vector search modules not available")
    VectorQueryChain = None

from chains.config_chain import llm_desc
from db.context import DBContext

router = APIRouter()
logger = logging.getLogger(__name__)


async def perform_vector_search(
    query: str,
    search_type: str,
    top_k: int,
    use_hyde: bool
) -> List[Dict[str, Any]]:
    """
    Perform vector search using RAG system

    Note: This is a simplified implementation as the actual vector search
    requires external vector database setup (e.g., Pinecone, Weaviate)
    """
    try:
        if VectorQueryChain is None:
            # Fallback to simple keyword search if vector search not available
            return await fallback_search(query, search_type, top_k)

        # Get RAG settings
        settings = get_rag_settings()

        # Create vector query chain
        vector_chain = VectorQueryChain(
            llm_hyde=llm_desc,
            llm_extract=llm_desc,
            vs_endpoint_name=settings.get('endpoint_name', 'default'),
            vs_index_fullname=settings.get('index_name', 'moobee-skills'),
            k=top_k,
            use_hyde=use_hyde,
            debug=True
        )

        # Perform search
        results = await vector_chain.search(
            query=query,
            filter_type=search_type
        )

        return results

    except Exception as e:
        logger.error(f"Vector search failed: {str(e)}")
        # Fallback to simple search
        return await fallback_search(query, search_type, top_k)


async def fallback_search(
    query: str,
    search_type: str,
    top_k: int
) -> List[Dict[str, Any]]:
    """
    Fallback search when vector database is not available
    Uses simple database queries (READONLY)
    """
    results = []

    try:
        with DBContext(ensure_schema=True, ensure_tables=False):
            query_lower = query.lower()

            if search_type in ["skills", "all"]:
                # Search skills
                from db.skills_roles.reader import load_master_skills_df_pandas_id

                skills_df = load_master_skills_df_pandas_id()

                # Simple substring matching
                matching_skills = skills_df[
                    skills_df['Skill'].str.lower().str.contains(query_lower, na=False) |
                    skills_df['NameKnown_Skill'].str.lower().str.contains(query_lower, na=False)
                ].head(top_k)

                for _, row in matching_skills.iterrows():
                    results.append({
                        'id': int(row['id']),
                        'name': row['NameKnown_Skill'] or row['Skill'],
                        'type': 'skill',
                        'description': None,  # Would need to fetch
                        'score': 0.8,  # Simulated score
                        'metadata': {
                            'synonyms': row.get('Synonyms_Skill', [])
                        }
                    })

            if search_type in ["roles", "all"]:
                # Search roles
                from db.skills_roles.reader import load_master_roles_df_pandas_id

                roles_df = load_master_roles_df_pandas_id()

                # Simple substring matching
                matching_roles = roles_df[
                    roles_df['Role'].str.lower().str.contains(query_lower, na=False) |
                    roles_df['NameKnown_Role'].str.lower().str.contains(query_lower, na=False)
                ].head(top_k)

                for _, row in matching_roles.iterrows():
                    results.append({
                        'id': int(row['id']),
                        'name': row['NameKnown_Role'] or row['Role'],
                        'type': 'role',
                        'description': None,
                        'score': 0.75,
                        'metadata': {
                            'synonyms': row.get('Synonyms_Role', [])
                        }
                    })

    except Exception as e:
        logger.error(f"Fallback search failed: {str(e)}")

    # Sort by score and limit
    results.sort(key=lambda x: x.get('score', 0), reverse=True)
    return results[:top_k]


@router.post("/search", response_model=VectorSearchResponse)
async def vector_search(
    request: VectorSearchRequest,
    x_request_id: str = Header(..., alias="X-Request-ID")
):
    """
    Perform semantic vector search for skills and roles.

    This endpoint:
    1. Searches using vector embeddings if available
    2. Falls back to keyword search if vector DB unavailable
    3. Returns ranked matches with similarity scores

    **IMPORTANT**: READONLY database access only.

    Args:
        request: Vector search request
        x_request_id: Request tracking ID

    Returns:
        VectorSearchResponse: Search matches

    Raises:
        HTTPException: On search failure
    """
    start_time = time.time()

    try:
        logger.info(f"[{x_request_id}] Starting vector search for query: {request.query}")

        # Perform search
        search_results = await perform_vector_search(
            query=request.query,
            search_type=request.search_type,
            top_k=request.top_k,
            use_hyde=request.use_hyde
        )

        # Convert results to response format
        matches = []

        for result in search_results:
            matches.append(VectorMatch(
                id=result.get('id', 0),
                name=result.get('name', ''),
                type=result.get('type', 'unknown'),
                description=result.get('description'),
                similarity_score=result.get('score', 0),
                metadata=result.get('metadata', {})
            ))

        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"[{x_request_id}] Vector search completed in {processing_time}ms, found {len(matches)} matches")

        return VectorSearchResponse(
            request_id=x_request_id,
            query=request.query,
            matches=matches,
            total_matches=len(matches),
            processing_time_ms=processing_time,
            timestamp=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"[{x_request_id}] Vector search error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Vector search failed: {str(e)}"
        )