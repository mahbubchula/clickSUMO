"""
Real-time SUMO simulation runner with TraCI integration.

This module provides live simulation control and monitoring through SUMO's TraCI API.
Supports interactive interventions like traffic light changes, lane closures, and rerouting.
"""

import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from queue import Queue, Empty
from typing import Dict, List, Optional, Callable, Any, Set
import xml.etree.ElementTree as ET

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class SimulationState(Enum):
    """Simulation state enumeration."""
    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class VehicleData:
    """Vehicle state data."""
    id: str
    type: str
    route: str
    position: tuple  # (x, y)
    speed: float
    angle: float
    edge: str
    lane: int
    waiting_time: float


@dataclass
class EdgeData:
    """Edge (road segment) state data."""
    id: str
    vehicle_count: int
    mean_speed: float
    occupancy: float
    travel_time: float


@dataclass
class SimulationMetrics:
    """Real-time simulation metrics."""
    current_time: float = 0.0
    total_vehicles: int = 0
    running_vehicles: int = 0
    arrived_vehicles: int = 0
    departed_vehicles: int = 0
    waiting_vehicles: int = 0
    teleported_vehicles: int = 0
    mean_speed: float = 0.0
    mean_waiting_time: float = 0.0
    total_delay: float = 0.0


@dataclass
class SimulationCommand:
    """Command for simulation control."""
    command_type: str  # 'pause', 'resume', 'stop', 'change_tl', 'close_lane', 'reroute'
    parameters: Dict[str, Any] = field(default_factory=dict)


class RealtimeSimulation:
    """
    Real-time SUMO simulation with TraCI control.

    Features:
    - Background thread for simulation execution
    - Command queue for UI → simulation communication
    - Callback system for simulation → UI updates
    - Interactive controls (traffic lights, lane closures, rerouting)
    """

    def __init__(
        self,
        config_file: Path,
        update_rate: float = 1.0,
        gui: bool = False,
        step_length: float = 1.0
    ):
        """
        Initialize real-time simulation.

        Args:
            config_file: Path to SUMO configuration file (.sumocfg)
            update_rate: Update frequency in Hz (1-10)
            gui: Whether to show SUMO GUI
            step_length: Simulation step length in seconds
        """
        self.config_file = Path(config_file)
        self.update_rate = max(0.1, min(update_rate, 10.0))  # Clamp to 0.1-10 Hz
        self.gui = gui
        self.step_length = step_length

        self.state = SimulationState.IDLE
        self.traci = None  # Will be imported when needed

        # Threading
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()

        # Communication
        self._command_queue: Queue[SimulationCommand] = Queue()
        self._callbacks: List[Callable[[SimulationMetrics], None]] = []

        # State tracking
        self.metrics = SimulationMetrics()
        self._vehicles: Dict[str, VehicleData] = {}
        self._edges: Dict[str, EdgeData] = {}
        self._interventions: List[Dict[str, Any]] = []

        # Configuration
        self.config = get_config()

        logger.info(f"RealtimeSimulation initialized: {config_file}, update_rate={update_rate}Hz, gui={gui}")

    def start(self) -> bool:
        """
        Start the simulation in a background thread.

        Returns:
            True if started successfully, False otherwise
        """
        if self.state != SimulationState.IDLE:
            logger.warning(f"Cannot start simulation in state: {self.state}")
            return False

        if not self.config_file.exists():
            logger.error(f"Configuration file not found: {self.config_file}")
            self.state = SimulationState.ERROR
            return False

        # Reset state
        self._stop_event.clear()
        self._pause_event.clear()
        self.metrics = SimulationMetrics()
        self._vehicles.clear()
        self._edges.clear()
        self._interventions.clear()

        # Start simulation thread
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()

        logger.info("Simulation thread started")
        return True

    def pause(self):
        """Pause the simulation."""
        if self.state == SimulationState.RUNNING:
            self._pause_event.set()
            self.state = SimulationState.PAUSED
            logger.info("Simulation paused")

    def resume(self):
        """Resume the simulation."""
        if self.state == SimulationState.PAUSED:
            self._pause_event.clear()
            self.state = SimulationState.RUNNING
            logger.info("Simulation resumed")

    def stop(self):
        """Stop the simulation."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        self.state = SimulationState.STOPPED
        logger.info("Simulation stopped")

    def is_running(self) -> bool:
        """Check if simulation is running."""
        return self.state == SimulationState.RUNNING

    def register_callback(self, callback: Callable[[SimulationMetrics], None]):
        """
        Register a callback for simulation updates.

        Args:
            callback: Function to call with metrics on each update
        """
        self._callbacks.append(callback)

    def send_command(self, command: SimulationCommand):
        """
        Send a command to the simulation.

        Args:
            command: SimulationCommand to execute
        """
        self._command_queue.put(command)
        logger.debug(f"Command queued: {command.command_type}")

    def change_traffic_light(self, tl_id: str, phase_index: int):
        """
        Change traffic light to specific phase.

        Args:
            tl_id: Traffic light ID
            phase_index: Phase index to switch to
        """
        cmd = SimulationCommand('change_tl', {'tl_id': tl_id, 'phase_index': phase_index})
        self.send_command(cmd)

    def close_lane(self, lane_id: str):
        """
        Close a lane (set disallowed for all vehicles).

        Args:
            lane_id: Lane ID to close
        """
        cmd = SimulationCommand('close_lane', {'lane_id': lane_id})
        self.send_command(cmd)

    def open_lane(self, lane_id: str):
        """
        Open a lane (allow all vehicle classes).

        Args:
            lane_id: Lane ID to open
        """
        cmd = SimulationCommand('open_lane', {'lane_id': lane_id})
        self.send_command(cmd)

    def reroute_vehicle(self, vehicle_id: str):
        """
        Force vehicle to reroute.

        Args:
            vehicle_id: Vehicle ID to reroute
        """
        cmd = SimulationCommand('reroute', {'vehicle_id': vehicle_id})
        self.send_command(cmd)

    def get_vehicles(self) -> List[VehicleData]:
        """Get current vehicle data."""
        return list(self._vehicles.values())

    def get_edges(self) -> List[EdgeData]:
        """Get current edge data."""
        return list(self._edges.values())

    def get_interventions(self) -> List[Dict[str, Any]]:
        """Get log of all interventions (for reproducibility)."""
        return self._interventions.copy()

    def _simulation_loop(self):
        """Main simulation loop (runs in background thread)."""
        try:
            self.state = SimulationState.INITIALIZING

            # Import TraCI (only when needed)
            try:
                import traci
                self.traci = traci
            except ImportError:
                logger.error("TraCI not available. Install SUMO with TraCI support.")
                self.state = SimulationState.ERROR
                return

            # Start SUMO
            sumo_cmd = self._build_sumo_command()
            logger.info(f"Starting SUMO: {' '.join(sumo_cmd)}")

            self.traci.start(sumo_cmd)
            self.state = SimulationState.RUNNING

            update_interval = 1.0 / self.update_rate
            last_update = time.time()

            # Main loop
            while not self._stop_event.is_set():
                # Handle pause
                if self._pause_event.is_set():
                    time.sleep(0.1)
                    continue

                # Process commands
                self._process_commands()

                # Step simulation
                self.traci.simulationStep()

                # Update metrics
                self._update_metrics()

                # Check if simulation ended
                if self.traci.simulation.getMinExpectedNumber() <= 0:
                    logger.info("Simulation finished (no more vehicles)")
                    break

                # Throttle updates
                now = time.time()
                if now - last_update >= update_interval:
                    self._notify_callbacks()
                    last_update = now

                # Sleep to control step rate
                time.sleep(self.step_length / 10.0)  # Small sleep to prevent CPU spinning

            # Cleanup
            self.traci.close()
            self.state = SimulationState.STOPPED
            logger.info("Simulation loop ended")

        except Exception as e:
            logger.error(f"Simulation error: {e}", exc_info=True)
            self.state = SimulationState.ERROR
            if self.traci:
                try:
                    self.traci.close()
                except:
                    pass

    def _build_sumo_command(self) -> List[str]:
        """Build SUMO command line."""
        cmd = ['sumo-gui' if self.gui else 'sumo']
        cmd.extend(['-c', str(self.config_file)])
        cmd.extend(['--step-length', str(self.step_length)])
        cmd.append('--start')  # Auto-start simulation

        if not self.gui:
            cmd.append('--no-warnings')

        return cmd

    def _process_commands(self):
        """Process commands from the queue."""
        try:
            while True:
                cmd = self._command_queue.get_nowait()
                self._execute_command(cmd)
        except Empty:
            pass

    def _execute_command(self, cmd: SimulationCommand):
        """Execute a simulation command."""
        try:
            timestamp = self.traci.simulation.getTime()

            if cmd.command_type == 'pause':
                self.pause()

            elif cmd.command_type == 'resume':
                self.resume()

            elif cmd.command_type == 'stop':
                self._stop_event.set()

            elif cmd.command_type == 'change_tl':
                tl_id = cmd.parameters['tl_id']
                phase_index = cmd.parameters['phase_index']
                self.traci.trafficlight.setPhase(tl_id, phase_index)
                self._interventions.append({
                    'time': timestamp,
                    'type': 'traffic_light_change',
                    'tl_id': tl_id,
                    'phase': phase_index
                })
                logger.info(f"Traffic light {tl_id} changed to phase {phase_index}")

            elif cmd.command_type == 'close_lane':
                lane_id = cmd.parameters['lane_id']
                self.traci.lane.setDisallowed(lane_id, ['all'])
                self._interventions.append({
                    'time': timestamp,
                    'type': 'lane_closure',
                    'lane_id': lane_id
                })
                logger.info(f"Lane {lane_id} closed")

            elif cmd.command_type == 'open_lane':
                lane_id = cmd.parameters['lane_id']
                self.traci.lane.setAllowed(lane_id, ['all'])
                self._interventions.append({
                    'time': timestamp,
                    'type': 'lane_opening',
                    'lane_id': lane_id
                })
                logger.info(f"Lane {lane_id} opened")

            elif cmd.command_type == 'reroute':
                vehicle_id = cmd.parameters['vehicle_id']
                self.traci.vehicle.rerouteTraveltime(vehicle_id)
                self._interventions.append({
                    'time': timestamp,
                    'type': 'rerouting',
                    'vehicle_id': vehicle_id
                })
                logger.info(f"Vehicle {vehicle_id} rerouted")

            else:
                logger.warning(f"Unknown command type: {cmd.command_type}")

        except Exception as e:
            logger.error(f"Error executing command {cmd.command_type}: {e}")

    def _update_metrics(self):
        """Update simulation metrics from TraCI."""
        try:
            # Current time
            self.metrics.current_time = self.traci.simulation.getTime()

            # Vehicle counts
            vehicle_ids = self.traci.vehicle.getIDList()
            self.metrics.total_vehicles = len(vehicle_ids)
            self.metrics.running_vehicles = len(vehicle_ids)
            self.metrics.arrived_vehicles = self.traci.simulation.getArrivedNumber()
            self.metrics.departed_vehicles = self.traci.simulation.getDepartedNumber()

            # Update vehicle data
            self._vehicles.clear()
            waiting_count = 0
            total_speed = 0.0
            total_waiting = 0.0

            for veh_id in vehicle_ids:
                try:
                    x, y = self.traci.vehicle.getPosition(veh_id)
                    speed = self.traci.vehicle.getSpeed(veh_id)
                    waiting_time = self.traci.vehicle.getWaitingTime(veh_id)

                    self._vehicles[veh_id] = VehicleData(
                        id=veh_id,
                        type=self.traci.vehicle.getTypeID(veh_id),
                        route=self.traci.vehicle.getRouteID(veh_id),
                        position=(x, y),
                        speed=speed,
                        angle=self.traci.vehicle.getAngle(veh_id),
                        edge=self.traci.vehicle.getRoadID(veh_id),
                        lane=self.traci.vehicle.getLaneIndex(veh_id),
                        waiting_time=waiting_time
                    )

                    total_speed += speed
                    total_waiting += waiting_time
                    if waiting_time > 0:
                        waiting_count += 1

                except Exception as e:
                    logger.debug(f"Error getting vehicle {veh_id} data: {e}")

            # Calculate aggregate metrics
            if vehicle_ids:
                self.metrics.mean_speed = total_speed / len(vehicle_ids)
                self.metrics.mean_waiting_time = total_waiting / len(vehicle_ids)
            else:
                self.metrics.mean_speed = 0.0
                self.metrics.mean_waiting_time = 0.0

            self.metrics.waiting_vehicles = waiting_count

            # Update edge data
            self._edges.clear()
            for edge_id in self.traci.edge.getIDList():
                try:
                    self._edges[edge_id] = EdgeData(
                        id=edge_id,
                        vehicle_count=self.traci.edge.getLastStepVehicleNumber(edge_id),
                        mean_speed=self.traci.edge.getLastStepMeanSpeed(edge_id),
                        occupancy=self.traci.edge.getLastStepOccupancy(edge_id),
                        travel_time=self.traci.edge.getTraveltime(edge_id)
                    )
                except Exception as e:
                    logger.debug(f"Error getting edge {edge_id} data: {e}")

        except Exception as e:
            logger.error(f"Error updating metrics: {e}")

    def _notify_callbacks(self):
        """Notify all registered callbacks with current metrics."""
        for callback in self._callbacks:
            try:
                callback(self.metrics)
            except Exception as e:
                logger.error(f"Error in callback: {e}")
