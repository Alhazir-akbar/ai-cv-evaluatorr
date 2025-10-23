"""
Test Vector Evaluation Response Format
Verify that API returns all required fields for frontend display
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json

print("=" * 70)
print("🧪 TESTING VECTOR EVALUATION RESPONSE FORMAT")
print("=" * 70)

# Test schema
print("\n1. Testing Response Schema...")
try:
    from app.schemas.evaluation import EvaluationResultResponse
    
    # Check if schema has required fields
    required_fields = [
        'similarity_score',
        'skills_match_score',
        'experience_match_score',
        'matched_keywords',
        'missing_requirements'
    ]
    
    schema_fields = EvaluationResultResponse.model_fields.keys()
    
    for field in required_fields:
        if field in schema_fields:
            print(f"    Schema has '{field}' field")
        else:
            print(f"   ❌ Schema missing '{field}' field")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test with mock data
print("\n2. Testing Response Object Creation...")
try:
    from datetime import datetime
    
    # Create a mock response
    response_data = {
        "job_id": "test-123",
        "status": "completed",
        "cv_match_rate": 78.79,
        "cv_feedback": "Good match",
        "recommendation": "strong_match",
        # Vector fields
        "similarity_score": 0.7879,
        "skills_match_score": 1.0,
        "experience_match_score": 0.8,
        "matched_keywords": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "AWS"],
        "missing_requirements": [],
        # Metadata
        "total_tokens_used": 0,
        "total_cost": 0.0,
        "processing_time_seconds": 0.43,
        "created_at": datetime.utcnow(),
        "completed_at": datetime.utcnow()
    }
    
    response = EvaluationResultResponse(**response_data)
    
    print(f"    Response object created successfully")
    print(f"    similarity_score: {response.similarity_score}")
    print(f"    skills_match_score: {response.skills_match_score}")
    print(f"    matched_keywords: {response.matched_keywords}")
    print(f"    missing_requirements: {response.missing_requirements}")
    
    # Convert to dict (simulating JSON response)
    response_dict = response.model_dump()
    
    # Check if all fields present
    print(f"\n   📦 Response JSON includes:")
    print(f"      - similarity_score: {response_dict.get('similarity_score')}")
    print(f"      - skills_match_score: {response_dict.get('skills_match_score')}")
    print(f"      - matched_keywords: {len(response_dict.get('matched_keywords', []))} skills")
    print(f"      - missing_requirements: {len(response_dict.get('missing_requirements', []))} missing")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test full evaluation flow
print("\n3. Testing Full Evaluation Flow...")
try:
    from app.db.database import SessionLocal
    from app.services.job_requirement_service import job_requirement_service
    from app.services.vector_evaluation_service import vector_evaluation_service
    from app.schemas.job_requirement import JobRequirementCreate
    from app.document.pdf_parser import PDFParser
    from app.db.models import Document
    import uuid
    from datetime import datetime
    
    db = SessionLocal()
    
    # 1. Create job requirement
    print("   Creating job requirement...")
    job_data = JobRequirementCreate(
        title="Senior Backend Engineer",
        description="Python developer with FastAPI, PostgreSQL, Docker expertise",
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "AWS"],
        experience_level="senior"
    )
    
    job_req = job_requirement_service.create_job_requirement(job_data, db)
    print(f"    Job created: {job_req.id}")
    
    # 2. Load CV
    print("   Loading CV document...")
    pdf_path = "static/pdf/Resume_Alhazirakbar Oktober_2025_ID.pdf"
    result = PDFParser.extract_text(pdf_path)
    text = result.get('text_content', '')
    
    cv_doc = Document(
        id=f"doc_cv_{uuid.uuid4().hex[:8]}",
        filename="Resume_Test.pdf",
        original_filename="Resume_Alhazirakbar Oktober_2025_ID.pdf",
        file_path=pdf_path,
        file_size=len(text),
        document_type="cv",
        mime_type="application/pdf",
        text_content=text,
        page_count=1,
        created_at=datetime.utcnow()
    )
    db.add(cv_doc)
    db.commit()
    db.refresh(cv_doc)
    print(f"    CV loaded: {cv_doc.id}")
    
    # 3. Evaluate
    print("   Running vector evaluation...")
    eval_result = vector_evaluation_service.evaluate_cv_similarity(
        job_requirement_id=job_req.id,
        cv_document_id=cv_doc.id,
        db=db,
        job_id=f"test_job_{uuid.uuid4().hex[:8]}"
    )
    
    print(f"\n   📊 EVALUATION RESULT:")
    print(f"   ═══════════════════════════════════════")
    print(f"    similarity_score: {eval_result.get('similarity_score', 0):.4f}")
    print(f"    skills_match_score: {eval_result.get('skills_match_score', 0):.4f}")
    print(f"    experience_match_score: {eval_result.get('experience_match_score', 0):.4f}")
    print(f"    matched_keywords: {eval_result.get('matched_keywords', [])}")
    print(f"    missing_requirements: {eval_result.get('missing_requirements', [])}")
    print(f"    recommendation: {eval_result.get('recommendation')}")
    
    # 4. Simulate API response
    print(f"\n   🌐 SIMULATED API RESPONSE:")
    api_response = {
        "job_id": "test-123",
        "status": "completed",
        "cv_match_rate": eval_result.get('cv_match_rate'),
        "recommendation": eval_result.get('recommendation'),
        "similarity_score": eval_result.get('similarity_score'),
        "skills_match_score": eval_result.get('skills_match_score'),
        "experience_match_score": eval_result.get('experience_match_score'),
        "matched_keywords": eval_result.get('matched_keywords'),
        "missing_requirements": eval_result.get('missing_requirements'),
        "processing_time_seconds": eval_result.get('processing_time_seconds'),
        "total_cost": 0.0,
        "total_tokens_used": 0
    }
    
    print(json.dumps(api_response, indent=2, default=str))
    
    # Cleanup
    db.delete(cv_doc)
    db.delete(job_req)
    db.commit()
    db.close()
    
    print(f"\n    Full flow test completed successfully")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()
    if 'db' in locals():
        db.rollback()
        db.close()

print("\n" + "=" * 70)
print(" TESTING COMPLETE")
print("=" * 70)
print("\nNOTE: If all tests passed, the API now returns proper data for frontend!")
print("Frontend should now display:")
print("  - Overall Similarity: XX% (not 0%)")
print("  - Skills Match: XX% (not 0%)")
print("  - Matched Skills: [badges with skill names]")
print("  - Missing Requirements: [badges with missing skills]")
