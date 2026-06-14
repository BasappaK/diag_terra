import streamlit as st
import os
import pathlib

def get_subdirectories(path: str):
    try:
        p = pathlib.Path(path).resolve()
        subdirs = []
        for item in p.iterdir():
            try:
                if item.is_dir():
                    subdirs.append(item.name)
            except (PermissionError, FileNotFoundError):
                continue
        subdirs.sort()
        return subdirs
    except Exception:
        return []

def render_folder_browser():
    # Initialize session state variables for browser
    if "current_browse_path" not in st.session_state:
        # Default to user's workspace
        workspace_path = r"c:\BK\07_web_apps\diagnostic_doctor_multiverse"
        if os.path.exists(workspace_path):
            st.session_state.current_browse_path = str(pathlib.Path(workspace_path).resolve())
        else:
            st.session_state.current_browse_path = str(pathlib.Path.cwd().resolve())

    if "selected_folder" not in st.session_state:
        st.session_state.selected_folder = None

    if "show_browser" not in st.session_state:
        st.session_state.show_browser = False

    # Path Input field and Browse toggle button
    st.markdown("<p style='font-size: 0.85rem; font-weight: 500; margin: 0;'>Select Target Folder Absolute Directory Path:</p>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([8, 2])
    with col1:
        # Display the text input to view or type the folder path
        default_val = st.session_state.selected_folder or st.session_state.current_browse_path
        typed_path = st.text_input(
            label="Folder Path Input",
            label_visibility="collapsed",
            value=default_val,
            placeholder="Type or browse absolute folder path...",
            key="folder_path_input_text"
        )
        # If the user types a new valid folder path, sync it
        if typed_path != st.session_state.selected_folder:
            if os.path.isdir(typed_path):
                st.session_state.selected_folder = typed_path
                st.session_state.current_browse_path = typed_path
            else:
                st.session_state.selected_folder = None
    
    with col2:
        if st.button("📁 Browse...", width="stretch", key="browse_btn"):
            st.session_state.show_browser = not st.session_state.show_browser
            st.rerun()

    # Windows-style Browse Dialog container
    if st.session_state.show_browser:
        current_path = st.session_state.current_browse_path
        
        # We wrap the dialog in a custom styled card container
        st.markdown(
            """
            <div id="explorer-anchor"></div>
            <style>
            /* Style to reduce text size and padding of all elements in the browse dialog */
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div button {
                font-size: 0.72rem !important;
                padding: 2px 4px !important;
                min-height: 24px !important;
                height: 24px !important;
                line-height: 1.2 !important;
            }
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div button p {
                font-size: 0.72rem !important;
            }
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div p,
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div span,
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div label {
                font-size: 0.72rem !important;
            }
            div[data-testid="element-container"]:has(#explorer-anchor) ~ div div[data-testid="stVerticalBlockBorderWrapper"] {
                padding: 6px !important;
            }
            </style>
            <div style="background-color: rgba(255,255,255,0.015); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 14px; margin-top: 10px; margin-bottom: 10px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);">
                <div style="color: #f8fafc; font-size: 0.85rem; font-weight: 600; margin-bottom: 12px; font-family: 'Inter', sans-serif; display: flex; align-items: center; gap: 6px;">
                    🖥️ Browse For Folder
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # 1. NAVIGATION & ADDRESS BAR
        addr_col1, addr_col2, addr_col3 = st.columns([0.6, 0.6, 8.8])
        
        with addr_col1:
            # Back/Up arrow button
            parent_dir = str(pathlib.Path(current_path).parent)
            is_root = parent_dir == current_path
            if st.button("⬆️", disabled=is_root, help="Up to parent directory", key="explorer_nav_up", width="stretch"):
                st.session_state.current_browse_path = parent_dir
                st.rerun()
                
        with addr_col2:
            # Jump to Workspace shortcut icon button
            workspace_path = r"c:\BK\07_web_apps\diagnostic_doctor_multiverse"
            if st.button("🏠", help="Go to Project Workspace", key="explorer_nav_home", width="stretch"):
                st.session_state.current_browse_path = workspace_path
                st.rerun()
                
        with addr_col3:
            # Styled Address Bar showing the path
            st.markdown(
                f"""
                <div style="background-color: rgba(0,0,0,0.25); border: 1px solid rgba(255,255,255,0.08); padding: 5px 12px; border-radius: 6px; font-size: 0.8rem; font-family: monospace; color: #60a5fa; line-height: 1.5; white-space: nowrap; overflow-x: auto; overflow-y: hidden; width: 100%; box-sizing: border-box;">
                    {current_path}
                </div>
                """, 
                unsafe_allow_html=True
            )
            
        st.write("")

        # 2. DUAL-PANE WORKSPACE (Left: Quick Access Sidebar, Right: Directory Listing)
        pane_left, pane_right = st.columns([2, 8])
        
        # Left pane (Quick Access Navigation Sidebar)
        with pane_left:
            st.markdown("<p style='font-size: 0.75rem; font-weight: 600; color: #a1a1aa; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;'>Quick access</p>", unsafe_allow_html=True)
            
            # Workspace Shortcut
            workspace_path = r"c:\BK\07_web_apps\diagnostic_doctor_multiverse"
            if os.path.exists(workspace_path):
                if st.button("📁 Workspace", width="stretch", key="qa_workspace"):
                    st.session_state.current_browse_path = workspace_path
                    st.rerun()
            
            # Root Drive Shortcut
            root_drive = str(pathlib.Path(current_path).anchor)
            drive_name = root_drive.strip(chr(92))
            if st.button(f"🖥️ Drive ({drive_name})", width="stretch", key="qa_root"):
                st.session_state.current_browse_path = root_drive
                st.rerun()
                
            # Desktop/User Profile shortcut
            user_profile = os.environ.get("USERPROFILE")
            if user_profile and os.path.exists(user_profile):
                if st.button("👤 Profile", width="stretch", key="qa_user"):
                    st.session_state.current_browse_path = user_profile
                    st.rerun()

        # Right pane (Main Directory Contents Pane)
        with pane_right:
            st.markdown("<p style='font-size: 0.75rem; font-weight: 600; color: #a1a1aa; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;'>Name</p>", unsafe_allow_html=True)
            
            # Fetch subfolders
            subdirs = get_subdirectories(current_path)
            
            if subdirs:
                # Scrollable vertical container of directory items
                with st.container(height=180, border=True):
                    cols = st.columns(2)
                    for idx, subdir in enumerate(subdirs):
                        col_idx = idx % 2
                        with cols[col_idx]:
                            # Each subfolder is a clean wide button
                            if st.button(f"📁 {subdir}", key=f"explorer_dir_{idx}", width="stretch"):
                                new_path = str(pathlib.Path(current_path) / subdir)
                                st.session_state.current_browse_path = new_path
                                st.rerun()
            else:
                st.info("This folder has no subdirectories.")
                
        st.write("")

        # 3. BOTTOM FOOTER CONTROLS (Select Folder / Cancel)
        st.markdown("<hr style='margin: 10px 0; border-color: rgba(255,255,255,0.08);' />", unsafe_allow_html=True)
        foot_col1, foot_col2 = st.columns([6.5, 3.5])
        
        with foot_col1:
            st.markdown(
                f"""
                <div style="font-size: 0.8rem; color: #a1a1aa; padding-top: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    Folder: <b style="color: #60a5fa;">{os.path.basename(current_path) or current_path}</b>
                </div>
                """,
                unsafe_allow_html=True
            )
            
        with foot_col2:
            btn_cancel, btn_ok = st.columns(2)
            with btn_cancel:
                if st.button("Cancel", width="stretch", key="explorer_cancel"):
                    st.session_state.show_browser = False
                    st.rerun()
            with btn_ok:
                if st.button("OK", type="primary", width="stretch", key="explorer_select"):
                    st.session_state.selected_folder = current_path
                    st.session_state.show_browser = False
                    st.rerun()
