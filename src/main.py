"""
Aliyun DNS Updater Main Application

This is the main entry point for the DNS updater application.
It orchestrates IP detection and DNS record updates.
"""

import sys
import logging
import argparse
import colorlog
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ip_detector import IPDetector
from src.dns_updater import AliyunDNSUpdater
from config.settings import get_config, Config


def setup_logging(level: str = 'INFO', colorize: bool = True) -> None:
    """
    Set up logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        colorize: Whether to use colored output
    """
    # Remove existing handlers
    logger = logging.getLogger()
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Set up new handler
    if colorize:
        handler = colorlog.StreamHandler()
        formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(levelname)s - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
    else:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper()))


def main(config: Config) -> int:
    """
    Main application logic.
    
    Args:
        config: Application configuration
        
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    logger = logging.getLogger(__name__)
    
    # Validate configuration
    if not config.validate():
        logger.error("Invalid configuration. Please check your settings.")
        return 1
    
    logger.info(f"Starting Aliyun DNS Updater for {config.get_full_domain()}")
    
    # Step 1: Detect current public IP
    logger.info("Detecting public IP address...")
    ip_detector = IPDetector()
    current_ip = ip_detector.get_public_ip()
    
    if not current_ip:
        logger.error("Failed to detect public IP address")
        return 1
    
    logger.info(f"Current public IP: {current_ip}")
    
    # Step 2: Initialize DNS updater
    dns_updater = AliyunDNSUpdater(
        config.access_key_id,
        config.access_key_secret,
        config.aliyun_region
    )
    
    # Step 3: Check current DNS record
    logger.info(f"Checking DNS record for {config.get_full_domain()}...")
    existing_record = dns_updater.find_record(
        config.domain_name,
        config.subdomain,
        config.record_type
    )
    
    if existing_record:
        existing_ip = existing_record.get('Value')
        logger.info(f"Current DNS record: {existing_ip}")
        
        if existing_ip == current_ip:
            logger.info("DNS record is already up to date")
            return 0
    else:
        logger.info("No existing DNS record found")
    
    # Step 4: Update or create DNS record
    if config.dry_run:
        logger.info(f"[DRY RUN] Would update {config.get_full_domain()} to {current_ip}")
        return 0
    
    logger.info(f"Updating DNS record to {current_ip}...")
    success = dns_updater.update_or_create_record(
        config.domain_name,
        config.subdomain,
        config.record_type,
        current_ip,
        config.record_ttl
    )
    
    if success:
        logger.info(f"Successfully updated {config.get_full_domain()} to {current_ip}")
        return 0
    else:
        logger.error("Failed to update DNS record")
        return 1


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Update Aliyun DNS records with current public IP',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                     # Run with default settings from .env
  %(prog)s --dry-run           # Simulate update without making changes
  %(prog)s --env-file prod.env # Use custom environment file
  %(prog)s --log-level DEBUG   # Enable debug logging
        """
    )
    
    parser.add_argument(
        '--env-file',
        type=str,
        help='Path to environment file (default: .env)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Simulate update without making actual changes'
    )
    
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Set logging level (default: INFO)'
    )
    
    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Disable colored output'
    )
    
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_arguments()
    
    # Set up logging
    setup_logging(args.log_level, not args.no_color)
    
    # Load configuration
    config = get_config(args.env_file)
    
    # Override dry_run if specified in command line
    if args.dry_run:
        config.dry_run = True
    
    # Override log level if different from config
    if args.log_level != config.log_level:
        setup_logging(args.log_level, not args.no_color)
    
    # Run main application
    try:
        exit_code = main(config)
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logging.info("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}", exc_info=True)
        sys.exit(1)
