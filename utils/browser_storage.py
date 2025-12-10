"""
Browser storage utilities untuk persistent login
Menggunakan Streamlit session state dengan timeout
"""

import streamlit as st
import time
from datetime import datetime, timedelta

class BrowserStorage:
    """
    Manager untuk persistent login dengan Streamlit session state
    """
    
    def __init__(self):
        self.login_duration_hours = 6
    
    def set_login_storage(self, username: str) -> None:
        """
        Simpan status login ke session state dengan expiry 6 jam
        
        Args:
            username (str): Username yang login
        """
        expiry_time = datetime.now() + timedelta(hours=self.login_duration_hours)
        
        # Simpan di session state Streamlit
        st.session_state.persistent_login = {
            "username": username,
            "login_time": datetime.now().isoformat(),
            "expiry_time": expiry_time.isoformat(),
            "logged_in": True
        }
    
    def get_login_storage(self) -> dict:
        """
        Ambil status login dari session state
        
        Returns:
            dict: Data login atau empty dict jika tidak ada/expired
        """
        if "persistent_login" in st.session_state:
            login_data = st.session_state.persistent_login
            
            try:
                expiry_time = datetime.fromisoformat(login_data.get("expiry_time", ""))
                now = datetime.now()
                
                if now < expiry_time:
                    return login_data
                else:
                    # Sudah expired, hapus
                    del st.session_state.persistent_login
            except:
                # Error parsing time, hapus data
                if "persistent_login" in st.session_state:
                    del st.session_state.persistent_login
        
        return {}
    
    def clear_login_storage(self) -> None:
        """
        Hapus status login dari session state (untuk logout)
        """
        if "persistent_login" in st.session_state:
            del st.session_state.persistent_login
    
    def check_login_status(self) -> dict:
        """
        Cek apakah user masih login berdasarkan session state
        
        Returns:
            dict: Login data jika valid, None jika tidak
        """
        login_data = self.get_login_storage()
        
        if login_data and isinstance(login_data, dict):
            if login_data.get("logged_in", False):
                return login_data
        
        return None
    
    def get_login_expiry_info(self) -> dict:
        """
        Dapatkan informasi expiry login
        
        Returns:
            dict: Informasi expiry time dan remaining time
        """
        login_data = self.get_login_storage()
        
        if login_data and isinstance(login_data, dict):
            try:
                expiry_time = datetime.fromisoformat(login_data.get("expiry_time", ""))
                now = datetime.now()
                remaining = expiry_time - now
                
                return {
                    "expiry_time": expiry_time,
                    "remaining_seconds": int(remaining.total_seconds()),
                    "remaining_hours": remaining.total_seconds() / 3600,
                    "is_valid": remaining.total_seconds() > 0
                }
            except:
                pass
        
        return {
            "expiry_time": None,
            "remaining_seconds": 0,
            "remaining_hours": 0,
            "is_valid": False
        }

# Global instance
browser_storage = BrowserStorage()