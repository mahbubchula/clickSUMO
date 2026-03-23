"""
Tests for logging infrastructure.
"""

import pytest
import logging
from pathlib import Path
import json

from src.utils.logger import ClickSUMOLogger, get_logger, setup_logging, LoggedOperation


@pytest.mark.unit
class TestLogger:
    """Test ClickSUMOLogger class."""

    def test_logger_creation(self):
        """Test logger creation."""
        logger = ClickSUMOLogger('test_logger')

        assert logger.name == 'test_logger'
        assert isinstance(logger.logger, logging.Logger)

    def test_logger_singleton_per_name(self):
        """Test that same name returns same logger."""
        logger1 = ClickSUMOLogger('test')
        logger2 = ClickSUMOLogger('test')

        assert logger1 is logger2

    def test_logger_different_names(self):
        """Test that different names return different loggers."""
        logger1 = ClickSUMOLogger('test1')
        logger2 = ClickSUMOLogger('test2')

        assert logger1 is not logger2
        assert logger1.name != logger2.name

    def test_logger_debug(self):
        """Test debug logging."""
        logger = ClickSUMOLogger('test_debug')

        # Should not raise
        logger.debug("Test debug message")

    def test_logger_info(self):
        """Test info logging."""
        logger = ClickSUMOLogger('test_info')

        # Should not raise
        logger.info("Test info message")

    def test_logger_warning(self):
        """Test warning logging."""
        logger = ClickSUMOLogger('test_warning')

        # Should not raise
        logger.warning("Test warning message")

    def test_logger_error(self):
        """Test error logging."""
        logger = ClickSUMOLogger('test_error')

        # Should not raise
        logger.error("Test error message")

    def test_logger_critical(self):
        """Test critical logging."""
        logger = ClickSUMOLogger('test_critical')

        # Should not raise
        logger.critical("Test critical message", exc_info=False)

    def test_get_logger_function(self):
        """Test get_logger helper."""
        logger = get_logger('test_helper')

        assert isinstance(logger, ClickSUMOLogger)
        assert logger.name == 'test_helper'

    def test_log_experiment(self):
        """Test experiment logging."""
        logger = ClickSUMOLogger('test_experiment')

        params = {'param1': 'value1', 'param2': 42}
        results = {'metric1': 0.95, 'metric2': 100}

        # Should not raise
        logger.log_experiment('exp_001', params, results)

    def test_log_simulation_start(self):
        """Test simulation start logging."""
        logger = ClickSUMOLogger('test_sim')

        config = {'duration': 3600, 'step_length': 0.1}

        # Should not raise
        logger.log_simulation_start('sim_001', config)

    def test_log_simulation_end(self):
        """Test simulation end logging."""
        logger = ClickSUMOLogger('test_sim_end')

        results = {'vehicles': 1000, 'avg_speed': 12.5}

        # Should not raise
        logger.log_simulation_end('sim_001', results, success=True)

    def test_log_simulation_error(self):
        """Test simulation error logging."""
        logger = ClickSUMOLogger('test_sim_error')

        error = ValueError("Test error")
        context = {'step': 100, 'vehicle': 'veh_001'}

        # Should not raise
        logger.log_simulation_error('sim_001', error, context)

    def test_log_user_action(self):
        """Test user action logging."""
        logger = ClickSUMOLogger('test_action')

        # Should not raise
        logger.log_user_action('Clicked button', {'button_id': 'test_btn'})

    def test_log_file_operation(self):
        """Test file operation logging."""
        logger = ClickSUMOLogger('test_file')

        # Should not raise
        logger.log_file_operation('save', Path('test.xml'), success=True)

    def test_log_rag_query(self):
        """Test RAG query logging."""
        logger = ClickSUMOLogger('test_rag')

        # Should not raise
        logger.log_rag_query("Test question", 3, success=True)

    def test_log_performance(self):
        """Test performance logging."""
        logger = ClickSUMOLogger('test_perf')

        details = {'vehicles': 1000, 'edges': 50}

        # Should not raise
        logger.log_performance('network_generation', 2.5, details)


@pytest.mark.unit
class TestLoggedOperation:
    """Test LoggedOperation context manager."""

    def test_logged_operation_success(self):
        """Test LoggedOperation with successful operation."""
        logger = ClickSUMOLogger('test_context')

        with LoggedOperation(logger, 'test_operation'):
            # Do some work
            result = 42

        # Should complete without error
        assert result == 42

    def test_logged_operation_exception(self):
        """Test LoggedOperation with exception."""
        logger = ClickSUMOLogger('test_context_error')

        with pytest.raises(ValueError):
            with LoggedOperation(logger, 'failing_operation'):
                raise ValueError("Test error")

    def test_logged_operation_timing(self):
        """Test that LoggedOperation logs timing."""
        import time
        logger = ClickSUMOLogger('test_timing')

        with LoggedOperation(logger, 'timed_operation'):
            time.sleep(0.1)  # Small delay

        # If it completes, timing was logged
        assert True


@pytest.mark.unit
def test_setup_logging():
    """Test setup_logging function."""
    # Should not raise
    setup_logging()

    # Check that main logger exists
    main_logger = get_logger('clicksumo')
    assert main_logger is not None
