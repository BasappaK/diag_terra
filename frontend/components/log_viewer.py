import streamlit as st
import time
from frontend import api_client
from frontend.components.folder_browser import render_folder_browser

def render_log_viewer():
    st.subheader("1. File Ingestion Configuration")
    
    # Check current backend status
    backend_status = api_client.get_status()
    st.session_state.is_processing = backend_status["is_processing"]
    st.session_state.processing_complete = backend_status["processing_complete"]
    
    # Retrieve data if not already cached in frontend session state
    if st.session_state.processing_complete and st.session_state.dataframe is None:
        st.session_state.dataframe = api_client.get_dataframe()
        
    # Render interactive folder browser
    render_folder_browser()
    
    selected_folder = st.session_state.get("selected_folder", None)

    if selected_folder and not st.session_state.is_processing and not st.session_state.processing_complete:
        st.markdown(
            f"""
            <div style="background-color: rgba(16, 185, 129, 0.08); border-left: 4px solid #10b981; padding: 6px 12px; border-radius: 4px; margin: 8px 0;">
                <span style="font-size: 0.85rem; font-weight: 600; color: #10b981;">Ready:</span>
                <code style="font-size: 0.8rem; margin-left: 4px;">{selected_folder}</code>
            </div>
            """,
            unsafe_allow_html=True
        )
        if st.button("🚀 Run Analysis", type="primary", width="stretch"):
            success = api_client.start_parse(selected_folder)
            if success:
                st.session_state.is_processing = True
                st.session_state.processing_complete = False
                st.session_state.dataframe = None
                st.rerun()
            else:
                st.error("Failed to connect to backend parser.")

    if st.session_state.processing_complete:
        if st.button("🔄 Reset / Parse New Folder Location", width="stretch"):
            api_client.reset_backend()
            st.session_state.processing_complete = False
            st.session_state.is_processing = False
            st.session_state.dataframe = None
            st.session_state.selected_folder = None
            st.rerun()

    # Fragment for pulling live log statuses from FastAPI
    @st.fragment(run_every=1.0)
    def render_live_logs():
        status = api_client.get_status()
        
        if status["is_processing"]:
            st.write("---")
            st.subheader("⚙️ Live Diagnostic Backend Engine Status")
            
            with st.container(height=160, border=True):
                for log in reversed(status["logs"]):
                    msg_txt = f"[{log['time']}] {log['message']}"
                    if log['level'] == 'success':
                        st.success(msg_txt)
                    elif log['level'] == 'warning':
                        st.warning(msg_txt)
                    elif log['level'] == 'error':
                        st.error(msg_txt)
                    else:
                        st.info(msg_txt)
                        
        elif status["processing_complete"] and st.session_state.dataframe is None:
            # Once complete, grab data, update state, and refresh outer page layout
            st.session_state.dataframe = api_client.get_dataframe()
            st.session_state.processing_complete = True
            st.session_state.is_processing = False
            st.rerun()

    if st.session_state.is_processing:
        render_live_logs()
