from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
class ExtractTechRoleSubclasses(BaseModel):
    """Result of analyzing synonyms vs. subclasses for a tech role."""
    reasoning: str = Field(
        description="Explanation of why certain roles were identified as subclasses."
    )  
    sub_classes: List[str] = Field(
        description="List of subclasses (more specialized roles than the main role)."
    )

class TechRoleSynonyms(BaseModel):
    """List of synonyms or alternate labels for a tech job role, including its most canonical version."""
    
    synonyms: list[str] = Field(
        description="List of synonyms, alternate titles, or similar role names referring to the same tech job role"
    )
    most_known_version: str = Field(
        description="The most commonly used, standardized, or canonical name of the job role"
    )
class TechSkillSynonyms(BaseModel):
    """List of synonyms for a technology, including the most known version"""
    
    synonyms: list[str] = Field(description="List of synonyms for the technology")
    most_known_version: str = Field(description="The most known or canonical version of the technology name")