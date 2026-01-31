"""Configuration management for Document Search Agent."""

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Any
from pathlib import Path


@dataclass
class LLMConfig:
    """Configuration for LLM integration."""
    model: str = "llama3.2"
    base_url: str = "http://localhost:11434"
    timeout: int = 30
    temperature: float = 0.7
    max_tokens: int = 1000


@dataclass
class SearchConfig:
    """Configuration for search functionality."""
    max_results: int = 10
    chunk_size: int = 1000
    chunk_overlap: int = 200
    similarity_threshold: float = 0.7
    enable_semantic_search: bool = True
    max_concurrent_llm_requests: int = 3
    max_text_length_for_llm: int = 3000


@dataclass
class UIConfig:
    """Configuration for UI settings."""
    window_size: List[int] = field(default_factory=lambda: [1200, 800])
    theme: str = "default"
    font_size: int = 12
    auto_save: bool = True


@dataclass
class CacheConfig:
    """Configuration for caching."""
    cache_dir: str = "./cache"
    max_cache_size_mb: int = 500
    enable_cache: bool = True
    cache_ttl_hours: int = 24


@dataclass
class Settings:
    """Main settings configuration."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)
    
    def __post_init__(self):
        """Load configuration after initialization."""
        self._load_config()
        self._validate_config()
    
    def _load_config(self) -> None:
        """Load configuration from JSON file."""
        config_path = Path(__file__).parent / "default_config.json"
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    
                # Update configurations with loaded data
                if 'llm' in config_data:
                    for key, value in config_data['llm'].items():
                        if hasattr(self.llm, key):
                            setattr(self.llm, key, value)
                
                if 'search' in config_data:
                    for key, value in config_data['search'].items():
                        if hasattr(self.search, key):
                            setattr(self.search, key, value)
                
                if 'ui' in config_data:
                    for key, value in config_data['ui'].items():
                        if hasattr(self.ui, key):
                            setattr(self.ui, key, value)
                
                if 'cache' in config_data:
                    for key, value in config_data['cache'].items():
                        if hasattr(self.cache, key):
                            setattr(self.cache, key, value)
                            
            except Exception as e:
                print(f"Warning: Could not load configuration: {e}")
                print("Using default configuration values")
    
    def _validate_config(self) -> None:
        """Validate configuration values."""
        # Validate LLM config
        if not self.llm.model:
            raise ValueError("LLM model cannot be empty")
        
        if self.llm.timeout <= 0:
            raise ValueError("LLM timeout must be positive")
        
        # Validate search config
        if self.search.max_results <= 0:
            raise ValueError("Search max_results must be positive")
        
        if self.search.chunk_size <= 0:
            raise ValueError("Search chunk_size must be positive")
        
        # Validate UI config
        if len(self.ui.window_size) != 2:
            raise ValueError("UI window_size must have exactly 2 values")
        
        if any(size <= 0 for size in self.ui.window_size):
            raise ValueError("UI window_size values must be positive")
        
        # Validate cache config
        if self.cache.max_cache_size_mb <= 0:
            raise ValueError("Cache max_cache_size_mb must be positive")
    
    def save_config(self, config_path: str = None) -> None:
        """Save current configuration to JSON file."""
        if config_path is None:
            config_path = Path(__file__).parent / "default_config.json"
        else:
            config_path = Path(config_path)
        
        config_data = {
            'llm': {
                'model': self.llm.model,
                'base_url': self.llm.base_url,
                'timeout': self.llm.timeout,
                'temperature': self.llm.temperature,
                'max_tokens': self.llm.max_tokens
            },
            'search': {
                'max_results': self.search.max_results,
                'chunk_size': self.search.chunk_size,
                'chunk_overlap': self.search.chunk_overlap,
                'similarity_threshold': self.search.similarity_threshold,
                'enable_semantic_search': self.search.enable_semantic_search
            },
            'ui': {
                'window_size': self.ui.window_size,
                'theme': self.ui.theme,
                'font_size': self.ui.font_size,
                'auto_save': self.ui.auto_save
            },
            'cache': {
                'cache_dir': self.cache.cache_dir,
                'max_cache_size_mb': self.cache.max_cache_size_mb,
                'enable_cache': self.cache.enable_cache,
                'cache_ttl_hours': self.cache.cache_ttl_hours
            }
        }
        
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2)
            print(f"Configuration saved to {config_path}")
        except Exception as e:
            print(f"Error saving configuration: {e}")


# Global settings instance
settings = Settings()