"""
Aliyun DNS Updater Module

This module handles all interactions with Aliyun DNS API
to query and update DNS records.
"""

import logging
from typing import Optional, List, Dict, Any
from aliyunsdkcore.client import AcsClient
from aliyunsdkalidns.request.v20150109 import (
    DescribeDomainRecordsRequest,
    UpdateDomainRecordRequest,
    AddDomainRecordRequest,
    DescribeDomainInfoRequest
)
import json

logger = logging.getLogger(__name__)


class AliyunDNSUpdater:
    """Manages DNS records in Aliyun DNS service."""
    
    def __init__(self, access_key_id: str, access_key_secret: str, region: str = 'cn-hangzhou'):
        """
        Initialize Aliyun DNS client.
        
        Args:
            access_key_id: Aliyun AccessKey ID
            access_key_secret: Aliyun AccessKey Secret
            region: Aliyun region (default: cn-hangzhou)
        """
        self.client = AcsClient(access_key_id, access_key_secret, region)
        self.region = region
        logger.info(f"Initialized Aliyun DNS client for region: {region}")
    
    def get_domain_info(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Get domain information.
        
        Args:
            domain: Domain name (e.g., example.com)
            
        Returns:
            Domain info dict or None if not found
        """
        try:
            request = DescribeDomainInfoRequest.DescribeDomainInfoRequest()
            request.set_accept_format('json')
            request.set_DomainName(domain)
            
            response = self.client.do_action_with_exception(request)
            result = json.loads(response)
            
            logger.debug(f"Domain info for {domain}: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to get domain info for {domain}: {str(e)}")
            return None
    
    def get_records(self, domain: str, subdomain: str = None, record_type: str = 'A') -> List[Dict[str, Any]]:
        """
        Get DNS records for a domain.
        
        Args:
            domain: Domain name (e.g., example.com)
            subdomain: Subdomain/RR value (e.g., file)
            record_type: Record type (default: A)
            
        Returns:
            List of DNS records
        """
        try:
            request = DescribeDomainRecordsRequest.DescribeDomainRecordsRequest()
            request.set_accept_format('json')
            request.set_DomainName(domain)
            request.set_PageSize(100)
            
            if subdomain:
                request.set_RRKeyWord(subdomain)
            if record_type:
                request.set_TypeKeyWord(record_type)
            
            response = self.client.do_action_with_exception(request)
            result = json.loads(response)
            
            records = result.get('DomainRecords', {}).get('Record', [])
            logger.info(f"Found {len(records)} records for {subdomain}.{domain} (type: {record_type})")
            
            return records
            
        except Exception as e:
            logger.error(f"Failed to get records: {str(e)}")
            return []
    
    def find_record(self, domain: str, subdomain: str, record_type: str = 'A') -> Optional[Dict[str, Any]]:
        """
        Find a specific DNS record.
        
        Args:
            domain: Domain name
            subdomain: Subdomain/RR value
            record_type: Record type
            
        Returns:
            Record dict or None if not found
        """
        records = self.get_records(domain, subdomain, record_type)
        
        # Find exact match
        for record in records:
            if record.get('RR') == subdomain and record.get('Type') == record_type:
                return record
        
        return None
    
    def update_record(self, record_id: str, subdomain: str, record_type: str, 
                     value: str, ttl: int = 600) -> bool:
        """
        Update an existing DNS record.
        
        Args:
            record_id: Record ID to update
            subdomain: Subdomain/RR value
            record_type: Record type
            value: New record value (IP address)
            ttl: Time to live in seconds
            
        Returns:
            True if successful, False otherwise
        """
        try:
            request = UpdateDomainRecordRequest.UpdateDomainRecordRequest()
            request.set_accept_format('json')
            request.set_RecordId(record_id)
            request.set_RR(subdomain)
            request.set_Type(record_type)
            request.set_Value(value)
            request.set_TTL(ttl)
            
            response = self.client.do_action_with_exception(request)
            result = json.loads(response)
            
            logger.info(f"Successfully updated record {record_id} with value: {value}")
            logger.debug(f"Update response: {result}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update record: {str(e)}")
            return False
    
    def add_record(self, domain: str, subdomain: str, record_type: str, 
                   value: str, ttl: int = 600) -> Optional[str]:
        """
        Add a new DNS record.
        
        Args:
            domain: Domain name
            subdomain: Subdomain/RR value
            record_type: Record type
            value: Record value (IP address)
            ttl: Time to live in seconds
            
        Returns:
            Record ID if successful, None otherwise
        """
        try:
            request = AddDomainRecordRequest.AddDomainRecordRequest()
            request.set_accept_format('json')
            request.set_DomainName(domain)
            request.set_RR(subdomain)
            request.set_Type(record_type)
            request.set_Value(value)
            request.set_TTL(ttl)
            
            response = self.client.do_action_with_exception(request)
            result = json.loads(response)
            
            record_id = result.get('RecordId')
            logger.info(f"Successfully added record for {subdomain}.{domain} with value: {value}")
            logger.debug(f"Add response: {result}")
            
            return record_id
            
        except Exception as e:
            logger.error(f"Failed to add record: {str(e)}")
            return None
    
    def update_or_create_record(self, domain: str, subdomain: str, record_type: str,
                               value: str, ttl: int = 600) -> bool:
        """
        Update existing record or create new one if not exists.
        
        Args:
            domain: Domain name
            subdomain: Subdomain/RR value
            record_type: Record type
            value: Record value (IP address)
            ttl: Time to live in seconds
            
        Returns:
            True if successful, False otherwise
        """
        # Check if record exists
        existing_record = self.find_record(domain, subdomain, record_type)
        
        if existing_record:
            # Check if update is needed
            if existing_record.get('Value') == value:
                logger.info(f"Record already up to date: {subdomain}.{domain} -> {value}")
                return True
            
            # Update existing record
            record_id = existing_record.get('RecordId')
            return self.update_record(record_id, subdomain, record_type, value, ttl)
        else:
            # Create new record
            record_id = self.add_record(domain, subdomain, record_type, value, ttl)
            return record_id is not None


def update_dns_record(config: Dict[str, Any], new_ip: str, dry_run: bool = False) -> bool:
    """
    Convenience function to update DNS record.
    
    Args:
        config: Configuration dictionary with keys:
            - access_key_id
            - access_key_secret
            - domain_name
            - subdomain
            - record_type
            - record_ttl
            - aliyun_region
        new_ip: New IP address to set
        dry_run: If True, only simulate the update
        
    Returns:
        True if successful, False otherwise
    """
    if dry_run:
        logger.info(f"[DRY RUN] Would update {config['subdomain']}.{config['domain_name']} to {new_ip}")
        return True
    
    updater = AliyunDNSUpdater(
        config['access_key_id'],
        config['access_key_secret'],
        config.get('aliyun_region', 'cn-hangzhou')
    )
    
    return updater.update_or_create_record(
        config['domain_name'],
        config['subdomain'],
        config.get('record_type', 'A'),
        new_ip,
        config.get('record_ttl', 600)
    )
