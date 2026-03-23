"""
Tests for XML generation classes.
"""

import pytest
import xml.etree.ElementTree as ET

from src.core import (
    Node, Edge, Phase, TrafficLight, VehicleType, Flow,
    NetworkGenerator, RouteGenerator, ConfigGenerator,
    kmh_to_ms, ms_to_kmh, calculate_webster_cycle
)


@pytest.mark.unit
class TestHelperFunctions:
    """Test helper functions."""

    def test_kmh_to_ms(self):
        """Test km/h to m/s conversion."""
        assert abs(kmh_to_ms(0) - 0.0) < 0.01
        assert abs(kmh_to_ms(36) - 10.0) < 0.01
        assert abs(kmh_to_ms(72) - 20.0) < 0.01
        assert abs(kmh_to_ms(100) - 27.78) < 0.01

    def test_ms_to_kmh(self):
        """Test m/s to km/h conversion."""
        assert abs(ms_to_kmh(0) - 0.0) < 0.01
        assert abs(ms_to_kmh(10) - 36.0) < 0.01
        assert abs(ms_to_kmh(20) - 72.0) < 0.01
        assert abs(ms_to_kmh(27.78) - 100.0) < 0.1

    def test_calculate_webster_cycle(self):
        """Test Webster cycle calculation."""
        # Simple test case
        lost_time = 10
        flow_ratios = [0.3, 0.4]

        cycle = calculate_webster_cycle(lost_time, flow_ratios)

        assert cycle is not None
        assert cycle > 0
        assert 30 <= cycle <= 180  # Reasonable bounds


@pytest.mark.unit
class TestNode:
    """Test Node class."""

    def test_node_creation(self):
        """Test node creation."""
        node = Node(id="n1", x=0.0, y=0.0, type="priority")

        assert node.id == "n1"
        assert node.x == 0.0
        assert node.y == 0.0
        assert node.type == "priority"

    def test_node_to_xml(self):
        """Test node XML generation."""
        node = Node(id="n1", x=100.0, y=200.0, type="traffic_light")
        xml = node.to_xml()

        assert xml.tag == "node"
        assert xml.get("id") == "n1"
        assert xml.get("x") == "100.0"
        assert xml.get("y") == "200.0"
        assert xml.get("type") == "traffic_light"


@pytest.mark.unit
class TestEdge:
    """Test Edge class."""

    def test_edge_creation(self):
        """Test edge creation."""
        edge = Edge(
            id="e1",
            from_node="n1",
            to_node="n2",
            priority=1,
            num_lanes=2,
            speed=13.89
        )

        assert edge.id == "e1"
        assert edge.from_node == "n1"
        assert edge.to_node == "n2"
        assert edge.num_lanes == 2

    def test_edge_to_xml(self):
        """Test edge XML generation."""
        edge = Edge(
            id="e1",
            from_node="n1",
            to_node="n2",
            priority=1,
            num_lanes=2,
            speed=13.89,
            length=100.0
        )
        xml = edge.to_xml()

        assert xml.tag == "edge"
        assert xml.get("id") == "e1"
        assert xml.get("from") == "n1"
        assert xml.get("to") == "n2"


@pytest.mark.unit
class TestPhase:
    """Test Phase class."""

    def test_phase_creation(self):
        """Test phase creation."""
        phase = Phase(duration=30, state="GGGrrr")

        assert phase.duration == 30
        assert phase.state == "GGGrrr"

    def test_phase_to_xml(self):
        """Test phase XML generation."""
        phase = Phase(duration=30, state="GGGrrr", min_dur=10, max_dur=60)
        xml = phase.to_xml()

        assert xml.tag == "phase"
        assert xml.get("duration") == "30"
        assert xml.get("state") == "GGGrrr"


@pytest.mark.unit
class TestTrafficLight:
    """Test TrafficLight class."""

    def test_traffic_light_creation(self):
        """Test traffic light creation."""
        tl = TrafficLight(id="tl1", type="static", programID="0")

        assert tl.id == "tl1"
        assert tl.type == "static"
        assert tl.programID == "0"

    def test_traffic_light_add_phase(self):
        """Test adding phases to traffic light."""
        tl = TrafficLight(id="tl1", type="static", programID="0")

        phase1 = Phase(duration=30, state="GGGrrr")
        phase2 = Phase(duration=30, state="rrrGGG")

        tl.add_phase(phase1)
        tl.add_phase(phase2)

        assert len(tl.phases) == 2

    def test_traffic_light_to_xml(self):
        """Test traffic light XML generation."""
        tl = TrafficLight(id="tl1", type="static", programID="0")
        tl.add_phase(Phase(duration=30, state="GGGrrr"))

        xml = tl.to_xml()

        assert xml.tag == "tlLogic"
        assert xml.get("id") == "tl1"
        assert xml.get("type") == "static"
        assert len(xml.findall("phase")) == 1


@pytest.mark.unit
class TestVehicleType:
    """Test VehicleType class."""

    def test_vehicle_type_creation(self):
        """Test vehicle type creation."""
        vtype = VehicleType(
            id="car",
            vclass="passenger",
            length=5.0,
            max_speed=50.0
        )

        assert vtype.id == "car"
        assert vtype.vclass == "passenger"
        assert vtype.length == 5.0

    def test_vehicle_type_to_xml(self):
        """Test vehicle type XML generation."""
        vtype = VehicleType(
            id="car",
            vclass="passenger",
            length=5.0,
            max_speed=50.0,
            accel=2.6,
            decel=4.5
        )
        xml = vtype.to_xml()

        assert xml.tag == "vType"
        assert xml.get("id") == "car"
        assert xml.get("vClass") == "passenger"
        assert xml.get("length") == "5.0"


@pytest.mark.unit
class TestFlow:
    """Test Flow class."""

    def test_flow_creation(self):
        """Test flow creation."""
        flow = Flow(
            id="flow1",
            from_edge="e1",
            to_edge="e2",
            begin=0,
            end=3600,
            vehs_per_hour=500
        )

        assert flow.id == "flow1"
        assert flow.from_edge == "e1"
        assert flow.to_edge == "e2"
        assert flow.vehs_per_hour == 500

    def test_flow_to_xml(self):
        """Test flow XML generation."""
        flow = Flow(
            id="flow1",
            from_edge="e1",
            to_edge="e2",
            begin=0,
            end=3600,
            vehs_per_hour=500,
            vtype="car"
        )
        xml = flow.to_xml()

        assert xml.tag == "flow"
        assert xml.get("id") == "flow1"
        assert xml.get("from") == "e1"
        assert xml.get("to") == "e2"


@pytest.mark.unit
class TestNetworkGenerator:
    """Test NetworkGenerator class."""

    def test_network_generator_creation(self):
        """Test network generator creation."""
        gen = NetworkGenerator()

        assert gen is not None
        assert len(gen.nodes) == 0
        assert len(gen.edges) == 0

    def test_network_generator_add_node(self):
        """Test adding node to network."""
        gen = NetworkGenerator()

        node = Node(id="n1", x=0.0, y=0.0, type="priority")
        gen.add_node(node)

        assert len(gen.nodes) == 1
        assert gen.nodes[0].id == "n1"

    def test_network_generator_add_edge(self):
        """Test adding edge to network."""
        gen = NetworkGenerator()

        edge = Edge(id="e1", from_node="n1", to_node="n2", priority=1, num_lanes=2, speed=13.89)
        gen.add_edge(edge)

        assert len(gen.edges) == 1
        assert gen.edges[0].id == "e1"

    def test_network_generator_to_xml(self):
        """Test network XML generation."""
        gen = NetworkGenerator()

        gen.add_node(Node(id="n1", x=0.0, y=0.0, type="priority"))
        gen.add_node(Node(id="n2", x=100.0, y=0.0, type="priority"))
        gen.add_edge(Edge(id="e1", from_node="n1", to_node="n2", priority=1, num_lanes=2, speed=13.89))

        xml_str = gen.to_xml()

        assert "<node" in xml_str
        assert "<edge" in xml_str
        assert 'id="n1"' in xml_str
        assert 'id="e1"' in xml_str


@pytest.mark.unit
class TestRouteGenerator:
    """Test RouteGenerator class."""

    def test_route_generator_creation(self):
        """Test route generator creation."""
        gen = RouteGenerator()

        assert gen is not None

    def test_route_generator_add_vehicle_type(self):
        """Test adding vehicle type."""
        gen = RouteGenerator()

        vtype = VehicleType(id="car", vclass="passenger", length=5.0, max_speed=50.0)
        gen.add_vehicle_type(vtype)

        assert len(gen.vehicle_types) == 1

    def test_route_generator_add_flow(self):
        """Test adding flow."""
        gen = RouteGenerator()

        flow = Flow(id="flow1", from_edge="e1", to_edge="e2", begin=0, end=3600, vehs_per_hour=500)
        gen.add_flow(flow)

        assert len(gen.flows) == 1

    def test_route_generator_to_xml(self):
        """Test route XML generation."""
        gen = RouteGenerator()

        vtype = VehicleType(id="car", vclass="passenger", length=5.0, max_speed=50.0)
        flow = Flow(id="flow1", from_edge="e1", to_edge="e2", begin=0, end=3600, vehs_per_hour=500)

        gen.add_vehicle_type(vtype)
        gen.add_flow(flow)

        xml_str = gen.to_xml()

        assert "<vType" in xml_str
        assert "<flow" in xml_str
        assert 'id="car"' in xml_str
        assert 'id="flow1"' in xml_str


@pytest.mark.unit
class TestConfigGenerator:
    """Test ConfigGenerator class."""

    def test_config_generator_creation(self):
        """Test config generator creation."""
        gen = ConfigGenerator(
            net_file="network.net.xml",
            route_file="routes.rou.xml",
            begin=0,
            end=3600
        )

        assert gen is not None
        assert gen.net_file == "network.net.xml"

    def test_config_generator_to_xml(self):
        """Test config XML generation."""
        gen = ConfigGenerator(
            net_file="network.net.xml",
            route_file="routes.rou.xml",
            begin=0,
            end=3600,
            step_length=0.1
        )

        xml_str = gen.to_xml()

        assert "<configuration" in xml_str
        assert "network.net.xml" in xml_str
        assert "routes.rou.xml" in xml_str
        assert "<begin" in xml_str
        assert "<end" in xml_str
