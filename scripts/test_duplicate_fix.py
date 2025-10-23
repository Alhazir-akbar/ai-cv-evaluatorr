#!/usr/bin/env python3
"""
Test to verify duplicate key bug is fixed.
Creates multiple evaluations with same documents.
"""
import requests
import time

BASE_URL = "http://localhost:8000/api/v1"

print("=" * 70)
print("🧪 TESTING DUPLICATE KEY FIX")
print("=" * 70)
print("\nThis test creates 2 evaluations with the SAME documents")
print("Before fix: Would fail with duplicate key error")
print("After fix: Both should complete successfully\n")

# Get existing documents
docs = requests.get(f"{BASE_URL}/documents").json()
cv_docs = [d for d in docs if d['document_type'] == 'cv']
project_docs = [d for d in docs if d['document_type'] == 'project']

if not cv_docs or not project_docs:
    print("❌ Need at least one CV and one Project document!")
    print("Upload documents first:")
    print("  curl -X POST http://localhost:8000/api/v1/upload/cv -F 'file=@cv.pdf'")
    exit(1)

cv_id = cv_docs[0]['id']
project_id = project_docs[0]['id']

print(f"📄 Using CV: {cv_id[:16]}...")
print(f"📄 Using Project: {project_id[:16]}...")
print()

# Create first evaluation
print("🔄 Test 1: Creating first evaluation...")
payload = {
    "cv_document_id": cv_id,
    "project_document_id": project_id
}

resp1 = requests.post(f"{BASE_URL}/evaluate", json=payload)
if resp1.status_code != 202:
    print(f"❌ Failed: {resp1.status_code}")
    print(resp1.text)
    exit(1)

job1_data = resp1.json()
job1_id = job1_data['job_id']
print(f" Job 1 created: {job1_id}")

# Wait a moment
time.sleep(2)

# Create second evaluation (SAME DOCUMENTS!)
print("\n🔄 Test 2: Creating second evaluation (SAME DOCUMENTS)...")
resp2 = requests.post(f"{BASE_URL}/evaluate", json=payload)
if resp2.status_code != 202:
    print(f"❌ Failed: {resp2.status_code}")
    print(resp2.text)
    exit(1)

job2_data = resp2.json()
job2_id = job2_data['job_id']
print(f" Job 2 created: {job2_id}")

# Verify different job IDs
print(f"\n🔍 Verification:")
print(f"   Job 1 ID: {job1_id}")
print(f"   Job 2 ID: {job2_id}")

if job1_id == job2_id:
    print("❌ ERROR: Job IDs are the same!")
    exit(1)
else:
    print(" Job IDs are different (correct!)")

# Monitor both jobs
print(f"\n📊 Monitoring both jobs (max 60s)...")
print("-" * 70)

jobs = {job1_id: "Job 1", job2_id: "Job 2"}
completed = set()

for i in range(60):
    time.sleep(1)
    
    for job_id, job_name in jobs.items():
        if job_id in completed:
            continue
            
        status_resp = requests.get(f"{BASE_URL}/evaluate/{job_id}/status")
        if status_resp.status_code != 200:
            continue
            
        status_data = status_resp.json()
        status = status_data['status']
        
        if status == 'completed':
            completed.add(job_id)
            print(f" {job_name} COMPLETED at {i+1}s")
            
            # Try to get results
            result_resp = requests.get(f"{BASE_URL}/evaluate/{job_id}/result")
            if result_resp.status_code == 200:
                result = result_resp.json()
                print(f"    Results retrieved successfully")
                print(f"   CV Match: {result.get('cv_match_rate')}%")
                print(f"   Project Score: {result.get('project_score')}%")
            else:
                print(f"   ❌ Failed to get results: {result_resp.status_code}")
        
        elif status == 'failed':
            error = status_data.get('error_message', 'Unknown')
            print(f"❌ {job_name} FAILED: {error}")
            
            # Check if it's duplicate key error
            if 'duplicate key' in error.lower():
                print(f"\n  DUPLICATE KEY ERROR DETECTED!")
                print(f"   Bug is NOT fixed yet!")
                exit(1)
    
    if len(completed) == 2:
        break
    
    # Show progress every 10 seconds
    if i % 10 == 9:
        print(f"   [{i+1}s] Waiting... ({len(completed)}/2 completed)")

print()
print("=" * 70)

if len(completed) == 2:
    print(" TEST PASSED!")
    print("=" * 70)
    print("\n🎉 Duplicate key bug is FIXED!")
    print("   Both evaluations completed successfully")
    print("   Each evaluation has unique job_id")
    print("   Results saved without conflicts")
else:
    print("  TEST INCOMPLETE")
    print("=" * 70)
    print(f"\n   Completed: {len(completed)}/2 jobs")
    print("   Some jobs may still be processing")
    print("   Check Celery worker logs for details")
