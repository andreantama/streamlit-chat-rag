"""
Halaman Chat utama untuk Medical RAG Chat
Menangani interface chat dengan upload PDF dan integrasi ke n8n
Menggunakan Redis untuk session management
Menggunakan browser storage untuk persistent login
"""

import streamlit as st
from streamlit_chat import message
import time
from utils.n8n_client import send_to_n8n
from utils.redis_client import redis_session_manager
from utils.browser_storage import BrowserStorage

def show_chat_page():
    """
    Menampilkan halaman chat utama dengan sidebar kategori dan area chat
    """
    
    # Initialize session untuk user pertama kali
    if "current_session_id" not in st.session_state and "username" in st.session_state:
        if "current_category" not in st.session_state:
            st.session_state.current_category = "Diagnosis ICD10 Rawat Inap"
        create_new_session(st.session_state.username, st.session_state.current_category)
    
    # CSS styling untuk chat interface
    st.markdown("""
    <style>
    .chat-container {
        height: 400px;
        overflow-y: auto;
        padding: 10px;
        border: 1px solid #ddd;
        border-radius: 10px;
        background-color: #f9f9f9;
    }
    .sidebar-category {
        padding: 10px;
        margin: 5px 0;
        border-radius: 5px;
        cursor: pointer;
        transition: background-color 0.3s;
    }
    .sidebar-category:hover {
        background-color: #e0e0e0;
    }
    .sidebar-category.active {
        background-color: #2E86AB;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header dengan info user dan logout
    show_header()
    
    # Sidebar dengan kategori chat
    show_sidebar()
    
    # Main chat area
    show_main_chat()

def show_header():
    """
    Menampilkan header dengan informasi user dan tombol logout
    """
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.title("🏥 Medical RAG Chat")
    
    with col2:
        st.write(f"👤 **{st.session_state.username}**")
    
    with col3:
        if st.button("Logout"):
            # Initialize browser storage
            browser_storage = BrowserStorage()
            
            # Hapus login dari browser storage
            browser_storage.clear_login_storage()
            
            # Reset session state untuk logout
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.chat_history = []
            st.session_state.current_category = "Diagnosis ICD10 Rawat Inap"
            st.rerun()

def show_sidebar():
    """
    Menampilkan sidebar dengan kategori-kategori chat
    Menggunakan Redis session management
    """
    with st.sidebar:
        st.header("📁 Kategori Chat")
        
        # Initialize current category jika belum ada
        if "current_category" not in st.session_state:
            st.session_state.current_category = "Diagnosis ICD10 Rawat Inap"
        
        # Daftar kategori medical diagnosis ICD10
        categories = [
            "Diagnosis ICD10 Rawat Inap", 
            "Diagnosis ICD10 Rawat Jalan"
        ]
        
        # Tampilkan kategori sebagai radio buttons
        selected_category = st.radio(
            "Pilih kategori diagnosis:",
            categories,
            index=categories.index(st.session_state.current_category)
        )
        
        # Update current category jika berubah
        if selected_category != st.session_state.current_category:
            st.session_state.current_category = selected_category
            
            # Buat session baru untuk kategori baru
            create_new_session(st.session_state.username, selected_category)
            st.rerun()
        
        # Tampilkan info kategori aktif dan session
        st.info(f"📋 Kategori aktif: **{st.session_state.current_category}**")
        
        # Display session info jika ada
        if "current_session_id" in st.session_state:
            st.caption(f"🔗 Session: {st.session_state.current_session_id[:8]}...")
        
        # Reset Session Button
        st.markdown("---")
        st.subheader("🔄 Reset Session")
        
        if st.button("🗑️ Reset Chat", use_container_width=True, help="Hapus semua chat dan mulai session baru"):
            reset_current_session()
            st.rerun()

def reset_current_session():
    """
    Reset session saat ini - hapus dari Redis dan buat session baru
    """
    if "current_session_id" in st.session_state:
        # Hapus session dari Redis
        session_deleted = redis_session_manager.delete_session(st.session_state.current_session_id)
        
        if session_deleted:
            st.success("✅ Session berhasil di-reset!")
        
        # Buat session baru
        new_session_id = redis_session_manager.create_session(
            st.session_state.username, 
            st.session_state.current_category
        )
        
        # Update session state
        st.session_state.current_session_id = new_session_id
        st.session_state.chat_history = []
        
        st.info(f"🆕 Session baru dibuat: {new_session_id[:8]}...")

def create_new_session(user_id: str, category: str):
    """
    Membuat session baru atau menggunakan session yang sudah ada
    
    Args:
        user_id (str): ID user
        category (str): Kategori chat
    """
    # Cek apakah sudah ada session untuk user dan kategori ini
    existing_session_id = redis_session_manager.get_user_session(user_id, category)
    
    if existing_session_id:
        # Gunakan session yang sudah ada
        st.session_state.current_session_id = existing_session_id
        
        # Load chat history dari Redis
        session_data = redis_session_manager.get_session(existing_session_id)
        if session_data and "chat_history" in session_data:
            st.session_state.chat_history = session_data["chat_history"]
        else:
            st.session_state.chat_history = []
    else:
        # Buat session baru
        new_session_id = redis_session_manager.create_session(user_id, category)
        st.session_state.current_session_id = new_session_id
        st.session_state.chat_history = []

def show_main_chat():
    """
    Menampilkan area chat utama dengan input dan riwayat chat
    Menggunakan Redis untuk session management dan response polling
    """
    # Pastikan session sudah dibuat
    if "current_session_id" not in st.session_state:
        create_new_session(st.session_state.username, st.session_state.current_category)
    
    # Initialize chat history jika belum ada
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    # Sinkronisasi chat history dari Redis
    sync_chat_history_from_redis()
    
    # Display chat history
    st.subheader(f"💬 Chat - {st.session_state.current_category}")
    
    # Container untuk chat messages
    chat_container = st.container()
    
    with chat_container:
        # Tampilkan semua pesan dalam chat history
        for i, msg in enumerate(st.session_state.chat_history):
            if msg["role"] == "user":
                # Pesan dari user (sebelah kanan)
                message(msg["content"], is_user=True, key=f"user_{i}")
            else:
                # Pesan dari assistant/bot (sebelah kiri)
                message(msg["content"], is_user=False, key=f"bot_{i}")
                
                # Cek apakah ini streaming message
                if msg.get("is_streaming", False):
                    st.markdown("⏳ **Menunggu response dari AI...**", unsafe_allow_html=True)
    
    # Cek apakah ada pending response
    check_pending_response()
    
    # Chat input form
    with st.form(key="chat_form", clear_on_submit=True):
        # File upload option in chat
        uploaded_file = st.file_uploader(
            "📎 Upload file PDF (opsional)",
            type=['pdf'],
            help="Upload file PDF untuk dianalisa bersama dengan pertanyaan Anda"
        )
        
        col1, col2 = st.columns([4, 1])
        
        with col1:
            user_input = st.text_area(
                "Ketik pesan Anda:",
                placeholder=f"Tanyakan sesuatu tentang {st.session_state.current_category.lower()}...",
                height=100,
                label_visibility="collapsed"
            )
        
        with col2:
            st.write("")  # Spacer
            st.write("")  # Spacer
            submit_button = st.form_submit_button("📤 Kirim", use_container_width=True)
    
    # Process chat input
    if submit_button and (user_input.strip() or uploaded_file):
        process_chat_message(user_input, uploaded_file)

def sync_chat_history_from_redis():
    """
    Sinkronisasi chat history dari Redis session
    Handle streaming messages dan partial updates
    """
    if "current_session_id" not in st.session_state:
        return
    
    session_data = redis_session_manager.get_session(st.session_state.current_session_id)
    if session_data and "chat_history" in session_data:
        # Selalu update untuk handle streaming changes
        redis_history = session_data["chat_history"]
        current_history = st.session_state.chat_history
        
        # Update jika ada perubahan jumlah message atau content streaming
        needs_update = False
        
        if len(redis_history) != len(current_history):
            needs_update = True
        else:
            # Cek apakah ada streaming message yang berubah
            for i, (redis_msg, current_msg) in enumerate(zip(redis_history, current_history)):
                if (redis_msg.get("content") != current_msg.get("content") or 
                    redis_msg.get("is_streaming") != current_msg.get("is_streaming")):
                    needs_update = True
                    break
        
        if needs_update:
            st.session_state.chat_history = redis_history

def check_pending_response():
    """
    Cek apakah ada response yang sedang pending dari n8n
    """
    if "current_session_id" not in st.session_state:
        return
    
    session_data = redis_session_manager.get_session(st.session_state.current_session_id)
    if session_data and session_data.get("pending_response", False):
        # Tampilkan spinner untuk pending response
        with st.spinner("⏳ Menunggu response dari AI..."):
            # Auto refresh setiap 2 detik untuk cek response baru
            time.sleep(2)
            st.rerun()

def process_chat_message(user_input, uploaded_file=None):
    """
    Memproses pesan chat dari user dan file upload (jika ada), lalu kirim ke n8n dengan session tracking
    
    Args:
        user_input (str): Pesan yang diketik user
        uploaded_file: File PDF yang diupload (opsional)
    """
    
    # Validasi file PDF jika ada upload
    if uploaded_file is not None:
        # Validasi apakah file benar-benar PDF
        if not uploaded_file.type == "application/pdf":
            st.error("❌ File harus berformat PDF!")
            return
        
        # Validasi ukuran file (maksimal 10MB)
        if uploaded_file.size > 10 * 1024 * 1024:  # 10MB
            st.error("❌ Ukuran file terlalu besar! Maksimal 10MB.")
            return
    
    # Buat pesan untuk ditampilkan di chat
    if uploaded_file is not None:
        if user_input.strip():
            message_content = f"📎 **File:** {uploaded_file.name}\n\n**Pertanyaan:** {user_input}"
        else:
            message_content = f"📎 **File diupload:** {uploaded_file.name}\n\nSilakan analisa file ini untuk kategori {st.session_state.current_category}"
            user_input = f"Analisa file {uploaded_file.name} untuk kategori {st.session_state.current_category}"
    else:
        message_content = user_input
    
    # Tambahkan pesan user ke Redis session
    session_id = st.session_state.current_session_id
    redis_session_manager.add_message_to_session(session_id, "user", message_content)
    
    # Update local chat history
    st.session_state.chat_history.append({
        "role": "user",
        "content": message_content
    })
    
    # Set pending response status
    redis_session_manager.set_pending_response(session_id, True)
    
    # Tampilkan loading spinner saat menunggu response
    with st.spinner("Mengirim ke n8n..."):
        # Kirim langsung ke n8n dengan session ID
        ai_response = send_to_n8n(
            message=user_input if user_input.strip() else f"Analisa file untuk {st.session_state.current_category}",
            pdf_file=uploaded_file,
            category=st.session_state.current_category,
            session_id=session_id
        )
    
    # Jika response langsung (non-async), tambahkan ke chat history
    if ai_response and not ai_response.startswith("⏳"):
        # Response langsung dari n8n (fallback mode)
        redis_session_manager.add_message_to_session(session_id, "assistant", ai_response)
        redis_session_manager.set_pending_response(session_id, False)
        
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": ai_response
        })
    else:
        # Response async, tampilkan status pending
        st.info("⏳ Pesan telah dikirim. Menunggu response dari AI...")
    
    # Refresh halaman untuk menampilkan pesan baru
    st.rerun()