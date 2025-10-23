"""
Test LLM evaluation directly (without Celery).
This tests the complete evaluation pipeline with real LLM calls.
"""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.db.models import Base, Document, DocumentType
from app.services.evaluation_service import EvaluationService
from datetime import datetime


# Create test database session
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


async def test_llm_evaluation():
    """Test complete LLM evaluation flow."""
    print("=" * 70)
    print("🧪 Testing LLM Evaluation Pipeline")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        # Create test documents in database
        print("\n📄 Creating test documents...")
        
        cv_text = """
John Doe - Senior Backend Engineer

PROFESSIONAL SUMMARY:
Experienced backend engineer with 5+ years of Python development.
Expert in building scalable APIs and microservices.

EXPERIENCE:
- Senior Backend Engineer at Tech Corp (2020-Present)
  * Built RESTful APIs using FastAPI serving 1M+ requests/day
  * Designed PostgreSQL database schemas for high-performance applications
  * Implemented async task queues with Celery and Redis
  * Led migration to microservices architecture

- Backend Developer at StartupXYZ (2018-2020)
  * Developed Django applications with 99.9% uptime
  * Optimized database queries reducing latency by 60%

EDUCATION:
- BS Computer Science, MIT (2018)
- GPA: 3.8/4.0

TECHNICAL SKILLS:
- Languages: Python, SQL, JavaScript
- Frameworks: FastAPI, Django, Flask
- Databases: PostgreSQL, Redis, MongoDB
- Tools: Docker, Kubernetes, AWS, Git
- Other: REST APIs, Celery, SQLAlchemy, pytest

CERTIFICATIONS:
- AWS Certified Solutions Architect
- Python Professional Certification
"""

        project_text = """
Document Processing API - Technical Project

PROJECT OVERVIEW:
Built a comprehensive REST API for document management and processing
using modern Python technologies and best practices.

PROBLEM STATEMENT:
Organizations need to efficiently manage, process, and extract information
from large volumes of PDF documents. Manual processing is time-consuming
and error-prone.

SOLUTION DESIGN:
Designed a scalable microservices architecture with:
- Document upload and storage service
- PDF text extraction pipeline
- Metadata management system
- RESTful API for client integration

TECHNICAL IMPLEMENTATION:

Backend Framework:
- FastAPI for high-performance async API
- Pydantic for data validation
- SQLAlchemy ORM for database operations

Database Design:
- PostgreSQL with proper indexing
- Normalized schema for documents and metadata
- Full-text search capabilities

PDF Processing:
- pdfplumber for reliable text extraction
- Handles various PDF formats and encodings
- Async processing for large files

API Design:
- RESTful endpoints with proper HTTP methods
- Request/response validation
- Comprehensive error handling
- OpenAPI documentation

CODE QUALITY:

Structure:
- Clean separation of concerns
- Service layer for business logic
- Repository pattern for data access
- Dependency injection with FastAPI

Error Handling:
- Custom exception classes
- Proper HTTP status codes
- Detailed error messages
- Logging throughout

Testing:
- 85% code coverage with pytest
- Unit tests for all services
- Integration tests for API endpoints
- Mock external dependencies

Documentation:
- Detailed README with setup instructions
- API documentation with examples
- Code comments for complex logic
- Architecture diagrams

DEPLOYMENT:
- Dockerized application
- Docker Compose for local development
- Environment-based configuration
- Production-ready logging

RESULTS:
- Successfully processes 1000+ documents/day
- Average processing time: 2 seconds per document
- 99.9% uptime
- Zero data loss

LEARNING & GROWTH:
- Gained deep understanding of async Python
- Mastered FastAPI best practices
- Improved system design skills
- Enhanced documentation abilities
"""

        # Create CV document
        cv_doc = Document(
            id="test-cv-001",
            filename="test_cv.pdf",
            original_filename="john_doe_cv.pdf",
            file_path="/tmp/test_cv.pdf",
            file_size=5000,
            document_type=DocumentType.CV,
            mime_type="application/pdf",
            text_content=cv_text,
            page_count=2,
            created_at=datetime.utcnow()
        )
        
        # Create project document
        project_doc = Document(
            id="test-project-001",
            filename="test_project.pdf",
            original_filename="document_api_project.pdf",
            file_path="/tmp/test_project.pdf",
            file_size=8000,
            document_type=DocumentType.PROJECT,
            mime_type="application/pdf",
            text_content=project_text,
            page_count=3,
            created_at=datetime.utcnow()
        )
        
        db.add(cv_doc)
        db.add(project_doc)
        db.commit()
        
        print(f" CV document created: {cv_doc.id}")
        print(f" Project document created: {project_doc.id}")
        
        # Reference context
        job_description = """
Senior Backend Engineer

We are looking for an experienced backend engineer with:
- 3+ years of Python development experience
- Strong understanding of RESTful APIs and microservices
- Experience with FastAPI or similar async frameworks
- Database design and optimization skills (PostgreSQL preferred)
- Experience with async task processing (Celery/Redis)
- Cloud deployment experience (AWS/GCP/Azure)
- Strong problem-solving and debugging skills
- Excellent communication and documentation skills

Responsibilities:
- Design and implement scalable backend services
- Optimize database performance
- Build and maintain REST APIs
- Write clean, tested, maintainable code
- Collaborate with frontend and DevOps teams

Nice to have:
- Experience with LLM/AI integration
- Knowledge of Docker and Kubernetes
- Contributions to open source projects
"""

        case_study = """
Build a Document Processing API

Requirements:
1. Create a REST API that can accept PDF document uploads
2. Extract and parse text from uploaded PDFs
3. Store documents in a PostgreSQL database with metadata
4. Provide endpoints to retrieve document information
5. Implement proper error handling and validation
6. Write comprehensive tests
7. Document the API and provide setup instructions

Technical Expectations:
- Use Python with FastAPI framework
- PostgreSQL for persistent storage
- Proper project structure and code organization
- Async operations where appropriate
- Type hints and data validation
- Unit and integration tests
- Clear README with setup instructions
- API documentation (OpenAPI/Swagger)

Evaluation Criteria:
- Code quality and structure
- API design
- Error handling
- Testing coverage
- Documentation quality
- Technical implementation
"""

        cv_rubric = """
CV Evaluation Criteria (100 points total):

1. Education (20 points):
   - Relevant CS degree: 15 points
   - GPA > 3.5: 5 points

2. Experience (30 points):
   - Years of experience (5+ years): 15 points
   - Backend/API experience: 10 points
   - Senior level progression: 5 points

3. Technical Skills (25 points):
   - Python expertise: 10 points
   - FastAPI/async frameworks: 8 points
   - Database skills (PostgreSQL): 7 points

4. Projects (15 points):
   - Relevant backend projects: 10 points
   - Scale and complexity: 5 points

5. Certifications (10 points):
   - Relevant certifications: 10 points
"""

        project_rubric = """
Project Evaluation Criteria (100 points total):

1. Problem Understanding (15 points):
   - Clear problem statement: 8 points
   - Appropriate scope: 7 points

2. Solution Design (20 points):
   - Architecture quality: 10 points
   - Scalability considerations: 5 points
   - Design patterns: 5 points

3. Technical Implementation (25 points):
   - Code quality: 10 points
   - Technology choices: 8 points
   - Best practices: 7 points

4. Error Handling (10 points):
   - Comprehensive error handling: 10 points

5. Testing (15 points):
   - Test coverage: 10 points
   - Test quality: 5 points

6. Documentation (15 points):
   - README quality: 8 points
   - Code comments: 4 points
   - API documentation: 3 points
"""

        # Run evaluation
        print("\n🤖 Running LLM evaluation...")
        print("   This will make real API calls to Replicate/OpenRouter")
        print("   Expected time: 30-60 seconds\n")
        
        result = await EvaluationService.evaluate_candidate(
            cv_document_id=cv_doc.id,
            project_document_id=project_doc.id,
            job_description=job_description,
            case_study=case_study,
            cv_rubric=cv_rubric,
            project_rubric=project_rubric,
            db=db
        )
        
        # Display results
        print("\n" + "=" * 70)
        print("📊 EVALUATION RESULTS")
        print("=" * 70)
        
        print(f"\n🎯 CV Match Rate: {result.cv_match_rate}%")
        print(f"🎯 Project Score: {result.project_score}%")
        print(f"🎯 Recommendation: {result.recommendation}")
        
        print(f"\n💰 Cost: ${result.total_cost:.4f}")
        print(f"⏱️  Processing Time: {result.processing_time_seconds:.1f}s")
        print(f"🔢 Total Tokens: {result.total_tokens_used}")
        
        print("\n📝 CV Feedback:")
        print("-" * 70)
        print(result.cv_feedback)
        
        print("\n📝 Project Feedback:")
        print("-" * 70)
        print(result.project_feedback)
        
        print("\n📝 Overall Summary:")
        print("-" * 70)
        print(result.overall_summary)
        
        print("\n📈 CV Parameter Scores:")
        for param, data in (result.cv_parameter_scores or {}).items():
            print(f"   {param}: {data.get('score', 'N/A')}/100")
        
        print("\n📈 Project Parameter Scores:")
        for param, data in (result.project_parameter_scores or {}).items():
            print(f"   {param}: {data.get('score', 'N/A')}/100")
        
        print("\n🔍 LLM Providers Used:")
        for llm_call in (result.llm_raw_responses or []):
            stage = llm_call.get('stage', 'unknown')
            provider = llm_call.get('provider', 'unknown')
            latency = llm_call.get('latency_ms', 0)
            tokens = llm_call.get('tokens', 0)
            cost = llm_call.get('cost', 0)
            print(f"   {stage}: {provider} ({latency:.0f}ms, {tokens} tokens, ${cost:.4f})")
        
        print("\n" + "=" * 70)
        print(" LLM Evaluation Test Complete!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error during evaluation: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    print("\n  WARNING: This test will make REAL API calls to LLM providers")
    print("   and will incur costs (estimated $0.01-0.02 per test)")
    print("\n   Press Ctrl+C to cancel, or wait 5 seconds to continue...\n")
    
    import time
    try:
        for i in range(5, 0, -1):
            print(f"   Starting in {i}...", end="\r")
            time.sleep(1)
        print("\n")
        asyncio.run(test_llm_evaluation())
    except KeyboardInterrupt:
        print("\n\n  Test cancelled by user")
