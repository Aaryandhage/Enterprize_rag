#!/usr/bin/env python3
"""
Quick response time test to measure actual performance improvements.
Run this after starting the backend server to test real response times.
"""

import requests
import time
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Test configuration
BASE_URL = "http://localhost:8000"
TEST_QUERIES = [
    "What is machine learning?",
    "Tell me about artificial intelligence",
    "Explain neural networks",
    "What are the benefits of automation?"
]

def test_auth():
    """Test authentication and get token"""
    # Try to register a test user first, then login
    register_data = {
        "email": "performance.test@example.com",
        "password": "testpass123",
        "full_name": "Performance Test User",
        "organization_name": "Test Organization"
    }
    
    # Try to register (will fail if user exists, which is fine)
    try:
        requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    except:
        pass  # User might already exist
    
    # Now try to login
    login_data = {
        "email": "performance.test@example.com",
        "password": "testpass123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
        if response.status_code == 200:
            return response.json()["access_token"]
        else:
            print(f"❌ Login failed: {response.status_code}")
            print("Please create a test user first or update credentials in this script")
            return None
    except Exception as e:
        print(f"❌ Auth test failed: {e}")
        return None

def test_query_performance(token, query, top_k=2):
    """Test a single query and measure response time"""
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "query": query,
        "top_k": top_k
    }
    
    start_time = time.time()
    try:
        response = requests.post(f"{BASE_URL}/api/chat/query", json=data, headers=headers)
        end_time = time.time()
        
        response_time = (end_time - start_time) * 1000  # Convert to ms
        
        if response.status_code == 200:
            result = response.json()
            return {
                "success": True,
                "response_time_ms": response_time,
                "answer_length": len(result.get("answer", "")),
                "sources_count": len(result.get("sources", [])),
                "confidence": result.get("confidence", 0)
            }
        else:
            return {
                "success": False,
                "response_time_ms": response_time,
                "error": f"HTTP {response.status_code}"
            }
    except Exception as e:
        end_time = time.time()
        response_time = (end_time - start_time) * 1000
        return {
            "success": False,
            "response_time_ms": response_time,
            "error": str(e)
        }

def main():
    print("🚀 Testing Response Time Performance")
    print("=" * 50)
    
    # Test authentication
    print("🔐 Testing authentication...")
    token = test_auth()
    if not token:
        print("❌ Cannot proceed without authentication")
        print("Please ensure the backend is running and create a test user")
        return
    
    print("✅ Authentication successful")
    print()
    
    # Test queries
    total_time = 0
    successful_queries = 0
    
    for i, query in enumerate(TEST_QUERIES, 1):
        print(f"🧪 Test {i}: '{query[:50]}...'")
        result = test_query_performance(token, query)
        
        if result["success"]:
            print(f"✅ Response time: {result['response_time_ms']:.0f}ms")
            print(f"   Answer length: {result['answer_length']} chars")
            print(f"   Sources: {result['sources_count']}")
            print(f"   Confidence: {result['confidence']:.2f}")
            total_time += result["response_time_ms"]
            successful_queries += 1
        else:
            print(f"❌ Failed: {result['error']}")
            print(f"   Time to failure: {result['response_time_ms']:.0f}ms")
        
        print()
    
    # Summary
    print("=" * 50)
    print(f"📊 Performance Summary:")
    print(f"   Successful queries: {successful_queries}/{len(TEST_QUERIES)}")
    
    if successful_queries > 0:
        avg_time = total_time / successful_queries
        print(f"   Average response time: {avg_time:.0f}ms")
        
        if avg_time < 3000:
            print("🎉 Excellent performance! Under 3 seconds average")
        elif avg_time < 5000:
            print("✅ Good performance! Under 5 seconds average")
        elif avg_time < 8000:
            print("⚠️  Acceptable performance, but could be improved")
        else:
            print("🚨 Performance needs improvement - over 8 seconds")
        
        print(f"\n🎯 Target: <3000ms | Previous: ~8000ms | Current: {avg_time:.0f}ms")
        
        if avg_time < 8000:
            improvement = ((8000 - avg_time) / 8000) * 100
            print(f"📈 Improvement: {improvement:.1f}% faster than before!")
    
    print("\n💡 Tips for further optimization:")
    print("   - Monitor Pinecone initialization logs (should only happen once)")
    print("   - Check for duplicate chat saves in logs")
    print("   - Verify LLM responses are under 800 tokens")

if __name__ == "__main__":
    main()