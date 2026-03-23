"""
Tests for real-time simulation runner.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

from src.simulation.realtime_runner import (
    RealtimeSimulation,
    SimulationState,
    SimulationCommand,
    SimulationMetrics,
    VehicleData,
    EdgeData
)


@pytest.mark.unit
class TestSimulationState:
    """Test SimulationState enum."""

    def test_simulation_states(self):
        """Test all simulation states exist."""
        assert SimulationState.IDLE.value == "idle"
        assert SimulationState.INITIALIZING.value == "initializing"
        assert SimulationState.RUNNING.value == "running"
        assert SimulationState.PAUSED.value == "paused"
        assert SimulationState.STOPPED.value == "stopped"
        assert SimulationState.ERROR.value == "error"


@pytest.mark.unit
class TestVehicleData:
    """Test VehicleData dataclass."""

    def test_vehicle_data_creation(self):
        """Test vehicle data creation."""
        veh = VehicleData(
            id="veh1",
            type="car",
            route="route1",
            position=(10.0, 20.0),
            speed=13.89,
            angle=45.0,
            edge="E1",
            lane=0,
            waiting_time=5.0
        )

        assert veh.id == "veh1"
        assert veh.type == "car"
        assert veh.position == (10.0, 20.0)
        assert veh.speed == 13.89


@pytest.mark.unit
class TestEdgeData:
    """Test EdgeData dataclass."""

    def test_edge_data_creation(self):
        """Test edge data creation."""
        edge = EdgeData(
            id="E1",
            vehicle_count=5,
            mean_speed=12.5,
            occupancy=0.3,
            travel_time=10.0
        )

        assert edge.id == "E1"
        assert edge.vehicle_count == 5
        assert edge.mean_speed == 12.5


@pytest.mark.unit
class TestSimulationMetrics:
    """Test SimulationMetrics dataclass."""

    def test_metrics_defaults(self):
        """Test default metric values."""
        metrics = SimulationMetrics()

        assert metrics.current_time == 0.0
        assert metrics.total_vehicles == 0
        assert metrics.running_vehicles == 0

    def test_metrics_with_values(self):
        """Test metrics with custom values."""
        metrics = SimulationMetrics(
            current_time=100.0,
            total_vehicles=50,
            running_vehicles=30,
            mean_speed=10.5
        )

        assert metrics.current_time == 100.0
        assert metrics.total_vehicles == 50
        assert metrics.mean_speed == 10.5


@pytest.mark.unit
class TestSimulationCommand:
    """Test SimulationCommand dataclass."""

    def test_command_creation(self):
        """Test command creation."""
        cmd = SimulationCommand('pause')

        assert cmd.command_type == 'pause'
        assert cmd.parameters == {}

    def test_command_with_parameters(self):
        """Test command with parameters."""
        cmd = SimulationCommand(
            'change_tl',
            parameters={'tl_id': 'J0', 'phase_index': 2}
        )

        assert cmd.command_type == 'change_tl'
        assert cmd.parameters['tl_id'] == 'J0'
        assert cmd.parameters['phase_index'] == 2


@pytest.mark.unit
class TestRealtimeSimulation:
    """Test RealtimeSimulation class."""

    def test_initialization(self, tmp_path):
        """Test simulation initialization."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(
            config_file=config_file,
            update_rate=2.0,
            gui=False,
            step_length=1.0
        )

        assert sim.config_file == config_file
        assert sim.update_rate == 2.0
        assert sim.gui is False
        assert sim.step_length == 1.0
        assert sim.state == SimulationState.IDLE

    def test_update_rate_clamping(self, tmp_path):
        """Test update rate is clamped to valid range."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        # Too low
        sim1 = RealtimeSimulation(config_file, update_rate=0.01)
        assert sim1.update_rate == 0.1

        # Too high
        sim2 = RealtimeSimulation(config_file, update_rate=20.0)
        assert sim2.update_rate == 10.0

        # Valid
        sim3 = RealtimeSimulation(config_file, update_rate=5.0)
        assert sim3.update_rate == 5.0

    def test_initial_state(self, tmp_path):
        """Test initial simulation state."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)

        assert sim.state == SimulationState.IDLE
        assert sim.metrics.current_time == 0.0
        assert len(sim.get_vehicles()) == 0
        assert len(sim.get_edges()) == 0
        assert len(sim.get_interventions()) == 0

    def test_register_callback(self, tmp_path):
        """Test callback registration."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)

        callback = Mock()
        sim.register_callback(callback)

        assert len(sim._callbacks) == 1

    def test_send_command(self, tmp_path):
        """Test sending commands."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)

        cmd = SimulationCommand('pause')
        sim.send_command(cmd)

        # Command should be in queue
        assert not sim._command_queue.empty()

    def test_change_traffic_light(self, tmp_path):
        """Test traffic light change command."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        sim.change_traffic_light('J0', 2)

        # Should have queued a command
        assert not sim._command_queue.empty()

        # Check command contents
        cmd = sim._command_queue.get()
        assert cmd.command_type == 'change_tl'
        assert cmd.parameters['tl_id'] == 'J0'
        assert cmd.parameters['phase_index'] == 2

    def test_close_lane(self, tmp_path):
        """Test lane closure command."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        sim.close_lane('E0_0')

        cmd = sim._command_queue.get()
        assert cmd.command_type == 'close_lane'
        assert cmd.parameters['lane_id'] == 'E0_0'

    def test_open_lane(self, tmp_path):
        """Test lane opening command."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        sim.open_lane('E0_0')

        cmd = sim._command_queue.get()
        assert cmd.command_type == 'open_lane'
        assert cmd.parameters['lane_id'] == 'E0_0'

    def test_reroute_vehicle(self, tmp_path):
        """Test vehicle rerouting command."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        sim.reroute_vehicle('veh1')

        cmd = sim._command_queue.get()
        assert cmd.command_type == 'reroute'
        assert cmd.parameters['vehicle_id'] == 'veh1'

    def test_start_missing_config(self, tmp_path):
        """Test starting with missing config file."""
        config_file = tmp_path / "missing.sumocfg"

        sim = RealtimeSimulation(config_file)
        result = sim.start()

        assert result is False
        assert sim.state == SimulationState.ERROR

    def test_start_wrong_state(self, tmp_path):
        """Test starting in wrong state."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        sim.state = SimulationState.RUNNING

        result = sim.start()
        assert result is False

    def test_is_running(self, tmp_path):
        """Test is_running method."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)

        sim.state = SimulationState.IDLE
        assert sim.is_running() is False

        sim.state = SimulationState.RUNNING
        assert sim.is_running() is True

        sim.state = SimulationState.PAUSED
        assert sim.is_running() is False

    def test_build_sumo_command(self, tmp_path):
        """Test SUMO command building."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        # Without GUI
        sim1 = RealtimeSimulation(config_file, gui=False, step_length=0.5)
        cmd1 = sim1._build_sumo_command()

        assert 'sumo' in cmd1[0]
        assert '-c' in cmd1
        assert str(config_file) in cmd1
        assert '--step-length' in cmd1
        assert '0.5' in cmd1
        assert '--start' in cmd1
        assert '--no-warnings' in cmd1

        # With GUI
        sim2 = RealtimeSimulation(config_file, gui=True)
        cmd2 = sim2._build_sumo_command()

        assert 'sumo-gui' in cmd2[0]
        assert '--no-warnings' not in cmd2

    def test_get_vehicles_empty(self, tmp_path):
        """Test getting vehicles when none exist."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        vehicles = sim.get_vehicles()

        assert vehicles == []

    def test_get_edges_empty(self, tmp_path):
        """Test getting edges when none exist."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        edges = sim.get_edges()

        assert edges == []

    def test_get_interventions_empty(self, tmp_path):
        """Test getting interventions when none exist."""
        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        sim = RealtimeSimulation(config_file)
        interventions = sim.get_interventions()

        assert interventions == []
