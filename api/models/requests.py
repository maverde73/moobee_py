"""
Request models for FastAPI endpoints
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class CVAnalysisRequest(BaseModel):
    """Request model for CV analysis"""
    cv_text: str = Field(..., min_length=100, max_length=50000, description="CV text to analyze")
    tenant_id: str = Field(..., description="Tenant identifier")
    employee_id: Optional[int] = Field(None, description="Employee ID if existing")
    language: str = Field("it", pattern="^(it|en)$", description="Language for analysis")
    extract_seniority: bool = Field(True, description="Extract seniority level")
    extract_skills: bool = Field(True, description="Extract skills and competencies")

    class Config:
        schema_extra = {
            "example": {
                "cv_text": "Senior Backend Developer with 10 years experience in Python, Django, FastAPI...",
                "tenant_id": "tenant_123",
                "employee_id": 456,
                "language": "en",
                "extract_seniority": True,
                "extract_skills": True
            }
        }


class ScoringType(str, Enum):
    """Scoring type enumeration"""
    SKILL_TO_ROLE = "skill_to_role"
    ROLE_TO_SKILL = "role_to_skill"


class ScoringRequest(BaseModel):
    """Request model for scoring calculation"""
    tenant_id: str = Field(..., description="Tenant identifier")
    skill_ids: List[int] = Field(..., min_items=1, max_items=100, description="List of skill IDs")
    role_ids: List[int] = Field(..., min_items=1, max_items=50, description="List of role IDs")
    scoring_type: ScoringType = Field(..., description="Type of scoring to calculate")
    use_cache: bool = Field(True, description="Use cached results if available")

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "tenant_123",
                "skill_ids": [1, 2, 3, 4, 5],
                "role_ids": [10, 11, 12],
                "scoring_type": "skill_to_role",
                "use_cache": True
            }
        }


class TournamentMode(str, Enum):
    """Tournament mode enumeration"""
    SCORE = "score"
    YES_NO = "yesno"


class TournamentTarget(BaseModel):
    """Single target for tournament"""
    target_id: str = Field(..., description="Unique target identifier")
    target_name: str = Field(..., description="Target name for tournament")
    candidates: List[str] = Field(..., min_items=2, max_items=100, description="Candidate list")


class BatchTournamentRequest(BaseModel):
    """Request for batch tournament execution"""
    tenant_id: str = Field(..., description="Tenant identifier")
    targets: List[TournamentTarget] = Field(..., min_items=1, max_items=50, description="Tournament targets")
    tournament_mode: TournamentMode = Field(TournamentMode.SCORE, description="Tournament mode")
    parallel_targets: int = Field(10, ge=1, le=100, description="Number of parallel tournaments")
    batch_size: int = Field(8, ge=1, le=20, description="Batch size for processing")

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "tenant_123",
                "targets": [
                    {
                        "target_id": "t1",
                        "target_name": "Python Developer",
                        "candidates": ["Django", "FastAPI", "Flask", "Pyramid"]
                    }
                ],
                "tournament_mode": "score",
                "parallel_targets": 10,
                "batch_size": 8
            }
        }


class SearchType(str, Enum):
    """Search type for RAG"""
    SKILLS = "skills"
    ROLES = "roles"
    ALL = "all"


class VectorSearchRequest(BaseModel):
    """Request for vector search"""
    tenant_id: str = Field(..., description="Tenant identifier")
    query: str = Field(..., min_length=3, max_length=500, description="Search query")
    search_type: SearchType = Field(SearchType.SKILLS, description="Type of search")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")
    use_hyde: bool = Field(True, description="Use Hypothetical Document Embedding")

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "tenant_123",
                "query": "machine learning frameworks",
                "search_type": "skills",
                "top_k": 5,
                "use_hyde": True
            }
        }


class SkillEnrichmentRequest(BaseModel):
    """Request for skill enrichment"""
    tenant_id: str = Field(..., description="Tenant identifier")
    skills: List[str] = Field(..., min_items=1, max_items=50, description="Skills to enrich")
    include_synonyms: bool = Field(True, description="Include synonyms")
    include_descriptions: bool = Field(True, description="Include extended descriptions")

    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "tenant_123",
                "skills": ["Python", "JavaScript", "Docker"],
                "include_synonyms": True,
                "include_descriptions": True
            }
        }