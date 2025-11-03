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
        
        # Support multiple subdomains
        self.subdomains = self._parse_subdomains()
        
        # DNS settings
        self.record_ttl = int(os.getenv('RECORD_TTL', '600'))
        self.record_type = os.getenv('RECORD_TYPE', 'A')
        
        # API settings
        self.aliyun_region = os.getenv('ALIYUN_REGION', 'cn-hangzhou')
        self.api_timeout = int(os.getenv('API_TIMEOUT', '30'))
        
        # Application settings
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
        
    def _parse_subdomains(self) -> list:
        """
        Parse subdomains from environment variables.
        
        Supports multiple formats:
        1. SUBDOMAIN=subdomain1,subdomain2,subdomain3
        2. SUBDOMAIN_1=subdomain1, SUBDOMAIN_2=subdomain2, etc.
        3. Legacy single SUBDOMAIN=subdomain
        
        Returns:
            List of subdomain strings
        """
        subdomains = []
        
        # First check for comma-separated list in SUBDOMAIN
        subdomain_str = os.getenv('SUBDOMAIN', '')
        if ',' in subdomain_str:
            # Parse comma-separated list
            subdomains = [s.strip() for s in subdomain_str.split(',') if s.strip()]
        elif subdomain_str:
            # Single subdomain (legacy format)
            subdomains = [subdomain_str.strip()]
        
        # Also check for numbered SUBDOMAIN_N variables
        i = 1
        while True:
            subdomain = os.getenv(f'SUBDOMAIN_{i}')
            if subdomain:
                subdomains.append(subdomain.strip())
                i += 1
            else:
                break
        
        # Remove duplicates while preserving order
        seen = set()
        unique_subdomains = []
        for subdomain in subdomains:
            if subdomain not in seen:
                seen.add(subdomain)
                unique_subdomains.append(subdomain)
        
        return unique_subdomains if unique_subdomains else ['subdomain']
        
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
        Get the full domain name for the first subdomain (legacy compatibility).
        
        Returns:
            Full domain name (e.g., subdomain.example.com)
        """
        if self.subdomain and self.subdomain != '@':
            return f"{self.subdomain}.{self.domain_name}"
        return self.domain_name
    
    def get_all_full_domains(self) -> list:
        """
        Get all full domain names for all subdomains.
        
        Returns:
            List of full domain names
        """
        full_domains = []
        for subdomain in self.subdomains:
            if subdomain and subdomain != '@':
                full_domains.append(f"{subdomain}.{self.domain_name}")
            else:
                full_domains.append(self.domain_name)
        return full_domains
    
    def __repr__(self) -> str:
        """String representation of config (hiding sensitive data)."""
        domains = self.get_all_full_domains()
        domain_str = domains[0] if len(domains) == 1 else f"{domains} (multiple)"
        return (
            f"Config("
            f"domain={domain_str}, "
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
