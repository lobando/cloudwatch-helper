"""Log parsing and error detection logic."""

import re
from typing import List, Dict, Any
from datetime import datetime


class LogParser:
    """Parser for detecting errors and issues in CloudWatch logs."""

    # Error detection patterns
    ERROR_KEYWORDS = [
        'ERROR', 'FAIL', 'FATAL', 'Exception', 'Traceback',
        'error:', 'failed', 'failure', 'critical'
    ]

    ERROR_PATTERNS = [
        r'\b(ERROR|FAIL|FATAL|CRITICAL)\b',  # Standard log levels
        r'Exception:',  # Java/Python exceptions
        r'Traceback \(most recent call last\):',  # Python tracebacks
        r'\b[45]\d{2}\b',  # HTTP 4xx, 5xx errors
        r'connection refused',
        r'timeout',
        r'timed out',
        r'access denied',
        r'permission denied',
        r'authentication failed',
        r'authorization failed',
        r'cannot connect',
        r'unable to',
        r'failed to',
        r'could not',
    ]

    def __init__(self):
        """Initialize log parser with compiled regex patterns."""
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.ERROR_PATTERNS]

    def is_error_log(self, message: str) -> bool:
        """
        Check if a log message contains an error.

        Args:
            message: Log message to check

        Returns:
            True if message contains error indicators
        """
        # Check against compiled patterns
        for pattern in self.compiled_patterns:
            if pattern.search(message):
                return True
        return False

    def extract_severity(self, message: str) -> str:
        """
        Extract severity level from log message.

        Args:
            message: Log message

        Returns:
            Severity level: 'FATAL', 'ERROR', 'WARNING', or 'UNKNOWN'
        """
        message_upper = message.upper()

        if any(keyword in message_upper for keyword in ['FATAL', 'CRITICAL']):
            return 'FATAL'
        elif 'ERROR' in message_upper or 'EXCEPTION' in message_upper:
            return 'ERROR'
        elif any(keyword in message_upper for keyword in ['WARN', 'WARNING']):
            return 'WARNING'
        elif re.search(r'\b5\d{2}\b', message):  # 5xx errors
            return 'ERROR'
        elif re.search(r'\b4\d{2}\b', message):  # 4xx errors
            return 'WARNING'
        else:
            return 'UNKNOWN'

    def parse_logs(self, log_events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Parse log events and identify errors.

        Args:
            log_events: List of log event dictionaries from CloudWatch

        Returns:
            Dictionary with parsed results including error analysis
        """
        if not log_events:
            return {
                'total_logs': 0,
                'error_logs': 0,
                'time_range': None,
                'errors': [],
                'summary': 'No logs found in the specified time range.'
            }

        # Process all logs
        errors = []
        error_count = 0

        for event in log_events:
            message = event['message']

            if self.is_error_log(message):
                error_count += 1
                errors.append({
                    'timestamp': event['timestamp'],
                    'message': message.strip(),
                    'stream': event.get('stream', 'unknown'),
                    'severity': self.extract_severity(message)
                })

        # Calculate time range
        timestamps = [event['timestamp'] for event in log_events]
        time_range = {
            'start': min(timestamps) if timestamps else None,
            'end': max(timestamps) if timestamps else None
        }

        # Generate summary
        summary = self._generate_summary(len(log_events), error_count, errors)

        # Calculate error rate
        error_rate = (error_count / len(log_events) * 100) if log_events else 0

        return {
            'total_logs': len(log_events),
            'error_logs': error_count,
            'error_rate': round(error_rate, 2),
            'time_range': time_range,
            'errors': errors[:100],  # Limit to first 100 errors
            'error_by_severity': self._count_by_severity(errors),
            'summary': summary
        }

    def _count_by_severity(self, errors: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count errors by severity level."""
        severity_counts = {'FATAL': 0, 'ERROR': 0, 'WARNING': 0, 'UNKNOWN': 0}
        for error in errors:
            severity = error.get('severity', 'UNKNOWN')
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        return severity_counts

    def _generate_summary(self, total_logs: int, error_count: int, errors: List[Dict[str, Any]]) -> str:
        """
        Generate a human-readable summary of the log analysis.

        Args:
            total_logs: Total number of logs
            error_count: Number of error logs
            errors: List of error details

        Returns:
            Summary string
        """
        if error_count == 0:
            return f"Analyzed {total_logs} logs. No errors detected."

        error_rate = (error_count / total_logs * 100) if total_logs > 0 else 0

        # Count by severity
        severity_counts = self._count_by_severity(errors)

        summary_parts = [
            f"Analyzed {total_logs} logs and found {error_count} errors ({error_rate:.1f}% error rate)."
        ]

        # Add severity breakdown
        severity_parts = []
        if severity_counts['FATAL'] > 0:
            severity_parts.append(f"{severity_counts['FATAL']} FATAL")
        if severity_counts['ERROR'] > 0:
            severity_parts.append(f"{severity_counts['ERROR']} ERROR")
        if severity_counts['WARNING'] > 0:
            severity_parts.append(f"{severity_counts['WARNING']} WARNING")

        if severity_parts:
            summary_parts.append(f"Breakdown: {', '.join(severity_parts)}.")

        # Identify common error patterns
        error_messages = [e['message'][:100] for e in errors[:50]]  # Sample first 50
        common_patterns = self._identify_common_patterns(error_messages)
        if common_patterns:
            summary_parts.append(f"Common issues: {', '.join(common_patterns)}.")

        return ' '.join(summary_parts)

    def _identify_common_patterns(self, messages: List[str]) -> List[str]:
        """Identify common error patterns in messages."""
        patterns = []
        messages_text = ' '.join(messages).lower()

        if 'timeout' in messages_text or 'timed out' in messages_text:
            patterns.append('timeouts')
        if 'connection' in messages_text and ('refused' in messages_text or 'failed' in messages_text):
            patterns.append('connection failures')
        if '500' in messages_text or '503' in messages_text:
            patterns.append('server errors')
        if '401' in messages_text or '403' in messages_text or 'access denied' in messages_text:
            patterns.append('authentication/authorization issues')
        if 'exception' in messages_text:
            patterns.append('exceptions')

        return patterns[:3]  # Return top 3 patterns
