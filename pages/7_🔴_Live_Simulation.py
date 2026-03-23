"""
Real-Time Simulation Dashboard

Interactive dashboard for live SUMO simulation monitoring and control.
Features:
- Live vehicle positions on map
- Real-time performance metrics
- Interactive controls (traffic lights, lane closures, rerouting)
- Event logging for reproducibility
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import time
from datetime import datetime

from src.ui.state import get_session_manager
from src.utils.logger import get_logger
from src.utils.config import get_config
from src.simulation.realtime_runner import (
    RealtimeSimulation,
    SimulationState,
    SimulationCommand,
    SimulationMetrics
)

# Initialize
logger = get_logger(__name__)
session = get_session_manager()
config = get_config()

st.set_page_config(
    page_title="Live Simulation - ClickSUMO",
    page_icon="🔴",
    layout="wide"
)

# Title
st.title("🔴 Live Simulation")
st.markdown("**Real-time SUMO simulation with interactive control**")

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")

    # Select configuration file
    outputs_dir = config.outputs_dir
    config_files = list(outputs_dir.glob("*.sumocfg"))

    if not config_files:
        st.warning("No SUMO configuration files found in outputs directory.")
        st.info(f"Generate a network and demand files first, then create a .sumocfg file in:\n`{outputs_dir}`")
        st.stop()

    selected_config = st.selectbox(
        "Configuration File",
        options=config_files,
        format_func=lambda x: x.name,
        help="Select SUMO configuration file to run"
    )

    # Simulation settings
    st.subheader("Settings")

    update_rate = st.slider(
        "Update Rate (Hz)",
        min_value=0.5,
        max_value=10.0,
        value=2.0,
        step=0.5,
        help="How often to update the dashboard (higher = smoother but more CPU)"
    )

    step_length = st.number_input(
        "Step Length (s)",
        min_value=0.1,
        max_value=1.0,
        value=1.0,
        step=0.1,
        help="Simulation time step in seconds"
    )

    use_gui = st.checkbox(
        "Show SUMO GUI",
        value=False,
        help="Launch SUMO with graphical interface (slower)"
    )

    st.divider()

    # Control buttons
    st.subheader("Controls")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("▶️ Start", use_container_width=True, type="primary"):
            # Initialize simulation
            sim = RealtimeSimulation(
                config_file=selected_config,
                update_rate=update_rate,
                gui=use_gui,
                step_length=step_length
            )

            # Register callback
            def update_metrics(metrics: SimulationMetrics):
                session.set('realtime_metrics', {
                    'current_time': metrics.current_time,
                    'total_vehicles': metrics.total_vehicles,
                    'running_vehicles': metrics.running_vehicles,
                    'arrived_vehicles': metrics.arrived_vehicles,
                    'departed_vehicles': metrics.departed_vehicles,
                    'waiting_vehicles': metrics.waiting_vehicles,
                    'mean_speed': metrics.mean_speed,
                    'mean_waiting_time': metrics.mean_waiting_time,
                })

            sim.register_callback(update_metrics)

            # Start simulation
            if sim.start():
                session.set('realtime_sim', sim)
                st.success("Simulation started!")
                st.rerun()
            else:
                st.error("Failed to start simulation")

    with col2:
        sim = session.get('realtime_sim')
        if sim and sim.is_running():
            if st.button("⏸️ Pause", use_container_width=True):
                sim.pause()
                st.rerun()
        elif sim and sim.state == SimulationState.PAUSED:
            if st.button("▶️ Resume", use_container_width=True):
                sim.resume()
                st.rerun()

    if sim and sim.state != SimulationState.IDLE:
        if st.button("⏹️ Stop", use_container_width=True, type="secondary"):
            sim.stop()
            session.delete('realtime_sim')
            session.delete('realtime_metrics')
            st.success("Simulation stopped")
            st.rerun()

    st.divider()

    # Status indicator
    st.subheader("Status")
    sim = session.get('realtime_sim')
    if sim:
        state_colors = {
            SimulationState.IDLE: "🔘",
            SimulationState.INITIALIZING: "🟡",
            SimulationState.RUNNING: "🟢",
            SimulationState.PAUSED: "🟡",
            SimulationState.STOPPED: "🔴",
            SimulationState.ERROR: "❌"
        }
        st.markdown(f"{state_colors.get(sim.state, '🔘')} **{sim.state.value.upper()}**")
    else:
        st.markdown("🔘 **IDLE**")

# Main content
sim = session.get('realtime_sim')

if not sim or sim.state == SimulationState.IDLE:
    # Welcome screen
    st.info("👈 Configure simulation settings in the sidebar and click **Start** to begin.")

    st.markdown("""
    ### Features

    **Real-Time Monitoring:**
    - 🚗 Live vehicle positions on interactive map
    - 📊 Performance metrics dashboard (speed, delay, throughput)
    - 📈 Time-series charts
    - 🗺️ Edge-level traffic visualization

    **Interactive Control:**
    - 🚦 Change traffic light phases
    - 🚧 Close/open lanes
    - 🔀 Reroute individual vehicles
    - ⏸️ Pause/resume simulation

    **Reproducibility:**
    - 📝 All interventions logged with timestamps
    - 💾 Export intervention log for experiment reproduction
    - 📄 Scenario replay capability

    ### Requirements

    1. **Network file** (.net.xml) - Create in Network Studio
    2. **Route file** (.rou.xml) - Create in Demand Generator
    3. **Configuration file** (.sumocfg) - Combines network + routes
    4. **SUMO with TraCI** - Ensure SUMO is installed with TraCI support

    ### Getting Started

    1. Generate a network in **Network Studio**
    2. Create traffic demand in **Demand Generator**
    3. Create a `.sumocfg` file that references both files
    4. Return here and select the configuration file
    5. Click **Start** to launch the simulation

    """)

    st.stop()

# Simulation is running - show dashboard
metrics = session.get('realtime_metrics', {})

if not metrics:
    st.warning("Waiting for simulation data...")
    time.sleep(1)
    st.rerun()

# Dashboard layout
st.subheader("📊 Performance Dashboard")

# KPI cards
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Simulation Time",
        f"{metrics.get('current_time', 0):.1f}s",
        help="Current simulation time"
    )

with col2:
    st.metric(
        "Running Vehicles",
        metrics.get('running_vehicles', 0),
        help="Vehicles currently in the network"
    )

with col3:
    st.metric(
        "Arrived",
        metrics.get('arrived_vehicles', 0),
        help="Vehicles that completed their trip"
    )

with col4:
    st.metric(
        "Mean Speed",
        f"{metrics.get('mean_speed', 0):.1f} m/s",
        help="Average speed of all vehicles"
    )

with col5:
    st.metric(
        "Waiting Vehicles",
        metrics.get('waiting_vehicles', 0),
        help="Vehicles currently waiting (stopped)"
    )

st.divider()

# Two columns for visualizations and controls
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("🗺️ Vehicle Positions")

    # Get vehicle data
    vehicles = sim.get_vehicles() if sim else []

    if vehicles:
        # Create scatter plot of vehicle positions
        veh_df = pd.DataFrame([
            {
                'id': v.id,
                'x': v.position[0],
                'y': v.position[1],
                'speed': v.speed,
                'type': v.type,
                'edge': v.edge,
                'waiting_time': v.waiting_time
            }
            for v in vehicles
        ])

        fig = px.scatter(
            veh_df,
            x='x',
            y='y',
            color='speed',
            size='speed',
            hover_data=['id', 'type', 'edge', 'waiting_time'],
            title=f"Vehicle Positions ({len(vehicles)} vehicles)",
            color_continuous_scale='RdYlGn',
            labels={'speed': 'Speed (m/s)'}
        )

        fig.update_layout(
            height=400,
            xaxis_title="X Position (m)",
            yaxis_title="Y Position (m)",
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No vehicles in network yet...")

    # Edge statistics
    st.subheader("🛣️ Edge Statistics")

    edges = sim.get_edges() if sim else []

    if edges:
        edge_df = pd.DataFrame([
            {
                'Edge': e.id,
                'Vehicles': e.vehicle_count,
                'Speed (m/s)': e.mean_speed,
                'Occupancy (%)': e.occupancy * 100,
                'Travel Time (s)': e.travel_time
            }
            for e in edges
            if e.vehicle_count > 0  # Only show edges with vehicles
        ])

        if not edge_df.empty:
            # Sort by occupancy
            edge_df = edge_df.sort_values('Occupancy (%)', ascending=False).head(10)

            fig = px.bar(
                edge_df,
                x='Edge',
                y='Occupancy (%)',
                color='Speed (m/s)',
                hover_data=['Vehicles', 'Travel Time (s)'],
                title="Top 10 Most Congested Edges",
                color_continuous_scale='RdYlGn_r'
            )

            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No edge data available yet...")

    else:
        st.info("No edge data available yet...")

with col_right:
    st.subheader("🎛️ Interactive Controls")

    # Traffic light control
    with st.expander("🚦 Traffic Light Control", expanded=False):
        st.markdown("**Change traffic light phase**")

        tl_id = st.text_input("Traffic Light ID", placeholder="e.g., J0")
        phase_idx = st.number_input("Phase Index", min_value=0, max_value=7, value=0)

        if st.button("Change Phase", use_container_width=True):
            if tl_id:
                sim.change_traffic_light(tl_id, phase_idx)
                st.success(f"Changed {tl_id} to phase {phase_idx}")
                logger.info(f"Manual traffic light change: {tl_id} → phase {phase_idx}")
            else:
                st.error("Enter traffic light ID")

    # Lane closure control
    with st.expander("🚧 Lane Control", expanded=False):
        st.markdown("**Close or open lanes**")

        lane_id = st.text_input("Lane ID", placeholder="e.g., E0_0")

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Close Lane", use_container_width=True):
                if lane_id:
                    sim.close_lane(lane_id)
                    st.success(f"Closed lane {lane_id}")
                    logger.info(f"Manual lane closure: {lane_id}")
                else:
                    st.error("Enter lane ID")

        with col_b:
            if st.button("Open Lane", use_container_width=True):
                if lane_id:
                    sim.open_lane(lane_id)
                    st.success(f"Opened lane {lane_id}")
                    logger.info(f"Manual lane opening: {lane_id}")
                else:
                    st.error("Enter lane ID")

    # Vehicle rerouting
    with st.expander("🔀 Vehicle Rerouting", expanded=False):
        st.markdown("**Force vehicle to recalculate route**")

        vehicle_id = st.text_input("Vehicle ID", placeholder="e.g., flow1.0")

        if st.button("Reroute Vehicle", use_container_width=True):
            if vehicle_id:
                sim.reroute_vehicle(vehicle_id)
                st.success(f"Rerouted vehicle {vehicle_id}")
                logger.info(f"Manual rerouting: {vehicle_id}")
            else:
                st.error("Enter vehicle ID")

    st.divider()

    # Intervention log
    st.subheader("📝 Intervention Log")

    interventions = sim.get_interventions() if sim else []

    if interventions:
        int_df = pd.DataFrame(interventions)

        st.dataframe(
            int_df,
            use_container_width=True,
            height=200
        )

        # Download button
        csv = int_df.to_csv(index=False)
        st.download_button(
            "💾 Download Log (CSV)",
            data=csv,
            file_name=f"interventions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:
        st.info("No interventions yet")

    st.markdown("*All interventions are logged for experiment reproducibility*")

# Auto-refresh
if sim and sim.is_running():
    # Refresh every 1/update_rate seconds
    time.sleep(1.0 / update_rate)
    st.rerun()

# Footer
st.divider()
st.caption("Real-time simulation powered by SUMO TraCI • ClickSUMO Phase 2.1")
