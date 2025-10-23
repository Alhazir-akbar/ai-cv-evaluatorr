"""
Database models for CV Screening System.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, JSON, Enum as SQLEnum
import enum

from app.db.database import Base

# Use JSON for SQLite compatibility, PostgreSQL will automatically use JSONB
JSONType = JSON


class DocumentType(str, enum.Enum):
    """Document type enumeration."""
    CV = "cv"
    PROJECT = "project"
    REFERENCE = "reference"


class JobStatus(str, enum.Enum):
    """Evaluation job status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(Base):
    """
    Uploaded document model.
    Stores metadata about uploaded PDF files.
    """
    __tablename__ = "documents"
    
    id = Column(String(36), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    document_type = Column(SQLEnum(DocumentType), nullable=False)
    mime_type = Column(String(100), nullable=False)
    
    # Extracted content
    text_content = Column(Text, nullable=True)
    page_count = Column(Integer, nullable=True)
    
    # Vector embedding (for similarity matching)
    embedding_json = Column(JSONType, nullable=True)  # Store embedding as JSON array
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Document(id={self.id}, type={self.document_type}, filename={self.filename})>"


class EvaluationJob(Base):
    """
    Evaluation job model.
    Tracks the status of CV and project evaluation jobs.
    """
    __tablename__ = "evaluation_jobs"
    
    id = Column(String(36), primary_key=True, index=True)
    
    # Document references
    cv_document_id = Column(String(36), nullable=False, index=True)
    project_document_id = Column(String(36), nullable=True, index=True)  # Optional for vector-only evaluation
    
    # Job requirement reference (for vector similarity matching)
    job_requirement_id = Column(String(36), nullable=True, index=True)
    
    # Job status
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING, nullable=False, index=True)
    
    # Processing info
    current_stage = Column(String(50), nullable=True)  # e.g., "parsing", "cv_eval", "project_eval"
    progress_percentage = Column(Float, default=0.0, nullable=False)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    
    # Celery task info
    celery_task_id = Column(String(255), nullable=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<EvaluationJob(id={self.id}, status={self.status})>"


class EvaluationResult(Base):
    """
    Evaluation result model.
    Stores the final evaluation results for a job.
    """
    __tablename__ = "evaluation_results"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    job_id = Column(String(36), nullable=False, unique=True, index=True)
    
    # CV Evaluation Results
    cv_match_rate = Column(Float, nullable=True)  # Overall CV match percentage (0-100)
    cv_feedback = Column(Text, nullable=True)  # Detailed CV feedback
    cv_parameter_scores = Column(JSONType, nullable=True)  # Individual parameter scores
    
    # Project Evaluation Results
    project_score = Column(Float, nullable=True)  # Overall project score (0-100)
    project_feedback = Column(Text, nullable=True)  # Detailed project feedback
    project_parameter_scores = Column(JSONType, nullable=True)  # Individual parameter scores
    
    # Overall Summary
    overall_summary = Column(Text, nullable=True)  # Final recommendation
    recommendation = Column(String(50), nullable=True)  # e.g., "strong_match", "moderate_match", "weak_match"
    
    # LLM Response Metadata
    llm_raw_responses = Column(JSONType, nullable=True)  # Store raw LLM responses for debugging
    
    # RAG Context Used
    rag_contexts = Column(JSONType, nullable=True)  # Store retrieved contexts for audit
    
    # Performance Metrics
    total_tokens_used = Column(Integer, nullable=True)
    total_cost = Column(Float, nullable=True)  # Estimated cost in USD
    processing_time_seconds = Column(Float, nullable=True)
    
    # Vector Similarity Metrics (NEW - for vector-based matching)
    similarity_score = Column(Float, nullable=True)  # Overall cosine similarity (0-1)
    skills_match_score = Column(Float, nullable=True)  # Skills matching score (0-1)
    experience_match_score = Column(Float, nullable=True)  # Experience matching score (0-1)
    matched_keywords = Column(JSONType, nullable=True)  # Keywords found in CV
    missing_requirements = Column(JSONType, nullable=True)  # Requirements not found
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<EvaluationResult(job_id={self.job_id}, cv_match={self.cv_match_rate})>"


class JobRequirement(Base):
    """
    Job requirement model.
    Stores job requirements with embeddings for vector similarity matching.
    """
    __tablename__ = "job_requirements"
    
    id = Column(String(36), primary_key=True, index=True)
    
    # Job details
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    required_skills = Column(JSONType, nullable=True)  # Array of skills ["Python", "FastAPI", ...]
    experience_level = Column(String(50), nullable=True)  # junior/mid/senior
    additional_requirements = Column(Text, nullable=True)
    
    # Vector embedding
    text_for_embedding = Column(Text, nullable=False)  # Combined text for embedding generation
    embedding_json = Column(JSONType, nullable=True)  # Embedding vector as JSON array
    
    # Metadata
    created_by = Column(String(100), nullable=True)
    is_active = Column(Integer, default=1, nullable=False)  # 1 = active, 0 = inactive
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<JobRequirement(id={self.id}, title={self.title})>"


class ReferenceDocument(Base):
    """
    Reference document model.
    Stores reference documents for RAG (job descriptions, rubrics, case studies).
    """
    __tablename__ = "reference_documents"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Document info
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    document_category = Column(String(100), nullable=False, index=True)  # e.g., "job_description", "rubric", "case_study"
    
    # Content
    text_content = Column(Text, nullable=False)
    
    # Metadata
    tags = Column(JSONType, nullable=True)  # Additional categorization tags
    doc_metadata = Column(JSONType, nullable=True)  # Flexible metadata field
    
    # Vector DB info
    vector_db_collection = Column(String(100), nullable=True)  # ChromaDB collection name
    is_indexed = Column(Integer, default=0, nullable=False)  # 0 = not indexed, 1 = indexed
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<ReferenceDocument(id={self.id}, category={self.document_category})>"
