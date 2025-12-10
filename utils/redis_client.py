"""
Redis client untuk session management
Menangani koneksi ke Redis dan operasi session
"""

import redis
import os
import json
import uuid
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Redis configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_URL = os.getenv("REDIS_URL", f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}")

class RedisSessionManager:
    """
    Manager untuk session Redis
    """
    
    def __init__(self):
        """
        Inisialisasi koneksi Redis
        """
        try:
            # Coba koneksi dengan URL terlebih dahulu
            if REDIS_PASSWORD:
                self.redis_client = redis.from_url(
                    f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"
                )
            else:
                self.redis_client = redis.from_url(REDIS_URL)
            
            # Test koneksi
            self.redis_client.ping()
            print("✅ Redis connection successful")
            
        except redis.ConnectionError:
            print("❌ Redis connection failed, using fallback mode")
            self.redis_client = None
    
    def generate_session_id(self) -> str:
        """
        Generate UUID untuk session baru
        
        Returns:
            str: UUID session ID
        """
        return str(uuid.uuid4())
    
    def create_session(self, user_id: str, category: str) -> str:
        """
        Membuat session baru untuk user dan kategori
        
        Args:
            user_id (str): ID user
            category (str): Kategori chat
            
        Returns:
            str: Session ID yang dibuat
        """
        session_id = self.generate_session_id()
        
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "category": category,
            "chat_history": [],
            "created_at": self._get_timestamp(),
            "status": "active"
        }
        
        if self.redis_client:
            try:
                # Simpan session dengan TTL 24 jam (86400 detik)
                self.redis_client.setex(
                    f"session:{session_id}", 
                    86400, 
                    json.dumps(session_data)
                )
                
                # Simpan mapping user -> session untuk lookup
                self.redis_client.setex(
                    f"user_session:{user_id}:{category}", 
                    86400, 
                    session_id
                )
                
                print(f"✅ Session created: {session_id}")
                
            except Exception as e:
                print(f"❌ Error creating session: {e}")
        
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Mendapatkan data session berdasarkan ID
        
        Args:
            session_id (str): Session ID
            
        Returns:
            Optional[Dict]: Data session atau None jika tidak ditemukan
        """
        if not self.redis_client:
            return None
            
        try:
            session_data = self.redis_client.get(f"session:{session_id}")
            if session_data:
                return json.loads(session_data)
        except Exception as e:
            print(f"❌ Error getting session: {e}")
        
        return None
    
    def get_user_session(self, user_id: str, category: str) -> Optional[str]:
        """
        Mendapatkan session ID untuk user dan kategori
        
        Args:
            user_id (str): ID user
            category (str): Kategori chat
            
        Returns:
            Optional[str]: Session ID atau None jika tidak ditemukan
        """
        if not self.redis_client:
            return None
            
        try:
            session_id = self.redis_client.get(f"user_session:{user_id}:{category}")
            if session_id:
                return session_id.decode('utf-8')
        except Exception as e:
            print(f"❌ Error getting user session: {e}")
        
        return None
    
    def update_session(self, session_id: str, data: Dict[str, Any]) -> bool:
        """
        Update data session
        
        Args:
            session_id (str): Session ID
            data (Dict): Data yang akan diupdate
            
        Returns:
            bool: True jika berhasil, False jika gagal
        """
        if not self.redis_client:
            return False
            
        try:
            # Get existing session
            existing_session = self.get_session(session_id)
            if not existing_session:
                return False
            
            # Update data
            existing_session.update(data)
            existing_session["updated_at"] = self._get_timestamp()
            
            # Save back to Redis
            self.redis_client.setex(
                f"session:{session_id}", 
                86400, 
                json.dumps(existing_session)
            )
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating session: {e}")
            return False
    
    def add_message_to_session(self, session_id: str, role: str, content: str) -> bool:
        """
        Menambahkan pesan ke chat history session
        
        Args:
            session_id (str): Session ID
            role (str): Role pengirim (user/assistant)
            content (str): Isi pesan
            
        Returns:
            bool: True jika berhasil
        """
        session = self.get_session(session_id)
        if not session:
            return False

        message = {
            "role": role,
            "content": content,
            "timestamp": self._get_timestamp(),
            "is_streaming": False
        }

        session["chat_history"].append(message)

        return self.update_session(session_id, {"chat_history": session["chat_history"]})
    
    def add_streaming_message(self, session_id: str, role: str, content: str, is_streaming: bool = True) -> bool:
        """
        Menambahkan atau mengupdate streaming message ke chat history session
        
        Args:
            session_id (str): Session ID
            role (str): Role pengirim (user/assistant)
            content (str): Isi pesan (bisa partial)
            is_streaming (bool): Status streaming
            
        Returns:
            bool: True jika berhasil
        """
        session = self.get_session(session_id)
        if not session:
            return False

        # Cari apakah ada streaming message assistant yang sedang aktif
        chat_history = session["chat_history"]
        streaming_message_index = None
        
        for i in range(len(chat_history) - 1, -1, -1):
            msg = chat_history[i]
            if msg.get("role") == "assistant" and msg.get("is_streaming", False):
                streaming_message_index = i
                break
        
        if streaming_message_index is not None and is_streaming:
            # Update existing streaming message
            chat_history[streaming_message_index]["content"] = content
            chat_history[streaming_message_index]["timestamp"] = self._get_timestamp()
        else:
            # Tambah message baru
            message = {
                "role": role,
                "content": content,
                "timestamp": self._get_timestamp(),
                "is_streaming": is_streaming
            }
            chat_history.append(message)

        return self.update_session(session_id, {"chat_history": chat_history})
    
    def set_pending_response(self, session_id: str, pending: bool = True) -> bool:
        """
        Set status pending response untuk session
        
        Args:
            session_id (str): Session ID
            pending (bool): Status pending
            
        Returns:
            bool: True jika berhasil
        """
        return self.update_session(session_id, {"pending_response": pending})
    
    def delete_session(self, session_id: str) -> bool:
        """
        Menghapus session
        
        Args:
            session_id (str): Session ID
            
        Returns:
            bool: True jika berhasil
        """
        if not self.redis_client:
            return False
            
        try:
            # Get session untuk mendapatkan user_id dan category
            session = self.get_session(session_id)
            if session:
                user_id = session.get("user_id")
                category = session.get("category")
                
                # Hapus session
                self.redis_client.delete(f"session:{session_id}")
                
                # Hapus mapping user session
                if user_id and category:
                    self.redis_client.delete(f"user_session:{user_id}:{category}")
                
                return True
                
        except Exception as e:
            print(f"❌ Error deleting session: {e}")
        
        return False
    
    def _get_timestamp(self) -> str:
        """
        Generate timestamp saat ini
        
        Returns:
            str: ISO timestamp
        """
        from datetime import datetime
        return datetime.now().isoformat()
    
    def health_check(self) -> Dict[str, Any]:
        """
        Cek status koneksi Redis
        
        Returns:
            Dict: Status health check
        """
        if not self.redis_client:
            return {
                "status": "error",
                "message": "Redis client not initialized",
                "connected": False
            }
        
        try:
            self.redis_client.ping()
            return {
                "status": "healthy",
                "message": "Redis connection active",
                "connected": True
            }
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Redis connection failed: {str(e)}",
                "connected": False
            }

# Global instance
redis_session_manager = RedisSessionManager()