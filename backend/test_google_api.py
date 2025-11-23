import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

print("=" * 80)
print("🔍 GOOGLE GEMINI API DIAGNOSTIC TEST")
print("=" * 80)
print()

# Test 1: Check if API key exists
print("1️⃣ Testing API Key Configuration...")
if not GOOGLE_API_KEY:
    print("❌ ERROR: GOOGLE_API_KEY not found in .env file")
    exit(1)
else:
    print(f"✅ API Key found: {GOOGLE_API_KEY[:20]}...{GOOGLE_API_KEY[-10:]}")
    print()

# Configure API
genai.configure(api_key=GOOGLE_API_KEY)

# Test 2: List available models
print("2️⃣ Testing API Connection - Listing Available Models...")
try:
    models = genai.list_models()
    available_models = []
    
    for model in models:
        available_models.append(model.name)
    
    print(f"✅ API Connection Successful! Found {len(available_models)} models")
    print("\n📋 Available Models:")
    for model_name in available_models:
        print(f"   - {model_name}")
    print()
except Exception as e:
    print(f"❌ ERROR: Failed to connect to API")
    print(f"   Error: {str(e)}")
    print()
    exit(1)

# Test 3: Check embedding models specifically
print("3️⃣ Testing Embedding Model Availability...")
embedding_models = [m for m in available_models if 'embedding' in m.lower()]
if embedding_models:
    print(f"✅ Found {len(embedding_models)} embedding model(s):")
    for model in embedding_models:
        print(f"   - {model}")
else:
    print("⚠️  WARNING: No embedding models found in available models list")
print()

# Test 4: Test embedding generation
print("4️⃣ Testing Embedding Generation...")
try:
    result = genai.embed_content(
        model="models/embedding-001",
        content="Hello, this is a test embedding",
        task_type="retrieval_document"
    )
    
    embedding = result['embedding']
    print(f"✅ Embedding Generation Successful!")
    print(f"   - Embedding dimensions: {len(embedding)}")
    print(f"   - First 5 values: {embedding[:5]}")
    print()
except Exception as e:
    print(f"❌ ERROR: Failed to generate embedding")
    print(f"   Error type: {type(e).__name__}")
    print(f"   Error message: {str(e)}")
    print()
    
    # Check if it's a quota error
    if "429" in str(e) or "quota" in str(e).lower():
        print("🚨 QUOTA ERROR DETECTED!")
        print("   This means your API key has zero quota for embeddings.")
        print()
        print("   Possible reasons:")
        print("   1. Free tier embedding quota is exhausted")
        print("   2. Billing not properly set up")
        print("   3. API key from restricted region")
        print("   4. Account-level restrictions")
        print()

# Test 5: Test LLM generation
print("5️⃣ Testing LLM (Chat) Generation...")
try:
    model = genai.GenerativeModel('gemini-2.0-flash-exp')
    response = model.generate_content("Say hello in one word")
    
    print(f"✅ LLM Generation Successful!")
    print(f"   Response: {response.text}")
    print()
except Exception as e:
    print(f"❌ ERROR: Failed to generate LLM response")
    print(f"   Error: {str(e)}")
    print()

# Test 6: Check account quotas
print("6️⃣ Checking API Usage & Quotas...")
print("   Please manually check your quota at:")
print("   🔗 https://ai.dev/usage?tab=rate-limit")
print()

print("=" * 80)
print("📊 DIAGNOSTIC SUMMARY")
print("=" * 80)
print()
print("If embedding test failed with 429/quota error:")
print("  → Your API key has ZERO embedding quota allocated")
print("  → You need to either:")
print("     1. Wait 24 hours for quota reset (if recently exhausted)")
print("     2. Upgrade to paid tier with billing")
print("     3. Switch to OpenAI (recommended)")
print()
print("If LLM test passed but embedding failed:")
print("  → Your account has quota for chat but NOT for embeddings")
print("  → This is a common issue with new Google accounts")
print("  → Embeddings have stricter limits than chat models")
print()
print("=" * 80)