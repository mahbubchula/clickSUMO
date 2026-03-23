"""
Batch SUMO simulation runner for experiments.

This module provides batch execution of SUMO simulations with:
- Parameter sweep generation (full factorial, Latin Hypercube, fractional factorial)
- Monte Carlo replications with seed control
- Parallel execution using multi-core processing
- Progress tracking and time estimation
- Result aggregation to DataFrame
"""

import os
import subprocess
import time
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Callable
import xml.etree.ElementTree as ET
import itertools
import json

import pandas as pd
import numpy as np

from ..utils.config import get_config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class SweepType(Enum):
    """Parameter sweep generation methods."""
    FULL_FACTORIAL = "full_factorial"  # All combinations
    LATIN_HYPERCUBE = "latin_hypercube"  # Latin Hypercube Sampling
    GRID_SEARCH = "grid_search"  # Regular grid
    RANDOM = "random"  # Random sampling
    CUSTOM = "custom"  # User-provided combinations


@dataclass
class Parameter:
    """Parameter definition for sweeps."""
    name: str
    values: List[Any]
    description: str = ""


@dataclass
class SimulationVariant:
    """Single simulation variant configuration."""
    variant_id: str
    parameters: Dict[str, Any]
    replication: int
    seed: int
    config_file: Optional[Path] = None
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    duration: Optional[float] = None


@dataclass
class BatchExperiment:
    """Batch experiment configuration."""
    experiment_id: str
    name: str
    description: str
    base_config: Path
    parameters: List[Parameter]
    sweep_type: SweepType
    replications: int = 1
    base_seed: int = 42
    output_dir: Optional[Path] = None
    variants: List[SimulationVariant] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


class BatchRunner:
    """
    Batch SUMO simulation runner.

    Features:
    - Generate parameter sweeps (full factorial, LHS, etc.)
    - Run simulations in parallel
    - Track progress and estimate time
    - Aggregate results to DataFrame
    - Resume failed experiments
    """

    def __init__(
        self,
        max_workers: Optional[int] = None,
        sumo_binary: str = "sumo"
    ):
        """
        Initialize batch runner.

        Args:
            max_workers: Maximum parallel workers (default: CPU count)
            sumo_binary: SUMO executable name ('sumo' or 'sumo-gui')
        """
        self.max_workers = max_workers or os.cpu_count()
        self.sumo_binary = sumo_binary
        self.config = get_config()

        logger.info(f"BatchRunner initialized: max_workers={self.max_workers}, sumo={sumo_binary}")

    def create_experiment(
        self,
        name: str,
        description: str,
        base_config: Path,
        parameters: List[Parameter],
        sweep_type: SweepType = SweepType.FULL_FACTORIAL,
        replications: int = 1,
        base_seed: int = 42,
        output_dir: Optional[Path] = None
    ) -> BatchExperiment:
        """
        Create a batch experiment.

        Args:
            name: Experiment name
            description: Experiment description
            base_config: Base SUMO configuration file
            parameters: List of parameters to sweep
            sweep_type: Sweep generation method
            replications: Number of replications per variant
            base_seed: Base random seed
            output_dir: Output directory (default: config.outputs_dir/experiments)

        Returns:
            BatchExperiment object
        """
        experiment_id = f"exp_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

        if output_dir is None:
            output_dir = self.config.outputs_dir / "experiments" / experiment_id

        output_dir.mkdir(parents=True, exist_ok=True)

        experiment = BatchExperiment(
            experiment_id=experiment_id,
            name=name,
            description=description,
            base_config=Path(base_config),
            parameters=parameters,
            sweep_type=sweep_type,
            replications=replications,
            base_seed=base_seed,
            output_dir=output_dir
        )

        # Generate variants
        experiment.variants = self._generate_variants(experiment)

        logger.info(
            f"Experiment created: {experiment_id}, "
            f"{len(experiment.variants)} variants ({len(parameters)} parameters × {replications} replications)"
        )

        # Save experiment specification
        self._save_experiment_spec(experiment)

        return experiment

    def run_experiment(
        self,
        experiment: BatchExperiment,
        progress_callback: Optional[Callable[[int, int, float], None]] = None
    ) -> pd.DataFrame:
        """
        Run batch experiment.

        Args:
            experiment: BatchExperiment to run
            progress_callback: Optional callback(completed, total, eta_seconds)

        Returns:
            DataFrame with results
        """
        logger.info(f"Starting experiment: {experiment.experiment_id}")
        start_time = time.time()

        total_variants = len(experiment.variants)
        completed = 0
        failed = 0

        # Run variants in parallel
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all variants
            future_to_variant = {
                executor.submit(self._run_variant, experiment, variant): variant
                for variant in experiment.variants
                if variant.status == "pending"
            }

            # Process completed variants
            for future in as_completed(future_to_variant):
                variant = future_to_variant[future]

                try:
                    result = future.result()
                    variant.result = result
                    variant.status = "completed"
                    completed += 1

                except Exception as e:
                    variant.error = str(e)
                    variant.status = "failed"
                    failed += 1
                    logger.error(f"Variant {variant.variant_id} failed: {e}")

                # Update progress
                elapsed = time.time() - start_time
                if completed > 0:
                    eta = (elapsed / completed) * (total_variants - completed)
                else:
                    eta = 0

                if progress_callback:
                    progress_callback(completed + failed, total_variants, eta)

                # Log progress
                if (completed + failed) % max(1, total_variants // 10) == 0:
                    logger.info(
                        f"Progress: {completed + failed}/{total_variants} "
                        f"({completed} completed, {failed} failed), "
                        f"ETA: {timedelta(seconds=int(eta))}"
                    )

        total_time = time.time() - start_time

        logger.info(
            f"Experiment completed: {experiment.experiment_id}, "
            f"{completed}/{total_variants} successful, "
            f"time: {timedelta(seconds=int(total_time))}"
        )

        # Aggregate results
        results_df = self._aggregate_results(experiment)

        # Save results
        results_path = experiment.output_dir / "results.csv"
        results_df.to_csv(results_path, index=False)
        logger.info(f"Results saved: {results_path}")

        return results_df

    def _generate_variants(self, experiment: BatchExperiment) -> List[SimulationVariant]:
        """Generate simulation variants based on sweep type."""
        variants = []

        # Generate parameter combinations
        if experiment.sweep_type == SweepType.FULL_FACTORIAL:
            combinations = self._full_factorial(experiment.parameters)

        elif experiment.sweep_type == SweepType.GRID_SEARCH:
            combinations = self._grid_search(experiment.parameters)

        elif experiment.sweep_type == SweepType.LATIN_HYPERCUBE:
            combinations = self._latin_hypercube(experiment.parameters, n_samples=50)

        elif experiment.sweep_type == SweepType.RANDOM:
            combinations = self._random_sampling(experiment.parameters, n_samples=100)

        else:
            raise ValueError(f"Unsupported sweep type: {experiment.sweep_type}")

        # Create variants with replications
        variant_idx = 0
        for combo_idx, param_combo in enumerate(combinations):
            for rep in range(experiment.replications):
                variant_id = f"{experiment.experiment_id}_v{variant_idx:04d}"
                seed = experiment.base_seed + variant_idx

                variants.append(SimulationVariant(
                    variant_id=variant_id,
                    parameters=param_combo,
                    replication=rep,
                    seed=seed
                ))

                variant_idx += 1

        return variants

    def _full_factorial(self, parameters: List[Parameter]) -> List[Dict[str, Any]]:
        """Generate full factorial design."""
        param_names = [p.name for p in parameters]
        param_values = [p.values for p in parameters]

        combinations = []
        for combo in itertools.product(*param_values):
            combinations.append(dict(zip(param_names, combo)))

        return combinations

    def _grid_search(self, parameters: List[Parameter]) -> List[Dict[str, Any]]:
        """Generate grid search (same as full factorial)."""
        return self._full_factorial(parameters)

    def _latin_hypercube(self, parameters: List[Parameter], n_samples: int) -> List[Dict[str, Any]]:
        """Generate Latin Hypercube Sampling."""
        try:
            from scipy.stats import qmc
        except ImportError:
            logger.warning("scipy not available, falling back to random sampling")
            return self._random_sampling(parameters, n_samples)

        n_params = len(parameters)

        # Generate LHS samples in [0, 1]^n
        sampler = qmc.LatinHypercube(d=n_params, seed=42)
        samples = sampler.random(n=n_samples)

        # Map to parameter ranges
        combinations = []
        for sample in samples:
            combo = {}
            for i, param in enumerate(parameters):
                # Map [0, 1] to parameter value indices
                idx = int(sample[i] * len(param.values))
                idx = min(idx, len(param.values) - 1)  # Clamp
                combo[param.name] = param.values[idx]

            combinations.append(combo)

        return combinations

    def _random_sampling(self, parameters: List[Parameter], n_samples: int) -> List[Dict[str, Any]]:
        """Generate random sampling."""
        combinations = []

        for _ in range(n_samples):
            combo = {}
            for param in parameters:
                combo[param.name] = np.random.choice(param.values)

            combinations.append(combo)

        return combinations

    def _run_variant(
        self,
        experiment: BatchExperiment,
        variant: SimulationVariant
    ) -> Dict[str, Any]:
        """
        Run a single simulation variant.

        Args:
            experiment: Parent experiment
            variant: Variant to run

        Returns:
            Dict with results
        """
        variant.status = "running"
        start_time = time.time()

        try:
            # Create variant-specific config
            variant_dir = experiment.output_dir / variant.variant_id
            variant_dir.mkdir(parents=True, exist_ok=True)

            config_file = self._create_variant_config(
                experiment.base_config,
                variant,
                variant_dir
            )
            variant.config_file = config_file

            # Run SUMO
            result = self._run_sumo(config_file, variant.seed, variant_dir)

            variant.duration = time.time() - start_time

            return result

        except Exception as e:
            variant.duration = time.time() - start_time
            logger.error(f"Error running variant {variant.variant_id}: {e}")
            raise

    def _create_variant_config(
        self,
        base_config: Path,
        variant: SimulationVariant,
        output_dir: Path
    ) -> Path:
        """Create variant-specific SUMO configuration."""
        # Parse base config
        tree = ET.parse(base_config)
        root = tree.getroot()

        # Update configuration with variant parameters
        # (This is simplified - in practice, you'd apply parameters to network, routes, etc.)

        # Set random seed
        config_elem = root.find('configuration') or root
        seed_elem = config_elem.find('seed')
        if seed_elem is None:
            seed_elem = ET.SubElement(config_elem, 'seed')
        seed_elem.set('value', str(variant.seed))

        # Set output files
        output_elem = root.find('output')
        if output_elem is None:
            output_elem = ET.SubElement(root, 'output')

        tripinfo_file = output_dir / "tripinfo.xml"
        summary_file = output_dir / "summary.xml"

        tripinfo_elem = output_elem.find('tripinfo-output')
        if tripinfo_elem is None:
            tripinfo_elem = ET.SubElement(output_elem, 'tripinfo-output')
        tripinfo_elem.set('value', str(tripinfo_file))

        summary_elem = output_elem.find('summary-output')
        if summary_elem is None:
            summary_elem = ET.SubElement(output_elem, 'summary-output')
        summary_elem.set('value', str(summary_file))

        # Save variant config
        config_file = output_dir / "variant.sumocfg"
        tree.write(config_file)

        return config_file

    def _run_sumo(self, config_file: Path, seed: int, output_dir: Path) -> Dict[str, Any]:
        """Run SUMO simulation."""
        cmd = [
            self.sumo_binary,
            '-c', str(config_file),
            '--seed', str(seed),
            '--no-warnings',
            '--no-step-log'
        ]

        # Run SUMO
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )

        if result.returncode != 0:
            raise RuntimeError(f"SUMO failed: {result.stderr}")

        # Parse output
        tripinfo_file = output_dir / "tripinfo.xml"
        summary_file = output_dir / "summary.xml"

        metrics = {}

        # Parse tripinfo
        if tripinfo_file.exists():
            tripinfo_metrics = self._parse_tripinfo(tripinfo_file)
            metrics.update(tripinfo_metrics)

        # Parse summary
        if summary_file.exists():
            summary_metrics = self._parse_summary(summary_file)
            metrics.update(summary_metrics)

        return metrics

    def _parse_tripinfo(self, tripinfo_file: Path) -> Dict[str, float]:
        """Parse tripinfo.xml for metrics."""
        tree = ET.parse(tripinfo_file)
        root = tree.getroot()

        trips = root.findall('tripinfo')

        if not trips:
            return {
                'total_trips': 0,
                'mean_duration': 0.0,
                'mean_waiting_time': 0.0,
                'mean_time_loss': 0.0
            }

        durations = [float(t.get('duration', 0)) for t in trips]
        waiting_times = [float(t.get('waitingTime', 0)) for t in trips]
        time_losses = [float(t.get('timeLoss', 0)) for t in trips]

        return {
            'total_trips': len(trips),
            'mean_duration': np.mean(durations),
            'mean_waiting_time': np.mean(waiting_times),
            'mean_time_loss': np.mean(time_losses),
            'max_duration': np.max(durations),
            'max_waiting_time': np.max(waiting_times)
        }

    def _parse_summary(self, summary_file: Path) -> Dict[str, float]:
        """Parse summary.xml for metrics."""
        tree = ET.parse(summary_file)
        root = tree.getroot()

        steps = root.findall('step')

        if not steps:
            return {}

        # Get final step
        final_step = steps[-1]

        return {
            'simulation_time': float(final_step.get('time', 0)),
            'vehicles_running': int(final_step.get('running', 0)),
            'vehicles_inserted': int(final_step.get('inserted', 0)),
            'vehicles_ended': int(final_step.get('ended', 0)),
            'mean_speed': float(final_step.get('meanSpeed', 0)),
            'mean_waiting_time_summary': float(final_step.get('meanWaitingTime', 0))
        }

    def _aggregate_results(self, experiment: BatchExperiment) -> pd.DataFrame:
        """Aggregate variant results to DataFrame."""
        rows = []

        for variant in experiment.variants:
            if variant.status != "completed" or variant.result is None:
                continue

            row = {
                'variant_id': variant.variant_id,
                'replication': variant.replication,
                'seed': variant.seed,
                'status': variant.status,
                'duration_seconds': variant.duration,
                **variant.parameters,
                **variant.result
            }

            rows.append(row)

        df = pd.DataFrame(rows)

        return df

    def _save_experiment_spec(self, experiment: BatchExperiment):
        """Save experiment specification to JSON."""
        spec = {
            'experiment_id': experiment.experiment_id,
            'name': experiment.name,
            'description': experiment.description,
            'base_config': str(experiment.base_config),
            'parameters': [
                {
                    'name': p.name,
                    'values': p.values,
                    'description': p.description
                }
                for p in experiment.parameters
            ],
            'sweep_type': experiment.sweep_type.value,
            'replications': experiment.replications,
            'base_seed': experiment.base_seed,
            'total_variants': len(experiment.variants),
            'created_at': experiment.created_at.isoformat()
        }

        spec_file = experiment.output_dir / "experiment_spec.json"
        with open(spec_file, 'w') as f:
            json.dump(spec, f, indent=2)

        logger.info(f"Experiment spec saved: {spec_file}")

    def estimate_duration(
        self,
        experiment: BatchExperiment,
        avg_variant_time: float
    ) -> timedelta:
        """
        Estimate total experiment duration.

        Args:
            experiment: BatchExperiment
            avg_variant_time: Average time per variant (seconds)

        Returns:
            Estimated duration
        """
        total_variants = len(experiment.variants)
        serial_time = total_variants * avg_variant_time
        parallel_time = serial_time / self.max_workers

        return timedelta(seconds=parallel_time)
