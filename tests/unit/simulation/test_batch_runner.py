"""
Tests for batch simulation runner.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import pandas as pd

from src.simulation.batch_runner import (
    BatchRunner,
    BatchExperiment,
    Parameter,
    SweepType,
    SimulationVariant
)


@pytest.mark.unit
class TestParameter:
    """Test Parameter dataclass."""

    def test_parameter_creation(self):
        """Test parameter creation."""
        param = Parameter(
            name="green_time",
            values=[20, 30, 40, 50],
            description="Green time in seconds"
        )

        assert param.name == "green_time"
        assert param.values == [20, 30, 40, 50]
        assert param.description == "Green time in seconds"


@pytest.mark.unit
class TestSweepType:
    """Test SweepType enum."""

    def test_sweep_types(self):
        """Test all sweep types exist."""
        assert SweepType.FULL_FACTORIAL.value == "full_factorial"
        assert SweepType.LATIN_HYPERCUBE.value == "latin_hypercube"
        assert SweepType.GRID_SEARCH.value == "grid_search"
        assert SweepType.RANDOM.value == "random"
        assert SweepType.CUSTOM.value == "custom"


@pytest.mark.unit
class TestSimulationVariant:
    """Test SimulationVariant dataclass."""

    def test_variant_creation(self):
        """Test variant creation."""
        variant = SimulationVariant(
            variant_id="var_001",
            parameters={'green_time': 30},
            replication=0,
            seed=42
        )

        assert variant.variant_id == "var_001"
        assert variant.parameters == {'green_time': 30}
        assert variant.replication == 0
        assert variant.seed == 42
        assert variant.status == "pending"

    def test_variant_defaults(self):
        """Test variant default values."""
        variant = SimulationVariant(
            variant_id="var_001",
            parameters={},
            replication=0,
            seed=42
        )

        assert variant.config_file is None
        assert variant.status == "pending"
        assert variant.result is None
        assert variant.error is None
        assert variant.duration is None


@pytest.mark.unit
class TestBatchRunner:
    """Test BatchRunner class."""

    def test_initialization(self):
        """Test batch runner initialization."""
        runner = BatchRunner(max_workers=4, sumo_binary="sumo")

        assert runner.max_workers == 4
        assert runner.sumo_binary == "sumo"

    def test_initialization_defaults(self):
        """Test default initialization."""
        import os
        runner = BatchRunner()

        assert runner.max_workers == os.cpu_count()
        assert runner.sumo_binary == "sumo"

    def test_full_factorial_generation(self):
        """Test full factorial sweep generation."""
        runner = BatchRunner()

        params = [
            Parameter("p1", [1, 2], "Param 1"),
            Parameter("p2", [10, 20, 30], "Param 2")
        ]

        combinations = runner._full_factorial(params)

        # Should have 2 × 3 = 6 combinations
        assert len(combinations) == 6

        # Check all combinations exist
        expected = [
            {'p1': 1, 'p2': 10},
            {'p1': 1, 'p2': 20},
            {'p1': 1, 'p2': 30},
            {'p1': 2, 'p2': 10},
            {'p1': 2, 'p2': 20},
            {'p1': 2, 'p2': 30},
        ]

        for combo in expected:
            assert combo in combinations

    def test_grid_search_generation(self):
        """Test grid search (same as full factorial)."""
        runner = BatchRunner()

        params = [
            Parameter("p1", [1, 2], "Param 1"),
            Parameter("p2", [10, 20], "Param 2")
        ]

        combinations = runner._grid_search(params)

        assert len(combinations) == 4  # 2 × 2

    def test_random_sampling_generation(self):
        """Test random sampling."""
        runner = BatchRunner()

        params = [
            Parameter("p1", [1, 2, 3], "Param 1"),
            Parameter("p2", [10, 20, 30], "Param 2")
        ]

        combinations = runner._random_sampling(params, n_samples=50)

        assert len(combinations) == 50

        # Check all combinations have valid values
        for combo in combinations:
            assert combo['p1'] in [1, 2, 3]
            assert combo['p2'] in [10, 20, 30]

    def test_create_experiment(self, tmp_path):
        """Test experiment creation."""
        runner = BatchRunner(max_workers=2)

        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        params = [
            Parameter("p1", [1, 2], "Param 1"),
            Parameter("p2", [10, 20], "Param 2")
        ]

        experiment = runner.create_experiment(
            name="Test Experiment",
            description="Testing experiment creation",
            base_config=config_file,
            parameters=params,
            sweep_type=SweepType.FULL_FACTORIAL,
            replications=2,
            base_seed=42,
            output_dir=tmp_path / "output"
        )

        assert experiment.name == "Test Experiment"
        assert experiment.description == "Testing experiment creation"
        assert experiment.base_config == config_file
        assert len(experiment.parameters) == 2
        assert experiment.sweep_type == SweepType.FULL_FACTORIAL
        assert experiment.replications == 2

        # Should have 4 combinations × 2 replications = 8 variants
        assert len(experiment.variants) == 8

        # Check output dir created
        assert experiment.output_dir.exists()

        # Check spec file created
        spec_file = experiment.output_dir / "experiment_spec.json"
        assert spec_file.exists()

    def test_variant_generation_seeds(self, tmp_path):
        """Test that variants get unique seeds."""
        runner = BatchRunner()

        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        params = [Parameter("p1", [1, 2], "Param 1")]

        experiment = runner.create_experiment(
            name="Seed Test",
            description="Test",
            base_config=config_file,
            parameters=params,
            sweep_type=SweepType.FULL_FACTORIAL,
            replications=3,
            base_seed=100
        )

        # Should have 2 combinations × 3 replications = 6 variants
        assert len(experiment.variants) == 6

        # Check seeds are unique and sequential
        seeds = [v.seed for v in experiment.variants]
        assert len(seeds) == len(set(seeds))  # All unique
        assert seeds == list(range(100, 106))  # Sequential from base_seed

    def test_parse_tripinfo(self, tmp_path):
        """Test tripinfo.xml parsing."""
        runner = BatchRunner()

        # Create sample tripinfo.xml
        tripinfo_content = """<?xml version="1.0"?>
<tripinfos>
    <tripinfo id="v1" duration="120.5" waitingTime="30.2" timeLoss="45.3"/>
    <tripinfo id="v2" duration="100.0" waitingTime="20.0" timeLoss="35.0"/>
    <tripinfo id="v3" duration="150.0" waitingTime="40.0" timeLoss="60.0"/>
</tripinfos>
"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_file.write_text(tripinfo_content)

        metrics = runner._parse_tripinfo(tripinfo_file)

        assert metrics['total_trips'] == 3
        assert abs(metrics['mean_duration'] - 123.5) < 0.1  # (120.5 + 100 + 150) / 3
        assert abs(metrics['mean_waiting_time'] - 30.067) < 0.1  # (30.2 + 20 + 40) / 3
        assert abs(metrics['mean_time_loss'] - 46.767) < 0.1  # (45.3 + 35 + 60) / 3
        assert metrics['max_duration'] == 150.0
        assert metrics['max_waiting_time'] == 40.0

    def test_parse_tripinfo_empty(self, tmp_path):
        """Test tripinfo parsing with no trips."""
        runner = BatchRunner()

        tripinfo_content = """<?xml version="1.0"?>
<tripinfos>
</tripinfos>
"""
        tripinfo_file = tmp_path / "tripinfo.xml"
        tripinfo_file.write_text(tripinfo_content)

        metrics = runner._parse_tripinfo(tripinfo_file)

        assert metrics['total_trips'] == 0
        assert metrics['mean_duration'] == 0.0

    def test_parse_summary(self, tmp_path):
        """Test summary.xml parsing."""
        runner = BatchRunner()

        summary_content = """<?xml version="1.0"?>
<summary>
    <step time="0.0" running="0" inserted="0" ended="0" meanSpeed="0.0" meanWaitingTime="0.0"/>
    <step time="100.0" running="10" inserted="50" ended="40" meanSpeed="12.5" meanWaitingTime="5.3"/>
</summary>
"""
        summary_file = tmp_path / "summary.xml"
        summary_file.write_text(summary_content)

        metrics = runner._parse_summary(summary_file)

        # Should parse final step
        assert metrics['simulation_time'] == 100.0
        assert metrics['vehicles_running'] == 10
        assert metrics['vehicles_inserted'] == 50
        assert metrics['vehicles_ended'] == 40
        assert metrics['mean_speed'] == 12.5
        assert metrics['mean_waiting_time_summary'] == 5.3

    def test_aggregate_results(self, tmp_path):
        """Test result aggregation to DataFrame."""
        runner = BatchRunner()

        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        params = [Parameter("p1", [1, 2], "Param 1")]

        experiment = runner.create_experiment(
            name="Test",
            description="Test",
            base_config=config_file,
            parameters=params,
            sweep_type=SweepType.FULL_FACTORIAL,
            replications=1
        )

        # Manually set results
        experiment.variants[0].status = "completed"
        experiment.variants[0].result = {'mean_duration': 100.0, 'total_trips': 10}
        experiment.variants[0].duration = 5.0

        experiment.variants[1].status = "completed"
        experiment.variants[1].result = {'mean_duration': 110.0, 'total_trips': 12}
        experiment.variants[1].duration = 6.0

        df = runner._aggregate_results(experiment)

        assert len(df) == 2
        assert 'variant_id' in df.columns
        assert 'p1' in df.columns
        assert 'mean_duration' in df.columns
        assert 'total_trips' in df.columns
        assert 'duration_seconds' in df.columns

        # Check values
        assert df.iloc[0]['mean_duration'] == 100.0
        assert df.iloc[1]['mean_duration'] == 110.0

    def test_estimate_duration(self, tmp_path):
        """Test duration estimation."""
        runner = BatchRunner(max_workers=4)

        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        params = [Parameter("p1", list(range(10)), "Param 1")]

        experiment = runner.create_experiment(
            name="Test",
            description="Test",
            base_config=config_file,
            parameters=params,
            sweep_type=SweepType.FULL_FACTORIAL,
            replications=2
        )

        # 10 combinations × 2 replications = 20 variants
        # With 4 workers and 30s per variant: 20 × 30 / 4 = 150s
        duration = runner.estimate_duration(experiment, avg_variant_time=30.0)

        expected_seconds = (20 * 30) / 4
        assert abs(duration.total_seconds() - expected_seconds) < 1

    def test_experiment_spec_saved(self, tmp_path):
        """Test that experiment spec is saved."""
        runner = BatchRunner()

        config_file = tmp_path / "test.sumocfg"
        config_file.write_text("<configuration/>")

        params = [Parameter("p1", [1, 2], "Param 1")]

        experiment = runner.create_experiment(
            name="Test",
            description="Test",
            base_config=config_file,
            parameters=params,
            output_dir=tmp_path / "exp"
        )

        spec_file = experiment.output_dir / "experiment_spec.json"
        assert spec_file.exists()

        # Read and verify
        import json
        with open(spec_file) as f:
            spec = json.load(f)

        assert spec['name'] == "Test"
        assert spec['experiment_id'] == experiment.experiment_id
        assert len(spec['parameters']) == 1
        assert spec['parameters'][0]['name'] == "p1"
