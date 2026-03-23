"""
Demand Generator
================

Define traffic demand with vehicle types, flows, and routes.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core import VehicleType, Flow, RouteGenerator, kmh_to_ms
from src.ui.state import get_session_manager
from src.utils.logger import get_logger, LoggedOperation

# Initialize
session = get_session_manager()
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Demand Generator - ClickSUMO",
    page_icon="🚗",
    layout="wide"
)

# Header
st.markdown('<h1>🚗 Demand Generator</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Define vehicles and traffic demand</p>', unsafe_allow_html=True)

# Check if network exists
if not session.is_network_generated():
    st.warning("⚠️ Please generate a network first in Network Studio!")
    st.info("👈 Go to **🏗️ Network Studio** in the sidebar to create a network.")
    logger.log_user_action("Viewed Demand Generator - no network")
    st.stop()

# Tabs
tab1, tab2, tab3 = st.tabs(["🚙 Vehicle Types", "🔄 Traffic Flows", "📥 Generate Files"])

# =============================================================================
# VEHICLE TYPES TAB
# =============================================================================

with tab1:
    st.markdown("### 🚙 Define Vehicle Types")

    col1, col2 = st.columns([2, 1])

    with col1:
        with st.expander("➕ Add New Vehicle Type", expanded=True):
            c1, c2 = st.columns(2)

            with c1:
                vtype_id = st.text_input("Type ID", "car", key="vtype_id")
                vclass = st.selectbox("Vehicle Class",
                    ["passenger", "truck", "bus", "motorcycle", "bicycle", "pedestrian"],
                    key="vclass")
                length = st.number_input("Length (m)", 1.0, 20.0, 5.0, key="length")
                max_speed = st.number_input("Max Speed (km/h)", 20.0, 250.0, 180.0, key="max_speed")

            with c2:
                accel = st.number_input("Acceleration (m/s²)", 0.5, 5.0, 2.6, key="accel")
                decel = st.number_input("Deceleration (m/s²)", 1.0, 10.0, 4.5, key="decel")
                sigma = st.slider("Driver Imperfection", 0.0, 1.0, 0.5, key="sigma",
                    help="0 = perfect driver, 1 = very imperfect")
                color = st.color_picker("Color", "#FF0000", key="color")

            if st.button("➕ Add Vehicle Type", key="add_vtype"):
                vtype = {
                    "id": vtype_id,
                    "vclass": vclass,
                    "length": length,
                    "max_speed": kmh_to_ms(max_speed),
                    "accel": accel,
                    "decel": decel,
                    "sigma": sigma,
                    "color": color
                }
                session.add_vehicle_type(vtype)
                logger.info(f"Added vehicle type: {vtype_id}")
                st.success(f"✅ Added: {vtype_id}")
                st.rerun()

    with col2:
        st.markdown("### 📋 Current Types")
        vehicle_types = session.get_vehicle_types()
        if vehicle_types:
            for i, vt in enumerate(vehicle_types):
                st.markdown(f"""
                <span style="color:{vt['color']}; font-size: 1.5rem; margin-right: 8px;">●</span>
                <strong>{vt['id']}</strong> ({vt['vclass']})
                """, unsafe_allow_html=True)
                if st.button("🗑️ Remove", key=f"del_vtype_{i}"):
                    vehicle_types.pop(i)
                    session.set_vehicle_types(vehicle_types)
                    logger.info(f"Removed vehicle type: {vt['id']}")
                    st.rerun()
        else:
            st.info("No vehicle types defined yet")

# =============================================================================
# TRAFFIC FLOWS TAB
# =============================================================================

with tab2:
    st.markdown("### 🔄 Define Traffic Flows")

    col1, col2 = st.columns([2, 1])

    with col1:
        with st.expander("➕ Add New Flow", expanded=True):
            c1, c2 = st.columns(2)

            with c1:
                flow_id = st.text_input("Flow ID", "flow_1", key="flow_id")
                from_edge = st.text_input("From Edge", "N2C", key="from_edge",
                    help="Edge ID where vehicles enter")
                to_edge = st.text_input("To Edge", "C2S", key="to_edge",
                    help="Edge ID where vehicles exit")

            with c2:
                vtype_options = ["DEFAULT_VEHTYPE"] + [vt['id'] for vt in session.get_vehicle_types()]
                vtype = st.selectbox("Vehicle Type", vtype_options, key="flow_vtype")
                begin = st.number_input("Begin Time (s)", 0, 86400, 0, key="begin")
                end = st.number_input("End Time (s)", 0, 86400, 3600, key="end")
                vph = st.number_input("Vehicles per Hour", 10, 5000, 500, key="vph")

            if st.button("➕ Add Flow", key="add_flow"):
                flow = {
                    "id": flow_id,
                    "from_edge": from_edge,
                    "to_edge": to_edge,
                    "vtype": vtype,
                    "begin": begin,
                    "end": end,
                    "vph": vph
                }
                session.add_flow(flow)
                logger.info(f"Added traffic flow: {flow_id} ({vph} veh/h)")
                st.success(f"✅ Added: {flow_id}")
                st.rerun()

    with col2:
        st.markdown("### 📋 Current Flows")
        flows = session.get_flows()
        if flows:
            for i, fl in enumerate(flows):
                st.markdown(f"""
                <div style="background: rgba(255,255,255,0.03); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.1); margin-bottom: 8px;">
                    <strong>{fl['id']}</strong><br>
                    {fl['from_edge']} → {fl['to_edge']}<br>
                    {fl['vph']} veh/h
                </div>
                """, unsafe_allow_html=True)
                if st.button("🗑️ Remove", key=f"del_flow_{i}"):
                    flows.pop(i)
                    session.set_flows(flows)
                    logger.info(f"Removed flow: {fl['id']}")
                    st.rerun()
        else:
            st.info("No flows defined yet")

# =============================================================================
# GENERATE FILES TAB
# =============================================================================

with tab3:
    st.markdown("### 📥 Generate Route File")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Vehicle Types", len(session.get_vehicle_types()))
    with col2:
        st.metric("Traffic Flows", len(session.get_flows()))
    with col3:
        total_vph = sum(fl['vph'] for fl in session.get_flows())
        st.metric("Total Vehicles/Hour", total_vph)

    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🔨 Generate Route File", type="primary", use_container_width=True):
            with LoggedOperation(logger, "Route file generation"):
                try:
                    with st.spinner("Generating route file..."):
                        os.makedirs("outputs", exist_ok=True)

                        routes = RouteGenerator()

                        # Add vehicle types
                        for vt in session.get_vehicle_types():
                            routes.add_vehicle_type(VehicleType(
                                id=vt['id'],
                                vclass=vt['vclass'],
                                length=vt['length'],
                                max_speed=vt['max_speed'],
                                accel=vt['accel'],
                                decel=vt['decel'],
                                sigma=vt['sigma'],
                                color=vt['color']
                            ))

                        # Add flows
                        for fl in session.get_flows():
                            routes.add_flow(Flow(
                                id=fl['id'],
                                from_edge=fl['from_edge'],
                                to_edge=fl['to_edge'],
                                vtype=fl['vtype'],
                                begin=fl['begin'],
                                end=fl['end'],
                                vehs_per_hour=fl['vph']
                            ))

                        output_path = "outputs/network.rou.xml"
                        routes.save(output_path)

                        # Mark demand as generated
                        session.set_demand_generated(True)

                        logger.info(f"Route file generated: {len(session.get_vehicle_types())} types, {len(session.get_flows())} flows")
                        st.success("✅ Route file generated!")

                        with open(output_path, 'r') as f:
                            route_content = f.read()

                        st.download_button(
                            label="⬇️ Download network.rou.xml",
                            data=route_content,
                            file_name="network.rou.xml",
                            mime="application/xml",
                            use_container_width=True
                        )

                        # Preview
                        with st.expander("📄 Preview Route File"):
                            st.code(route_content[:2000] + ("..." if len(route_content) > 2000 else ""), language="xml")

                except Exception as e:
                    logger.error(f"Route generation failed: {e}", exc_info=True)
                    st.error(f"❌ Error generating route file: {str(e)}")

# Log page view
logger.log_user_action("Viewed Demand Generator page")
