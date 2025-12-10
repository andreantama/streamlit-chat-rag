"""
Webhook server untuk menerima response dari n8n
Berjalan secara terpisah dari Streamlit app
"""

from flask import Flask, request, jsonify
import os
import json
from dotenv import load_dotenv
from utils.redis_client import redis_session_manager

# Load environment variables
load_dotenv()

app = Flask(__name__)

WEBHOOK_PORT = int(os.getenv("WEBHOOK_RESPONSE_PORT", 8502))

@app.route('/webhook/n8n-response', methods=['POST'])
def handle_n8n_response():
    """
    Endpoint untuk menerima response dari n8n
    Expected payload: {
        "session_id": "uuid", 
        "response": "AI response text",
        "is_streaming": true/false
    }
    """
    try:
        # Get JSON data dari request
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        session_id = data.get("session_id")
        response_text = data.get("response")
        is_streaming = data.get("is_streaming", False)  # Default false jika tidak ada
        
        if not session_id or not response_text:
            return jsonify({"error": "Missing session_id or response"}), 400
        
        # Cek apakah session valid
        session = redis_session_manager.get_session(session_id)
        if not session:
            return jsonify({"error": f"Session {session_id} not found"}), 404
        
        # Handle streaming response
        if is_streaming:
            # Untuk streaming response, update atau tambahkan partial response
            success = redis_session_manager.add_streaming_message(
                session_id, 
                "assistant", 
                response_text,
                is_streaming=True
            )
            
            # Set pending response tetap True untuk streaming
            redis_session_manager.set_pending_response(session_id, True)
            
        else:
            # Response final/complete
            success = redis_session_manager.add_message_to_session(
                session_id, 
                "assistant", 
                response_text
            )
            
            # Set pending response ke False karena selesai
            redis_session_manager.set_pending_response(session_id, False)
        
        if success:
            return jsonify({
                "status": "success",
                "message": "Response saved to session",
                "session_id": session_id,
                "is_streaming": is_streaming
            }), 200
        else:
            return jsonify({"error": "Failed to save response"}), 500
            
    except Exception as e:
        return jsonify({"error": f"Internal error: {str(e)}"}), 500

@app.route('/webhook/health', methods=['GET'])
def health_check():
    """
    Health check endpoint
    """
    redis_health = redis_session_manager.health_check()
    
    return jsonify({
        "status": "healthy",
        "webhook_server": "running",
        "redis": redis_health
    }), 200

@app.route('/session/<session_id>', methods=['GET'])
def get_session_info(session_id):
    """
    Debug endpoint untuk melihat info session
    """
    session = redis_session_manager.get_session(session_id)
    
    if not session:
        return jsonify({"error": "Session not found"}), 404
    
    return jsonify(session), 200

@app.route('/sessions/user/<user_id>/category/<category>', methods=['GET'])
def get_user_session_info(user_id, category):
    """
    Debug endpoint untuk melihat session user berdasarkan kategori
    """
    session_id = redis_session_manager.get_user_session(user_id, category)
    
    if not session_id:
        return jsonify({"error": "Session not found"}), 404
    
    session = redis_session_manager.get_session(session_id)
    return jsonify({"session_id": session_id, "session": session}), 200

if __name__ == '__main__':
    print(f"🚀 Starting webhook server on port {WEBHOOK_PORT}")
    print(f"📡 Webhook endpoint: http://localhost:{WEBHOOK_PORT}/webhook/n8n-response")
    print(f"🏥 Health check: http://localhost:{WEBHOOK_PORT}/webhook/health")
    
    app.run(
        host='0.0.0.0',
        port=WEBHOOK_PORT,
        debug=True,
        threaded=True
    )