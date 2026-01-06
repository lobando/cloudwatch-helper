"""AWS CloudWatch client wrapper with credential handling."""

import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import boto3
from botocore.exceptions import ClientError, NoCredentialsError


class CloudWatchClient:
    """Wrapper for AWS CloudWatch Logs API calls."""

    def __init__(self, profile: Optional[str] = None, region: Optional[str] = None):
        """
        Initialize CloudWatch client.

        Args:
            profile: AWS profile name (defaults to AWS_PROFILE env var or 'default')
            region: AWS region (defaults to AWS_REGION env var or 'us-east-1')
        """
        self.profile = profile or os.environ.get('AWS_PROFILE', 'default')
        self.region = region or os.environ.get('AWS_REGION', 'us-east-1')
        self._client = None
        self._log_groups_cache = None
        self._cache_time = None
        self._cache_ttl = 300  # 5 minutes

    @property
    def client(self):
        """Lazy initialization of boto3 client."""
        if self._client is None:
            try:
                session = boto3.Session(profile_name=self.profile, region_name=self.region)
                self._client = session.client('logs')
            except NoCredentialsError:
                raise Exception(
                    "AWS credentials not found. Please configure credentials using:\n"
                    "1. AWS CLI: aws configure\n"
                    "2. Environment variables: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY\n"
                    "3. ~/.aws/credentials file"
                )
        return self._client

    def list_log_groups(self, prefix: Optional[str] = None, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        List CloudWatch log groups.

        Args:
            prefix: Optional prefix to filter log groups
            use_cache: Whether to use cached results (5 min TTL)

        Returns:
            List of log group dictionaries with name, arn, and creation time
        """
        # Check cache
        if use_cache and self._log_groups_cache is not None and self._cache_time:
            if datetime.now() - self._cache_time < timedelta(seconds=self._cache_ttl):
                groups = self._log_groups_cache
                if prefix:
                    groups = [g for g in groups if g['name'].startswith(prefix)]
                return groups

        try:
            paginator = self.client.get_paginator('describe_log_groups')
            page_params = {}
            if prefix:
                page_params['logGroupNamePrefix'] = prefix

            log_groups = []
            for page in paginator.paginate(**page_params):
                for group in page['logGroups']:
                    log_groups.append({
                        'name': group['logGroupName'],
                        'arn': group['arn'],
                        'created': datetime.fromtimestamp(group['creationTime'] / 1000).isoformat(),
                        'stored_bytes': group.get('storedBytes', 0)
                    })

            # Update cache if no prefix was used
            if not prefix:
                self._log_groups_cache = log_groups
                self._cache_time = datetime.now()

            return log_groups

        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'AccessDeniedException':
                raise Exception(
                    f"Access denied to CloudWatch Logs. "
                    f"Please ensure your AWS credentials have logs:DescribeLogGroups permission."
                )
            elif error_code == 'ThrottlingException':
                raise Exception("AWS API throttling - too many requests. Please retry in a moment.")
            else:
                raise Exception(f"AWS API error: {e}")

    def filter_log_events(
        self,
        log_group: str,
        hours: int = 1,
        filter_pattern: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Filter log events from a log group.

        Args:
            log_group: CloudWatch log group name
            hours: Number of hours to look back
            filter_pattern: Optional CloudWatch filter pattern

        Returns:
            List of log events with timestamp, message, and stream name
        """
        try:
            # Calculate time range
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)

            # Convert to milliseconds since epoch
            start_ms = int(start_time.timestamp() * 1000)
            end_ms = int(end_time.timestamp() * 1000)

            # Prepare filter parameters
            filter_params = {
                'logGroupName': log_group,
                'startTime': start_ms,
                'endTime': end_ms,
            }

            if filter_pattern:
                filter_params['filterPattern'] = filter_pattern

            # Paginate through results
            paginator = self.client.get_paginator('filter_log_events')
            log_events = []

            for page in paginator.paginate(**filter_params):
                for event in page['events']:
                    log_events.append({
                        'timestamp': datetime.fromtimestamp(event['timestamp'] / 1000).isoformat(),
                        'message': event['message'],
                        'stream': event.get('logStreamName', 'unknown'),
                        'ingestion_time': datetime.fromtimestamp(event['ingestionTime'] / 1000).isoformat()
                    })

            return log_events

        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ResourceNotFoundException':
                raise Exception(f"Log group '{log_group}' not found.")
            elif error_code == 'AccessDeniedException':
                raise Exception(
                    f"Access denied to log group '{log_group}'. "
                    f"Please ensure your AWS credentials have logs:FilterLogEvents permission."
                )
            elif error_code == 'ThrottlingException':
                raise Exception("AWS API throttling - too many requests. Please retry in a moment.")
            else:
                raise Exception(f"AWS API error: {e}")

    def test_connection(self) -> Dict[str, Any]:
        """
        Test AWS connection and credentials.

        Returns:
            Dictionary with connection status and account info
        """
        try:
            # Try to list log groups to verify credentials
            groups = self.list_log_groups(use_cache=False)

            # Get account ID from STS
            sts = boto3.client('sts')
            identity = sts.get_caller_identity()

            return {
                'status': 'success',
                'account_id': identity['Account'],
                'user_arn': identity['Arn'],
                'region': self.region,
                'log_groups_count': len(groups)
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }
