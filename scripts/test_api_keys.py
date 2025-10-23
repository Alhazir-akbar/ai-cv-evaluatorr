"""
Test API keys for Replicate and OpenRouter.
Verifies that both LLM providers are accessible.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("=" * 60)
print("Testing LLM Provider API Keys")
print("=" * 60)

# Test Replicate
print("\n1️⃣  Testing Replicate...")
replicate_token = os.getenv("REPLICATE_API_TOKEN")
if replicate_token:
    print(f"   Token found: {replicate_token[:15]}...{replicate_token[-5:]}")
    try:
        import requests
        # Test with account endpoint instead of specific model
        response = requests.get(
            "https://api.replicate.com/v1/account",
            headers={"Authorization": f"Token {replicate_token}"},
            timeout=10
        )
        if response.status_code == 200:
            print("    Replicate API key is VALID!")
            account = response.json()
            print(f"   Account: {account.get('username', 'N/A')}")
        else:
            print(f"   ❌ Replicate API returned status {response.status_code}")
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"     Could not test Replicate: {e}")
else:
    print("   ❌ REPLICATE_API_TOKEN not found in .env")

# Test OpenRouter
print("\n2️⃣  Testing OpenRouter...")
openrouter_key = os.getenv("OPENROUTER_API_KEY")
if openrouter_key:
    print(f"   Key found: {openrouter_key[:20]}...{openrouter_key[-5:]}")
    try:
        import requests
        response = requests.get(
            "https://openrouter.ai/api/v1/models",
            headers={"Authorization": f"Bearer {openrouter_key}"},
            timeout=10
        )
        if response.status_code == 200:
            print("    OpenRouter API key is VALID!")
            models = response.json().get("data", [])
            llama_models = [m for m in models if "llama" in m.get("id", "").lower()]
            print(f"   Found {len(llama_models)} Llama models available")
        else:
            print(f"   ❌ OpenRouter API returned status {response.status_code}")
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"     Could not test OpenRouter: {e}")
else:
    print("   ❌ OPENROUTER_API_KEY not found in .env")

print("\n" + "=" * 60)
print(" API Key Test Complete!")
print("=" * 60)
