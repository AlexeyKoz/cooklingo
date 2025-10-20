"""
Configuration management for CookLingo.
Loads settings from .env and config.yaml files.
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any, Optional


class Config:
    """Configuration manager for CookLingo application."""

    def __init__(self, env_path: Optional[str] = None, config_path: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            env_path: Path to .env file (default: .env in project root)
            config_path: Path to config.yaml (default: config.yaml in project root)
        """
        # Determine project root
        self.project_root = Path(__file__).parent.parent

        # Load .env file
        if env_path is None:
            env_path = self.project_root / '.env'
        load_dotenv(env_path)

        # Load config.yaml
        if config_path is None:
            config_path = self.project_root / 'config.yaml'

        self.yaml_config = {}
        if Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                self.yaml_config = yaml.safe_load(f) or {}

        # Validate required settings
        self._validate_config()

    def _validate_config(self):
        """Validate that required configuration exists."""
        required_env_vars = ['DATABASE_PATH']
        missing = []

        for var in required_env_vars:
            if not os.getenv(var):
                missing.append(var)

        if missing:
            print(
                f"⚠️  Warning: Missing environment variables: {', '.join(missing)}")
            print("   Some features may not work. Check your .env file.")

    # Environment variables (from .env)

    # Groq Configuration (commented out temporarily)
    # @property
    # def groq_api_key(self) -> str:
    #     return os.getenv('GROQ_API_KEY', '')
    #
    # @property
    # def groq_model(self) -> str:
    #     return os.getenv('GROQ_MODEL', 'mixtral-8x7b-32768')
    #
    # @property
    # def groq_temperature(self) -> float:
    #     return float(os.getenv('GROQ_TEMPERATURE', '0.3'))
    #
    # @property
    # def groq_max_tokens(self) -> int:
    #     return int(os.getenv('GROQ_MAX_TOKENS', '500'))

    # Gemini Configuration (Active)
    @property
    def gemini_api_key(self) -> str:
        return os.getenv('GEMINI_API_KEY', '')

    @property
    def gemini_model(self) -> str:
        return os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')

    @property
    def gemini_temperature(self) -> float:
        return float(os.getenv('GEMINI_TEMPERATURE', '0.3'))

    @property
    def gemini_max_tokens(self) -> int:
        return int(os.getenv('GEMINI_MAX_TOKENS', '2048'))

    @property
    def brave_api_key(self) -> str:
        return os.getenv('BRAVE_API_KEY', '')

    @property
    def brave_max_results(self) -> int:
        return int(os.getenv('BRAVE_MAX_RESULTS', '10'))

    @property
    def brave_safe_search(self) -> str:
        return os.getenv('BRAVE_SAFE_SEARCH', 'moderate')

    @property
    def cache_ttl_hours(self) -> int:
        return int(os.getenv('CACHE_TTL_HOURS', '4'))

    @property
    def cache_empty_search_ttl_hours(self) -> int:
        return int(os.getenv('CACHE_EMPTY_SEARCH_TTL_HOURS', '1'))

    @property
    def cache_max_size_mb(self) -> int:
        return int(os.getenv('CACHE_MAX_SIZE_MB', '50'))

    @property
    def database_path(self) -> Path:
        db_path = os.getenv('DATABASE_PATH', 'cooklingo.db')
        return self.project_root / db_path

    @property
    def batch_size(self) -> int:
        return int(os.getenv('BATCH_SIZE', '50'))

    @property
    def max_concurrent_translations(self) -> int:
        return int(os.getenv('MAX_CONCURRENT_TRANSLATIONS', '5'))

    @property
    def search_delay_ms(self) -> int:
        return int(os.getenv('SEARCH_DELAY_MS', '100'))

    @property
    def min_confidence_for_sync(self) -> int:
        return int(os.getenv('MIN_CONFIDENCE_FOR_SYNC', '75'))

    @property
    def require_verification_for_basic(self) -> bool:
        return os.getenv('REQUIRE_VERIFICATION_FOR_BASIC', 'true').lower() == 'true'

    @property
    def log_level(self) -> str:
        return os.getenv('LOG_LEVEL', 'INFO')

    @property
    def log_file(self) -> Path:
        log_file = os.getenv('LOG_FILE', 'cooklingo.log')
        return self.project_root / log_file

    # YAML configuration
    def get_yaml_config(self, *keys: str, default: Any = None) -> Any:
        """
        Get value from YAML config using dot notation.

        Args:
            *keys: Keys to traverse (e.g., 'languages', 'source')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        config = self.yaml_config
        for key in keys:
            if isinstance(config, dict) and key in config:
                config = config[key]
            else:
                return default
        return config

    @property
    def source_language(self) -> str:
        return self.get_yaml_config('languages', 'source', default='en')

    @property
    def target_languages(self) -> list:
        return self.get_yaml_config('languages', 'targets', default=['ru', 'he'])

    @property
    def cache_enabled(self) -> bool:
        return self.get_yaml_config('cache', 'enabled', default=True)

    @property
    def index_load_on_startup(self) -> bool:
        return self.get_yaml_config('index', 'load_on_startup', default=True)

    @property
    def export_directory(self) -> Path:
        export_dir = self.get_yaml_config(
            'export', 'directory', default='./exports/')
        return self.project_root / export_dir

    def __repr__(self) -> str:
        return f"<Config database={self.database_path} languages={self.target_languages}>"


# Global config instance
_config = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config
