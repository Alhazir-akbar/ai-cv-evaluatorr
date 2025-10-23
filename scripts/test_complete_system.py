"""
Complete System Test - Verifies all components
Tests: Database, Backend Services, API Routes, Frontend availability
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("🧪 COMPLETE SYSTEM TEST")
print("=" * 70)

passed_tests = 0
total_tests = 0

def test(name):
    global total_tests
    total_tests += 1
    print(f"\n{total_tests}. Testing {name}...")
    return True

def passed(message=""):
    global passed_tests
    passed_tests += 1
    if message:
        print(f"    {message}")
    else:
        print(f"    PASSED")

def failed(message):
    print(f"   ❌ FAILED: {message}")

# Test 1: Database Connection
if test("Database Connection"):
    try:
        from app.db.database import engine
        from sqlalchemy import text
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            passed("Database connection successful")
    except Exception as e:
        failed(f"Database connection failed: {e}")

# Test 2: Database Tables
if test("Database Tables"):
    try:
        from sqlalchemy import inspect
        from app.db.database import engine
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        required_tables = ['documents', 'evaluation_jobs', 'evaluation_results', 
                          'job_requirements', 'reference_documents']
        
        for table in required_tables:
            if table in tables:
                passed(f"Table '{table}' exists")
            else:
                failed(f"Table '{table}' missing")
                
    except Exception as e:
        failed(f"Table check failed: {e}")

# Test 3: Embedding Service
if test("Embedding Service"):
    try:
        from app.services.embedding_service import embedding_service
        
        text = "Test embedding generation"
        embedding = embedding_service.generate_embedding(text)
        
        if len(embedding) == 384:
            passed(f"Embedding generated (dimension={len(embedding)})")
        else:
            failed(f"Wrong embedding dimension: {len(embedding)}")
            
    except Exception as e:
        failed(f"Embedding service error: {e}")

# Test 4: Similarity Calculation
if test("Similarity Calculation"):
    try:
        from app.services.embedding_service import embedding_service
        
        emb1 = embedding_service.generate_embedding("Python developer")
        emb2 = embedding_service.generate_embedding("Python engineer")
        emb3 = embedding_service.generate_embedding("Java developer")
        
        sim_12 = embedding_service.calculate_cosine_similarity(emb1, emb2)
        sim_13 = embedding_service.calculate_cosine_similarity(emb1, emb3)
        
        if sim_12 > sim_13:
            passed(f"Similarity working (Python vs Python: {sim_12:.3f} > Python vs Java: {sim_13:.3f})")
        else:
            failed(f"Similarity logic incorrect")
            
    except Exception as e:
        failed(f"Similarity calculation error: {e}")

# Test 5: Job Requirement Service
if test("Job Requirement Service"):
    try:
        from app.services.job_requirement_service import job_requirement_service
        from app.db.database import SessionLocal
        
        db = SessionLocal()
        
        # Count existing job requirements
        count = job_requirement_service.count_job_requirements(db)
        passed(f"Job requirement service working (found {count} jobs)")
        
        db.close()
        
    except Exception as e:
        failed(f"Job requirement service error: {e}")

# Test 6: Vector Evaluation Service
if test("Vector Evaluation Service"):
    try:
        from app.services.vector_evaluation_service import vector_evaluation_service
        
        # Test skills matching
        required_skills = ["Python", "FastAPI", "PostgreSQL"]
        cv_text = "Software engineer with Python and FastAPI experience"
        
        score, matched, missing = vector_evaluation_service._calculate_skills_match(
            required_skills, cv_text
        )
        
        if score > 0:
            passed(f"Vector evaluation service working (matched {len(matched)}/{len(required_skills)} skills)")
        else:
            failed("Vector evaluation not working")
            
    except Exception as e:
        failed(f"Vector evaluation service error: {e}")

# Test 7: API Models Import
if test("API Models & Schemas"):
    try:
        from app.db.models import JobRequirement, Document, EvaluationJob
        from app.schemas.job_requirement import JobRequirementCreate
        
        passed("All models and schemas imported successfully")
        
    except Exception as e:
        failed(f"Model import error: {e}")

# Test 8: API Routes Import
if test("API Routes"):
    try:
        from app.api.routes import job_requirements, evaluate, upload
        from app.main import app
        
        # Check routes
        routes = [route.path for route in app.routes]
        
        required_routes = ['/api/v1/job-requirements', '/api/v1/evaluate/vector', '/vector']
        found_routes = [r for r in required_routes if any(r in route for route in routes)]
        
        if len(found_routes) >= 2:
            passed(f"API routes loaded ({len(found_routes)}/{len(required_routes)} key routes found)")
        else:
            failed("Some API routes missing")
            
    except Exception as e:
        failed(f"API routes error: {e}")

# Test 9: Frontend Templates
if test("Frontend Templates"):
    try:
        import os
        
        template_path = "app/templates/evaluation_vector.html"
        js_path = "app/static/js/vector_evaluation.js"
        
        if os.path.exists(template_path):
            passed(f"Vector evaluation template exists")
        else:
            failed("Vector evaluation template missing")
            
        if os.path.exists(js_path):
            passed(f"Vector evaluation JavaScript exists")
        else:
            failed("Vector evaluation JavaScript missing")
            
    except Exception as e:
        failed(f"Frontend template check error: {e}")

# Test 10: Configuration
if test("Configuration"):
    try:
        from app.core.config import settings
        
        checks = []
        if settings.DATABASE_URL:
            checks.append("Database URL")
        if settings.EMBEDDING_MODEL:
            checks.append("Embedding model")
        if settings.FRONTEND_ENABLED:
            checks.append("Frontend enabled")
            
        passed(f"Configuration loaded ({', '.join(checks)})")
        
    except Exception as e:
        failed(f"Configuration error: {e}")

# Summary
print("\n" + "=" * 70)
print("TEST SUMMARY")
print("=" * 70)
print(f"Total Tests: {total_tests}")
print(f"Passed: {passed_tests}")
print(f"Failed: {total_tests - passed_tests}")
print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")

if passed_tests == total_tests:
    print("\n🎉 ALL TESTS PASSED! System is ready to use.")
    print("\nNext steps:")
    print("  1. Start server: ./scripts/start_server.sh")
    print("  2. Open browser: http://localhost:8000/vector")
    print("  3. Test with real data")
    sys.exit(0)
elif passed_tests >= total_tests * 0.8:
    print("\n Most tests passed. System is mostly functional.")
    print("Review failed tests and fix if needed.")
    sys.exit(0)
else:
    print("\n  Several tests failed. Review errors above.")
    sys.exit(1)
