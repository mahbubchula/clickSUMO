"""
Output Analyzer
===============

Analyze simulation results with interactive visualizations.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ui.state import get_session_manager
from src.utils.logger import get_logger

# Initialize
session = get_session_manager()
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Output Analyzer - ClickSUMO",
    page_icon="📊",
    layout="wide"
)

# Header
st.markdown('<h1>📊 Output Analyzer</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Analyze simulation results and generate reports</p>', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload & Parse", "📈 Visualizations", "🎨 Advanced Charts", "📋 Export"])

# =============================================================================
# UPLOAD & PARSE TAB
# =============================================================================

with tab1:
    st.markdown("### 📤 Upload SUMO Output Files")
    st.markdown('<p style="color: #94a3b8;">Support for multiple SUMO output formats</p>', unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("#### 📊 Core Output Files")

        tripinfo_file = st.file_uploader("Upload tripinfo.xml", type=['xml'], key="tripinfo",
                                        help="Contains vehicle trip information (duration, waiting time, etc.)")

        if tripinfo_file:
            try:
                tree = ET.parse(tripinfo_file)
                root = tree.getroot()

                trips = []
                for tripinfo in root.findall('tripinfo'):
                    trip_data = {
                        'id': tripinfo.get('id'),
                        'depart': float(tripinfo.get('depart', 0)),
                        'arrival': float(tripinfo.get('arrival', 0)),
                        'duration': float(tripinfo.get('duration', 0)),
                        'waitingTime': float(tripinfo.get('waitingTime', 0)),
                        'timeLoss': float(tripinfo.get('timeLoss', 0)),
                        'routeLength': float(tripinfo.get('routeLength', 0)),
                        'vType': tripinfo.get('vType', 'unknown')
                    }
                    trips.append(trip_data)

                session.set_trips_data(trips)
                logger.info(f"Loaded {len(trips)} trips from tripinfo.xml")
                st.success(f"✅ Loaded {len(trips)} trips")

                import pandas as pd
                df = pd.DataFrame(trips)
                st.dataframe(df.head(10), use_container_width=True)

            except Exception as e:
                logger.error(f"Error parsing tripinfo.xml: {e}", exc_info=True)
                st.error(f"❌ Error parsing file: {str(e)}")

        st.markdown("---")
        summary_file = st.file_uploader("Upload summary.xml", type=['xml'], key="summary",
                                       help="Contains step-by-step simulation statistics")

        if summary_file:
            try:
                tree = ET.parse(summary_file)
                root = tree.getroot()

                summary_data = []
                for step in root.findall('step'):
                    step_data = {
                        'time': float(step.get('time', 0)),
                        'loaded': int(step.get('loaded', 0)),
                        'inserted': int(step.get('inserted', 0)),
                        'running': int(step.get('running', 0)),
                        'waiting': int(step.get('waiting', 0)),
                        'ended': int(step.get('ended', 0)),
                        'meanSpeed': float(step.get('meanSpeed', 0)),
                        'meanWaitingTime': float(step.get('meanWaitingTime', 0))
                    }
                    summary_data.append(step_data)

                session.set_summary_data(summary_data)
                logger.info(f"Loaded {len(summary_data)} time steps from summary.xml")
                st.success(f"✅ Loaded {len(summary_data)} time steps")

            except Exception as e:
                logger.error(f"Error parsing summary.xml: {e}", exc_info=True)
                st.error(f"❌ Error parsing file: {str(e)}")

    with col2:
        st.markdown("#### 🌍 Environmental Data")

        emissions_file = st.file_uploader("Upload emissions.xml", type=['xml'], key="emissions",
                                         help="Contains vehicle emissions data (CO2, NOx, etc.)")

        if emissions_file:
            try:
                tree = ET.parse(emissions_file)
                root = tree.getroot()

                emissions = []
                for vehicle in root.findall('.//vehicle'):
                    emission_data = {
                        'id': vehicle.get('id'),
                        'time': float(vehicle.get('time', 0)),
                        'CO2': float(vehicle.get('CO2', 0)),
                        'CO': float(vehicle.get('CO', 0)),
                        'HC': float(vehicle.get('HC', 0)),
                        'NOx': float(vehicle.get('NOx', 0)),
                        'PMx': float(vehicle.get('PMx', 0)),
                        'fuel': float(vehicle.get('fuel', 0)),
                        'electricity': float(vehicle.get('electricity', 0))
                    }
                    emissions.append(emission_data)

                session.set_emissions_data(emissions)
                logger.info(f"Loaded emissions for {len(emissions)} records")
                st.success(f"✅ Loaded emissions for {len(emissions)} records")

            except Exception as e:
                logger.error(f"Error parsing emissions.xml: {e}", exc_info=True)
                st.error(f"❌ Error parsing file: {str(e)}")

# =============================================================================
# VISUALIZATIONS TAB
# =============================================================================

with tab2:
    st.markdown("### 📈 Interactive Visualizations")

    trips_data = session.get_trips_data()
    if not trips_data:
        st.info("📤 Please upload a tripinfo.xml file in Upload tab first")
    else:
        import pandas as pd
        import plotly.express as px
        import plotly.graph_objects as go

        df = pd.DataFrame(trips_data)

        # KPI Summary
        st.markdown("#### 📊 Key Performance Indicators")
        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Vehicles", len(df))
        col2.metric("Avg Duration", f"{df['duration'].mean():.1f}s")
        col3.metric("Avg Waiting Time", f"{df['waitingTime'].mean():.1f}s")
        col4.metric("Avg Time Loss", f"{df['timeLoss'].mean():.1f}s")

        st.markdown("---")

        # Travel Time Distribution
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### 🕐 Travel Time Distribution")
            fig_duration = px.histogram(df, x='duration', nbins=30,
                                       title="Trip Duration Distribution",
                                       labels={'duration': 'Duration (s)', 'count': 'Number of Vehicles'},
                                       color_discrete_sequence=['#8b5cf6'])
            fig_duration.update_layout(showlegend=False)
            st.plotly_chart(fig_duration, use_container_width=True)

        with col2:
            st.markdown("#### ⏱️ Waiting Time Distribution")
            fig_waiting = px.histogram(df, x='waitingTime', nbins=30,
                                      title="Waiting Time Distribution",
                                      labels={'waitingTime': 'Waiting Time (s)', 'count': 'Number of Vehicles'},
                                      color_discrete_sequence=['#06b6d4'])
            fig_waiting.update_layout(showlegend=False)
            st.plotly_chart(fig_waiting, use_container_width=True)

        # Time Loss Analysis
        st.markdown("#### 📉 Time Loss Analysis")
        fig_timeloss = px.box(df, y='timeLoss',
                             title="Time Loss Distribution (Box Plot)",
                             labels={'timeLoss': 'Time Loss (s)'},
                             color_discrete_sequence=['#6366f1'])
        st.plotly_chart(fig_timeloss, use_container_width=True)

        # Departure vs Arrival Timeline
        st.markdown("#### 🚦 Traffic Timeline")
        fig_timeline = go.Figure()
        fig_timeline.add_trace(go.Scatter(x=df['depart'], y=df.index,
                                         mode='markers', name='Departure',
                                         marker=dict(color='#8b5cf6', size=5)))
        fig_timeline.add_trace(go.Scatter(x=df['arrival'], y=df.index,
                                         mode='markers', name='Arrival',
                                         marker=dict(color='#6366f1', size=5)))
        fig_timeline.update_layout(title="Vehicle Departures and Arrivals",
                                  xaxis_title="Time (s)",
                                  yaxis_title="Vehicle Index",
                                  height=400)
        st.plotly_chart(fig_timeline, use_container_width=True)

        # Emissions Visualization (if available)
        emissions_data = session.get_emissions_data()
        if emissions_data:
            st.markdown("---")
            st.markdown("#### 🌍 Emissions Analysis")

            df_emissions = pd.DataFrame(emissions_data)

            col1, col2, col3 = st.columns(3)
            col1.metric("Total CO2", f"{df_emissions['CO2'].sum():.2f} mg")
            col2.metric("Total NOx", f"{df_emissions['NOx'].sum():.2f} mg")
            col3.metric("Total Fuel", f"{df_emissions['fuel'].sum():.2f} ml")

            emission_totals = {
                'CO2': df_emissions['CO2'].sum(),
                'CO': df_emissions['CO'].sum(),
                'NOx': df_emissions['NOx'].sum(),
                'PMx': df_emissions['PMx'].sum()
            }

            fig_emissions = px.bar(x=list(emission_totals.keys()), y=list(emission_totals.values()),
                                  title="Total Emissions by Type",
                                  labels={'x': 'Emission Type', 'y': 'Amount (mg)'},
                                  color=list(emission_totals.keys()),
                                  color_discrete_sequence=px.colors.qualitative.Set2)
            st.plotly_chart(fig_emissions, use_container_width=True)

# =============================================================================
# ADVANCED CHARTS TAB
# =============================================================================

with tab3:
    st.markdown("### 🎨 Advanced Visualizations")
    st.markdown('<p style="color: #94a3b8; font-weight: 500;">Publication-ready charts and detailed analysis</p>', unsafe_allow_html=True)

    trips_data = session.get_trips_data()
    if not trips_data:
        st.info("📤 Please upload tripinfo.xml file first")
    else:
        import pandas as pd
        import plotly.express as px

        df = pd.DataFrame(trips_data)

        # Violin plot for distribution comparison
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 🎻 Duration Distribution (Violin Plot)")
            fig_violin = px.violin(df, y='duration', box=True, points='all',
                                  title="Trip Duration Detailed Distribution",
                                  color_discrete_sequence=['#8b5cf6'])
            st.plotly_chart(fig_violin, use_container_width=True)

        with col2:
            st.markdown("#### 📦 Time Loss by Vehicle Type")
            if 'vType' in df.columns:
                fig_box_vtype = px.box(df, x='vType', y='timeLoss',
                                      title="Time Loss Distribution by Vehicle Type",
                                      color='vType')
                st.plotly_chart(fig_box_vtype, use_container_width=True)

        # 3D Scatter Plot
        if 'routeLength' in df.columns:
            st.markdown("#### 🌐 3D Performance Analysis")
            fig_3d = px.scatter_3d(df, x='routeLength', y='duration', z='waitingTime',
                                  color='timeLoss',
                                  title="3D: Route Length vs Duration vs Waiting Time",
                                  labels={'routeLength': 'Route Length (m)',
                                         'duration': 'Duration (s)',
                                         'waitingTime': 'Waiting Time (s)'},
                                  color_continuous_scale='Plasma')
            st.plotly_chart(fig_3d, use_container_width=True)

# =============================================================================
# EXPORT TAB
# =============================================================================

with tab4:
    st.markdown("### 📋 Export Analysis Report")

    trips_data = session.get_trips_data()
    if not trips_data:
        st.info("📤 Please upload tripinfo.xml file first")
    else:
        import pandas as pd
        df = pd.DataFrame(trips_data)

        st.markdown('<p style="color: #cbd5e1; font-size: 1.05rem; margin-bottom: 1.5rem; font-weight: 500;">Export your simulation data in various formats for further analysis, reporting, or integration with other tools.</p>', unsafe_allow_html=True)

        st.markdown("#### 📊 Statistical Summary")
        stats_summary = df[['duration', 'waitingTime', 'timeLoss']].describe()
        st.dataframe(stats_summary, use_container_width=True)

        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### 📄 Export as CSV")
            st.markdown('<p style="color: #94a3b8; font-size: 0.9rem;">Comma-separated values for spreadsheet applications</p>', unsafe_allow_html=True)
            csv = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name="sumo_analysis.csv",
                mime="text/csv",
                use_container_width=True,
                key="export_csv"
            )

        with col2:
            st.markdown("#### 📝 Export as JSON")
            st.markdown('<p style="color: #94a3b8; font-size: 0.9rem;">JSON format for web applications and APIs</p>', unsafe_allow_html=True)
            import json
            json_data = df.to_json(orient='records', indent=2)
            st.download_button(
                label="⬇️ Download JSON",
                data=json_data,
                file_name="sumo_analysis.json",
                mime="application/json",
                use_container_width=True,
                key="export_json"
            )

        st.markdown("---")
        st.markdown("#### 📐 Export LaTeX Table")
        latex_table = stats_summary.to_latex(float_format="%.2f")
        st.download_button(
            label="⬇️ Download LaTeX",
            data=latex_table,
            file_name="sumo_table.tex",
            mime="text/plain",
            use_container_width=True,
            key="export_latex"
        )

# Log page view
logger.log_user_action("Viewed Output Analyzer page")
