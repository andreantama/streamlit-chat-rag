"""
Aplikasi Streamlit Chat RAG untuk Analisa Resume Medis
File utama yang mengatur routing dan konfigurasi aplikasi
"""

import streamlit as st
from pages.login import show_login_page
from pages.chat import show_chat_page

# Konfigurasi halaman Streamlit
st.set_page_config(
    page_title="Medical RAG Chat",  # Judul yang muncul di tab browser
    page_icon="🏥",  # Icon di tab browser
    layout="wide",  # Layout lebar untuk mengakomodasi sidebar dan chat
    initial_sidebar_state="expanded"  # Sidebar terbuka saat pertama load
)

def main():
    """
    Fungsi utama yang mengatur routing aplikasi
    - Jika belum login, tampilkan halaman login
    - Jika sudah login, tampilkan halaman chat
    """
    
    # Initialize session state untuk menyimpan status login
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    
    # Initialize session state untuk menyimpan username
    if "username" not in st.session_state:
        st.session_state.username = ""
    
    # Routing: cek status login untuk menentukan halaman yang ditampilkan
    if not st.session_state.logged_in:
        # Jika belum login, tampilkan halaman login
        show_login_page()
    else:
        # Jika sudah login, tampilkan halaman chat
        show_chat_page()

# Entry point aplikasi
if __name__ == "__main__":
    main()