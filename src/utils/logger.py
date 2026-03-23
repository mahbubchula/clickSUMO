"""
ClickSUMO Logging Infrastructure
=================================

Comprehensive logging system for debugging, experiment reproducibility,
and production monitoring.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import logging
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from logging.handlers import RotatingFileHandler
from .config import get_config


class ClickSUMOLogger:
    """
    Centralized logger for clickSUMO application.

    Handles multiple logging levels:
    - Console: INFO+ (user-facing messages)
    - File: DEBUG+ (detailed debugging)
    - Experiment: JSON format (reproducibility)
    """

    _instances = {}

    def __new__(cls, name: str):
        """Implement singleton pattern per logger name."""
        if name not in cls._instances:
            instance = super().__new__(cls)
            cls._instances[name] = instance
            instance._initialized = False
        return cls._instances[name]

    def __init__(self, name: str):
        """
        Initialize logger.

        Args:
            name: Logger name (typically module name)
        """
        if self._initialized:
            return

        self.name = name
        self.logger = logging.getLogger(name)
        config = get_config()

        # Set base logging level
        log_level = config.get('logging.level', 'INFO')
        self.logger.setLevel(getattr(logging, log_level))

        # Prevent duplicate handlers
        if self.logger.handlers:
            return

        # Get log directory from config
        self.logs_dir = config.logs_dir

        # Setup handlers
        self._setup_console_handler(config)
        self._setup_file_handler(config)

        self._initialized = True

    def _setup_console_handler(self, config):
        """Setup console output handler."""
        console_level = config.get('logging.console_level', 'INFO')

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, console_level))

        # User-friendly format for console
        console_format = logging.Formatter(
            '%(levelname)s: %(message)s'
        )
        console_handler.setFormatter(console_format)

        self.logger.addHandler(console_handler)

    def _setup_file_handler(self, config):
        """Setup file output handler with rotation."""
        file_level = config.get('logging.file_level', 'DEBUG')
        max_bytes = config.get('logging.max_file_size_mb', 100) * 1024 * 1024
        backup_count = config.get('logging.backup_count', 5)

        # Log file path with date
        log_filename = f"clicksumo_{datetime.now().strftime('%Y%m%d')}.log"
        log_path = self.logs_dir / log_filename

        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, file_level))

        # Detailed format for file
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)

        self.logger.addHandler(file_handler)

    # === Standard Logging Methods ===

    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message, extra=kwargs)

    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, extra=kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message, extra=kwargs)

    def error(self, message: str, exc_info: bool = False, **kwargs):
        """Log error message."""
        self.logger.error(message, exc_info=exc_info, extra=kwargs)

    def critical(self, message: str, exc_info: bool = True, **kwargs):
        """Log critical message."""
        self.logger.critical(message, exc_info=exc_info, extra=kwargs)

    # === Specialized Logging Methods ===

    def log_experiment(self, experiment_id: str, params: Dict[str, Any], results: Optional[Dict[str, Any]] = None):
        """
        Log experiment execution for reproducibility.

        Args:
            experiment_id: Unique experiment identifier
            params: Experiment parameters
            results: Experiment results (optional)
        """
        config = get_config()
        if not config.get('logging.log_experiments', True):
            return

        experiment_log_path = self.logs_dir / "experiments.jsonl"

        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'experiment_id': experiment_id,
            'parameters': params,
            'results': results,
            'logger_name': self.name
        }

        try:
            with open(experiment_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')

            self.logger.debug(f"Logged experiment: {experiment_id}")
        except Exception as e:
            self.logger.error(f"Failed to log experiment {experiment_id}: {e}", exc_info=True)

    def log_simulation_start(self, sim_id: str, config_params: Dict[str, Any]):
        """
        Log simulation start.

        Args:
            sim_id: Simulation identifier
            config_params: Simulation configuration parameters
        """
        self.info(f"Starting simulation: {sim_id}")
        self.debug(f"Simulation config: {json.dumps(config_params, indent=2)}")

        # Log to simulation log file
        self._log_simulation_event(sim_id, 'start', config_params)

    def log_simulation_end(self, sim_id: str, results: Dict[str, Any], success: bool = True):
        """
        Log simulation completion.

        Args:
            sim_id: Simulation identifier
            results: Simulation results
            success: Whether simulation completed successfully
        """
        if success:
            self.info(f"Simulation completed successfully: {sim_id}")
        else:
            self.warning(f"Simulation completed with errors: {sim_id}")

        self.debug(f"Simulation results: {json.dumps(results, indent=2)}")

        # Log to simulation log file
        self._log_simulation_event(sim_id, 'end', {'results': results, 'success': success})

    def log_simulation_error(self, sim_id: str, error: Exception, context: Optional[Dict[str, Any]] = None):
        """
        Log simulation error with full context.

        Args:
            sim_id: Simulation identifier
            error: Exception that occurred
            context: Additional context (optional)
        """
        self.error(
            f"Simulation error in {sim_id}: {type(error).__name__}: {str(error)}",
            exc_info=True
        )

        if context:
            self.debug(f"Error context: {json.dumps(context, indent=2)}")

        # Log to simulation log file
        self._log_simulation_event(sim_id, 'error', {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context
        })

    def _log_simulation_event(self, sim_id: str, event_type: str, data: Dict[str, Any]):
        """
        Log simulation event to dedicated simulation log.

        Args:
            sim_id: Simulation identifier
            event_type: Type of event (start, end, error)
            data: Event data
        """
        sim_log_path = self.logs_dir / "simulations.jsonl"

        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'simulation_id': sim_id,
            'event_type': event_type,
            'data': data
        }

        try:
            with open(sim_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to log simulation event: {e}", exc_info=True)

    def log_user_action(self, action: str, details: Optional[Dict[str, Any]] = None):
        """
        Log user action for usage analytics and debugging.

        Args:
            action: Action description
            details: Additional details (optional)
        """
        self.info(f"User action: {action}")
        if details:
            self.debug(f"Action details: {json.dumps(details, indent=2)}")

    def log_file_operation(self, operation: str, file_path: Path, success: bool = True, error: Optional[Exception] = None):
        """
        Log file operations (save/load projects, exports).

        Args:
            operation: Operation type (save, load, export)
            file_path: Path to file
            success: Whether operation succeeded
            error: Exception if operation failed
        """
        if success:
            self.info(f"File {operation}: {file_path}")
        else:
            self.error(
                f"File {operation} failed: {file_path} - {error}",
                exc_info=True
            )

    def log_rag_query(self, query: str, num_results: int, success: bool = True):
        """
        Log RAG query for debugging.

        Args:
            query: User query
            num_results: Number of results returned
            success: Whether query succeeded
        """
        if success:
            self.debug(f"RAG query successful: '{query}' ({num_results} results)")
        else:
            self.warning(f"RAG query failed: '{query}'")

    def log_performance(self, operation: str, duration_seconds: float, details: Optional[Dict[str, Any]] = None):
        """
        Log performance metrics.

        Args:
            operation: Operation name
            duration_seconds: Duration in seconds
            details: Additional details (optional)
        """
        self.info(f"Performance: {operation} completed in {duration_seconds:.2f}s")
        if details:
            self.debug(f"Performance details: {json.dumps(details, indent=2)}")

        # Log to performance log
        perf_log_path = self.logs_dir / "performance.jsonl"

        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'duration_seconds': duration_seconds,
            'details': details
        }

        try:
            with open(perf_log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to log performance: {e}")


# === Convenience Functions ===

def get_logger(name: str) -> ClickSUMOLogger:
    """
    Get or create logger instance.

    Args:
        name: Logger name (typically __name__)

    Returns:
        ClickSUMOLogger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Processing started")
    """
    return ClickSUMOLogger(name)


def setup_logging():
    """
    Setup global logging configuration.
    Call this once at application startup.
    """
    config = get_config()

    # Ensure log directory exists
    config.ensure_directories()

    # Suppress verbose third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)

    # Create main application logger
    main_logger = get_logger('clicksumo')
    main_logger.info("="*60)
    main_logger.info("ClickSUMO Application Started")
    main_logger.info(f"Version: {config.get('project.version', '2.0.0')}")
    main_logger.info(f"Log directory: {config.logs_dir}")
    main_logger.info("="*60)


# === Context Manager for Logging Operations ===

class LoggedOperation:
    """
    Context manager for logging operation start/end and timing.

    Example:
        >>> logger = get_logger(__name__)
        >>> with LoggedOperation(logger, "Network generation"):
        ...     generate_network()
    """

    def __init__(self, logger: ClickSUMOLogger, operation_name: str):
        """
        Initialize logged operation.

        Args:
            logger: Logger instance
            operation_name: Name of operation
        """
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None

    def __enter__(self):
        """Start operation logging."""
        self.start_time = datetime.now()
        self.logger.info(f"Starting: {self.operation_name}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """End operation logging."""
        duration = (datetime.now() - self.start_time).total_seconds()

        if exc_type is None:
            self.logger.info(f"Completed: {self.operation_name} ({duration:.2f}s)")
            self.logger.log_performance(self.operation_name, duration)
        else:
            self.logger.error(
                f"Failed: {self.operation_name} ({duration:.2f}s) - {exc_type.__name__}: {exc_val}",
                exc_info=True
            )

        # Don't suppress exceptions
        return False
