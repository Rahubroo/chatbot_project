"""Test script to verify the BigQuery chatbot system."""

import requests
import json
import time
import sys
from pathlib import Path

# Configuration
API_BASE_URL = "http://localhost:8000"
API_KEY = "demo-key-12345"

def test_health_check():
    """Test the health check endpoint."""
    print("🔍 Testing health check...")
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/health")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['status']}")
            print(f"   BigQuery connected: {data['bigquery_connected']}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_session_creation():
    """Test session creation."""
    print("🔍 Testing session creation...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/session/new",
            headers={"X-API-Key": API_KEY},
            json={"user_type": "human"}
        )
        if response.status_code == 200:
            data = response.json()
            session_id = data["session_id"]
            print(f"✅ Session created: {session_id[:8]}...")
            return session_id
        else:
            print(f"❌ Session creation failed: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Session creation error: {e}")
        return None

def test_chat_message(session_id, message):
    """Test sending a chat message."""
    print(f"🔍 Testing chat: '{message}'")
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/chat",
            headers={"X-API-Key": API_KEY},
            json={
                "session_id": session_id,
                "message": message,
                "user_type": "human"
            }
        )
        if response.status_code == 200:
            data = response.json()
            if data["success"]:
                print(f"✅ Chat response: {data['response'][:100]}...")
                return True
            else:
                print(f"❌ Chat failed: {data.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ Chat request failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Chat error: {e}")
        return False

def test_agent_query():
    """Test agent-to-agent query."""
    print("🔍 Testing agent query...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/agent/query",
            headers={"X-API-Key": API_KEY},
            json={
                "query": "What data do you have available?",
                "agent_id": "test-agent-001",
                "return_structured": False
            }
        )
        if response.status_code == 200:
            data = response.json()
            if data["success"]:
                print(f"✅ Agent response: {data['answer'][:100]}...")
                return True
            else:
                print(f"❌ Agent query failed: {data.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ Agent query request failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Agent query error: {e}")
        return False

def test_datasets_info():
    """Test datasets info endpoint."""
    print("🔍 Testing datasets info...")
    try:
        response = requests.get(
            f"{API_BASE_URL}/api/v1/datasets",
            headers={"X-API-Key": API_KEY}
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Datasets info: {len(data['metric_categories'])} categories")
            return True
        else:
            print(f"❌ Datasets info failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Datasets info error: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Starting BigQuery Chatbot System Tests")
    print("=" * 50)
    
    # Wait for API to be ready
    print("⏳ Waiting for API to be ready...")
    for i in range(30):  # Wait up to 30 seconds
        try:
            response = requests.get(f"{API_BASE_URL}/api/v1/health", timeout=1)
            if response.status_code == 200:
                break
        except:
            pass
        time.sleep(1)
        print(f"   Attempt {i+1}/30...")
    else:
        print("❌ API not ready after 30 seconds")
        return False
    
    # Run tests
    tests_passed = 0
    total_tests = 6
    
    # Test 1: Health check
    if test_health_check():
        tests_passed += 1
    
    # Test 2: Session creation
    session_id = test_session_creation()
    if session_id:
        tests_passed += 1
        
        # Test 3: Basic chat
        if test_chat_message(session_id, "Hello, what data do you have?"):
            tests_passed += 1
        
        # Test 4: Data query
        if test_chat_message(session_id, "What was the revenue in Q2 2024?"):
            tests_passed += 1
    
    # Test 5: Agent query
    if test_agent_query():
        tests_passed += 1
    
    # Test 6: Datasets info
    if test_datasets_info():
        tests_passed += 1
    
    # Results
    print("=" * 50)
    print(f"📊 Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! System is working correctly.")
        return True
    else:
        print("⚠️  Some tests failed. Check the logs above for details.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
