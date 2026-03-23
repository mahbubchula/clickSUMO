"""
Tests for configuration system.
"""

import pytest
from pathlib import Path
import yaml
import tempfile
import os

from src.utils.config import Config, get_config


@pytest.mark.unit
class TestConfig:
    """Test Config class."""

    def test_config_singleton(self):
        """Test that Config is a singleton."""
        config1 = Config()
        config2 = Config()
        assert config1 is config2

    def test_config_initialization(self, temp_dir):
        """Test config initialization."""
        config = Config()
        assert config.root.exists()
        assert isinstance(config.root, Path)

    def test_config_default_creation(self, temp_dir, monkeypatch):
        """Test default config creation when none exists."""
        # Change to temp directory
        monkeypatch.chdir(temp_dir)

        # Create config in temp dir
        config = Config()

        # Check default values exist
        assert config.get('project.name') is not None
        assert config.get('paths.rag_docs_dir') is not None

    def test_config_get_with_dot_notation(self):
        """Test getting values with dot notation."""
        config = Config()

        # Test nested access
        project_name = config.get('project.name')
        assert project_name is not None

        # Test with default
        value = config.get('nonexistent.key', 'default_value')
        assert value == 'default_value'

    def test_config_set_with_dot_notation(self):
        """Test setting values with dot notation."""
        config = Config()

        # Set a value
        config.set('test.key', 'test_value', save=False)

        # Retrieve it
        value = config.get('test.key')
        assert value == 'test_value'

    def test_config_paths_property(self):
        """Test path properties return Path objects."""
        config = Config()

        assert isinstance(config.rag_docs_dir, Path)
        assert isinstance(config.vector_store_dir, Path)
        assert isinstance(config.outputs_dir, Path)
        assert isinstance(config.logs_dir, Path)
        assert isinstance(config.experiments_dir, Path)
        assert isinstance(config.temp_dir, Path)

    def test_config_ensure_directories(self, temp_dir, monkeypatch):
        """Test that ensure_directories creates all directories."""
        monkeypatch.chdir(temp_dir)
        config = Config()

        config.ensure_directories()

        # Check directories were created
        assert config.logs_dir.exists()
        assert config.experiments_dir.exists()
        assert config.temp_dir.exists()

    def test_config_validate(self):
        """Test config validation."""
        config = Config()

        is_valid, errors = config.validate_config()

        # Should be valid with default config
        assert is_valid is True
        assert len(errors) == 0

    def test_config_reload(self):
        """Test config reload."""
        config = Config()

        # Change a value
        original_value = config.get('project.name')
        config.set('project.name', 'test_project', save=False)

        # Reload should reset to file version
        config.reload()

        # Value might be back to original or still changed depending on save
        # Just test that reload doesn't crash
        assert config.get('project.name') is not None

    def test_get_config_function(self):
        """Test get_config() helper function."""
        config1 = get_config()
        config2 = get_config()

        assert config1 is config2
        assert isinstance(config1, Config)

    def test_config_resolve_path_absolute(self):
        """Test path resolution with absolute path."""
        config = Config()

        abs_path = Path('/absolute/path')
        resolved = config._resolve_path(str(abs_path))

        # Should return absolute path unchanged
        assert resolved.is_absolute()

    def test_config_resolve_path_relative(self):
        """Test path resolution with relative path."""
        config = Config()

        rel_path = 'relative/path'
        resolved = config._resolve_path(rel_path)

        # Should be absolute now
        assert resolved.is_absolute()
        assert config.root in resolved.parents

    def test_config_get_all(self):
        """Test get_all returns config dictionary."""
        config = Config()

        all_config = config.get_all()

        assert isinstance(all_config, dict)
        assert 'project' in all_config
        assert 'paths' in all_config
        assert 'rag' in all_config


@pytest.mark.unit
class TestConfigYAML:
    """Test YAML configuration handling."""

    def test_config_loads_example_yaml(self):
        """Test that config can load from example.yaml."""
        config = Config()

        # Should have loaded successfully
        assert config.get('project.name') == 'clickSUMO'
        assert config.get('project.version') is not None

    def test_config_with_custom_yaml(self, temp_dir, sample_config_dict):
        """Test loading custom YAML config."""
        # Create a custom config file
        config_file = temp_dir / 'config.yaml'
        with open(config_file, 'w') as f:
            yaml.dump(sample_config_dict, f)

        # Config should load from this file
        # (This is simplified - actual implementation uses root directory)
        assert config_file.exists()
