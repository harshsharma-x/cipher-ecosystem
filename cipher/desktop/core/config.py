"""Configuration management for CIPHER."""

import os
from pathlib import Path
from typing import Any, Optional
import yaml
from dotenv import load_dotenv


class Config:
    """Centralized configuration loader."""
    
    _instance = None
    
    def __new__(cls, config_path: str = "config.yaml"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config_path: str = "config.yaml"):
        if self._initialized:
            return
        
        # Load environment variables
        load_dotenv()
        
        # Load YAML config
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_file, "r") as f:
            self._config = yaml.safe_load(f)
        
        # Substitute environment variables
        self._substitute_env_vars(self._config)
        
        self._initialized = True
    
    def _substitute_env_vars(self, obj: Any) -> Any:
        """Recursively substitute ${VAR} with environment variables."""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                    var_name = value[2:-1]
                    obj[key] = os.getenv(var_name, "")
                else:
                    self._substitute_env_vars(value)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                if isinstance(item, str) and item.startswith("${") and item.endswith("}"):
                    var_name = item[2:-1]
                    obj[i] = os.getenv(var_name, "")
                else:
                    self._substitute_env_vars(item)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get config value using dot notation (e.g., 'api.anthropic.model')."""
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value
    
    def get_api_config(self) -> dict:
        """Get API configuration."""
        return self.get("api", {})
    
    def get_memory_config(self) -> dict:
        """Get memory configuration."""
        return self.get("memory", {})
    
    def get_logging_config(self) -> dict:
        """Get logging configuration."""
        return self.get("logging", {})
    
    def get_security_config(self) -> dict:
        """Get security configuration."""
        return self.get("security", {})
    
    def is_debug(self) -> bool:
        """Check if debug mode is enabled."""
        return self.get("dev.debug_mode", False)
