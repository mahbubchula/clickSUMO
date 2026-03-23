"""
Batch Experiment Designer

Design and run systematic experiments with parameter sweeps and replications.
Features:
- Parameter sweep specification
- Multiple sweep types (full factorial, Latin Hypercube, random)
- Statistical replications with seed control
- Parallel execution
- Progress tracking with ETA
- Result aggregation and export
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import time
from datetime import datetime, timedelta

from src.ui.state import get_session_manager
from src.utils.logger import get_logger
from src.utils.config import get_config
from src.simulation.batch_runner import (
    BatchRunner,
    BatchExperiment,
    Parameter,
    SweepType
)

# Initialize
logger = get_logger(__name__)
session = get_session_manager()
config = get_config()

st.set_page_config(
    page_title="Batch Experiments - ClickSUMO",
    page_icon="🔬",
    layout="wide"
)

# Title
st.title("🔬 Batch Experiments")
st.markdown("**Design and run systematic experiments with parameter sweeps**")

# Tabs
tab1, tab2, tab3 = st.tabs(["📋 Design", "▶️ Run", "📊 Results"])

# Tab 1: Experiment Design
with tab1:
    st.header("Experiment Design")

    col1, col2 = st.columns([2, 1])

    with col1:
        # Basic information
        st.subheader("1. Basic Information")

        exp_name = st.text_input(
            "Experiment Name",
            placeholder="e.g., Traffic Signal Optimization",
            help="Short descriptive name for the experiment"
        )

        exp_description = st.text_area(
            "Description",
            placeholder="Describe the research question and objectives...",
            help="Detailed description of the experiment"
        )

        # Base configuration
        st.subheader("2. Base Configuration")

        outputs_dir = config.outputs_dir
        config_files = list(outputs_dir.glob("*.sumocfg"))

        if not config_files:
            st.warning("No SUMO configuration files found. Create a network and routes first.")
            st.stop()

        base_config = st.selectbox(
            "Base SUMO Configuration",
            options=config_files,
            format_func=lambda x: x.name,
            help="Base configuration that will be modified for each variant"
        )

        # Parameter specification
        st.subheader("3. Parameters")

        st.markdown("Define parameters to sweep over:")

        # Get existing parameters from session
        if 'batch_parameters' not in st.session_state:
            st.session_state.batch_parameters = []

        # Add parameter form
        with st.expander("➕ Add Parameter", expanded=len(st.session_state.batch_parameters) == 0):
            param_name = st.text_input("Parameter Name", placeholder="e.g., green_time")
            param_description = st.text_input("Description", placeholder="Green time for main approach (s)")

            # Values input
            values_input = st.text_input(
                "Values (comma-separated)",
                placeholder="e.g., 20, 30, 40, 50, 60",
                help="Enter values separated by commas"
            )

            if st.button("Add Parameter"):
                if param_name and values_input:
                    # Parse values
                    try:
                        values = [float(v.strip()) for v in values_input.split(',')]

                        param = Parameter(
                            name=param_name,
                            values=values,
                            description=param_description
                        )

                        st.session_state.batch_parameters.append(param)
                        st.success(f"Added parameter: {param_name}")
                        st.rerun()

                    except ValueError:
                        st.error("Invalid values. Use numbers separated by commas.")
                else:
                    st.error("Enter parameter name and values")

        # Display existing parameters
        if st.session_state.batch_parameters:
            st.markdown("**Defined Parameters:**")

            params_data = []
            for i, param in enumerate(st.session_state.batch_parameters):
                params_data.append({
                    'ID': i,
                    'Name': param.name,
                    'Values': f"{len(param.values)} values",
                    'Range': f"{min(param.values)} - {max(param.values)}",
                    'Description': param.description
                })

            df_params = pd.DataFrame(params_data)
            st.dataframe(df_params, use_container_width=True, hide_index=True)

            # Remove parameter
            param_to_remove = st.selectbox(
                "Remove parameter",
                options=range(len(st.session_state.batch_parameters)),
                format_func=lambda i: st.session_state.batch_parameters[i].name
            )

            if st.button("🗑️ Remove"):
                st.session_state.batch_parameters.pop(param_to_remove)
                st.rerun()

        else:
            st.info("No parameters defined yet. Add at least one parameter to proceed.")

        # Sweep configuration
        st.subheader("4. Sweep Configuration")

        col_a, col_b = st.columns(2)

        with col_a:
            sweep_type = st.selectbox(
                "Sweep Type",
                options=[
                    SweepType.FULL_FACTORIAL,
                    SweepType.LATIN_HYPERCUBE,
                    SweepType.RANDOM,
                    SweepType.GRID_SEARCH
                ],
                format_func=lambda x: x.value.replace('_', ' ').title(),
                help="Method for generating parameter combinations"
            )

        with col_b:
            replications = st.number_input(
                "Replications per Variant",
                min_value=1,
                max_value=100,
                value=3,
                help="Number of times to run each variant with different seeds"
            )

        base_seed = st.number_input(
            "Base Random Seed",
            min_value=0,
            max_value=9999,
            value=42,
            help="Base seed for reproducibility (each variant gets seed+index)"
        )

        # Execution settings
        st.subheader("5. Execution Settings")

        col_c, col_d = st.columns(2)

        with col_c:
            import os
            max_workers = st.number_input(
                "Parallel Workers",
                min_value=1,
                max_value=os.cpu_count() or 4,
                value=min(4, os.cpu_count() or 4),
                help=f"Number of parallel simulations (max: {os.cpu_count() or 4} cores)"
            )

        with col_d:
            avg_time = st.number_input(
                "Avg. Time per Variant (s)",
                min_value=1,
                max_value=600,
                value=30,
                help="Estimated time for one simulation (for duration estimation)"
            )

    with col2:
        st.subheader("📊 Experiment Summary")

        if st.session_state.batch_parameters:
            # Calculate total variants
            if sweep_type == SweepType.FULL_FACTORIAL:
                total_combos = 1
                for param in st.session_state.batch_parameters:
                    total_combos *= len(param.values)
            elif sweep_type == SweepType.LATIN_HYPERCUBE:
                total_combos = 50  # Default LHS samples
            elif sweep_type == SweepType.RANDOM:
                total_combos = 100  # Default random samples
            else:
                total_combos = 1

            total_variants = total_combos * replications

            st.metric("Parameters", len(st.session_state.batch_parameters))
            st.metric("Combinations", total_combos)
            st.metric("Replications", replications)
            st.metric("**Total Variants**", total_variants)

            st.divider()

            # Time estimation
            serial_time = total_variants * avg_time
            parallel_time = serial_time / max_workers

            st.markdown("**Time Estimate:**")
            st.metric(
                "Serial Execution",
                str(timedelta(seconds=int(serial_time))),
                help="If running one at a time"
            )
            st.metric(
                f"Parallel ({max_workers} workers)",
                str(timedelta(seconds=int(parallel_time))),
                help="With parallel execution"
            )

            st.divider()

            # Create experiment button
            if exp_name and base_config:
                if st.button("✅ Create Experiment", type="primary", use_container_width=True):
                    try:
                        runner = BatchRunner(max_workers=max_workers)

                        experiment = runner.create_experiment(
                            name=exp_name,
                            description=exp_description,
                            base_config=base_config,
                            parameters=st.session_state.batch_parameters,
                            sweep_type=sweep_type,
                            replications=replications,
                            base_seed=base_seed
                        )

                        session.set('current_experiment', experiment)
                        session.set('batch_runner', runner)

                        st.success(f"Experiment created: {experiment.experiment_id}")
                        st.info(f"Output directory: {experiment.output_dir}")

                        logger.info(f"Experiment created: {experiment.experiment_id}, {total_variants} variants")

                        # Switch to run tab
                        st.rerun()

                    except Exception as e:
                        st.error(f"Error creating experiment: {e}")
                        logger.error(f"Experiment creation error: {e}", exc_info=True)

            else:
                st.warning("Enter experiment name and select base config")

        else:
            st.info("Add parameters to see summary")

# Tab 2: Run Experiment
with tab2:
    st.header("Run Experiment")

    experiment = session.get('current_experiment')
    runner = session.get('batch_runner')

    if not experiment or not runner:
        st.info("👈 Create an experiment in the Design tab first")
        st.stop()

    # Experiment info
    st.subheader(f"📋 {experiment.name}")
    st.markdown(f"*{experiment.description}*")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Experiment ID", experiment.experiment_id[-12:])  # Show last 12 chars

    with col2:
        st.metric("Total Variants", len(experiment.variants))

    with col3:
        st.metric("Replications", experiment.replications)

    with col4:
        st.metric("Parameters", len(experiment.parameters))

    st.divider()

    # Run controls
    col_run1, col_run2 = st.columns([3, 1])

    with col_run1:
        if st.button("▶️ Start Experiment", type="primary", use_container_width=True):
            session.set('experiment_running', True)
            st.rerun()

    with col_run2:
        if st.button("📂 Open Output Dir", use_container_width=True):
            import subprocess
            subprocess.Popen(f'explorer "{experiment.output_dir}"')

    # Progress tracking
    if session.get('experiment_running', False):
        st.subheader("🔄 Running Experiment...")

        # Progress container
        progress_bar = st.progress(0)
        status_text = st.empty()
        metrics_container = st.container()

        # Progress callback
        def update_progress(completed, total, eta):
            progress = completed / total
            progress_bar.progress(progress)
            status_text.text(
                f"Completed: {completed}/{total} variants ({progress*100:.1f}%) | "
                f"ETA: {timedelta(seconds=int(eta))}"
            )

        try:
            # Run experiment
            results_df = runner.run_experiment(
                experiment,
                progress_callback=update_progress
            )

            session.set('experiment_results', results_df)
            session.set('experiment_running', False)

            st.success("✅ Experiment completed!")
            st.balloons()

            logger.info(f"Experiment {experiment.experiment_id} completed successfully")

        except Exception as e:
            st.error(f"❌ Experiment failed: {e}")
            logger.error(f"Experiment execution error: {e}", exc_info=True)
            session.set('experiment_running', False)

    else:
        st.info("Click **Start Experiment** to begin")

# Tab 3: Results
with tab3:
    st.header("Results")

    results_df = session.get('experiment_results')

    if results_df is None or results_df.empty:
        st.info("No results yet. Run an experiment first.")
        st.stop()

    # Results summary
    st.subheader("📊 Summary Statistics")

    # Metrics
    completed = len(results_df[results_df['status'] == 'completed'])
    failed = len(results_df[results_df['status'] == 'failed'])

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Variants", len(results_df))

    with col2:
        st.metric("Completed", completed, delta=None)

    with col3:
        st.metric("Failed", failed, delta=f"-{failed}" if failed > 0 else "0")

    with col4:
        success_rate = (completed / len(results_df)) * 100
        st.metric("Success Rate", f"{success_rate:.1f}%")

    st.divider()

    # Results table
    st.subheader("📋 Detailed Results")

    # Column selection
    all_columns = results_df.columns.tolist()
    display_columns = st.multiselect(
        "Select columns to display",
        options=all_columns,
        default=all_columns[:10]  # Show first 10 by default
    )

    if display_columns:
        st.dataframe(
            results_df[display_columns],
            use_container_width=True,
            height=400
        )

    # Download results
    csv = results_df.to_csv(index=False)
    st.download_button(
        "💾 Download Results (CSV)",
        data=csv,
        file_name=f"experiment_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

    st.divider()

    # Visualizations
    st.subheader("📈 Visualizations")

    # Select metrics to visualize
    numeric_columns = results_df.select_dtypes(include=['float64', 'int64']).columns.tolist()

    if numeric_columns:
        viz_type = st.selectbox(
            "Visualization Type",
            options=["Box Plot", "Scatter Plot", "Histogram", "Parallel Coordinates"]
        )

        if viz_type == "Box Plot":
            y_col = st.selectbox("Metric", options=numeric_columns)

            fig = px.box(
                results_df,
                y=y_col,
                title=f"{y_col} Distribution",
                points="all"
            )
            st.plotly_chart(fig, use_container_width=True)

        elif viz_type == "Scatter Plot":
            col_x, col_y = st.columns(2)
            with col_x:
                x_col = st.selectbox("X-axis", options=numeric_columns)
            with col_y:
                y_col = st.selectbox("Y-axis", options=numeric_columns, index=min(1, len(numeric_columns)-1))

            fig = px.scatter(
                results_df,
                x=x_col,
                y=y_col,
                color='replication',
                title=f"{y_col} vs {x_col}",
                trendline="ols"
            )
            st.plotly_chart(fig, use_container_width=True)

        elif viz_type == "Histogram":
            hist_col = st.selectbox("Metric", options=numeric_columns)

            fig = px.histogram(
                results_df,
                x=hist_col,
                nbins=30,
                title=f"{hist_col} Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)

        elif viz_type == "Parallel Coordinates":
            selected_cols = st.multiselect(
                "Metrics to compare",
                options=numeric_columns,
                default=numeric_columns[:5]
            )

            if selected_cols:
                fig = px.parallel_coordinates(
                    results_df,
                    dimensions=selected_cols,
                    title="Parallel Coordinates Plot"
                )
                st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No numeric columns available for visualization")

# Footer
st.divider()
st.caption("Batch experiment runner powered by multi-core processing • ClickSUMO Phase 2.2")
