"""
Halaman Login untuk Aplikasi Medical RAG Chat
Menangani autentikasi user sederhana dengan username/password
Menggunakan browser storage untuk persistent login
"""

import streamlit as st
from utils.browser_storage import BrowserStorage

def show_login_page():
    """
    Menampilkan halaman login dengan form username dan password
    Menggunakan session state untuk menyimpan status login
    Dengan browser storage untuk persistent login (6 jam)
    """
    
    # Initialize browser storage
    browser_storage = BrowserStorage()
    
    # Check if user is already logged in from browser storage
    if not st.session_state.get("logged_in", False):
        login_status = browser_storage.check_login_status()
        if login_status:
            st.session_state.logged_in = True
            st.session_state.username = login_status.get("username", "admin")
            st.rerun()
    
    # CSS untuk styling halaman login
    st.markdown("""
    <style>
    .main-title {
        text-align: center;
        color: #2E86AB;
        font-size: 2.5em;
        margin-bottom: 30px;
    }
    .login-container {
        max-width: 400px;
        margin: 0 auto;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Container untuk centering form login
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        # Title aplikasi
        st.markdown('<h1 class="main-title">🏥 Medical RAG Chat</h1>', unsafe_allow_html=True)
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        
        # Form login
        st.subheader("Login")
        
        # Input username
        username = st.text_input(
            "Username",
            placeholder="Masukkan username Anda",
            help="Gunakan username yang telah terdaftar"
        )
        
        # Input password
        password = st.text_input(
            "Password", 
            type="password",
            placeholder="Masukkan password Anda",
            help="Password untuk mengakses aplikasi"
        )
        
        # Tombol login
        if st.button("Login", use_container_width=True):
            # Validasi login sederhana (dalam implementasi nyata gunakan database)
            if validate_user(username, password):
                # Set session state jika login berhasil
                st.session_state.logged_in = True
                st.session_state.username = username
                
                # Simpan login status ke browser storage (expired 6 jam)
                browser_storage.set_login_storage(username)
                
                # Tampilkan pesan sukses
                st.success(f"Selamat datang, {username}!")
                st.rerun()  # Refresh halaman untuk redirect ke chat
            else:
                # Tampilkan pesan error jika login gagal
                st.error("Username atau password salah!")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Informasi admin credentials
        st.info("""
        **Admin Login:**
        - Username: `admin`
        - Password: `admin123`
        """)

def validate_user(username, password):
    """
    Fungsi untuk validasi admin credentials
    Hanya menerima akun admin
    
    Args:
        username (str): Username yang diinput user
        password (str): Password yang diinput user
    
    Returns:
        bool: True jika credentials valid, False jika tidak
    """
    
    # Admin credentials
    return username == "admin" and password == "admin123"