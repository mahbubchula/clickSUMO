"""
Tests for session state manager.
"""

import pytest
from datetime import datetime

from src.ui.state.session_manager import SessionManager, get_session_manager


@pytest.mark.unit
class TestSessionManager:
    """Test SessionManager class."""

    def test_session_manager_singleton(self):
        """Test that SessionManager is a singleton."""
        sm1 = SessionManager()
        sm2 = SessionManager()

        assert sm1 is sm2

    def test_session_manager_initialization(self):
        """Test session manager initializes defaults."""
        sm = SessionManager()

        # Check defaults are set
        assert sm.get_network_nodes() == []
        assert sm.get_network_edges() == []
        assert sm.get_vehicle_types() == []
        assert sm.get_flows() == []

    # Network Studio Methods
    def test_network_nodes_operations(self):
        """Test network nodes get/set operations."""
        sm = SessionManager()

        nodes = [{'id': 'n1', 'x': 0, 'y': 0}]
        sm.set_network_nodes(nodes)

        assert sm.get_network_nodes() == nodes

    def test_add_network_node(self):
        """Test adding a network node."""
        sm = SessionManager()

        node = {'id': 'n1', 'x': 0, 'y': 0}
        sm.add_network_node(node)

        nodes = sm.get_network_nodes()
        assert len(nodes) == 1
        assert nodes[0] == node

    def test_network_edges_operations(self):
        """Test network edges get/set operations."""
        sm = SessionManager()

        edges = [{'id': 'e1', 'from': 'n1', 'to': 'n2'}]
        sm.set_network_edges(edges)

        assert sm.get_network_edges() == edges

    def test_add_network_edge(self):
        """Test adding a network edge."""
        sm = SessionManager()

        edge = {'id': 'e1', 'from': 'n1', 'to': 'n2'}
        sm.add_network_edge(edge)

        edges = sm.get_network_edges()
        assert len(edges) == 1
        assert edges[0] == edge

    def test_network_type_operations(self):
        """Test network type get/set."""
        sm = SessionManager()

        sm.set_network_type('grid')
        assert sm.get_network_type() == 'grid'

    def test_network_generated_flag(self):
        """Test network generated flag."""
        sm = SessionManager()

        assert sm.is_network_generated() is False

        sm.set_network_generated(True)
        assert sm.is_network_generated() is True

    def test_network_xml_operations(self):
        """Test network XML get/set."""
        sm = SessionManager()

        xml_content = '<network>test</network>'
        sm.set_network_xml(xml_content)

        assert sm.get_network_xml() == xml_content
        assert sm.is_network_generated() is True

    # Demand Generator Methods
    def test_vehicle_types_operations(self):
        """Test vehicle types get/set operations."""
        sm = SessionManager()

        vtypes = [{'id': 'car', 'vclass': 'passenger'}]
        sm.set_vehicle_types(vtypes)

        assert sm.get_vehicle_types() == vtypes

    def test_add_vehicle_type(self):
        """Test adding a vehicle type."""
        sm = SessionManager()

        vtype = {'id': 'car', 'vclass': 'passenger'}
        sm.add_vehicle_type(vtype)

        vtypes = sm.get_vehicle_types()
        assert len(vtypes) == 1
        assert vtypes[0] == vtype

    def test_flows_operations(self):
        """Test flows get/set operations."""
        sm = SessionManager()

        flows = [{'id': 'flow1', 'vph': 500}]
        sm.set_flows(flows)

        assert sm.get_flows() == flows

    def test_add_flow(self):
        """Test adding a flow."""
        sm = SessionManager()

        flow = {'id': 'flow1', 'vph': 500}
        sm.add_flow(flow)

        flows = sm.get_flows()
        assert len(flows) == 1
        assert flows[0] == flow

    def test_demand_generated_flag(self):
        """Test demand generated flag."""
        sm = SessionManager()

        assert sm.is_demand_generated() is False

        sm.set_demand_generated(True)
        assert sm.is_demand_generated() is True

    # Signal Designer Methods
    def test_traffic_lights_operations(self):
        """Test traffic lights get/set operations."""
        sm = SessionManager()

        lights = [{'id': 'tl1', 'type': 'static'}]
        sm.set_traffic_lights(lights)

        assert sm.get_traffic_lights() == lights

    def test_add_traffic_light(self):
        """Test adding a traffic light."""
        sm = SessionManager()

        light = {'id': 'tl1', 'type': 'static'}
        sm.add_traffic_light(light)

        lights = sm.get_traffic_lights()
        assert len(lights) == 1
        assert lights[0] == light

    def test_signal_phases_operations(self):
        """Test signal phases get/set operations."""
        sm = SessionManager()

        phases = [{'duration': 30, 'state': 'GGGrrr'}]
        sm.set_signal_phases(phases)

        assert sm.get_signal_phases() == phases

    # Output Analyzer Methods
    def test_trips_data_operations(self):
        """Test trips data get/set operations."""
        sm = SessionManager()

        trips = [{'id': 'v1', 'duration': 120}]
        sm.set_trips_data(trips)

        assert sm.get_trips_data() == trips

    def test_summary_data_operations(self):
        """Test summary data get/set operations."""
        sm = SessionManager()

        summary = [{'time': 0, 'running': 10}]
        sm.set_summary_data(summary)

        assert sm.get_summary_data() == summary

    def test_edge_data_operations(self):
        """Test edge data get/set operations."""
        sm = SessionManager()

        edge_data = [{'id': 'e1', 'speed': 12.5}]
        sm.set_edge_data(edge_data)

        assert sm.get_edge_data() == edge_data

    def test_emissions_data_operations(self):
        """Test emissions data get/set operations."""
        sm = SessionManager()

        emissions = [{'id': 'v1', 'CO2': 100}]
        sm.set_emissions_data(emissions)

        assert sm.get_emissions_data() == emissions

    # Project Management Methods
    def test_current_project_operations(self):
        """Test current project get/set operations."""
        sm = SessionManager()

        sm.set_current_project('test_project')

        assert sm.get_current_project() == 'test_project'
        assert sm.is_project_modified() is False

    def test_project_modified_flag(self):
        """Test project modified flag."""
        sm = SessionManager()

        assert sm.is_project_modified() is False

        sm.set_project_modified(True)
        assert sm.is_project_modified() is True

    def test_last_saved_operations(self):
        """Test last saved timestamp operations."""
        sm = SessionManager()

        now = datetime.now()
        sm.set_last_saved(now)

        saved_time = sm.get_last_saved()
        assert saved_time == now
        assert sm.is_project_modified() is False

    # RAG Assistant Methods
    def test_rag_initialized_flag(self):
        """Test RAG initialized flag."""
        sm = SessionManager()

        assert sm.is_rag_initialized() is False

        sm.set_rag_initialized(True)
        assert sm.is_rag_initialized() is True

    def test_chat_history_operations(self):
        """Test chat history operations."""
        sm = SessionManager()

        # Initially empty
        assert sm.get_chat_history() == []

        # Add messages
        sm.add_chat_message('user', 'Hello')
        sm.add_chat_message('assistant', 'Hi there!')

        history = sm.get_chat_history()
        assert len(history) == 2
        assert history[0]['role'] == 'user'
        assert history[0]['content'] == 'Hello'
        assert history[1]['role'] == 'assistant'

    def test_clear_chat_history(self):
        """Test clearing chat history."""
        sm = SessionManager()

        sm.add_chat_message('user', 'Test')
        assert len(sm.get_chat_history()) == 1

        sm.clear_chat_history()
        assert len(sm.get_chat_history()) == 0

    def test_groq_api_key_operations(self):
        """Test Groq API key get/set operations."""
        sm = SessionManager()

        sm.set_groq_api_key('test_api_key')

        assert sm.get_groq_api_key() == 'test_api_key'

    # UI State Methods
    def test_current_page_operations(self):
        """Test current page get/set operations."""
        sm = SessionManager()

        sm.set_current_page('network_studio')

        assert sm.get_current_page() == 'network_studio'

    def test_show_advanced_toggle(self):
        """Test show advanced toggle."""
        sm = SessionManager()

        assert sm.get_show_advanced() is False

        sm.toggle_advanced()
        assert sm.get_show_advanced() is True

        sm.toggle_advanced()
        assert sm.get_show_advanced() is False

    def test_theme_operations(self):
        """Test theme get/set operations."""
        sm = SessionManager()

        sm.set_theme('dark')

        assert sm.get_theme() == 'dark'

    # Simulation State Methods
    def test_simulation_running_flag(self):
        """Test simulation running flag."""
        sm = SessionManager()

        assert sm.is_simulation_running() is False

        sm.set_simulation_running(True)
        assert sm.is_simulation_running() is True

    def test_simulation_results_operations(self):
        """Test simulation results get/set operations."""
        sm = SessionManager()

        results = {'avg_speed': 12.5, 'total_vehicles': 1000}
        sm.set_simulation_results(results)

        assert sm.get_simulation_results() == results
        assert sm.get_last_simulation() is not None

    # Generic Methods
    def test_generic_get_set(self):
        """Test generic get/set methods."""
        sm = SessionManager()

        sm.set('custom_key', 'custom_value')

        assert sm.get('custom_key') == 'custom_value'
        assert sm.get('nonexistent_key', 'default') == 'default'

    def test_delete_key(self):
        """Test deleting a key."""
        sm = SessionManager()

        sm.set('test_key', 'test_value')
        assert sm.get('test_key') == 'test_value'

        sm.delete('test_key')
        assert sm.get('test_key') is None

    def test_export_state(self):
        """Test exporting state."""
        sm = SessionManager()

        sm.set('test_key', 'test_value')
        exported = sm.export_state()

        assert isinstance(exported, dict)
        assert 'test_key' in exported

    def test_import_state(self):
        """Test importing state."""
        sm = SessionManager()

        state_dict = {'imported_key': 'imported_value'}
        sm.import_state(state_dict)

        assert sm.get('imported_key') == 'imported_value'

    def test_reset_workspace(self):
        """Test resetting workspace."""
        sm = SessionManager()

        # Set some data
        sm.add_network_node({'id': 'n1'})
        sm.set_groq_api_key('test_key')

        # Reset
        sm.reset_workspace()

        # Workspace data should be cleared
        assert len(sm.get_network_nodes()) == 0

        # But API key should be preserved
        assert sm.get_groq_api_key() == 'test_key'


@pytest.mark.unit
def test_get_session_manager_function():
    """Test get_session_manager helper."""
    sm1 = get_session_manager()
    sm2 = get_session_manager()

    assert sm1 is sm2
    assert isinstance(sm1, SessionManager)
