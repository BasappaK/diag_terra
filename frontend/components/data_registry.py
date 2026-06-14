import streamlit as st
import pandas as pd
from datetime import datetime
from frontend import api_client

def render_data_registry():
    st.subheader("📋 Advanced Global Diagnostic Registry Data Grid")
    
    if st.session_state.dataframe is None:
        st.info("Please ingest and analyze a folder in Tab 1 first.")
        return
        
    df_master = st.session_state.dataframe.copy()
    
    # --- COLLAPSIBLE EXCEL-STYLE COLUMN FILTERS GRID PANEL ---
    with st.expander("🔍 Filter Registry Database", expanded=False):
        row1_cols = st.columns(4)
        row2_cols = st.columns(4)
        
        # Row 1 Filters
        with row1_cols[0]:
            sel_file = st.multiselect("Filter File", options=sorted(df_master["File"].dropna().unique().tolist()))
        with row1_cols[1]:
            sel_module = st.multiselect("Filter Module", options=sorted(df_master["Module"].dropna().unique().tolist()))
        with row1_cols[2]:
            sel_code = st.multiselect("Filter DTC Code", options=sorted(df_master["Code"].dropna().unique().tolist()))
        with row1_cols[3]:
            sel_status = st.multiselect("Filter Issue Status", options=sorted(df_master["Issue Status"].dropna().unique().tolist()))
            
        # Row 2 Filters
        with row2_cols[0]:
            sel_prog = st.multiselect("Filter Program", options=sorted(df_master["Program name"].dropna().unique().tolist()))
        with row2_cols[1]:
            sel_auth = st.multiselect("Filter Author", options=sorted(df_master["Author"].dropna().unique().tolist()))
        with row2_cols[2]:
            sel_vin = st.multiselect("Filter VIN Number", options=sorted(df_master["VIN Number"].dropna().unique().tolist()))
        with row2_cols[3]:
            search_desc = st.text_input("Search Description Keyword", placeholder="Type search phrase...")

    # Filter operations mapped to master data cache copy
    df_filtered = df_master.copy()
    if sel_file:
        df_filtered = df_filtered[df_filtered["File"].isin(sel_file)]
    if sel_module:
        df_filtered = df_filtered[df_filtered["Module"].isin(sel_module)]
    if sel_code:
        df_filtered = df_filtered[df_filtered["Code"].isin(sel_code)]
    if sel_status:
        df_filtered = df_filtered[df_filtered["Issue Status"].isin(sel_status)]
    if sel_prog:
        df_filtered = df_filtered[df_filtered["Program name"].isin(sel_prog)]
    if sel_auth:
        df_filtered = df_filtered[df_filtered["Author"].isin(sel_auth)]
    if sel_vin:
        df_filtered = df_filtered[df_filtered["VIN Number"].isin(sel_vin)]
    if search_desc:
        df_filtered = df_filtered[df_filtered["Description"].str.contains(search_desc, case=False, na=False)]
        
    st.write("") 
    
    # --- PAGINATION CALCULATIONS ---
    if "registry_page_size" not in st.session_state:
        st.session_state.registry_page_size = 100
    if "registry_current_page" not in st.session_state:
        st.session_state.registry_current_page = 1

    total_rows = len(df_filtered)
    page_size_val = st.session_state.registry_page_size
    
    if page_size_val == "All":
        page_size_int = total_rows
        total_pages = 1
        current_page_val = 1
    else:
        page_size_int = int(page_size_val)
        total_pages = max(1, (total_rows + page_size_int - 1) // page_size_int)
        current_page_val = min(total_pages, max(1, st.session_state.registry_current_page))
        st.session_state.registry_current_page = current_page_val
        
    start_idx = (current_page_val - 1) * page_size_int
    end_idx = min(total_rows, current_page_val * page_size_int)
    df_page = df_filtered.iloc[start_idx:end_idx]
    
    # Versioning key for data editor state to safely force re-mount and reset values on submit
    if "registry_key_version" not in st.session_state:
        st.session_state.registry_key_version = 0
    editor_key = f"data_editor_registry_{st.session_state.registry_key_version}"

    # Immutable field configurations based on new column mappings
    all_disabled_fields = ["File", "Module", "Code", "Description", "Program name", "VIN Number", "Last Updated"]
    
    # Configure interactive columns (like status dropdown picker)
    status_options = ['New', 'Open', 'In Progress', 'Closed', 'Under Investigation']
    
    # Dynamic Data Editing Sheet Environment
    edited_df = st.data_editor(
        df_page, 
        disabled=all_disabled_fields, 
        hide_index=True, 
        width="stretch", 
        key=editor_key,
        column_config={
            "Issue Status": st.column_config.SelectboxColumn(
                "Issue Status",
                help="Select current status",
                width="medium",
                options=status_options,
                required=True
            ),
            "Comments": st.column_config.TextColumn(
                "Comments",
                help="Enter details and notes",
                width="large"
            ),
            "Author": st.column_config.TextColumn(
                "Author",
                help="Author or owner's name",
                width="medium"
            )
        }
    )
    
    # Render pagination controls at the bottom right corner
    col_empty, col_size, col_page, col_info = st.columns([5.5, 1.2, 0.8, 2.5])
    with col_size:
        st.selectbox(
            "Rows per page",
            options=[50, 100, 250, 500, "All"],
            key="registry_page_size",
            label_visibility="collapsed"
        )
    with col_page:
        if page_size_val != "All":
            st.number_input(
                "Page",
                min_value=1,
                max_value=total_pages,
                key="registry_current_page",
                step=1,
                label_visibility="collapsed"
            )
    with col_info:
        start_row = start_idx + 1 if total_rows > 0 else 0
        end_row = end_idx
        st.markdown(
            f"""
            <div style="font-size: 0.8rem; color: #a1a1aa; text-align: right; padding-top: 6px;">
                Showing <b>{start_row}</b>-<b>{end_row}</b> of <b>{total_rows:,}</b> entries
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    # Sync edits back to FastAPI backend using the editor state dictionary
    editor_state = st.session_state.get(editor_key)
    if editor_state and editor_state.get("edited_rows"):
        any_updated = False
        for str_idx, edits in editor_state["edited_rows"].items():
            pos = int(str_idx)
            # Map page position back to absolute index in df_page
            if pos < len(df_page):
                idx = df_page.index[pos]
                old_row = df_master.loc[idx]
                
                # Fetch edited fields or default to existing values
                new_comments = edits.get("Comments", old_row["Comments"])
                new_status = edits.get("Issue Status", old_row["Issue Status"])
                new_author = edits.get("Author", old_row["Author"])
                
                # If values have changed, push updates
                if (new_comments != old_row["Comments"] or 
                    new_status != old_row["Issue Status"] or 
                    new_author != old_row["Author"]):
                    
                    success = api_client.update_row(
                        index=idx,
                        comments=new_comments,
                        issue_status=new_status,
                        author=new_author
                    )
                    if success:
                        any_updated = True
                        last_updated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        # Update local state in-place to avoid complete network re-fetch
                        st.session_state.dataframe.loc[idx, "Comments"] = new_comments
                        st.session_state.dataframe.loc[idx, "Issue Status"] = new_status
                        st.session_state.dataframe.loc[idx, "Author"] = new_author
                        st.session_state.dataframe.loc[idx, "Last Updated"] = last_updated_time
                        
        if any_updated:
            st.session_state.registry_key_version += 1
            st.toast("✅ Grid changes saved! Timestamp updated.", icon="💾")
            st.rerun()

    # Excel Export Engine Utility Block
    st.write("---")
    st.subheader("📥 Export Records Hub")
    
    excel_bytes = api_client.export_excel()
    if excel_bytes:
        st.download_button(
            label="📥 Export Complete Matrix Records to Microsoft Excel (.xlsx)",
            data=excel_bytes,
            file_name=f"Diagnostic_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch"
        )
