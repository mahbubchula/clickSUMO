"""
Network Studio
==============

Visual network design with templates, custom editor, and OSM import.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import os
import sys
import zipfile
import io
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core import NetworkGenerator
from src.network import list_templates, create_network
from src.ui.state import get_session_manager
from src.utils.logger import get_logger, LoggedOperation

# Initialize
session = get_session_manager()
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Network Studio - ClickSUMO",
    page_icon="🏗️",
    layout="wide"
)

# Header
st.markdown('<h1>🏗️ Network Studio</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Create and configure your road network</p>', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3 = st.tabs(["📋 Templates", "✏️ Custom Editor", "🗺️ OSM Import"])

# =============================================================================
# TEMPLATES TAB
# =============================================================================

with tab1:
    st.markdown("### 🎨 Choose a Network Template")

    templates = list_templates()

    template_icons = {
        "4way": "🚦",
        "3way": "🔀",
        "roundabout": "🔄",
        "grid": "🏙️",
        "corridor": "🛤️",
        "highway": "🛣️"
    }

    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown("**Select Template:**")
        selected_template = st.radio(
            "template",
            options=[t['key'] for t in templates],
            format_func=lambda x: f"{template_icons.get(x, '📍')} {[t['name'] for t in templates if t['key']==x][0]}",
            label_visibility="collapsed"
        )

    with col2:
        template_desc = {
            "4way": "Standard 4-way signalized intersection. Perfect for studying signal timing and queue dynamics.",
            "3way": "T-intersection (3-way). Common in residential areas and minor arterials.",
            "roundabout": "Modern roundabout with configurable arms. Great for comparing with signalized intersections.",
            "grid": "Grid network like downtown areas. Ideal for network-level analysis.",
            "corridor": "Arterial corridor with multiple signals. Perfect for signal coordination studies.",
            "highway": "Highway segment with on/off ramps. For freeway merge/diverge analysis."
        }

        st.info(f"ℹ️ {template_desc.get(selected_template, 'Select a template')}")

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Configuration based on template
    st.markdown("### ⚙️ Configure Parameters")

    if selected_template == "4way":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🛣️ Road Geometry**")
            arm_length = st.slider("Arm Length (m)", 100, 500, 200)
            lanes = st.slider("Lanes per Direction", 1, 4, 2)
        with col2:
            st.markdown("**🚗 Traffic Settings**")
            speed = st.slider("Speed Limit (km/h)", 30, 80, 50)
        with col3:
            st.markdown("**🚦 Signal Timing**")
            green_ns = st.slider("Green Time N-S (s)", 15, 60, 30)
            green_ew = st.slider("Green Time E-W (s)", 15, 60, 30)
            yellow = st.slider("Yellow Time (s)", 2, 5, 3)

        config = {
            "arm_length": arm_length,
            "lanes_per_arm": lanes,
            "speed_limit": speed,
            "green_time_ns": green_ns,
            "green_time_ew": green_ew,
            "yellow_time": yellow
        }

    elif selected_template == "grid":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🏙️ Grid Size**")
            rows = st.slider("Rows", 2, 10, 3)
            cols = st.slider("Columns", 2, 10, 3)
        with col2:
            st.markdown("**🛣️ Block Settings**")
            block_length = st.slider("Block Length (m)", 100, 500, 200)
            lanes = st.slider("Lanes", 1, 4, 2)
        with col3:
            st.markdown("**🚦 Signals**")
            speed = st.slider("Speed Limit (km/h)", 30, 80, 50)
            signalized = st.checkbox("Signalized Intersections", True)

        config = {
            "rows": rows,
            "cols": cols,
            "block_length": block_length,
            "lanes": lanes,
            "speed_limit": speed,
            "signalized": signalized
        }

    elif selected_template == "corridor":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🛤️ Corridor Layout**")
            num_int = st.slider("Number of Intersections", 2, 10, 5)
            spacing = st.slider("Spacing (m)", 200, 500, 300)
        with col2:
            st.markdown("**🛣️ Road Settings**")
            main_lanes = st.slider("Main Road Lanes", 2, 4, 3)
            cross_lanes = st.slider("Cross Street Lanes", 1, 3, 2)
        with col3:
            st.markdown("**🚗 Speed**")
            main_speed = st.slider("Main Road Speed (km/h)", 40, 80, 60)
            signalized = st.checkbox("Signalized", True)

        config = {
            "num_intersections": num_int,
            "spacing": spacing,
            "main_lanes": main_lanes,
            "cross_lanes": cross_lanes,
            "main_speed": main_speed,
            "signalized": signalized
        }

    elif selected_template == "roundabout":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🔄 Roundabout Size**")
            num_arms = st.slider("Number of Arms", 3, 6, 4)
            radius = st.slider("Radius (m)", 15, 50, 30)
        with col2:
            st.markdown("**🛣️ Approach Roads**")
            arm_length = st.slider("Arm Length (m)", 100, 300, 200)
            lanes = st.slider("Lanes per Arm", 1, 2, 1)
        with col3:
            st.markdown("**🔄 Circulating**")
            rb_lanes = st.slider("Roundabout Lanes", 1, 3, 2)
            speed = st.slider("Speed Limit (km/h)", 20, 50, 30)

        config = {
            "num_arms": num_arms,
            "radius": radius,
            "arm_length": arm_length,
            "lanes_per_arm": lanes,
            "roundabout_lanes": rb_lanes,
            "speed_limit": speed
        }

    elif selected_template == "highway":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🛣️ Highway Length**")
            length = st.slider("Length (m)", 1000, 5000, 2000)
            lanes = st.slider("Lanes", 2, 5, 3)
        with col2:
            st.markdown("**🚗 Speed**")
            speed = st.slider("Speed Limit (km/h)", 80, 130, 100)
        with col3:
            st.markdown("**🔀 Ramps**")
            num_ramps = st.slider("Number of Ramps", 1, 4, 2)
            ramp_lanes = st.slider("Ramp Lanes", 1, 2, 1)

        config = {
            "length": length,
            "lanes": lanes,
            "speed_limit": speed,
            "num_ramps": num_ramps,
            "ramp_lanes": ramp_lanes
        }

    elif selected_template == "3way":
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**🛣️ Road Geometry**")
            arm_length = st.slider("Arm Length (m)", 100, 500, 200)
            lanes = st.slider("Lanes per Arm", 1, 4, 2)
        with col2:
            st.markdown("**🚗 Settings**")
            speed = st.slider("Speed Limit (km/h)", 30, 80, 50)
            has_signal = st.checkbox("Has Traffic Signal", True)

        config = {
            "arm_length": arm_length,
            "lanes_per_arm": lanes,
            "speed_limit": speed,
            "has_signal": has_signal
        }

    else:
        config = {}

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Generate button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        generate_clicked = st.button("🔨 Generate Network", use_container_width=True, type="primary")

    if generate_clicked:
        with LoggedOperation(logger, f"Network generation: {selected_template}"):
            with st.spinner("🔄 Generating network..."):
                try:
                    network = create_network(selected_template, **config)

                    output_dir = "outputs"
                    os.makedirs(output_dir, exist_ok=True)
                    network.save_all(output_dir, "network")

                    # Save to session using SessionManager
                    session.set_network_xml(str(network))  # Store network object

                    files = [f for f in os.listdir(output_dir) if f.startswith("network.") and f.endswith(".xml")]

                    logger.info(f"Network generated: {selected_template} ({len(files)} files)")
                    st.success("✅ Network generated successfully!")

                    st.markdown("### 📥 Download Your Files")

                    cols = st.columns(len(files))
                    for i, f in enumerate(files):
                        filepath = os.path.join(output_dir, f)
                        with open(filepath, 'r') as file:
                            file_content = file.read()
                        with cols[i]:
                            st.download_button(
                                label=f"⬇️ {f}",
                                data=file_content,
                                file_name=f,
                                mime="application/xml",
                                key=f"download_{f}",
                                use_container_width=True
                            )

                    st.markdown("---")

                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                        for f in files:
                            filepath = os.path.join(output_dir, f)
                            zip_file.write(filepath, f)
                    zip_buffer.seek(0)

                    col1, col2, col3 = st.columns([1, 2, 1])
                    with col2:
                        st.download_button(
                            label="📦 Download ALL Files (ZIP)",
                            data=zip_buffer.getvalue(),
                            file_name="sumo_network.zip",
                            mime="application/zip",
                            key="download_all_zip",
                            use_container_width=True
                        )

                except Exception as e:
                    logger.error(f"Network generation failed: {e}", exc_info=True)
                    st.error(f"❌ Error: {str(e)}")

# =============================================================================
# CUSTOM EDITOR TAB
# =============================================================================

with tab2:
    st.markdown("### ✏️ Custom Network Editor")
    st.markdown('<p style="color: #94a3b8; font-weight: 500;">Build your network by adding nodes and edges manually</p>', unsafe_allow_html=True)

    st.info("🚧 Custom editor will be available soon. Use templates for now or import from OSM.")

    st.markdown("""
    **Coming features:**
    - Visual node placement
    - Interactive edge drawing
    - Connection configuration
    - Real-time network preview
    """)

# =============================================================================
# OSM IMPORT TAB
# =============================================================================

with tab3:
    st.markdown("### 🗺️ OpenStreetMap Import")
    st.markdown('<p style="color: #94a3b8; font-weight: 500;">Import real-world networks from OpenStreetMap</p>', unsafe_allow_html=True)

    st.info("🚧 OSM import feature coming in Phase 2.")

    st.markdown("""
    **Planned capabilities:**
    - Search by place name
    - Bounding box selection
    - OSM file upload
    - Network simplification options
    - Public transit import
    """)

# Log page view
logger.log_user_action("Viewed Network Studio page")
