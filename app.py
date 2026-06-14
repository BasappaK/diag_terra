import streamlit as st
import os

# Set page configuration first
st.set_page_config(page_title="Vehicle Diagnostics Dashboard v1.2.0", layout="wide")

# Load and inject custom CSS for compact spacing and smaller text
css_path = os.path.join(os.path.dirname(__file__), "frontend", "style.css")
if os.path.exists(css_path):
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Import modular frontend components
from frontend import api_client
from frontend.components.log_viewer import render_log_viewer
from frontend.components.charts import render_charts
from frontend.components.data_registry import render_data_registry

# Initialize Session State
if 'is_processing' not in st.session_state:
    st.session_state.is_processing = False
if 'processing_complete' not in st.session_state:
    st.session_state.processing_complete = False
if 'dataframe' not in st.session_state:
    st.session_state.dataframe = None

# Streamlit Title Header & Version Badge
try:
    backend_status = api_client.get_status()
    api_version = backend_status.get("version", "1.2.0")
except Exception:
    api_version = "1.2.0"

# Streamlit Title Header & Version Badge
st.title("⚡ Production Vehicle Diagnostic Parser")
st.caption(f"🚀 Version {api_version} | Backend Parser Engine Connected")

# Set up tabs
tab1, tab2 = st.tabs(["📊 DTC Summary & Insights", "📋 Detailed Data Report"])

# --- TAB 1: Summary, Configuration, Logs & Visuals ---
with tab1:
    render_log_viewer()
    if st.session_state.dataframe is not None:
        render_charts(st.session_state.dataframe)

# --- TAB 2: Detailed Registry Editing & Export Grid ---
with tab2:
    render_data_registry()