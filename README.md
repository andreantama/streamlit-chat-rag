# Medical RAG Chat Application

Aplikasi chat interaktif untuk analisa resume medis menggunakan RAG (Retrieval Augmented Generation) dengan integrasi n8n dan Redis session management.

## ⚡ Quick Start

### 🐳 Docker Deployment (Recommended)

```bash
# 1. Clone project
git clone <repository-url>
cd streamlit-chat-rag

# 2. Start with Docker Compose
docker-compose up --build

# Access applications:
# - Streamlit: http://localhost:8501
# - Webhook: http://localhost:8502  
# - Redis: localhost:6717
```

### 🔧 Manual Development Setup

```bash
# 1. Clone project
git clone <repository-url>
cd streamlit-chat-rag

# 2. Setup virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/Mac atau venv\Scripts\activate (Windows)

# 3. Install dependencies  
pip install -r requirements.txt

# 4. Setup Redis
sudo apt install redis-server  # Ubuntu/Debian
redis-server &

# 5. Setup environment variables
cp .env .env.local  # Edit sesuai konfigurasi Anda

# 6. Start webhook server (Terminal 1)
python3 webhook_server.py

# 7. Start Streamlit app (Terminal 2)
streamlit run app.py
```

**🌐 Akses aplikasi di:** http://localhost:8501  
**🔑 Login:** `admin`/`admin123` (single admin account)

## 🚀 Fitur Utama

- **Single Admin Login**: Autentikasi sederhana dengan satu akun admin
- **Persistent Login**: Login otomatis bertahan 6 jam di browser storage
- **Interactive Chat**: Interface chat menggunakan streamlit-chat
- **PDF Upload**: Upload file PDF langsung di chat input
- **UUID Session Management**: Session tracking dengan Redis
- **Session Reset**: Tombol reset untuk membersihkan chat history per kategori
- **Streaming Response**: Real-time partial response dari N8N dengan indicator "⏳ Menunggu response dari AI..."
- **Async Response**: Response dari n8n diterima via webhook
- **ICD10 Categories**: 2 kategori diagnosis (Rawat Inap/Rawat Jalan)
- **Auto-Refresh UI**: Chat otomatis update saat ada response baru

## 📋 Persyaratan

- Python 3.8+
- Redis Server
- N8N workflow yang sudah dikonfigurasi

## 🏗️ Arsitektur Sistem

```
[User] → [Streamlit:8501] → [Redis:6379] → [N8N Webhook] 
                                             ↓
[UI Auto-Refresh] ← [Redis Update] ← [Webhook Server:8502] ← [N8N Response]
```

## 🛠️ Setup Lengkap

### 1. Install Dependencies

#### Redis Server
```bash
# Ubuntu/Debian
sudo apt install redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Test Redis
redis-cli ping  # Should return PONG
```

#### Python Dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Environment Configuration

File `.env` sudah dikonfigurasi dengan:

```env
# N8N Configuration
N8N_WEBHOOK_URL=https://n8n-workflow.rsudrsoetomo.jatimprov.go.id/webhook-test/f9aacd3e-336d-4037-bfed-45412062d5bf
N8N_SESSION_COOKIE=1765246445.36.190.50993|4d98716ca87ff38dc6b271703d9015cd

# Redis Configuration  
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_URL=redis://localhost:6379/0

# Webhook Configuration
WEBHOOK_RESPONSE_PORT=8502
```

## 🐳 Docker Deployment

### Quick Docker Setup

```bash
# Start semua services dengan Docker Compose
docker-compose up --build

# Atau gunakan script helper
./docker/start-dev.sh    # Development dengan logs
./docker/start-prod.sh   # Production mode (detached)
```

### Docker Services

| Service | Port | Description |
|---------|------|-------------|
| **app** | 8501, 8502 | Streamlit + Webhook Server |
| **redis** | 6717 | Redis Database (internal: 6379) |

### Docker Environment

```env
# Docker-specific environment variables
REDIS_HOST=redis
REDIS_PORT=6379  # Internal container port
REDIS_URL=redis://redis:6379/0
WEBHOOK_RESPONSE_PORT=8502

# External access
# Redis: localhost:6717
# Streamlit: http://localhost:8501
# Webhook: http://localhost:8502
```

### Docker Commands

```bash
# Build dan start
docker-compose up --build

# Start di background
docker-compose up -d

# View logs
docker-compose logs -f
docker-compose logs -f app    # App logs only
docker-compose logs -f redis  # Redis logs only

# Stop services
docker-compose down

# Restart specific service
docker-compose restart app
docker-compose restart redis

# Access container shell
docker-compose exec app bash
docker-compose exec redis redis-cli

# Clean up
docker-compose down -v  # Remove volumes
docker system prune -f  # Remove unused images
```

### 3. Menjalankan Aplikasi (Manual)

#### Terminal 1: Webhook Server
```bash
source venv/bin/activate
python3 webhook_server.py
```
**Output:** Webhook server running di http://localhost:8502

#### Terminal 2: Streamlit App
```bash
source venv/bin/activate  
streamlit run app.py
```
**Output:** Streamlit app running di http://localhost:8501

#### Terminal 3: Redis (jika belum auto-start)
```bash
redis-server
```

## 🔗 Session ID Flow: Streamlit ↔ N8N Integration

### 📤 Data yang Dikirim ke N8N

```bash
POST https://n8n-workflow.rsudrsoetomo.jatimprov.go.id/webhook-test/f9aacd3e-336d-4037-bfed-45412062d5bf

Content-Type: multipart/form-data

Form Fields:
- text: "Pasien mengeluh lemas dan pucat"
- category: "Diagnosis ICD10 Rawat Inap"
- session_id: "a1b2c3d4-e5f6-7890-abcd-ef1234567890"  # UUID Session
- timestamp: "2025-12-09T10:30:00"  
- file: [binary PDF data] (jika ada upload)

Headers:
- Cookie: n8n-session=1765246445.36.190.50993|4d98716ca87ff38dc6b271703d9015cd
```

### 🔧 Konfigurasi N8N Workflow

#### Node 1: Webhook Trigger
```json
{
  "httpMethod": "POST",
  "path": "f9aacd3e-336d-4037-bfed-45412062d5bf",
  "responseMode": "onReceived"
}
```

#### Node 2: Extract Session ID
```javascript
// Fungsi untuk extract data dari webhook
const sessionId = $input.first().body.session_id;  // ← Ambil session_id
const userMessage = $input.first().body.text;
const category = $input.first().body.category;
const pdfFile = $input.first().binary?.file;

console.log("Session ID:", sessionId);  // Debug log

return {
  session_id: sessionId,    // ← Teruskan session_id
  message: userMessage,
  category: category,
  has_file: !!pdfFile,
  pdf_data: pdfFile
};
```

#### Node 3: AI Processing
```javascript
// Proses dengan AI/LLM
const prompt = `
Kategori: ${$json.category}
Pesan: ${$json.message}
${$json.has_file ? 'File PDF disertakan untuk analisis.' : ''}

Berikan diagnosis sesuai kategori ICD10.
`;

// Call your AI service (OpenAI, Claude, etc.)
const aiResponse = "Hasil analisis: Berdasarkan gejala yang disampaikan...";

return {
  session_id: $json.session_id,    // ← Teruskan session_id
  ai_response: aiResponse
};
```

#### Node 4: Send Response to Streamlit
```json
{
  "node_type": "HTTP Request",
  "method": "POST", 
  "url": "http://localhost:8502/webhook/n8n-response",
  "headers": {
    "Content-Type": "application/json"
  },
  "body": {
    "session_id": "{{$json.session_id}}",    // ← Gunakan session_id dari flow
    "response": "{{$json.ai_response}}"
  }
}
```

### 📥 Response dari N8N ke Streamlit

```bash
POST http://localhost:8502/webhook/n8n-response

Body:
{
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "response": "Hasil analisis dari AI...",
  "is_streaming": false
}
```

### 🌊 Streaming Response Feature

#### Streaming Response Flow:
1. **N8N sends partial response** → `is_streaming: true`
2. **Streamlit shows partial text** + "⏳ Menunggu response dari AI..."
3. **N8N sends final response** → `is_streaming: false`
4. **Streamlit removes streaming indicator**

#### Streaming Response Format:
```json
{
  "session_id": "uuid-session-id",
  "response": "Partial AI response...",
  "is_streaming": true
}
```

#### N8N Streaming Implementation:
```javascript
// Node 1: Send Partial Response
return {
  session_id: $json.session_id,
  response: "Sedang menganalisa gejala...",
  is_streaming: true
};

// Node 2: Send Final Response
return {
  session_id: $json.session_id, 
  response: "Diagnosis: Berdasarkan gejala yang disampaikan, pasien kemungkinan mengalami anemia ringan (ICD-10: D50.9).",
  is_streaming: false
};
```

#### Streamlit Behavior:
- **When `is_streaming: true`**: Shows partial response + "⏳ Menunggu response dari AI..."
- **When `is_streaming: false`**: Shows final response without streaming indicator
- **Auto-sync**: Real-time updates from Redis session

## 🧪 Testing & Debugging

### Test Session Flow
```bash
# Test otomatis semua komponen
python3 test_session_flow.py
```

### Test Manual dengan Curl

#### Test kirim data ke N8N (simulasi Streamlit)
```bash
curl -X POST 'https://n8n-workflow.rsudrsoetomo.jatimprov.go.id/webhook-test/f9aacd3e-336d-4037-bfed-45412062d5bf' \
  --header 'Cookie: n8n-session=1765246445.36.190.50993|4d98716ca87ff38dc6b271703d9015cd' \
  --form 'text="Test dari Streamlit"' \
  --form 'category="Diagnosis ICD10 Rawat Inap"' \
  --form 'session_id="test-12345"' \
  --form 'timestamp="2025-12-09T10:30:00"'
```

#### Test response dari N8N ke Streamlit
```bash
# Test streaming response (partial)
curl -X POST http://localhost:8502/webhook/n8n-response \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-12345", 
    "response": "Sedang menganalisa gejala...",
    "is_streaming": true
  }'

# Test final response
curl -X POST http://localhost:8502/webhook/n8n-response \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-12345", 
    "response": "Hasil analisis: Pasien menunjukkan gejala anemia ringan (ICD-10: D50.9).",
    "is_streaming": false
  }'
```

### Debug Commands

```bash
# Check webhook server health
curl http://localhost:8502/webhook/health

# Check specific session  
curl http://localhost:8502/session/YOUR_SESSION_ID

# Check Redis directly
redis-cli
> KEYS session:*
> GET session:YOUR_SESSION_ID

# Test Redis connection
python3 -c "from utils.redis_client import redis_session_manager; print(redis_session_manager.health_check())"

# Test N8N connection
python3 -c "from utils.n8n_client import test_n8n_connection; print(test_n8n_connection())"
```

## 🏗️ Struktur Project

```
streamlit-chat-rag/
├── app.py                    # Entry point aplikasi
├── requirements.txt          # Dependencies Python
├── README.md                # Dokumentasi lengkap
├── .env                     # Environment variables
├── .gitignore               # Git ignore file
├── webhook_server.py        # Webhook server untuk receive response N8N
├── test_session_flow.py     # Testing script untuk session flow
├── pages/
│   ├── __init__.py
│   ├── login.py             # Halaman login (single admin)
│   └── chat.py              # Halaman chat dengan Redis integration
├── utils/
│   ├── __init__.py
│   ├── n8n_client.py        # N8N webhook client
│   └── redis_client.py      # Redis session management
└── venv/                    # Virtual environment (auto-generated)
```

## 🔧 Development Guide

### Daily Workflow
```bash
# 1. Aktifkan environment
source venv/bin/activate

# 2. Start Redis (jika belum running)
redis-server &

# 3. Start webhook server (Terminal 1)
python3 webhook_server.py

# 4. Start Streamlit (Terminal 2)  
streamlit run app.py

# 5. Development dengan auto-reload
streamlit run app.py --server.runOnSave true

# 6. Selesai development
deactivate
```

### Menambah Dependencies
```bash
pip install package-name
pip freeze > requirements.txt
```

### Session Management dengan Redis

#### Session Structure
```json
{
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "user_id": "admin",
  "category": "Diagnosis ICD10 Rawat Inap", 
  "chat_history": [
    {"role": "user", "content": "pesan", "timestamp": "ISO"},
    {"role": "assistant", "content": "response", "timestamp": "ISO"}
  ],
  "pending_response": false,
  "created_at": "2025-12-09T10:30:00",
  "updated_at": "2025-12-09T10:35:00"
}
```

#### Session Flow
1. **User Login** → Generate session untuk kategori default
2. **Ganti Kategori** → Generate session baru dengan UUID baru  
3. **Kirim Chat** → Simpan ke Redis + kirim ke N8N dengan session_id
4. **N8N Response** → Webhook menerima + simpan ke Redis berdasarkan session_id
5. **UI Update** → Auto-refresh tampilkan response baru

### 🔄 Session Reset & Persistent Login Features

#### Session Reset
- **Lokasi**: Tombol "Reset Session" di sidebar setiap kategori
- **Fungsi**: Menghapus chat history dan membuat session UUID baru
- **Implementasi**: `reset_current_session()` function
- **Workflow**:
  1. User klik "Reset Session" 
  2. Konfirmasi dialog ditampilkan
  3. Session lama dihapus dari Redis
  4. Session baru dibuat dengan UUID baru
  5. Chat history dikosongkan
  6. UI refresh otomatis

#### Persistent Login (Browser Storage)
- **Durasi**: Login bertahan 6 jam di browser
- **Teknologi**: JavaScript localStorage via Streamlit
- **Auto-Login**: Check storage saat app load
- **Logout**: Clear storage saat logout manual

```python
# Browser Storage Structure
{
  "isLoggedIn": true,
  "username": "admin", 
  "loginTime": 1702118400000,  # Unix timestamp
  "expiryTime": 1702140000000  # loginTime + 6 hours
}
```

**Keuntungan:**
- User tidak perlu login berulang dalam 6 jam
- Session tetap aman dengan auto-logout
- UX yang lebih smooth untuk penggunaan berulang

## 📝 Fitur dan Perubahan Terbaru

### ✅ Single Admin Account
- Hanya satu akun: `admin`/`admin123`
- Simplified authentication system

### ✅ Updated Categories
- **Diagnosis ICD10 Rawat Inap**
- **Diagnosis ICD10 Rawat Jalan**

### ✅ Integrated File Upload
- Upload PDF langsung di chat input
- File validation (PDF only, max 10MB)
- File dikirim langsung ke N8N tanpa preprocessing

### ✅ Redis Session Management  
- UUID session tracking per user + category
- Session TTL 24 jam
- Automatic session creation/retrieval

### ✅ Async Response Handling
- Webhook server terpisah untuk receive response N8N
- UI auto-refresh saat ada response baru  
- Pending status indicator

## 🚨 Troubleshooting

### Redis Issues
```bash
# Redis tidak running
sudo systemctl status redis-server
sudo systemctl start redis-server

# Redis connection failed
redis-cli ping
# Jika tidak response, restart Redis
sudo systemctl restart redis-server
```

### Webhook Issues
```bash
# Port 8502 sudah digunakan
lsof -i :8502
# Kill process yang menggunakan port
sudo kill -9 <PID>

# Webhook server tidak response
curl http://localhost:8502/webhook/health
```

### Session Issues
```bash
# Clear all sessions
redis-cli FLUSHDB

# Check specific session
redis-cli GET session:YOUR_SESSION_ID
```

### N8N Issues
- Pastikan workflow aktif di N8N
- Verify webhook URL dan session cookie
- Check N8N logs untuk error response

## 📋 Checklist Setup Complete

### ✅ Streamlit Side (Ready)
- [x] Redis session management dengan UUID
- [x] Session ID dikirim ke N8N dalam form data
- [x] Webhook server running di port 8502
- [x] UI auto-refresh saat ada response baru
- [x] Error handling dan fallback
- [x] Single admin authentication
- [x] Integrated PDF upload

### 🔧 N8N Side (Perlu Setup)
- [ ] **Extract session_id** dari webhook body: `$input.first().body.session_id`
- [ ] **Pass session_id** through semua nodes dalam workflow
- [ ] **Send response** ke `http://localhost:8502/webhook/n8n-response` dengan session_id
- [ ] **Test workflow** dengan sample data

## 🎯 Key Points untuk N8N

### ⚠️ PENTING - Jangan Lupa:
1. **Session ID harus di-extract** dari webhook input
2. **Session ID harus di-pass** ke semua nodes berikutnya  
3. **Response harus dikirim** dengan session_id yang sama
4. **URL webhook response** harus ke `http://localhost:8502/webhook/n8n-response`

### 🎉 Success Indicators

✅ **Working correctly jika:**
1. Session ID muncul di log N8N nodes
2. Response berhasil dikirim ke webhook tanpa error
3. Chat UI di Streamlit otomatis update dengan response
4. Redis session berisi chat history lengkap

## 🤝 Contributing

Silakan buat pull request atau issue untuk improvement dan bug fixes.

## 📄 License

MIT License - silakan digunakan dan dimodifikasi sesuai kebutuhan.

---

**🔄 Session ID Flow: Streamlit → N8N → Webhook → Redis → UI Update** ✨

## 🛠️ Instalasi & Setup

### Persyaratan
- Python 3.8 atau lebih tinggi
- pip (Python package manager)

### Setup Virtual Environment (Recommended)

**1. Clone atau download project ini**
```bash
git clone <repository-url>
cd streamlit-chat-rag
```

**2. Buat virtual environment**
```bash
# Linux/Mac
python3 -m venv venv

# Windows
python -m venv venv
```

**3. Aktifkan virtual environment**
```bash
# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate
```

**4. Upgrade pip dan install dependencies**
```bash
# Upgrade pip ke versi terbaru
pip install --upgrade pip

# Install semua dependencies
pip install -r requirements.txt
```

**5. Konfigurasi environment variables (opsional)**
```bash
# Copy template environment
cp .env.example .env

# Edit file .env dengan konfigurasi n8n Anda
nano .env  # atau text editor favorit Anda
```

**6. Jalankan aplikasi**
```bash
streamlit run app.py
```

### Akses Aplikasi
- Buka browser dan kunjungi: **http://localhost:8501**
- Login dengan kredensial demo yang tersedia

### Deaktivasi Virtual Environment
```bash
# Ketika selesai development
deactivate
```

## 🔑 Demo Login Credentials

- **Doctor**: `doctor` / `medical123`
- **Nurse**: `nurse` / `nurse123`  
- **Admin**: `admin` / `admin123`

## 🏗️ Struktur Project

```
streamlit-chat-rag/
├── app.py                 # File utama aplikasi
├── requirements.txt       # Dependencies Python
├── README.md             # Dokumentasi
├── .env.example          # Template environment variables
├── .gitignore            # Git ignore file
├── Makefile             # Command shortcuts (opsional)
├── pages/
│   ├── __init__.py
│   ├── login.py          # Halaman login
│   └── chat.py           # Halaman chat utama
├── utils/
│   ├── __init__.py
│   └── n8n_client.py     # Client untuk komunikasi dengan n8n
└── venv/                 # Virtual environment (dibuat saat setup)
```

## 📱 Kategori Medical

1. **General** - Konsultasi umum
2. **Diagnosa Umum** - Analisa diagnosis umum
3. **Analisa Lab** - Interpretasi hasil laboratorium
4. **Radiologi** - Analisa hasil radiologi
5. **Kardiologi** - Spesialisasi jantung
6. **Neurologi** - Spesialisasi saraf
7. **Onkologi** - Spesialisasi kanker
8. **Pediatri** - Spesialisasi anak
9. **Geriatri** - Spesialisasi lansia
10. **Emergency** - Kasus darurat

## ⚙️ Konfigurasi n8n

Untuk menggunakan aplikasi ini dengan n8n:

1. Buat workflow n8n dengan webhook trigger
2. Konfigurasi endpoint webhook untuk menerima POST request dengan payload:
   ```json
   {
     "message": "string",
     "category": "string", 
     "pdf_content": "string (optional)",
     "timestamp": "string",
     "has_pdf": "boolean"
   }
   ```

3. Setup response dari n8n dalam format:
   ```json
   {
     "message": "AI response text"
   }
   ```

## 🔧 Development Guide

### Workflow Development dengan Virtual Environment

**1. Aktivasi Environment untuk Development**
```bash
# Pastikan virtual environment aktif sebelum coding
source venv/bin/activate  # Linux/Mac
# atau
venv\Scripts\activate     # Windows

# Verifikasi environment aktif
which python              # Harus menunjuk ke venv/bin/python
pip list                  # Lihat package yang terinstall
```

**2. Menambah Dependencies Baru**
```bash
# Install package baru
pip install package-name

# Update requirements.txt
pip freeze > requirements.txt
```

**3. Running dalam Development Mode**
```bash
# Jalankan dengan auto-reload (untuk development)
streamlit run app.py --server.runOnSave true

# Atau dengan debug mode
streamlit run app.py --logger.level debug
```

**4. Testing dan Debugging**
```bash
# Test koneksi n8n
python -c "from utils.n8n_client import test_n8n_connection; print(test_n8n_connection())"

# Jalankan Python REPL untuk testing
python
>>> from utils.n8n_client import send_to_n8n
>>> send_to_n8n("test message", category="General")
```

**5. Struktur Development**
- **app.py**: Entry point dan routing aplikasi
- **pages/**: Halaman-halaman aplikasi (login, chat)
- **utils/**: Utility functions dan integrations
- **venv/**: Isolated Python environment (jangan di-commit)

### Tips Development:

1. **Selalu aktifkan virtual environment** sebelum coding
2. **Update requirements.txt** setiap kali install package baru  
3. **Gunakan .env file** untuk konfigurasi lokal
4. **Test fitur secara bertahap** dengan streamlit auto-reload
5. **Backup konfigurasi** sebelum perubahan besar

### Environment Variables untuk Development:
```bash
# File .env untuk development
N8N_WEBHOOK_URL=http://localhost:5678/webhook/medical-rag
N8N_API_KEY=dev-api-key
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=localhost
```

## 🛠️ Virtual Environment Management

### Mengapa Virtual Environment?
Virtual environment memungkinkan:
- **Isolasi dependencies** - Tidak konflik dengan project Python lain
- **Reproducible environment** - Sama persis di berbagai mesin
- **Clean development** - Dependencies terkontrol dan terdokumentasi
- **Easy deployment** - Requirements jelas dan minimal

### Command Reference:

**Setup awal (sekali saja):**
```bash
python3 -m venv venv           # Buat virtual environment
source venv/bin/activate       # Aktifkan (Linux/Mac)
pip install -r requirements.txt # Install dependencies
```

**Daily development workflow:**
```bash
source venv/bin/activate       # Aktifkan environment
streamlit run app.py          # Jalankan aplikasi
# ... development work ...
deactivate                    # Deaktifkan saat selesai
```

**Maintenance:**
```bash
pip freeze > requirements.txt  # Update dependencies list
pip install --upgrade streamlit # Upgrade package tertentu
pip list --outdated           # Cek package yang outdated
```

### Troubleshooting Virtual Environment:

**Jika virtual environment corrupt:**
```bash
rm -rf venv/                  # Hapus environment lama
python3 -m venv venv          # Buat ulang
source venv/bin/activate      # Aktifkan
pip install -r requirements.txt # Install ulang
```

**Jika ada masalah permissions:**
```bash
# Linux/Mac
chmod +x venv/bin/activate

# Windows: Jalankan sebagai Administrator
```

## 🔧 Customization

### Menambah Kategori Baru
Edit file `pages/chat.py` di bagian `categories` list:
```python
categories = [
    "General",
    "Kategori Baru Anda",
    # ... kategori lainnya
]
```

### Mengubah Credentials Login
Edit file `pages/login.py` di fungsi `validate_user()`:
```python
valid_credentials = {
    "username_baru": "password_baru",
    # ... credentials lainnya
}
```

### Styling Custom
Modifikasi CSS di masing-masing file pages untuk mengubah tampilan.

## 📝 Notes

- File ini menggunakan session state untuk menyimpan data sementara
- PDF processing menggunakan PyPDF2 untuk ekstraksi teks
- Aplikasi memiliki fallback response jika n8n tidak tersedia
- Error handling sudah diimplementasikan untuk berbagai skenario
- Virtual environment menjaga dependencies tetap terisolasi

## 🤝 Contributing

Silakan buat pull request atau issue untuk improvement dan bug fixes.

## 📄 License

MIT License - silakan digunakan dan dimodifikasi sesuai kebutuhan.