"""
Pydantic schemas for job requirements.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator


class JobRequirementCreate(BaseModel):
    """Schema for creating a new job requirement."""
    title: str = Field(..., min_length=1, max_length=255, description="Job title")
    description: str = Field(..., min_length=10, description="Detailed job description")
    required_skills: Optional[List[str]] = Field(None, description="List of required skills")
    experience_level: Optional[str] = Field(None, description="Experience level: junior, mid, or senior")
    additional_requirements: Optional[str] = Field(None, description="Additional requirements or notes")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator identifier")
    
    @validator('experience_level')
    def validate_experience_level(cls, v):
        if v and v.lower() not in ['junior', 'mid', 'senior', 'entry', 'lead', 'principal']:
            raise ValueError('Experience level must be one of: junior, mid, senior, entry, lead, principal')
        return v.lower() if v else None
    
    @validator('required_skills')
    def validate_skills(cls, v):
        if v:
            # Remove empty strings and trim whitespace
            skills = [s.strip() for s in v if s and s.strip()]
            if len(skills) > 50:
                raise ValueError('Maximum 50 skills allowed')
            return skills
        return []


class JobRequirementUpdate(BaseModel):
    """Schema for updating a job requirement."""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    required_skills: Optional[List[str]] = None
    experience_level: Optional[str] = None
    additional_requirements: Optional[str] = None
    is_active: Optional[bool] = None
    
    @validator('experience_level')
    def validate_experience_level(cls, v):
        if v and v.lower() not in ['junior', 'mid', 'senior', 'entry', 'lead', 'principal']:
            raise ValueError('Experience level must be one of: junior, mid, senior, entry, lead, principal')
        return v.lower() if v else None


class JobRequirementResponse(BaseModel):
    """Schema for job requirement response."""
    id: str
    title: str
    description: str
    required_skills: Optional[List[str]] = []
    experience_level: Optional[str] = None
    additional_requirements: Optional[str] = None
    created_by: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    
    # Optional: include embedding info (but not the full vector)
    has_embedding: bool = Field(default=False, description="Whether embedding has been generated")
    
    class Config:
        from_attributes = True


class JobRequirementListResponse(BaseModel):
    """Schema for list of job requirements."""
    total: int
    items: List[JobRequirementResponse]


class VectorEvaluationRequest(BaseModel):
    """Schema for vector-based evaluation request."""
    job_requirement_id: str = Field(..., description="Job requirement UUID")
    cv_document_id: str = Field(..., description="CV document UUID")
    
    # Optional: enable LLM-generated feedback (costs extra)
    generate_llm_feedback: bool = Field(default=False, description="Generate detailed feedback using LLM")


class VectorEvaluationResponse(BaseModel):
    """Schema for vector evaluation response."""
    job_id: str
    status: str
    cv_document_id: str
    job_requirement_id: str
    created_at: datetime
    message: str = "Vector evaluation job created"
    
    # If completed, include results
    similarity_score: Optional[float] = None
    skills_match_score: Optional[float] = None
    experience_match_score: Optional[float] = None
    matched_keywords: Optional[List[str]] = None
    missing_requirements: Optional[List[str]] = None
    
    class Config:
        from_attributes = True
