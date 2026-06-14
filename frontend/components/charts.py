import streamlit as st
import plotly.express as px
import pandas as pd

def render_charts(df: pd.DataFrame):
    if df is None or df.empty:
        st.info("No data available to display charts.")
        return
        
    st.write("---")
    
    # Retrieve chart theme customization settings from session state
    color_mode = st.session_state.get("chart_color_mode", "Colorful")
    theme_color = st.session_state.get("chart_theme_color", "Blue")
    
    # Accent color mapping for solid elements
    solid_colors = {
        "Blue": "#2563eb",
        "Teal": "#0d9488",
        "Indigo": "#4f46e5",
        "Purple": "#9333ea",
        "Slate": "#475569"
    }
    theme_solid = solid_colors.get(theme_color, "#2563eb")
    
    # Monochromatic sequential palette mapping
    if color_mode == "Single Color / Monochromatic":
        if theme_color == "Blue":
            blue_palette = ["#93c5fd", "#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8", "#1e40af", "#1e3a8a"]
            seq_scale = blue_palette
            dtc_scale = blue_palette
            prog_scale = blue_palette
        elif theme_color == "Teal":
            teal_palette = ["#99f6e4", "#5eead4", "#2dd4bf", "#14b8a6", "#0d9488", "#0f766e", "#115e59"]
            seq_scale = teal_palette
            dtc_scale = teal_palette
            prog_scale = teal_palette
        elif theme_color == "Indigo":
            indigo_palette = ["#c7d2fe", "#a5b4fc", "#818cf8", "#6366f1", "#4f46e5", "#3730a3", "#312e81"]
            seq_scale = indigo_palette
            dtc_scale = indigo_palette
            prog_scale = indigo_palette
        elif theme_color == "Purple":
            purple_palette = ["#e9d5ff", "#d8b4fe", "#c084fc", "#a855f7", "#9333ea", "#7e22ce", "#581c87"]
            seq_scale = purple_palette
            dtc_scale = purple_palette
            prog_scale = purple_palette
        else: # Slate
            slate_palette = ["#cbd5e1", "#94a3b8", "#64748b", "#475569", "#334155", "#1e293b", "#0f172a"]
            seq_scale = slate_palette
            dtc_scale = slate_palette
            prog_scale = slate_palette
    else:
        seq_scale = None
        dtc_scale = px.colors.qualitative.Safe
        prog_scale = px.colors.qualitative.Pastel
    
    # Retrieve active filter selections from session state (defaults to empty lists)
    sel_programs = st.session_state.get("chart_filter_programs", [])
    sel_modules = st.session_state.get("chart_filter_modules", [])
    sel_codes = st.session_state.get("chart_filter_codes", [])
        
    # Hardcoded Hierarchies (DTC and Program)
    # DTC: Code -> Module -> Program name
    # Program: Program name -> Module -> Code
    dtc_hierarchy = ["Code", "Module", "Program name"]
    program_hierarchy = ["Program name", "Module", "Code"]
        
    # Apply filtering
    df_filtered = df.copy()
    if sel_programs:
        df_filtered = df_filtered[df_filtered["Program name"].isin(sel_programs)]
    if sel_modules:
        df_filtered = df_filtered[df_filtered["Module"].isin(sel_modules)]
    if sel_codes:
        df_filtered = df_filtered[df_filtered["Code"].isin(sel_codes)]
        
    if df_filtered.empty:
        st.warning("⚠️ No data matches the selected filters. Please adjust your filters in the 'Chart Filters' panel.")
        return

    # Check for heavy rendering
    has_vin_in_dtc = "VIN Number" in dtc_hierarchy
    has_vin_in_prog = "VIN Number" in program_hierarchy
    if (has_vin_in_dtc or has_vin_in_prog) and len(df_filtered) > 500:
        st.warning(f"⚠️ Warning: Rendering {len(df_filtered)} records with individual VIN Numbers may cause chart layout to become crowded and slow.")

    # --- EXECUTIVE KPI METRIC CARDS ---
    st.subheader("⚡ Executive Diagnostics Summary")
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    
    total_records = len(df_filtered)
    unique_dtcs = df_filtered['Code'].nunique()
    unique_programs = df_filtered['Program name'].nunique()
    open_issues = len(df_filtered[df_filtered['Issue Status'] == 'Open'])
    
    with kpi_col1:
        st.metric("Total DTC Records", f"{total_records:,}")
    with kpi_col2:
        st.metric("Unique DTC Codes", f"{unique_dtcs}")
    with kpi_col3:
        st.metric("Active Programs", f"{unique_programs}")
    with kpi_col4:
        st.metric("Open Issue Statuses", f"{open_issues}")
        
    st.write("---")
    
    # --- SIDE-BY-SIDE HIERARCHICAL DRILL-DOWN ANALYTICS ---
    col_hdr, col_settings = st.columns([8.2, 1.8])
    with col_hdr:
        st.subheader("🔍 Side-by-Side Multi-Perspective Drill-Down Tree")
    with col_settings:
        with st.popover("⚙️ Theme Settings", width="stretch"):
            st.markdown("**Chart Color Settings**")
            color_mode_sel = st.radio(
                "Color Palette Mode:",
                options=["Colorful", "Single Color / Monochromatic"],
                key="chart_color_mode"
            )
            if color_mode_sel == "Single Color / Monochromatic":
                st.selectbox(
                    "Accent Theme Color:",
                    options=["Blue", "Teal", "Indigo", "Purple", "Slate"],
                    key="chart_theme_color"
                )

    # Chart Filters Panel inside the Drill-Down Tree section
    with st.expander("🛠️ Chart Filters", expanded=False):
        filt_col1, filt_col2, filt_col3 = st.columns(3)
        with filt_col1:
            st.multiselect(
                "Filter by Program name:",
                options=sorted(df["Program name"].dropna().unique().tolist()),
                key="chart_filter_programs"
            )
        with filt_col2:
            st.multiselect(
                "Filter by Module:",
                options=sorted(df["Module"].dropna().unique().tolist()),
                key="chart_filter_modules"
            )
        with filt_col3:
            st.multiselect(
                "Filter by DTC Code:",
                options=sorted(df["Code"].dropna().unique().tolist()),
                key="chart_filter_codes"
            )
    # Retrieve active chart style from Session State (defaults to Linear Icicle Layout)
    chart_style = st.session_state.get("drilldown_chart_style", "Linear Icicle Layout")
    
    drilldown_col1, drilldown_col2 = st.columns(2)
    
    # Customize layout to look professional and space-optimized
    plotly_layout_kwargs = dict(
        margin=dict(t=40, l=10, r=10, b=10),
        height=400,
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0"
    )

    with drilldown_col1:
        path_str = " ➔ ".join(dtc_hierarchy)
        st.markdown(f"<p style='font-size: 0.9rem; font-weight: 600; text-align: center;'>Based on DTC ({path_str})</p>", unsafe_allow_html=True)
        
        if chart_style == "Radial Sunburst Layout":
            fig_dtc = px.sunburst(
                df_filtered, 
                path=dtc_hierarchy, 
                color_discrete_sequence=dtc_scale
            )
        elif chart_style == "Rectangular Nested Treemap Layout":
            fig_dtc = px.treemap(
                df_filtered, 
                path=dtc_hierarchy, 
                color_discrete_sequence=dtc_scale
            )
        else: # "Linear Icicle Layout"
            fig_dtc = px.icicle(
                df_filtered, 
                path=dtc_hierarchy, 
                color_discrete_sequence=dtc_scale
            )
            
        fig_dtc.update_layout(**plotly_layout_kwargs)
        st.plotly_chart(fig_dtc, width="stretch")
        
    with drilldown_col2:
        path_str = " ➔ ".join(program_hierarchy)
        st.markdown(f"<p style='font-size: 0.9rem; font-weight: 600; text-align: center;'>Based on Program ({path_str})</p>", unsafe_allow_html=True)
        
        if chart_style == "Radial Sunburst Layout":
            fig_prog = px.sunburst(
                df_filtered, 
                path=program_hierarchy, 
                color_discrete_sequence=prog_scale
            )
        elif chart_style == "Rectangular Nested Treemap Layout":
            fig_prog = px.treemap(
                df_filtered, 
                path=program_hierarchy, 
                color_discrete_sequence=prog_scale
            )
        else: # "Linear Icicle Layout"
            fig_prog = px.icicle(
                df_filtered, 
                path=program_hierarchy, 
                color_discrete_sequence=prog_scale
            )
            
        fig_prog.update_layout(**plotly_layout_kwargs)
        st.plotly_chart(fig_prog, width="stretch")
        
    # --- MINIMIZED STYLE SELECTION EXPANDER (UNDER THE CHARTS DISPLAY) ---
    with st.expander("🔄 Switch Chart Layout Style", expanded=False):
        selected_style = st.radio(
            "Choose Alternative Layout Representation Style:",
            options=["Linear Icicle Layout", "Radial Sunburst Layout", "Rectangular Nested Treemap Layout"],
            index=0 if chart_style == "Linear Icicle Layout" else (1 if chart_style == "Radial Sunburst Layout" else 2),
            key="drilldown_style_radio",
            horizontal=True
        )
        # If selection changed, store and rerun
        if selected_style != chart_style:
            st.session_state["drilldown_chart_style"] = selected_style
            st.rerun()
            
    st.write("---")
    

    # --- 2x2 GRID OF DETAILED BAR & METRIC CHARTS ---
    st.subheader("📊 Core Distribution Metrics")
    
    row1_col1, row1_col2 = st.columns(2)
    
    # Chart 1: Top 20 DTCs by count
    with row1_col1:
        code_counts = df_filtered['Code'].value_counts().reset_index().head(20)
        if len(code_counts.columns) == 2:
            code_counts.columns = ['Code', 'DTC Count']
        top_dtc_kwargs = {
            "x": 'Code',
            "y": 'DTC Count',
            "title": "Top DTCs by Count (Max 20)"
        }
        if color_mode == "Single Color / Monochromatic":
            top_dtc_kwargs["color"] = 'DTC Count'
            top_dtc_kwargs["color_continuous_scale"] = seq_scale
        else:
            top_dtc_kwargs["color"] = 'DTC Count'
            top_dtc_kwargs["color_continuous_scale"] = px.colors.sequential.Viridis
            
        fig_top_dtc = px.bar(code_counts, **top_dtc_kwargs)
        fig_top_dtc.update_layout(
            margin=dict(t=50, l=10, r=10, b=10),
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0"
        )
        st.plotly_chart(fig_top_dtc, width="stretch")
        
    # Chart 2: Top Modules by DTC count
    with row1_col2:
        module_counts = df_filtered['Module'].value_counts().reset_index()
        if len(module_counts.columns) == 2:
            module_counts.columns = ['Module', 'DTC Count']
        top_mod_kwargs = {
            "x": 'Module',
            "y": 'DTC Count',
            "title": "Top Modules by DTC Count"
        }
        if color_mode == "Single Color / Monochromatic":
            top_mod_kwargs["color"] = 'DTC Count'
            top_mod_kwargs["color_continuous_scale"] = seq_scale
        else:
            top_mod_kwargs["color"] = 'DTC Count'
            top_mod_kwargs["color_continuous_scale"] = px.colors.sequential.Plasma
            
        fig_top_mod = px.bar(module_counts, **top_mod_kwargs)
        fig_top_mod.update_layout(
            margin=dict(t=50, l=10, r=10, b=10),
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0"
        )
        st.plotly_chart(fig_top_mod, width="stretch")

    row2_col1, row2_col2 = st.columns(2)

    # Chart 3: Horizontal stacked bar chart: Module on Y, DTC Count on X, grouped by Issue Status
    with row2_col1:
        status_by_mod = df_filtered.groupby(['Module', 'Issue Status']).size().reset_index(name='DTC Count')
        fig_status_mod = px.bar(
            status_by_mod,
            x='DTC Count',
            y='Module',
            color='Issue Status',
            orientation='h',
            title="Module DTC Counts by Issue Status",
            color_discrete_sequence=dtc_scale,
            labels={'DTC Count': 'Count of DTCs', 'Module': 'System Module'}
        )
        fig_status_mod.update_layout(
            barmode='stack',
            yaxis={'categoryorder':'total ascending'},
            margin=dict(t=50, l=10, r=10, b=10),
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0"
        )
        st.plotly_chart(fig_status_mod, width="stretch")
        
    # Chart 4: Other Metrics: Donut chart for Program Name faults distribution
    with row2_col2:
        prog_counts = df_filtered['Program name'].value_counts().reset_index()
        if len(prog_counts.columns) == 2:
            prog_counts.columns = ['Program name', 'Fault Count']
        fig_donut = px.pie(
            prog_counts,
            values='Fault Count',
            names='Program name',
            hole=0.4,
            title="DTC Distribution by Program Name",
            color_discrete_sequence=prog_scale
        )
        fig_donut.update_layout(
            margin=dict(t=50, l=10, r=10, b=10),
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0"
        )
        st.plotly_chart(fig_donut, width="stretch")

    # Chart 5: Monthly Counts by Status
    row3_col1, row3_col2 = st.columns(2)
    with row3_col1:
        try:
            # Convert "Last Updated" to datetime
            df_filtered['Last Updated Datetime'] = pd.to_datetime(df_filtered['Last Updated'], errors='coerce')
            df_time = df_filtered.dropna(subset=['Last Updated Datetime']).copy()
            
            # Sort by Year-Month string
            df_time['Month'] = df_time['Last Updated Datetime'].dt.strftime('%Y-%m')
            
            # Group by Month and Issue Status
            issues_over_time = df_time.groupby(['Month', 'Issue Status']).size().reset_index(name='Issue Count')
            issues_over_time = issues_over_time.sort_values('Month')
            
            # Draw a beautiful stacked bar chart
            fig_time = px.bar(
                issues_over_time,
                x='Month',
                y='Issue Count',
                color='Issue Status',
                barmode='stack',
                title="Monthly Counts by Status",
                color_discrete_sequence=dtc_scale,
                labels={'Issue Count': 'Number of Issues', 'Month': 'Log Month'}
            )
            
            fig_time.update_layout(
                margin=dict(t=50, l=10, r=10, b=10),
                height=300,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0"
            )
            st.plotly_chart(fig_time, width="stretch")
        except Exception as e:
            st.error(f"Failed to generate monthly trend chart: {e}")
