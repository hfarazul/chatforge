"""Configuration loader for RAG Chatbot Framework"""

import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv


class Config:
    """Configuration manager that loads from YAML and environment variables"""

    _instance: Optional["Config"] = None
    _config: Dict[str, Any] = {}

    def __new__(cls) -> "Config":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._config:
            self.load()

    def load(self, config_path: Optional[str] = None) -> None:
        """Load configuration from YAML file and environment variables"""
        # Load environment variables from .env file
        load_dotenv()

        # Determine config file path
        if config_path is None:
            # Look for config in standard locations
            possible_paths = [
                Path("config/config.yaml"),
                Path("config.yaml"),
                Path.home() / ".rag_chatbot" / "config.yaml",
            ]
            for path in possible_paths:
                if path.exists():
                    config_path = str(path)
                    break

        if config_path and Path(config_path).exists():
            with open(config_path, "r") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}

        # Override with environment variables where applicable
        self._apply_env_overrides()

    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to config"""
        # LLM provider override
        if os.getenv("LLM_PROVIDER"):
            self._config.setdefault("llm", {})["provider"] = os.getenv("LLM_PROVIDER")

        # Pixeltable directory override
        if os.getenv("PIXELTABLE_DIR"):
            self._config.setdefault("data", {})["pixeltable_dir"] = os.getenv("PIXELTABLE_DIR")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value by dot-notation key (e.g., 'llm.provider')"""
        keys = key.split(".")
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default

            if value is None:
                return default

        return value

    def get_llm_config(self) -> Dict[str, Any]:
        """Get the full LLM configuration"""
        return self._config.get("llm", {})

    def get_data_config(self) -> Dict[str, Any]:
        """Get the data/Pixeltable configuration"""
        return self._config.get("data", {})

    def get_rag_config(self) -> Dict[str, Any]:
        """Get the RAG configuration"""
        return self._config.get("rag", {})

    def get_table_config(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific table"""
        tables = self._config.get("data", {}).get("tables", [])
        for table in tables:
            if table.get("name") == table_name:
                return table
        return None

    @property
    def app_name(self) -> str:
        return self.get("app.name", "RAG Assistant")

    @property
    def llm_provider(self) -> str:
        return self.get("llm.provider", "openai")

    @property
    def raw(self) -> Dict[str, Any]:
        """Access raw config dictionary"""
        return self._config


# Global config instance
def get_config() -> Config:
    """Get the global configuration instance"""
    return Config()
