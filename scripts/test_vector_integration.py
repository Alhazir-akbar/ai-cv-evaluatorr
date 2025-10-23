"""
Integration test for vector matching - end-to-end workflow.
Tests: Job Requirement creation -> CV Upload -> Vector Evaluation
"""
import sys
from pathlib import Path
import requests
import json
from io import BytesIO

sys.path.insert(0, str(Path(__file__).parent.parent))

BASE_URL = "http://localhost:8000"

print("=" * 70)
print("VECTOR MATCHING INTEGRATION TEST")
print("=" * 70)

def create_test_cv_text():
    """Create test CV content."""
    return """
    JOHN DOE
    Senior Backend Engineer
    
    PROFESSIONAL SUMMARY
    Experienced backend engineer with 6 years of Python development.
    Expert in building scalable APIs and microservices.
    
    SKILLS
    - Python, FastAPI, Django
    - PostgreSQL, MySQL, MongoDB
    - Docker, Kubernetes
    - AWS, GCP
    - Git, CI/CD
    
    EXPERIENCE
    Senior Backend Engineer - Tech Company (2020-Present)
    - Built RESTful APIs serving 1M+ requests/day
    - Optimized database queries reducing latency by 50%
    - Led team of 3 junior developers
    
    Backend Developer - Startup Inc (2018-2020)
    - Developed microservices architecture
    - Implemented CI/CD pipelines
    - Worked with PostgreSQL and Redis
    
    EDUCATION
    B.S. Computer Science - University (2014-2018)
    """

def test_api_health():
    """Test if API is running."""
    print("\n1. Testing API Health...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("   SUCCESS API is running")
            return True
        else:
            print(f"   FAILED API returned {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("   FAILED Cannot connect to API")
        print("   Please start the API server first:")
        print("   uvicorn app.main:app --reload")
        return False

def test_create_job_requirement():
    """Test creating a job requirement."""
    print("\n2. Testing Job Requirement Creation...")
    
    job_data = {
        "title": "Senior Backend Engineer",
        "description": "Looking for experienced Python backend developer with FastAPI knowledge",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "experience_level": "senior"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/job-requirements",
            json=job_data
        )
        
        if response.status_code == 201:
            result = response.json()
            job_id = result['id']
            print(f"   SUCCESS Job created: {job_id}")
            print(f"   Title: {result['title']}")
            print(f"   Has embedding: {result.get('has_embedding', False)}")
            return job_id
        else:
            print(f"   FAILED Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"   FAILED Error: {e}")
        return None

def test_list_job_requirements():
    """Test listing job requirements."""
    print("\n3. Testing List Job Requirements...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/v1/job-requirements")
        
        if response.status_code == 200:
            result = response.json()
            total = result.get('total', 0)
            print(f"   SUCCESS Found {total} job requirements")
            if result.get('items'):
                print(f"   Latest: {result['items'][0]['title']}")
            return True
        else:
            print(f"   FAILED Status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   FAILED Error: {e}")
        return False

def test_upload_cv():
    """Test uploading a CV (creates a simple text file as PDF)."""
    print("\n4. Testing CV Upload...")
    
    # Create a simple text file (in real scenario, use actual PDF)
    cv_content = create_test_cv_text()
    
    try:
        # For testing, we'll create a dummy file
        files = {
            'file': ('test_cv.txt', cv_content.encode(), 'text/plain')
        }
        
        # Note: This might fail if API strictly checks for PDF
        # In production, use actual PDF file
        response = requests.post(
            f"{BASE_URL}/api/v1/upload/cv",
            files=files
        )
        
        # If text files are not allowed, skip this test
        if response.status_code in [400, 422]:
            print("   SKIPPED CV upload requires actual PDF file")
            print("   Create a test PDF and run manual test")
            return None
        
        if response.status_code == 200:
            result = response.json()
            doc_id = result['document_id']
            print(f"   SUCCESS CV uploaded: {doc_id}")
            return doc_id
        else:
            print(f"   FAILED Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"   FAILED Error: {e}")
        return None

def test_vector_evaluation(job_req_id, cv_doc_id):
    """Test vector similarity evaluation."""
    print("\n5. Testing Vector Evaluation...")
    
    if not job_req_id or not cv_doc_id:
        print("   SKIPPED Missing job_requirement_id or cv_document_id")
        return False
    
    eval_data = {
        "job_requirement_id": job_req_id,
        "cv_document_id": cv_doc_id
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/evaluate/vector",
            json=eval_data
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   SUCCESS Evaluation completed")
            print(f"   Similarity Score: {result.get('cv_match_rate', 0):.1f}%")
            print(f"   Skills Match: {(result.get('skills_match_score', 0) * 100):.1f}%")
            print(f"   Recommendation: {result.get('recommendation', 'N/A')}")
            print(f"   Processing Time: {result.get('processing_time_seconds', 0):.2f}s")
            print(f"   Cost: ${result.get('total_cost', 0):.2f}")
            return True
        else:
            print(f"   FAILED Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"   FAILED Error: {e}")
        return False

def test_backend_services():
    """Test backend services without API (if available)."""
    print("\n6. Testing Backend Services (Direct)...")
    
    try:
        from app.services.embedding_service import embedding_service
        
        # Test embedding generation
        text = "Python backend developer with FastAPI experience"
        embedding = embedding_service.generate_embedding(text)
        
        print(f"   SUCCESS Embedding generated (dim={len(embedding)})")
        return True
        
    except Exception as e:
        print(f"   FAILED Error: {e}")
        return False

# Run all tests
def main():
    print("\nStarting integration tests...")
    print("Make sure the API server is running on http://localhost:8000\n")
    
    results = {
        "api_health": False,
        "create_job": False,
        "list_jobs": False,
        "upload_cv": False,
        "vector_eval": False,
        "backend_services": False
    }
    
    # Test 1: API Health
    results["api_health"] = test_api_health()
    if not results["api_health"]:
        print("\nCannot proceed - API is not running")
        return
    
    # Test 2: Create Job Requirement
    job_id = test_create_job_requirement()
    results["create_job"] = job_id is not None
    
    # Test 3: List Job Requirements
    results["list_jobs"] = test_list_job_requirements()
    
    # Test 4: Upload CV
    cv_id = test_upload_cv()
    results["upload_cv"] = cv_id is not None
    
    # Test 5: Vector Evaluation
    if job_id and cv_id:
        results["vector_eval"] = test_vector_evaluation(job_id, cv_id)
    
    # Test 6: Backend Services
    results["backend_services"] = test_backend_services()
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"  {test:<20} [{status}]")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\nALL TESTS PASSED")
    elif passed > total / 2:
        print("\nMOST TESTS PASSED - Some features may need database")
    else:
        print("\nMANY TESTS FAILED - Check configuration")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()
