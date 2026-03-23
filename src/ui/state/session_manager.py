"""
ClickSUMO Session State Manager
================================

Centralized management of Streamlit session state to avoid direct
st.session_state access throughout the codebase.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import streamlit as st
from typing import Any, Dict, List, Optional, Callable
from pathlib import Path
from datetime import datetime


class SessionManager:
    """
    Centralized session state manager for clickSUMO.

    Provides type-safe, structured access to session state variables
    instead of direct st.session_state dictionary access.
    """

    def __init__(self):
        """Initialize session manager."""
        self._ensure_defaults()

    def _ensure_defaults(self):
        """Ensure all default session state variables exist."""
        defaults = {
            # Network Studio
            'network_nodes': [],
            'network_edges': [],
            'network_type': 'grid',
            'network_generated': False,
            'network_xml': None,

            # Demand Generator
            'vehicle_types': [],
            'flows': [],
            'routes': [],
            'demand_generated': False,

            # Signal Designer
            'traffic_lights': [],
            'signal_phases': [],
            'signal_programs': {},

            # Output Analyzer
            'trips_data': None,
            'summary_data': None,
            'edge_data': None,
            'emissions_data': None,
            'analysis_file': None,

            # Project Management
            'current_project': None,
            'project_modified': False,
            'last_saved': None,

            # RAG Assistant
            'rag_initialized': False,
            'chat_history': [],
            'groq_api_key': None,

            # UI State
            'current_page': 'home',
            'show_advanced': False,
            'theme': 'nebula',

            # Simulation State
            'simulation_running': False,
            'simulation_results': None,
            'last_simulation': None,
        }

        for key, default_value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default_value

    # === Network Studio Methods ===

    def get_network_nodes(self) -> List[Dict]:
        """Get current network nodes."""
        return st.session_state.get('network_nodes', [])

    def set_network_nodes(self, nodes: List[Dict]):
        """Set network nodes."""
        st.session_state.network_nodes = nodes
        self._mark_modified()

    def add_network_node(self, node: Dict):
        """Add a network node."""
        nodes = self.get_network_nodes()
        nodes.append(node)
        self.set_network_nodes(nodes)

    def get_network_edges(self) -> List[Dict]:
        """Get current network edges."""
        return st.session_state.get('network_edges', [])

    def set_network_edges(self, edges: List[Dict]):
        """Set network edges."""
        st.session_state.network_edges = edges
        self._mark_modified()

    def add_network_edge(self, edge: Dict):
        """Add a network edge."""
        edges = self.get_network_edges()
        edges.append(edge)
        self.set_network_edges(edges)

    def get_network_type(self) -> str:
        """Get current network type."""
        return st.session_state.get('network_type', 'grid')

    def set_network_type(self, network_type: str):
        """Set network type."""
        st.session_state.network_type = network_type

    def is_network_generated(self) -> bool:
        """Check if network is generated."""
        return st.session_state.get('network_generated', False)

    def set_network_generated(self, generated: bool):
        """Set network generated status."""
        st.session_state.network_generated = generated

    def get_network_xml(self) -> Optional[str]:
        """Get generated network XML."""
        return st.session_state.get('network_xml')

    def set_network_xml(self, xml_content: str):
        """Set network XML content."""
        st.session_state.network_xml = xml_content
        self.set_network_generated(True)
        self._mark_modified()

    # === Demand Generator Methods ===

    def get_vehicle_types(self) -> List[Dict]:
        """Get vehicle types."""
        return st.session_state.get('vehicle_types', [])

    def set_vehicle_types(self, vehicle_types: List[Dict]):
        """Set vehicle types."""
        st.session_state.vehicle_types = vehicle_types
        self._mark_modified()

    def add_vehicle_type(self, vehicle_type: Dict):
        """Add a vehicle type."""
        types = self.get_vehicle_types()
        types.append(vehicle_type)
        self.set_vehicle_types(types)

    def get_flows(self) -> List[Dict]:
        """Get traffic flows."""
        return st.session_state.get('flows', [])

    def set_flows(self, flows: List[Dict]):
        """Set traffic flows."""
        st.session_state.flows = flows
        self._mark_modified()

    def add_flow(self, flow: Dict):
        """Add a traffic flow."""
        flows = self.get_flows()
        flows.append(flow)
        self.set_flows(flows)

    def is_demand_generated(self) -> bool:
        """Check if demand is generated."""
        return st.session_state.get('demand_generated', False)

    def set_demand_generated(self, generated: bool):
        """Set demand generated status."""
        st.session_state.demand_generated = generated

    # === Signal Designer Methods ===

    def get_traffic_lights(self) -> List[Dict]:
        """Get traffic lights."""
        return st.session_state.get('traffic_lights', [])

    def set_traffic_lights(self, lights: List[Dict]):
        """Set traffic lights."""
        st.session_state.traffic_lights = lights
        self._mark_modified()

    def add_traffic_light(self, light: Dict):
        """Add a traffic light."""
        lights = self.get_traffic_lights()
        lights.append(light)
        self.set_traffic_lights(lights)

    def get_signal_phases(self) -> List[Dict]:
        """Get signal phases."""
        return st.session_state.get('signal_phases', [])

    def set_signal_phases(self, phases: List[Dict]):
        """Set signal phases."""
        st.session_state.signal_phases = phases
        self._mark_modified()

    # === Output Analyzer Methods ===

    def get_trips_data(self) -> Optional[List[Dict]]:
        """Get trips data from analysis."""
        return st.session_state.get('trips_data')

    def set_trips_data(self, data: List[Dict]):
        """Set trips data."""
        st.session_state.trips_data = data

    def get_summary_data(self) -> Optional[List[Dict]]:
        """Get summary data."""
        return st.session_state.get('summary_data')

    def set_summary_data(self, data: List[Dict]):
        """Set summary data."""
        st.session_state.summary_data = data

    def get_edge_data(self) -> Optional[List[Dict]]:
        """Get edge data."""
        return st.session_state.get('edge_data')

    def set_edge_data(self, data: List[Dict]):
        """Set edge data."""
        st.session_state.edge_data = data

    def get_emissions_data(self) -> Optional[List[Dict]]:
        """Get emissions data."""
        return st.session_state.get('emissions_data')

    def set_emissions_data(self, data: List[Dict]):
        """Set emissions data."""
        st.session_state.emissions_data = data

    # === Project Management Methods ===

    def get_current_project(self) -> Optional[str]:
        """Get current project name."""
        return st.session_state.get('current_project')

    def set_current_project(self, project_name: str):
        """Set current project name."""
        st.session_state.current_project = project_name
        self.set_project_modified(False)

    def is_project_modified(self) -> bool:
        """Check if project has unsaved changes."""
        return st.session_state.get('project_modified', False)

    def set_project_modified(self, modified: bool):
        """Set project modified status."""
        st.session_state.project_modified = modified

    def _mark_modified(self):
        """Mark current project as modified."""
        self.set_project_modified(True)

    def get_last_saved(self) -> Optional[datetime]:
        """Get last save timestamp."""
        return st.session_state.get('last_saved')

    def set_last_saved(self, timestamp: Optional[datetime] = None):
        """Set last save timestamp (defaults to now)."""
        if timestamp is None:
            timestamp = datetime.now()
        st.session_state.last_saved = timestamp
        self.set_project_modified(False)

    # === RAG Assistant Methods ===

    def is_rag_initialized(self) -> bool:
        """Check if RAG is initialized."""
        return st.session_state.get('rag_initialized', False)

    def set_rag_initialized(self, initialized: bool):
        """Set RAG initialized status."""
        st.session_state.rag_initialized = initialized

    def get_chat_history(self) -> List[Dict]:
        """Get chat history."""
        return st.session_state.get('chat_history', [])

    def add_chat_message(self, role: str, content: str):
        """Add a message to chat history."""
        history = self.get_chat_history()
        history.append({
            'role': role,
            'content': content,
            'timestamp': datetime.now()
        })
        st.session_state.chat_history = history

    def clear_chat_history(self):
        """Clear chat history."""
        st.session_state.chat_history = []

    def get_groq_api_key(self) -> Optional[str]:
        """Get Groq API key."""
        return st.session_state.get('groq_api_key')

    def set_groq_api_key(self, api_key: str):
        """Set Groq API key."""
        st.session_state.groq_api_key = api_key

    # === UI State Methods ===

    def get_current_page(self) -> str:
        """Get current page."""
        return st.session_state.get('current_page', 'home')

    def set_current_page(self, page: str):
        """Set current page."""
        st.session_state.current_page = page

    def get_show_advanced(self) -> bool:
        """Check if advanced options are shown."""
        return st.session_state.get('show_advanced', False)

    def toggle_advanced(self):
        """Toggle advanced options visibility."""
        current = self.get_show_advanced()
        st.session_state.show_advanced = not current

    def get_theme(self) -> str:
        """Get current theme."""
        return st.session_state.get('theme', 'nebula')

    def set_theme(self, theme: str):
        """Set theme."""
        st.session_state.theme = theme

    # === Simulation State Methods ===

    def is_simulation_running(self) -> bool:
        """Check if simulation is running."""
        return st.session_state.get('simulation_running', False)

    def set_simulation_running(self, running: bool):
        """Set simulation running status."""
        st.session_state.simulation_running = running

    def get_simulation_results(self) -> Optional[Dict]:
        """Get simulation results."""
        return st.session_state.get('simulation_results')

    def set_simulation_results(self, results: Dict):
        """Set simulation results."""
        st.session_state.simulation_results = results
        st.session_state.last_simulation = datetime.now()

    def get_last_simulation(self) -> Optional[datetime]:
        """Get last simulation timestamp."""
        return st.session_state.get('last_simulation')

    # === Generic Methods ===

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a session state value.

        Args:
            key: Session state key
            default: Default value if key doesn't exist

        Returns:
            Session state value or default
        """
        return st.session_state.get(key, default)

    def set(self, key: str, value: Any):
        """
        Set a session state value.

        Args:
            key: Session state key
            value: Value to set
        """
        st.session_state[key] = value

    def delete(self, key: str):
        """
        Delete a session state key.

        Args:
            key: Key to delete
        """
        if key in st.session_state:
            del st.session_state[key]

    def clear_all(self):
        """Clear all session state (use with caution!)."""
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        self._ensure_defaults()

    def reset_workspace(self):
        """Reset workspace to clean state (keeps user preferences)."""
        # Keep these keys
        keep_keys = ['groq_api_key', 'theme', 'show_advanced']
        keep_values = {key: st.session_state.get(key) for key in keep_keys if key in st.session_state}

        # Clear all
        self.clear_all()

        # Restore kept values
        for key, value in keep_values.items():
            st.session_state[key] = value

    def export_state(self) -> Dict:
        """
        Export current session state as dictionary.

        Returns:
            Dictionary of session state (excluding sensitive data)
        """
        exclude_keys = ['groq_api_key']
        return {
            key: value
            for key, value in st.session_state.items()
            if key not in exclude_keys and not key.startswith('_')
        }

    def import_state(self, state_dict: Dict):
        """
        Import session state from dictionary.

        Args:
            state_dict: Dictionary of state to import
        """
        for key, value in state_dict.items():
            st.session_state[key] = value


# === Global Instance ===

_session_manager = None


def get_session_manager() -> SessionManager:
    """
    Get global session manager instance.

    Returns:
        SessionManager instance
    """
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
