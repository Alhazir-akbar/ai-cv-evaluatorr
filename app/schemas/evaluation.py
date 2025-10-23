"""
Pydantic schemas for evaluation operations.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class EvaluationRequest(BaseModel):
    """Request model for starting evaluation."""
    cv_document_id: str = Field(..., description="ID of uploaded CV document")
    project_document_id: str = Field(..., description="ID of uploaded project document")


class EvaluationJobResponse(BaseModel):
    """Response model for evaluation job creation."""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Job status")
    cv_document_id: str
    project_document_id: str
    created_at: datetime
    message: str = Field(default="Evaluation job created successfully")
    
    class Config:
        from_attributes = True


class JobStatus(BaseModel):
    """Job status information."""
    job_id: str
    status: str = Field(..., description="pending/processing/completed/failed")
    current_stage: Optional[str] = Field(None, description="Current processing stage")
    progress_percentage: float = Field(..., description="Progress 0-100")
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class CVEvaluationResult(BaseModel):
    """CV evaluation results."""
    cv_match_rate: float = Field(..., description="Overall CV match percentage (0-100)")
    cv_feedback: str = Field(..., description="Detailed feedback on CV")
    cv_parameter_scores: Dict[str, Any] = Field(..., description="Individual parameter scores")


class ProjectEvaluationResult(BaseModel):
    """Project evaluation results."""
    project_score: float = Field(..., description="Overall project score (0-100)")
    project_feedback: str = Field(..., description="Detailed feedback on project")
    project_parameter_scores: Dict[str, Any] = Field(..., description="Individual parameter scores")


class EvaluationResultResponse(BaseModel):
    """Complete evaluation result response."""
    job_id: str
    status: str
    
    # CV Results
    cv_match_rate: Optional[float] = None
    cv_feedback: Optional[str] = None
    cv_parameter_scores: Optional[Dict[str, Any]] = None
    
    # Project Results
    project_score: Optional[float] = None
    project_feedback: Optional[str] = None
    project_parameter_scores: Optional[Dict[str, Any]] = None
    
    # Overall Summary
    overall_summary: Optional[str] = None
    recommendation: Optional[str] = None
    
    # Vector Evaluation Details (for frontend display)
    similarity_score: Optional[float] = None
    skills_match_score: Optional[float] = None
    experience_match_score: Optional[float] = None
    matched_keywords: Optional[List[str]] = None
    missing_requirements: Optional[List[str]] = None
    
    # Metadata
    total_tokens_used: Optional[int] = None
    total_cost: Optional[float] = None
    processing_time_seconds: Optional[float] = None
    
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
