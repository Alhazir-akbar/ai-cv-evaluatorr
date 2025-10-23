#!/usr/bin/env python3
"""Simple evaluation test - creates job and monitors it."""
import requests
import time
import json

BASE_URL = "http://localhost:8000/api/v1"

print("=" * 60)
print("🧪 SIMPLE EVALUATION TEST")
print("=" * 60)

# Get latest CV and Project
print("\n📋 Getting existing documents...")
docs = requests.get(f"{BASE_URL}/documents").json()
cv_docs = [d for d in docs if d['document_type'] == 'cv']
project_docs = [d for d in docs if d['document_type'] == 'project']

if not cv_docs:
    print("❌ No CV documents found. Upload one first!")
    exit(1)
    
if not project_docs:
    print("❌ No project documents found. Upload one first!")
    exit(1)

cv_id = cv_docs[0]['id']
project_id = project_docs[0]['id']

print(f" Using CV: {cv_id[:16]}...")
print(f" Using Project: {project_id[:16]}...")

# Create evaluation job
print("\n⚙️  Creating evaluation job...")
payload = {
    "cv_document_id": cv_id,
    "project_document_id": project_id
}

response = requests.post(f"{BASE_URL}/evaluate", json=payload)

if response.status_code != 202:
    print(f"❌ Failed to create job: {response.status_code}")
    print(response.text)
    exit(1)

job_data = response.json()
job_id = job_data['job_id']
print(f" Job created: {job_id}")
print(f"   Status: {job_data['status']}")

# Monitor job
print("\n📊 Monitoring job (max 90s)...")
print("-" * 60)

for i in range(90):
    time.sleep(1)
    
    status_resp = requests.get(f"{BASE_URL}/evaluate/{job_id}/status")
    if status_resp.status_code != 200:
        print(f"❌ Status check failed: {status_resp.status_code}")
        break
    
    status_data = status_resp.json()
    status = status_data['status']
    progress = status_data.get('progress_percentage', 0)
    stage = status_data.get('current_stage') or 'none'
    
    # Print every 5 seconds or on status change
    if i % 5 == 0 or status in ['completed', 'failed', 'processing']:
        print(f"[{i+1:2d}s] Status: {status:12s} | Stage: {stage:20s} | Progress: {progress:5.1f}%")
    
    if status == 'completed':
        print("\n JOB COMPLETED!")
        print("-" * 60)
        
        # Get results
        result_resp = requests.get(f"{BASE_URL}/evaluate/{job_id}/result")
        if result_resp.status_code == 200:
            result = result_resp.json()
            
            print("\n📊 EVALUATION RESULTS:")
            print("=" * 60)
            print(f"CV Match Rate:    {result.get('cv_match_rate', 'N/A')}%")
            print(f"Project Score:    {result.get('project_score', 'N/A')}%")
            print(f"Recommendation:   {result.get('recommendation', 'N/A')}")
            print(f"\nCost:             ${result.get('total_cost', 0):.4f}")
            print(f"Processing Time:  {result.get('processing_time_seconds', 0):.1f}s")
            print(f"Total Tokens:     {result.get('total_tokens_used', 0):,}")
            
            print("\n📝 CV Feedback (preview):")
            print("-" * 60)
            feedback = result.get('cv_feedback', 'N/A')
            print(feedback[:300] + "..." if len(feedback) > 300 else feedback)
            
            print("\n📝 Overall Summary (preview):")
            print("-" * 60)
            summary = result.get('overall_summary', 'N/A')
            print(summary[:300] + "..." if len(summary) > 300 else summary)
            
            print("\n" + "=" * 60)
            print(" TEST SUCCESSFUL!")
            print("=" * 60)
        else:
            print(f"❌ Failed to get results: {result_resp.status_code}")
            print(result_resp.text)
        
        exit(0)
    
    elif status == 'failed':
        error = status_data.get('error_message', 'Unknown error')
        print(f"\n❌ JOB FAILED!")
        print(f"Error: {error}")
        exit(1)

print("\n  Timeout after 90s")
print("Job is still pending. Check if Celery worker is running:")
print("  ps aux | grep celery")
