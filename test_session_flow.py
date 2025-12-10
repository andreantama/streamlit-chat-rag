#!/usr/bin/env python3
"""
Test script untuk memverifikasi Session ID flow
Streamlit → N8N → Webhook → Redis
"""

import requests
import json
import time
from utils.redis_client import redis_session_manager

def test_session_creation():
    """Test pembuatan session baru"""
    print("🧪 Test 1: Session Creation")
    
    # Buat session baru
    session_id = redis_session_manager.create_session("admin", "Diagnosis ICD10 Rawat Inap")
    print(f"✅ Session created: {session_id}")
    
    # Verify session exists
    session_data = redis_session_manager.get_session(session_id)
    if session_data:
        print(f"✅ Session verified: {session_data['category']}")
        return session_id
    else:
        print("❌ Session not found")
        return None

def test_add_message_to_session(session_id):
    """Test menambah pesan ke session"""
    print("\n🧪 Test 2: Add Message to Session")
    
    # Tambah pesan user
    success = redis_session_manager.add_message_to_session(
        session_id, 
        "user", 
        "Test message from user"
    )
    
    if success:
        print("✅ User message added to session")
    else:
        print("❌ Failed to add user message")
    
    # Set pending response
    redis_session_manager.set_pending_response(session_id, True)
    print("✅ Pending response status set")

def test_webhook_response(session_id):
    """Test webhook response dari 'N8N'"""
    print("\n🧪 Test 3: Simulate N8N Response")
    
    # Simulasi response dari N8N
    webhook_url = "http://localhost:8502/webhook/n8n-response"
    payload = {
        "session_id": session_id,
        "response": "Hasil analisis: Berdasarkan gejala yang disampaikan, kemungkinan pasien mengalami anemia ringan. Disarankan untuk melakukan pemeriksaan hemoglobin lebih lanjut."
    }
    
    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
        
        if response.status_code == 200:
            print("✅ Webhook response successful")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Webhook failed: {response.status_code}")
            print(f"   Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Webhook server not running")
        print("   Start with: python3 webhook_server.py")
        
    except Exception as e:
        print(f"❌ Webhook error: {e}")

def test_session_data_after_response(session_id):
    """Test data session setelah menerima response"""
    print("\n🧪 Test 4: Verify Session Data")
    
    # Tunggu sebentar untuk proses webhook
    time.sleep(1)
    
    # Cek session data
    session_data = redis_session_manager.get_session(session_id)
    
    if session_data:
        chat_history = session_data.get("chat_history", [])
        print(f"✅ Session has {len(chat_history)} messages:")
        
        for i, msg in enumerate(chat_history):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:50]
            print(f"   {i+1}. [{role}] {content}...")
            
        # Cek pending status
        pending = session_data.get("pending_response", False)
        print(f"✅ Pending response: {pending}")
        
    else:
        print("❌ Session data not found")

def test_n8n_data_format():
    """Test format data yang dikirim ke N8N"""
    print("\n🧪 Test 5: N8N Data Format")
    
    from utils.n8n_client import get_current_timestamp
    
    # Simulasi data yang dikirim ke N8N
    sample_data = {
        "text": "Pasien mengeluh lemas dan pucat",
        "category": "Diagnosis ICD10 Rawat Inap",
        "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "timestamp": get_current_timestamp()
    }
    
    print("✅ Sample data untuk N8N:")
    print(json.dumps(sample_data, indent=2))

def test_redis_health():
    """Test koneksi Redis"""
    print("\n🧪 Test 6: Redis Health Check")
    
    health = redis_session_manager.health_check()
    status = health.get("status", "unknown")
    
    if status == "healthy":
        print("✅ Redis connection healthy")
    else:
        print(f"❌ Redis issue: {health.get('message', 'Unknown error')}")

def main():
    """Jalankan semua test"""
    print("🚀 Starting Session ID Flow Tests")
    print("=" * 50)
    
    # Test Redis health dulu
    test_redis_health()
    
    # Test session creation
    session_id = test_session_creation()
    
    if not session_id:
        print("\n❌ Cannot continue without valid session")
        return
    
    # Test message handling
    test_add_message_to_session(session_id)
    
    # Test webhook response
    test_webhook_response(session_id)
    
    # Verify final state
    test_session_data_after_response(session_id)
    
    # Test data format
    test_n8n_data_format()
    
    print("\n" + "=" * 50)
    print("🏁 Test completed!")
    print(f"📋 Session ID used: {session_id}")
    print("🔗 For Streamlit UI: http://localhost:8501")
    print("🔗 For Webhook server: http://localhost:8502/webhook/health")

if __name__ == "__main__":
    main()