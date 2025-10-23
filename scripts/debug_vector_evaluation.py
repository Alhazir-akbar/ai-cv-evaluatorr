"""
Debug Vector Evaluation - Test with real PDF
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("🔍 DEBUG VECTOR EVALUATION")
print("=" * 70)

# Test 1: Load and parse PDF
print("\n1. Testing PDF Parsing...")
text = ""
try:
    from app.document.pdf_parser import PDFParser
    
    pdf_path = "static/pdf/Resume_Alhazirakbar Oktober_2025_ID.pdf"
    
    result = PDFParser.extract_text(pdf_path)
    text = result.get('text_content', '')
    
    print(f"    PDF parsed successfully")
    print(f"   📄 Text length: {len(text)} characters")
    print(f"   📄 Page count: {result.get('page_count', 0)}")
    print(f"   📝 First 300 chars:\n   {text[:300]}...")
    print(f"\n   📝 Contains 'Python': {'Python' in text or 'python' in text.lower()}")
    print(f"   📝 Contains 'FastAPI': {'FastAPI' in text or 'fastapi' in text.lower()}")
    print(f"   📝 Contains 'JavaScript': {'JavaScript' in text or 'javascript' in text.lower()}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Generate embeddings
print("\n2. Testing Embedding Generation...")
try:
    from app.services.embedding_service import embedding_service
    
    # Test with job description
    job_text = "Senior Backend Engineer with Python, FastAPI, PostgreSQL experience"
    job_embedding = embedding_service.generate_embedding(job_text)
    
    print(f"    Job embedding generated: {len(job_embedding)} dimensions")
    
    # Test with CV text
    cv_embedding = embedding_service.generate_embedding(text[:1000])  # First 1000 chars
    
    print(f"    CV embedding generated: {len(cv_embedding)} dimensions")
    
    # Calculate similarity
    similarity = embedding_service.calculate_cosine_similarity(job_embedding, cv_embedding)
    
    print(f"    Similarity calculated: {similarity:.4f} ({similarity*100:.1f}%)")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Skills matching
print("\n3. Testing Skills Matching...")
try:
    from app.services.vector_evaluation_service import vector_evaluation_service
    
    required_skills = ["Python", "FastAPI", "PostgreSQL", "Docker"]
    
    score, matched, missing = vector_evaluation_service._calculate_skills_match(
        required_skills, text
    )
    
    print(f"    Skills match score: {score*100:.1f}%")
    print(f"    Matched skills: {matched}")
    print(f"     Missing skills: {missing}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Create job requirement and test full flow
print("\n4. Testing Full Evaluation Flow...")
try:
    from app.db.database import SessionLocal
    from app.services.job_requirement_service import job_requirement_service
    from app.services.vector_evaluation_service import vector_evaluation_service
    from app.db.models import Document
    import uuid
    from datetime import datetime
    
    db = SessionLocal()
    
    # Create test job requirement
    print("   Creating test job requirement...")
    from app.schemas.job_requirement import JobRequirementCreate
    
    job_data = JobRequirementCreate(
        title="Senior Backend Engineer",
        description="Experienced Python developer with FastAPI, PostgreSQL, Docker expertise",
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
        experience_level="senior"
    )
    
    job_req = job_requirement_service.create_job_requirement(job_data, db)
    print(f"    Job requirement created: {job_req.id}")
    print(f"    Has embedding: {job_req.embedding_json is not None}")
    
    # Create test CV document
    print("   Creating test CV document...")
    cv_doc = Document(
        id=f"doc_cv_{uuid.uuid4().hex[:8]}",
        filename="Resume_Alhazirakbar.pdf",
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
    
    print(f"    CV document created: {cv_doc.id}")
    print(f"    Text length: {len(cv_doc.text_content)} chars")
    
    # Test evaluation
    print("   Running vector evaluation...")
    result = vector_evaluation_service.evaluate_cv_similarity(
        job_requirement_id=job_req.id,
        cv_document_id=cv_doc.id,
        db=db,
        job_id=f"test_job_{uuid.uuid4().hex[:8]}"
    )
    
    print(f"\n   📊 EVALUATION RESULTS:")
    print(f"   ═══════════════════════════════════════")
    print(f"   Overall Match: {result['cv_match_rate']:.1f}%")
    print(f"   Similarity Score: {result['similarity_score']:.4f} ({result['similarity_score']*100:.1f}%)")
    print(f"   Skills Match: {result['skills_match_score']:.4f} ({result['skills_match_score']*100:.1f}%)")
    print(f"   Experience Match: {result['experience_match_score']:.4f} ({result['experience_match_score']*100:.1f}%)")
    print(f"   Matched Keywords: {result['matched_keywords'][:10]}")
    print(f"   Missing Requirements: {result['missing_requirements']}")
    print(f"   Recommendation: {result['recommendation']}")
    print(f"   Processing Time: {result['processing_time_seconds']:.2f}s")
    
    # Cleanup
    db.delete(cv_doc)
    db.delete(job_req)
    db.commit()
    db.close()
    
    print(f"\n    Test completed successfully")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()
    if 'db' in locals():
        db.rollback()
        db.close()

print("\n" + "=" * 70)
print("DEBUG COMPLETE")
print("=" * 70)
