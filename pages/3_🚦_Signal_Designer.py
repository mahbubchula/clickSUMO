"""
Signal Designer
===============

Design and optimize traffic signal timing.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core import Phase, TrafficLight
from src.ui.state import get_session_manager
from src.utils.logger import get_logger, LoggedOperation

# Initialize
session = get_session_manager()
logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Signal Designer - ClickSUMO",
    page_icon="🚦",
    layout="wide"
)

# Header
st.markdown('<h1>🚦 Signal Designer</h1>', unsafe_allow_html=True)
st.markdown('<p style="color: #94a3b8; font-weight: 500;">Design and optimize traffic signals</p>', unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["🎨 Phase Editor", "⏱️ Webster's Optimization", "🔄 Coordination", "📊 Capacity Analysis"])

# =============================================================================
# PHASE EDITOR TAB
# =============================================================================

with tab1:
    st.markdown("### 🎨 Visual Traffic Signal Phase Editor")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("#### Signal Configuration")

        junction_id = st.text_input("Junction ID", "C", help="ID of the junction with traffic lights")
        signal_type = st.selectbox("Signal Type", ["static", "actuated", "delay_based"],
                                  help="Type of traffic light controller")

        num_phases = st.number_input("Number of Phases", min_value=2, max_value=8, value=4,
                                    help="Total number of signal phases")

        st.markdown("---")
        st.markdown("#### Define Phases")

        phases_list = session.get_signal_phases()

        for i in range(num_phases):
            with st.expander(f"Phase {i+1}", expanded=(i < 2)):
                phase_duration = st.number_input(f"Duration (s)", min_value=5, max_value=120, value=30, key=f"dur_{i}")

                state_help = "Enter signal state (G=Green, y=yellow, r=red). Example: 'GGGrrr' for 3 green, 3 red"
                phase_state = st.text_input(f"State", "GGGrrr", key=f"state_{i}", help=state_help)

                min_dur = st.number_input(f"Min Duration (actuated)", min_value=5, max_value=60, value=10, key=f"min_{i}")
                max_dur = st.number_input(f"Max Duration (actuated)", min_value=10, max_value=120, value=60, key=f"max_{i}")

                if st.button(f"Save Phase {i+1}", key=f"save_{i}"):
                    phase_data = {
                        "duration": phase_duration,
                        "state": phase_state,
                        "minDur": min_dur,
                        "maxDur": max_dur
                    }
                    # Update or append phase
                    if len(phases_list) <= i:
                        phases_list.append(phase_data)
                    else:
                        phases_list[i] = phase_data
                    session.set_signal_phases(phases_list)
                    logger.info(f"Saved signal phase {i+1}: {phase_duration}s, state={phase_state}")
                    st.success(f"✅ Phase {i+1} saved!")

    with col2:
        st.markdown("#### Preview & Generate")

        phases_list = session.get_signal_phases()
        if phases_list:
            st.markdown("**Current Phases:**")
            total_cycle = 0
            for i, phase in enumerate(phases_list):
                st.markdown(f"""
                <div style="background: rgba(255,255,255,0.03); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.08); margin-bottom: 8px;">
                    <strong>Phase {i+1}</strong><br>
                    Duration: {phase['duration']}s<br>
                    State: <code style="background: #2d3748; padding: 2px 4px; border-radius: 4px; color: #f8fafc;">{phase['state']}</code>
                </div>
                """, unsafe_allow_html=True)
                total_cycle += phase['duration']

            st.metric("Total Cycle Length", f"{total_cycle} seconds")

            st.markdown("---")

            if st.button("🔨 Generate Traffic Light File", type="primary", use_container_width=True):
                with LoggedOperation(logger, "Traffic light file generation"):
                    try:
                        tl = TrafficLight(id=junction_id, type=signal_type, programID="0")
                        for phase_data in phases_list:
                            tl.add_phase(Phase(
                                duration=phase_data['duration'],
                                state=phase_data['state'],
                                min_dur=phase_data['minDur'],
                                max_dur=phase_data['maxDur']
                            ))

                        os.makedirs("outputs", exist_ok=True)
                        output_path = "outputs/custom_signals.tll.xml"

                        root = ET.Element("additional")
                        tl_elem = tl.to_xml()
                        root.append(tl_elem)

                        tree = ET.ElementTree(root)
                        ET.indent(tree, space="    ")
                        tree.write(output_path, encoding="utf-8", xml_declaration=True)

                        logger.info(f"Traffic light file generated: {junction_id}, {len(phases_list)} phases, cycle={total_cycle}s")
                        st.success("✅ Traffic light file generated!")

                        with open(output_path, 'r') as f:
                            tl_content = f.read()

                        st.download_button(
                            label="⬇️ Download custom_signals.tll.xml",
                            data=tl_content,
                            file_name="custom_signals.tll.xml",
                            mime="application/xml",
                            use_container_width=True
                        )
                    except Exception as e:
                        logger.error(f"Traffic light generation failed: {e}", exc_info=True)
                        st.error(f"❌ Error: {str(e)}")
        else:
            st.info("Define and save phases to see preview")

# =============================================================================
# WEBSTER'S OPTIMIZATION TAB
# =============================================================================

with tab2:
    st.markdown("### ⏱️ Webster's Method for Optimal Signal Timing")
    st.markdown("Minimize delay using the Webster formula for optimal cycle length")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("#### Input Parameters")

        lost_time = st.number_input("Lost Time per Phase (s)", min_value=1, max_value=10, value=3,
                                   help="Time lost during each phase change (startup + clearance)")

        num_approaches = st.number_input("Number of Approaches", min_value=2, max_value=8, value=4)

        flows = []
        saturations = []

        for i in range(num_approaches):
            with st.expander(f"Approach {i+1}"):
                flow = st.number_input(f"Traffic Flow (veh/h)", min_value=0, max_value=3000, value=800, key=f"flow_{i}")
                saturation = st.number_input(f"Saturation Flow (veh/h)", min_value=1000, max_value=3600,
                                            value=1800, key=f"sat_{i}",
                                            help="Maximum flow capacity when green")
                flows.append(flow)
                saturations.append(saturation)

    with col2:
        st.markdown("#### Optimization Results")

        if st.button("🧮 Calculate Optimal Timing", type="primary"):
            with LoggedOperation(logger, "Webster's optimization"):
                try:
                    # Calculate critical flow ratios (y_i = q_i / s_i)
                    flow_ratios = [q/s for q, s in zip(flows, saturations)]
                    Y = sum(flow_ratios)  # Sum of critical flow ratios

                    if Y >= 1.0:
                        st.error("❌ Total flow ratio (Y) must be < 1.0. Reduce flows or increase saturation flows.")
                        st.info(f"Current Y = {Y:.2f}")
                    else:
                        # Webster's formula for optimal cycle length
                        L = lost_time * num_approaches  # Total lost time
                        C_opt = (1.5 * L + 5) / (1 - Y)

                        # Ensure reasonable bounds
                        C_opt = max(30, min(C_opt, 180))

                        # Calculate green times proportionally
                        effective_green_time = C_opt - L
                        green_times = []

                        for ratio in flow_ratios:
                            g_i = (ratio / Y) * effective_green_time
                            green_times.append(g_i)

                        st.success("✅ Optimization Complete!")

                        st.markdown("**Optimal Cycle Length:**")
                        st.metric("Cycle Time", f"{C_opt:.1f} seconds")

                        st.markdown("---")
                        st.markdown("**Green Times per Approach:**")

                        for i, (g, ratio) in enumerate(zip(green_times, flow_ratios)):
                            col_a, col_b, col_c = st.columns(3)
                            col_a.metric(f"Approach {i+1}", f"{g:.1f}s")
                            col_b.metric("Flow Ratio", f"{ratio:.2f}")
                            col_c.metric("Utilization", f"{(ratio * 100):.0f}%")

                        st.markdown("---")
                        st.markdown("**Performance Metrics:**")
                        avg_delay = (C_opt * (1 - Y)**2) / (2 * (1 - Y * C_opt / (C_opt - L)))
                        st.metric("Estimated Avg Delay", f"{avg_delay:.1f} seconds")

                        logger.info(f"Webster's optimization: C_opt={C_opt:.1f}s, Y={Y:.2f}, avg_delay={avg_delay:.1f}s")

                        # Save optimal timing
                        if st.button("💾 Save as Traffic Light Config"):
                            phases_list = []
                            yellow_time = 3

                            for i, g in enumerate(green_times):
                                # Green phase
                                state_green = ["r"] * num_approaches
                                state_green[i] = "G"
                                phases_list.append({
                                    "duration": int(g),
                                    "state": "".join(state_green),
                                    "minDur": int(g * 0.5),
                                    "maxDur": int(g * 1.5)
                                })
                                # Yellow phase
                                state_yellow = state_green.copy()
                                state_yellow[i] = "y"
                                phases_list.append({
                                    "duration": yellow_time,
                                    "state": "".join(state_yellow),
                                    "minDur": yellow_time,
                                    "maxDur": yellow_time
                                })

                            session.set_signal_phases(phases_list)
                            logger.info("Saved Webster's optimal timing to signal phases")
                            st.success("✅ Saved! Go to Phase Editor tab to generate file.")

                except Exception as e:
                    logger.error(f"Webster's optimization failed: {e}", exc_info=True)
                    st.error(f"❌ Error: {str(e)}")

# =============================================================================
# COORDINATION TAB
# =============================================================================

with tab3:
    st.markdown("### 🔄 Signal Coordination & Green Wave")
    st.info("🚧 **Coming Soon** - Offset calculation for coordinated signals")

    st.markdown("""
    **Planned Features:**
    - Calculate offsets for green wave progression
    - Bandwidth maximization
    - Bi-directional coordination
    - MAXBAND algorithm
    """)

# =============================================================================
# CAPACITY ANALYSIS TAB
# =============================================================================

with tab4:
    st.markdown("### 📊 Capacity Analysis")
    st.info("🚧 **Coming Soon** - Level of Service and capacity analysis")

    st.markdown("""
    **Planned Features:**
    - Level of Service (LOS) calculation
    - Delay estimation (HCM 2010)
    - Queue length analysis
    - Critical lane volume
    - V/C ratio analysis
    """)

# Log page view
logger.log_user_action("Viewed Signal Designer page")
