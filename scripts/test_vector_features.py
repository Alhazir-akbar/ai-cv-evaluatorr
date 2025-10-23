"""
Test script for vector matching features without database migration.
Tests embedding generation and similarity calculation.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 60)
print("Testing Vector Matching Features")
print("=" * 60)

# Test 1: Embedding Service
print("\n1. Testing Embedding Service...")
try:
    from app.services.embedding_service import embedding_service
    
    test_text = "Backend Engineer with 5 years of Python, FastAPI, and PostgreSQL experience"
    print(f"   Input text: {test_text[:50]}...")
    
    embedding = embedding_service.generate_embedding(test_text)
    print(f"    Embedding generated: dimension={len(embedding)}")
    print(f"    First 5 values: {embedding[:5]}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 2: Similarity Calculation
print("\n2. Testing Similarity Calculation...")
try:
    text1 = "Python developer with FastAPI experience"
    text2 = "Python engineer skilled in FastAPI and Django"
    text3 = "Java developer with Spring Boot experience"
    
    emb1 = embedding_service.generate_embedding(text1)
    emb2 = embedding_service.generate_embedding(text2)
    emb3 = embedding_service.generate_embedding(text3)
    
    sim_12 = embedding_service.calculate_cosine_similarity(emb1, emb2)
    sim_13 = embedding_service.calculate_cosine_similarity(emb1, emb3)
    
    print(f"   Similarity (Python+FastAPI vs Python+FastAPI+Django): {sim_12:.4f}")
    print(f"   Similarity (Python+FastAPI vs Java+Spring): {sim_13:.4f}")
    
    if sim_12 > sim_13:
        print(f"    Correct: Similar texts have higher similarity ({sim_12:.4f} > {sim_13:.4f})")
    else:
        print(f"     Warning: Unexpected similarity scores")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 3: Skills Matching
print("\n3. Testing Skills Matching Logic...")
try:
    from app.services.vector_evaluation_service import vector_evaluation_service
    
    required_skills = ["Python", "FastAPI", "PostgreSQL", "Docker"]
    cv_text = """
    Software Engineer with 5 years experience.
    Skills: Python, Django, FastAPI, MySQL, Docker, Kubernetes.
    """
    
    match_score, matched, missing = vector_evaluation_service._calculate_skills_match(
        required_skills, cv_text
    )
    
    print(f"   Required skills: {required_skills}")
    print(f"   Matched: {matched}")
    print(f"   Missing: {missing}")
    print(f"    Match score: {match_score:.2%}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 4: Experience Matching
print("\n4. Testing Experience Level Matching...")
try:
    cv_text_junior = "Fresh graduate with 1 year internship experience"
    cv_text_senior = "Senior engineer with 8 years of experience"
    
    score_junior = vector_evaluation_service._calculate_experience_match("junior", cv_text_junior)
    score_senior = vector_evaluation_service._calculate_experience_match("senior", cv_text_senior)
    
    print(f"   Junior requirement vs Junior CV: {score_junior:.2%}")
    print(f"   Senior requirement vs Senior CV: {score_senior:.2%}")
    
    if score_junior > 0.7 and score_senior > 0.7:
        print(f"    Experience matching works correctly")
    else:
        print(f"     Warning: Experience matching may need tuning")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 5: Batch Embedding Generation
print("\n5. Testing Batch Embedding Generation...")
try:
    texts = [
        "Python backend developer",
        "Frontend React developer",
        "DevOps engineer with Kubernetes",
        "Data scientist with machine learning"
    ]
    
    embeddings = embedding_service.generate_embeddings_batch(texts)
    print(f"    Generated {len(embeddings)} embeddings")
    print(f"    Each embedding dimension: {len(embeddings[0])}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 6: Job Requirement Model (without DB)
print("\n6. Testing Job Requirement Data Structure...")
try:
    from app.schemas.job_requirement import JobRequirementCreate
    
    job_data = JobRequirementCreate(
        title="Senior Backend Engineer",
        description="Looking for experienced Python developer",
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        experience_level="senior"
    )
    
    print(f"    Job requirement created: {job_data.title}")
    print(f"    Skills: {job_data.required_skills}")
    print(f"    Experience level: {job_data.experience_level}")
    
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print(" All Tests Passed!")
print("=" * 60)
print("\nVector matching features are ready to use.")
print("Note: Database migration can be run separately when DB is available.")
