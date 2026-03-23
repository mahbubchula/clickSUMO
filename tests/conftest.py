"""
Pytest configuration and fixtures for ClickSUMO tests.
"""

import pytest
import os
import sys
from pathlib import Path
import tempfile
import shutil

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def sample_config_dict():
    """Sample configuration dictionary."""
    return {
        'project': {
            'name': 'clickSUMO',
            'version': '2.0.0'
        },
        'paths': {
            'rag_docs_dir': 'test_docs',
            'vector_store_dir': 'test_vector_db',
            'outputs_dir': 'test_outputs',
            'logs_dir': 'test_logs',
            'experiments_dir': 'test_experiments',
            'temp_dir': 'test_temp'
        },
        'rag': {
            'max_results': 5,
            'chunk_size': 1000,
            'chunk_overlap': 200
        },
        'logging': {
            'level': 'DEBUG',
            'console_level': 'INFO',
            'file_level': 'DEBUG'
        }
    }


@pytest.fixture
def sample_network_xml():
    """Sample network XML content."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<net version="1.16" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
    <node id="N" x="0.0" y="100.0" type="priority"/>
    <node id="S" x="0.0" y="-100.0" type="priority"/>
    <node id="E" x="100.0" y="0.0" type="priority"/>
    <node id="W" x="-100.0" y="0.0" type="priority"/>
    <node id="C" x="0.0" y="0.0" type="traffic_light"/>
    <edge id="N2C" from="N" to="C" priority="1" numLanes="2">
        <lane id="N2C_0" index="0" speed="13.89" length="100.0"/>
        <lane id="N2C_1" index="1" speed="13.89" length="100.0"/>
    </edge>
</net>'''


@pytest.fixture
def sample_tripinfo_xml():
    """Sample tripinfo XML content."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<tripinfos>
    <tripinfo id="veh0" depart="0.00" arrival="120.50" duration="120.50"
              waitingTime="15.20" timeLoss="25.30" routeLength="500.0" vType="car"/>
    <tripinfo id="veh1" depart="5.00" arrival="125.30" duration="120.30"
              waitingTime="12.10" timeLoss="22.40" routeLength="500.0" vType="car"/>
    <tripinfo id="veh2" depart="10.00" arrival="135.80" duration="125.80"
              waitingTime="18.50" timeLoss="28.90" routeLength="500.0" vType="truck"/>
</tripinfos>'''


@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton instances between tests."""
    # Reset Config singleton
    from src.utils.config import Config
    Config._instance = None

    # Reset SessionManager singleton
    from src.ui.state.session_manager import _session_manager
    import src.ui.state.session_manager as sm
    sm._session_manager = None

    yield
