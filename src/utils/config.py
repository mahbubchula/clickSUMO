"""
ClickSUMO Configuration Manager
================================

Centralized configuration system for managing paths, settings,
and user-specific configurations across all platforms.

Author: Mahbub Hassan
Copyright © 2026 Mahbub Hassan
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class Config:
    """
    Centralized configuration manager for clickSUMO.

    Handles:
    - Cross-platform path management
    - User-specific settings
    - Default configurations
    - First-run setup
    """

    _instance = None

    def __new__(cls):
        """Singleton pattern to ensure one config instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize configuration manager."""
        if self._initialized:
            return

        # Project root directory (E:\clickSUMO)
        self.root = Path(__file__).parent.parent.parent

        # Configuration files
        self.config_file = self.root / "config.yaml"
        self.example_config_file = self.root / "config.example.yaml"

        # Load configuration
        self._config = self._load_config()
        self._initialized = True

    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from YAML file.

        Returns:
            Dictionary containing configuration settings
        """
        # If user config doesn't exist, create from example
        if not self.config_file.exists():
            if self.example_config_file.exists():
                # Copy example to config
                with open(self.example_config_file, 'r') as f:
                    config_data = yaml.safe_load(f)

                # Update paths to be relative to current installation
                config_data = self._update_default_paths(config_data)

                # Save user config
                with open(self.config_file, 'w') as f:
                    yaml.dump(config_data, f, default_flow_style=False, sort_keys=False)

                return config_data
            else:
                # Create minimal default config
                return self._create_default_config()

        # Load existing config
        try:
            with open(self.config_file, 'r') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Warning: Could not load config.yaml: {e}")
            return self._create_default_config()

    def _create_default_config(self) -> Dict[str, Any]:
        """
        Create default configuration structure.

        Returns:
            Default configuration dictionary
        """
        default_config = {
            'project': {
                'name': 'clickSUMO',
                'version': '2.0.0'
            },
            'paths': {
                'rag_docs_dir': 'sumo_docs',
                'vector_store_dir': 'vector_db',
                'outputs_dir': 'outputs',
                'logs_dir': 'logs',
                'experiments_dir': 'experiments',
                'temp_dir': 'temp'
            },
            'rag': {
                'max_results': 5,
                'chunk_size': 1000,
                'chunk_overlap': 200,
                'embedding_model': 'all-MiniLM-L6-v2'
            },
            'simulation': {
                'default_step_length': 0.1,
                'default_begin_time': 0,
                'default_end_time': 3600,
                'max_vehicles': 10000
            },
            'logging': {
                'level': 'INFO',
                'console_level': 'INFO',
                'file_level': 'DEBUG',
                'max_file_size_mb': 100,
                'backup_count': 5
            },
            'ui': {
                'theme': 'nebula',
                'page_load_timeout': 30,
                'auto_save_interval': 300
            }
        }

        # Save to both example and user config
        with open(self.example_config_file, 'w') as f:
            yaml.dump(default_config, f, default_flow_style=False, sort_keys=False)

        with open(self.config_file, 'w') as f:
            yaml.dump(default_config, f, default_flow_style=False, sort_keys=False)

        return default_config

    def _update_default_paths(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update default paths to be relative to installation directory.

        Args:
            config: Configuration dictionary

        Returns:
            Updated configuration
        """
        # Ensure all paths are relative to root
        if 'paths' in config:
            for key, value in config['paths'].items():
                if isinstance(value, str) and not Path(value).is_absolute():
                    # Keep as relative path
                    continue

        return config

    # === Path Properties ===

    @property
    def rag_docs_dir(self) -> Path:
        """Path to RAG documentation directory."""
        path = self._config.get('paths', {}).get('rag_docs_dir', 'sumo_docs')
        return self._resolve_path(path)

    @property
    def vector_store_dir(self) -> Path:
        """Path to vector store directory."""
        path = self._config.get('paths', {}).get('vector_store_dir', 'vector_db')
        return self._resolve_path(path)

    @property
    def outputs_dir(self) -> Path:
        """Path to simulation outputs directory."""
        path = self._config.get('paths', {}).get('outputs_dir', 'outputs')
        return self._resolve_path(path)

    @property
    def logs_dir(self) -> Path:
        """Path to logs directory."""
        path = self._config.get('paths', {}).get('logs_dir', 'logs')
        abs_path = self._resolve_path(path)
        abs_path.mkdir(parents=True, exist_ok=True)
        return abs_path

    @property
    def experiments_dir(self) -> Path:
        """Path to experiments directory."""
        path = self._config.get('paths', {}).get('experiments_dir', 'experiments')
        abs_path = self._resolve_path(path)
        abs_path.mkdir(parents=True, exist_ok=True)
        return abs_path

    @property
    def temp_dir(self) -> Path:
        """Path to temporary files directory."""
        path = self._config.get('paths', {}).get('temp_dir', 'temp')
        abs_path = self._resolve_path(path)
        abs_path.mkdir(parents=True, exist_ok=True)
        return abs_path

    def _resolve_path(self, path: str) -> Path:
        """
        Resolve path to absolute path.

        Args:
            path: Relative or absolute path string

        Returns:
            Absolute Path object
        """
        path_obj = Path(path)
        if path_obj.is_absolute():
            return path_obj
        else:
            return (self.root / path_obj).resolve()

    # === Configuration Getters ===

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.

        Args:
            key: Configuration key (e.g., 'rag.max_results')
            default: Default value if key not found

        Returns:
            Configuration value

        Example:
            >>> config = Config()
            >>> config.get('rag.max_results')
            5
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value if value is not None else default

    def set(self, key: str, value: Any, save: bool = True):
        """
        Set configuration value using dot notation.

        Args:
            key: Configuration key (e.g., 'rag.max_results')
            value: Value to set
            save: Whether to save to config file immediately

        Example:
            >>> config = Config()
            >>> config.set('rag.max_results', 10)
        """
        keys = key.split('.')
        config_ref = self._config

        # Navigate to the nested dictionary
        for k in keys[:-1]:
            if k not in config_ref:
                config_ref[k] = {}
            config_ref = config_ref[k]

        # Set the value
        config_ref[keys[-1]] = value

        # Save if requested
        if save:
            self.save()

    def save(self):
        """Save current configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                yaml.dump(self._config, f, default_flow_style=False, sort_keys=False)
        except Exception as e:
            print(f"Error saving configuration: {e}")

    def reload(self):
        """Reload configuration from file."""
        self._config = self._load_config()

    def get_all(self) -> Dict[str, Any]:
        """Get entire configuration dictionary."""
        return self._config.copy()

    # === Utility Methods ===

    def ensure_directories(self):
        """Create all necessary directories if they don't exist."""
        directories = [
            self.rag_docs_dir,
            self.vector_store_dir,
            self.outputs_dir,
            self.logs_dir,
            self.experiments_dir,
            self.temp_dir
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def validate_config(self) -> tuple[bool, list[str]]:
        """
        Validate configuration completeness and correctness.

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []

        # Check required sections
        required_sections = ['project', 'paths', 'rag', 'simulation', 'logging', 'ui']
        for section in required_sections:
            if section not in self._config:
                errors.append(f"Missing required section: {section}")

        # Check required paths
        required_paths = ['rag_docs_dir', 'vector_store_dir', 'outputs_dir', 'logs_dir']
        if 'paths' in self._config:
            for path_key in required_paths:
                if path_key not in self._config['paths']:
                    errors.append(f"Missing required path: {path_key}")

        return (len(errors) == 0, errors)

    def __repr__(self) -> str:
        """String representation of configuration."""
        return f"Config(root={self.root}, config_file={self.config_file})"


# Global config instance
_global_config = None


def get_config() -> Config:
    """
    Get global configuration instance.

    Returns:
        Config instance
    """
    global _global_config
    if _global_config is None:
        _global_config = Config()
    return _global_config
