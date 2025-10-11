"""
Response models for FastAPI endpoints
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ExtractedSkill(BaseModel):
    """Single extracted skill from CV"""
    skill_name: str = Field(..., description="Name of the skill")
    skill_type: str = Field(..., description="Type of skill")
    skill_synonyms: List[str] = Field(default_factory=list, description="Synonyms of the skill")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")
    matched_in_db: bool = Field(..., description="Whether skill exists in database")
    skill_id: Optional[int] = Field(None, description="Database ID if matched")


class SeniorityInfo(BaseModel):
    """Seniority information extracted from CV"""
    role: str = Field(..., description="Identified role")
    track: str = Field(..., description="Track (Backend, Frontend, etc.)")
    subtrack: Optional[str] = Field(None, description="Specialization within track")
    seniority: str = Field(..., description="Seniority level (Junior, Middle, Senior)")
    grade: Optional[str] = Field(None, description="Internal grade (J1, J2, M1, M2, S1, S2)")
    years_experience: float = Field(..., ge=0, description="Years of experience")
    reasoning: str = Field(..., description="Reasoning for assessment")


class CVAnalysisResponse(BaseModel):
    """Response from CV analysis"""
    request_id: str = Field(..., description="Request tracking ID")
    employee_id: Optional[int] = Field(None, description="Employee ID if provided")
    seniority_info: Optional[SeniorityInfo] = Field(None, description="Seniority assessment")
    skills: List[ExtractedSkill] = Field(default_factory=list, description="Extracted skills")
    total_skills_found: int = Field(..., description="Total number of skills found")
    matched_skills_count: int = Field(..., description="Number of skills matched in DB")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ScoreItem(BaseModel):
    """Single scoring result"""
    skill_id: int = Field(..., description="Skill ID")
    skill_name: str = Field(..., description="Skill name")
    role_id: int = Field(..., description="Role ID")
    role_name: str = Field(..., description="Role name")
    score: float = Field(..., ge=0, le=1, description="Score value")
    score_type: str = Field(..., description="Score type (value or grading)")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in score")


class ScoringResponse(BaseModel):
    """Response from scoring calculation"""
    request_id: str = Field(..., description="Request tracking ID")
    scores: List[ScoreItem] = Field(default_factory=list, description="Calculated scores")
    total_combinations: int = Field(..., description="Total combinations evaluated")
    from_cache: bool = Field(..., description="Whether results came from cache")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class TournamentResult(BaseModel):
    """Result from single tournament"""
    target_id: str = Field(..., description="Target identifier")
    target_name: str = Field(..., description="Target name")
    winners: List[str] = Field(default_factory=list, description="Tournament winners")
    scores: Dict[str, float] = Field(default_factory=dict, description="Candidate scores")
    stopped_all_no: bool = Field(..., description="Whether tournament stopped on all NO")
    rounds_executed: int = Field(..., description="Number of rounds executed")


class BatchTournamentResponse(BaseModel):
    """Response from batch tournament"""
    request_id: str = Field(..., description="Request tracking ID")
    results: List[TournamentResult] = Field(default_factory=list, description="Tournament results")
    total_targets: int = Field(..., description="Total targets processed")
    successful_tournaments: int = Field(..., description="Number of successful tournaments")
    failed_tournaments: int = Field(..., description="Number of failed tournaments")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class VectorMatch(BaseModel):
    """Single vector search match"""
    id: int = Field(..., description="Match ID")
    name: str = Field(..., description="Match name")
    type: str = Field(..., description="Match type (skill or role)")
    description: Optional[str] = Field(None, description="Match description")
    similarity_score: float = Field(..., ge=0, le=1, description="Similarity score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class VectorSearchResponse(BaseModel):
    """Response from vector search"""
    request_id: str = Field(..., description="Request tracking ID")
    query: str = Field(..., description="Original search query")
    matches: List[VectorMatch] = Field(default_factory=list, description="Search matches")
    total_matches: int = Field(..., description="Total matches found")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class EnrichedSkill(BaseModel):
    """Skill with enriched metadata"""
    skill_name: str = Field(..., description="Skill name")
    canonical_name: Optional[str] = Field(None, description="Canonical skill name")
    synonyms: List[str] = Field(default_factory=list, description="Skill synonyms")
    extended_description: Optional[str] = Field(None, description="Extended description")
    skill_type: Optional[str] = Field(None, description="Skill type classification")
    found_in_db: bool = Field(..., description="Whether found in database")


class SkillEnrichmentResponse(BaseModel):
    """Response from skill enrichment"""
    request_id: str = Field(..., description="Request tracking ID")
    enriched_skills: List[EnrichedSkill] = Field(default_factory=list, description="Enriched skills")
    total_processed: int = Field(..., description="Total skills processed")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class HealthStatus(str, Enum):
    """Health status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class SystemMetrics(BaseModel):
    """System metrics for health check"""
    cpu_percent: float = Field(..., description="CPU usage percentage")
    memory_percent: float = Field(..., description="Memory usage percentage")
    disk_percent: float = Field(..., description="Disk usage percentage")


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: HealthStatus = Field(..., description="Service health status")
    service: str = Field("BE_py_FastAPI", description="Service name")
    version: str = Field(..., description="Service version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    system: Optional[SystemMetrics] = Field(None, description="System metrics")
    database: str = Field(..., description="Database connection status")
    models: Dict[str, str] = Field(default_factory=dict, description="Model status")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }