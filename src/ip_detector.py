"""
Public IP Detection Module

This module provides functionality to detect the public IP address
using multiple external services for reliability.
"""

import requests
import logging
from typing import Optional, List, Dict
import time

logger = logging.getLogger(__name__)


class IPDetector:
    """Detects public IP address using multiple services with fallback support."""
    
    # List of IP detection services in order of preference
    IP_SERVICES: List[Dict[str, str]] = [
        {
            "name": "ipify",
            "url": "https://api.ipify.org",
            "timeout": 5
        },
        {
            "name": "icanhazip",
            "url": "https://icanhazip.com",
            "timeout": 5
        },
        {
            "name": "checkip.amazonaws",
            "url": "https://checkip.amazonaws.com",
            "timeout": 5
        },
        {
            "name": "ipinfo",
            "url": "https://ipinfo.io/ip",
            "timeout": 5
        },
        {
            "name": "myip.dnsomatic",
            "url": "https://myip.dnsomatic.com",
            "timeout": 5
        }
    ]
    
    def __init__(self, retry_delay: float = 1.0):
        """
        Initialize IP Detector.
        
        Args:
            retry_delay: Delay in seconds between retry attempts
        """
        self.retry_delay = retry_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Aliyun-DNS-Updater/1.0'
        })
    
    def get_public_ip(self) -> Optional[str]:
        """
        Get public IP address using multiple services with fallback.
        
        Returns:
            Public IP address as string, or None if all services fail
        """
        for service in self.IP_SERVICES:
            try:
                ip = self._fetch_ip_from_service(service)
                if ip and self._validate_ip(ip):
                    logger.info(f"Successfully detected IP {ip} using {service['name']}")
                    return ip
            except Exception as e:
                logger.warning(f"Failed to get IP from {service['name']}: {str(e)}")
                if service != self.IP_SERVICES[-1]:  # Don't delay after last service
                    time.sleep(self.retry_delay)
        
        logger.error("Failed to detect public IP from all services")
        return None
    
    def _fetch_ip_from_service(self, service: Dict[str, str]) -> Optional[str]:
        """
        Fetch IP from a specific service.
        
        Args:
            service: Service configuration dictionary
            
        Returns:
            IP address string or None
        """
        try:
            response = self.session.get(
                service['url'],
                timeout=service['timeout']
            )
            response.raise_for_status()
            
            # Clean up the response
            ip = response.text.strip()
            
            # Some services return additional info, extract just the IP
            if '\n' in ip:
                ip = ip.split('\n')[0]
            
            return ip
            
        except requests.RequestException as e:
            raise Exception(f"Request failed: {str(e)}")
    
    def _validate_ip(self, ip: str) -> bool:
        """
        Validate if the string is a valid IPv4 address.
        
        Args:
            ip: IP address string to validate
            
        Returns:
            True if valid IPv4, False otherwise
        """
        try:
            parts = ip.split('.')
            if len(parts) != 4:
                return False
            
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            
            return True
        except (ValueError, AttributeError):
            return False
    
    def __del__(self):
        """Clean up session on deletion."""
        if hasattr(self, 'session'):
            self.session.close()


def get_current_ip() -> Optional[str]:
    """
    Convenience function to get current public IP.
    
    Returns:
        Public IP address or None if detection fails
    """
    detector = IPDetector()
    return detector.get_public_ip()


if __name__ == "__main__":
    # Test the IP detector
    import colorlog
    
    # Set up colored logging for testing
    handler = colorlog.StreamHandler()
    handler.setFormatter(
        colorlog.ColoredFormatter(
            '%(log_color)s%(levelname)s:%(name)s:%(message)s'
        )
    )
    logger = logging.getLogger()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    print("Testing IP detection...")
    ip = get_current_ip()
    if ip:
        print(f"[SUCCESS] Your public IP address is: {ip}")
    else:
        print("[FAILED] Failed to detect public IP address")
