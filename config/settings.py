"""
Configuration settings for Aliyun DNS Updater

Loads settings from environment variables with validation.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)


class Config:
    """Application configuration class."""
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize configuration.
        
        Args:
            env_file: Path to .env file (optional)
        """
        # Load environment variables
        if env_file:
            load_dotenv(env_file)
        else:
            # Try to load from default locations
            env_paths = [
                Path('.env'),
                Path('..', '.env'),
                Path('config', '.env')
            ]
            for path in env_paths:
                if path.exists():
                    load_dotenv(path)
                    logger.info(f"Loaded environment from {path}")
                    break
        
        # Aliyun credentials
        self.access_key_id = os.getenv('ALIYUN_ACCESS_KEY_ID')
        self.access_key_secret = os.getenv('ALIYUN_ACCESS_KEY_SECRET')
        
        # Domain configuration
        self.domain_name = os.getenv('DOMAIN_NAME', 'example.com')
        self.subdomain = os.getenv('SUBDOMAIN', 'subdomain')
        
        # DNS settings
        self.record_ttl = int(os.getenv('RECORD_TTL', '600'))
        self.record_type = os.getenv('RECORD_TYPE', 'A')
        
        # API settings
        self.aliyun_region = os.getenv('ALIYUN_REGION', 'cn-hangzhou')
        self.api_timeout = int(os.getenv('API_TIMEOUT', '30'))
        
        # Application settings
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
        
    def validate(self) -> bool:
        """
        Validate configuration.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        errors = []
        
        if not self.access_key_id:
            errors.append("ALIYUN_ACCESS_KEY_ID is required")
        
        if not self.access_key_secret:
            errors.append("ALIYUN_ACCESS_KEY_SECRET is required")
        
        if not self.domain_name:
            errors.append("DOMAIN_NAME is required")
        
        if self.record_ttl < 1 or self.record_ttl > 86400:
            errors.append("RECORD_TTL must be between 1 and 86400 seconds")
        
        if self.record_type not in ['A', 'AAAA']:
            errors.append("RECORD_TYPE must be 'A' or 'AAAA'")
        
        if errors:
            for error in errors:
                logger.error(f"Configuration error: {error}")
            return False
        
        return True
    
    def get_full_domain(self) -> str:
        """
        Get the full domain name.
        
        Returns:
            Full domain name (e.g., subdomain.example.com)
        """
        if self.subdomain and self.subdomain != '@':
            return f"{self.subdomain}.{self.domain_name}"
        return self.domain_name
    
    def __repr__(self) -> str:
        """String representation of config (hiding sensitive data)."""
        return (
            f"Config("
            f"domain={self.get_full_domain()}, "
            f"ttl={self.record_ttl}, "
            f"type={self.record_type}, "
            f"region={self.aliyun_region})"
        )


# Global config instance
config = Config()


def get_config(env_file: Optional[str] = None) -> Config:
    """
    Get configuration instance.
    
    Args:
        env_file: Optional path to .env file
        
    Returns:
        Config instance
    """
    global config
    if env_file or not hasattr(config, 'access_key_id'):
        config = Config(env_file)
    return config
