"""
Client untuk komunikasi dengan n8n workflow
Menangani HTTP requests ke n8n webhook endpoints
"""

import requests
import json
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables dari .env file
load_dotenv()

# Konfigurasi n8n endpoints
# Ganti URL ini dengan webhook URL n8n Anda
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "https://your-n8n-instance.com/webhook/medical-rag")
N8N_API_KEY = os.getenv("N8N_API_KEY", "your-api-key")  # Jika menggunakan API key

def send_to_n8n(message: str, pdf_file = None, category: str = "General", session_id: str = None) -> str:
    """
    Mengirim data dan file PDF ke n8n workflow sesuai format yang diharapkan
    
    Args:
        message (str): Pesan dari user
        pdf_file: File PDF object dari Streamlit (jika ada file yang diupload)
        category (str): Kategori medical analysis yang dipilih
        session_id (str): UUID session untuk tracking response
    
    Returns:
        str: Response dari n8n workflow atau status pending
    """
    
    try:
        # Prepare data untuk multipart form sesuai format curl
        # Menggunakan 'text' sesuai dengan parameter curl
        data = {
            "text": message,
            "category": category,
            "timestamp": get_current_timestamp()
        }
        
        # Tambahkan session_id jika ada
        if session_id:
            data["session_id"] = session_id
        
        # Prepare files untuk upload
        files = {}
        if pdf_file is not None:
            # Reset file pointer ke awal
            pdf_file.seek(0)
            # Menggunakan 'file' sesuai dengan parameter curl
            files["file"] = (pdf_file.name, pdf_file.read(), "application/pdf")
        
        # Headers untuk request
        headers = {}
        
        # Tambahkan session cookie jika tersedia
        cookies = {}
        session_cookie = os.getenv("N8N_SESSION_COOKIE")
        if session_cookie:
            cookies["n8n-session"] = session_cookie
        
        # Kirim POST request ke n8n webhook dengan multipart/form-data
        response = requests.post(
            N8N_WEBHOOK_URL,
            data=data,
            files=files,
            headers=headers,
            cookies=cookies,
            timeout=30  # Timeout 30 detik
        )
        
        # Cek status response
        if response.status_code == 200:
            # Jika ada session_id, return status pending
            if session_id:
                return "⏳ Pesan telah dikirim ke n8n. Menunggu response..."
            
            # Untuk backward compatibility, parse response langsung jika tidak ada session_id
            try:
                response_data = response.json()
                
                # Ambil message dari response n8n
                if "message" in response_data:
                    return response_data["message"]
                elif "response" in response_data:
                    return response_data["response"]
                else:
                    return str(response_data)
            except:
                return response.text
        
        else:
            # Handle error response
            return f"❌ Error dari n8n: {response.status_code} - {response.text}"
    
    except requests.exceptions.Timeout:
        return "⏰ Request timeout. n8n mungkin sedang sibuk, coba lagi nanti."
    
    except requests.exceptions.ConnectionError:
        return "🔌 Tidak dapat terhubung ke n8n. Pastikan n8n sedang berjalan dan URL webhook benar."
    
    except requests.exceptions.RequestException as e:
        return f"❌ Error mengirim request: {str(e)}"
    
    except json.JSONDecodeError:
        return "❌ Response dari n8n bukan format JSON yang valid."
    
    except Exception as e:
        return f"❌ Error tidak terduga: {str(e)}"

def get_current_timestamp():
    """
    Mendapatkan timestamp saat ini dalam format ISO
    
    Returns:
        str: Timestamp dalam format ISO 8601
    """
    from datetime import datetime
    return datetime.now().isoformat()

def test_n8n_connection() -> dict:
    """
    Test koneksi ke n8n untuk memastikan webhook berfungsi
    
    Returns:
        dict: Status koneksi dan informasi debug
    """
    
    test_payload = {
        "message": "Test connection",
        "category": "Test",
        "timestamp": get_current_timestamp(),
        "is_test": True
    }
    
    try:
        headers = {"Content-Type": "application/json"}
        
        if N8N_API_KEY and N8N_API_KEY != "your-api-key":
            headers["Authorization"] = f"Bearer {N8N_API_KEY}"
        
        response = requests.post(
            N8N_WEBHOOK_URL,
            json=test_payload,
            headers=headers,
            timeout=10
        )
        
        return {
            "status": "success" if response.status_code == 200 else "error",
            "status_code": response.status_code,
            "response": response.text[:200],  # Limit response text
            "url": N8N_WEBHOOK_URL
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "url": N8N_WEBHOOK_URL
        }

# Fallback response jika n8n tidak tersedia
def get_fallback_response(message: str, category: str) -> str:
    """
    Memberikan response fallback jika n8n tidak tersedia
    
    Args:
        message (str): Pesan dari user
        category (str): Kategori yang dipilih
    
    Returns:
        str: Response fallback
    """
    
    fallback_responses = {
        "General": "Maaf, sistem RAG sedang tidak tersedia. Silakan coba lagi nanti atau hubungi administrator.",
        "Diagnosa Umum": "Untuk diagnosa umum, mohon konsultasikan dengan dokter spesialis yang tepat.",
        "Analisa Lab": "Hasil lab memerlukan interpretasi dari dokter. Sistem analisa otomatis sedang maintenance.",
        "Radiologi": "Interpretasi radiologi memerlukan expertise radiolog. Sistem tidak tersedia saat ini.",
        "Kardiologi": "Untuk masalah jantung, segera konsultasi dengan dokter spesialis jantung.",
        "Neurologi": "Masalah neurologi memerlukan evaluasi spesialis. Sistem sedang maintenance.",
        "Onkologi": "Untuk kasus onkologi, diperlukan second opinion dari dokter spesialis kanker.",
        "Pediatri": "Kasus anak memerlukan penanganan khusus dari dokter spesialis anak.",
        "Geriatri": "Pasien geriatri memerlukan assessment komprehensif dari geriatris.",
        "Emergency": "Untuk kasus emergency, segera ke IGD terdekat!"
    }
    
    base_response = fallback_responses.get(category, fallback_responses["General"])
    return f"🤖 **[Sistem Offline]** {base_response}\n\n📝 **Pesan Anda:** {message}"