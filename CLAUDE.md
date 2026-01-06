# Claude Code Plugin Development Best Practices

This document outlines best practices for developing and maintaining Claude Code plugins, with specific focus on MCP server integration and AWS service plugins like this CloudWatch helper.

## Table of Contents

- [Plugin Architecture](#plugin-architecture)
- [MCP Server Development](#mcp-server-development)
- [Agent Design](#agent-design)
- [Command Implementation](#command-implementation)
- [Skill Organization](#skill-organization)
- [AWS Integration](#aws-integration)
- [Code Quality](#code-quality)
- [Testing Strategy](#testing-strategy)
- [Documentation Standards](#documentation-standards)
- [Security Considerations](#security-considerations)

## Plugin Architecture

### Directory Structure

Follow the standard Claude Code plugin layout:

```
plugin-name/
├── .claude-plugin/
│   └── plugin.json          # Plugin manifest
├── .mcp.json                # MCP server config (if bundled)
├── agents/                  # Autonomous agents
├── commands/                # Slash commands
├── skills/                  # Knowledge bases
├── hooks/                   # Event hooks (optional)
├── mcp-server/             # Bundled MCP server (optional)
└── CLAUDE.md               # This file
```

### Plugin Manifest (plugin.json)

- Use semantic versioning
- Provide clear name and description
- List all capabilities (agents, commands, skills)
- Include author and license information
- Keep manifest minimal but complete

```json
{
  "name": "plugin-name",
  "version": "1.0.0",
  "description": "Brief description of what the plugin does",
  "author": "Your Name",
  "license": "MIT"
}
```

## MCP Server Development

### Architecture Principles

1. **Single Responsibility**: Each MCP server should focus on one service or domain
2. **Self-Contained**: Bundle MCP servers with plugins when possible for easier distribution
3. **Stateless Operations**: Avoid maintaining state between tool calls when possible
4. **Efficient Caching**: Cache expensive operations (API calls, list operations) appropriately

### Using uvx for MCP Servers (Recommended)

Use `uvx` instead of direct Python execution for cleaner, isolated environments:

**Benefits:**
- No manual dependency installation required
- Automatic virtual environment management
- Isolated from system Python packages
- Simpler configuration

**Setup:**

1. Define a script entry point in `pyproject.toml`:
```toml
[project.scripts]
your-server-name = "your_package.mcp_server:run"
```

2. Configure `.mcp.json` to use uvx:
```json
{
  "mcpServers": {
    "your-server-name": {
      "command": "uvx",
      "args": [
        "--from",
        "${CLAUDE_PLUGIN_ROOT}/mcp-server",
        "your-server-name"
      ]
    }
  }
}
```

3. Ensure your `mcp_server.py` has a `run()` function:
```python
def run():
    """Synchronous entry point for the MCP server."""
    import asyncio
    asyncio.run(main())

if __name__ == "__main__":
    run()
```

**Alternative (Direct Python):**

Only use direct Python execution if you have specific requirements:
```json
{
  "mcpServers": {
    "your-server-name": {
      "command": "python",
      "args": ["-m", "your_package.mcp_server"],
      "cwd": "${CLAUDE_PLUGIN_ROOT}/mcp-server/src",
      "env": {
        "PYTHONPATH": "${CLAUDE_PLUGIN_ROOT}/mcp-server/src"
      }
    }
  }
}
```

### Error Handling

```python
# GOOD: Descriptive errors with context
try:
    result = aws_client.get_logs(log_group)
except botocore.exceptions.ClientError as e:
    error_code = e.response['Error']['Code']
    if error_code == 'ResourceNotFoundException':
        raise ValueError(f"Log group '{log_group}' not found")
    elif error_code == 'AccessDeniedException':
        raise PermissionError(f"Insufficient permissions for log group '{log_group}'")
    raise

# BAD: Generic errors
except Exception as e:
    raise Exception(str(e))
```

### Tool Design

1. **Clear Names**: Use descriptive tool names (`list_log_groups` not `get_groups`)
2. **Typed Parameters**: Always specify parameter types and constraints
3. **Helpful Descriptions**: Include examples in tool descriptions
4. **Sensible Defaults**: Provide default values for optional parameters
5. **Return Structured Data**: Return JSON-serializable dictionaries, not objects

```python
@server.tool()
async def read_logs(
    log_group: str,
    hours: int = 1,
    filter_pattern: str = "",
    limit: int = 100
) -> dict:
    """
    Read and analyze CloudWatch logs.

    Args:
        log_group: Log group name (e.g., /aws/lambda/function-name)
        hours: Hours to look back (default: 1)
        filter_pattern: CloudWatch filter pattern (optional)
        limit: Max events to return (default: 100)

    Returns:
        {
            "events": [...],
            "summary": {...},
            "errors_found": int
        }
    """
```

### Caching Strategy

```python
# GOOD: Cache expensive list operations
class CloudWatchClient:
    def __init__(self):
        self._log_groups_cache = None
        self._cache_time = None
        self._cache_ttl = 300  # 5 minutes

    def list_log_groups(self, force_refresh: bool = False):
        if (force_refresh or
            self._log_groups_cache is None or
            time.time() - self._cache_time > self._cache_ttl):
            self._log_groups_cache = self._fetch_log_groups()
            self._cache_time = time.time()
        return self._log_groups_cache
```

## Agent Design

### When to Create an Agent

Create an agent when users need:
- Autonomous multi-step workflows
- Domain expertise applied automatically
- Proactive investigation and analysis
- Context-aware decision making

### Triggering Patterns

Be specific about triggering patterns to avoid false positives:

```markdown
<!-- GOOD: Specific, intent-based triggers -->
Use this agent when the user mentions:
- "check the logs"
- "debug this error"
- "why is [service] failing"
- "investigate [problem]"

<!-- BAD: Overly broad triggers -->
Use this agent when the user mentions:
- "error"
- "logs"
- "problem"
```

### Agent Structure

```markdown
---
name: agent-name
description: Brief one-line description
color: blue
tools: ["tool1", "tool2"]
---

# Agent Name

## Purpose
Clear explanation of what this agent does and when it runs.

## Capabilities
- Specific capability 1
- Specific capability 2

## Workflow
1. Step-by-step process
2. Decision points
3. Output format

## Examples
[Include example interactions]
```

### Agent Best Practices

1. **Start with Context Gathering**: Always read/search before acting
2. **Explain Actions**: Tell the user what you're investigating
3. **Progressive Disclosure**: Start with summary, offer details
4. **Error Recovery**: Handle failures gracefully, suggest alternatives
5. **Clear Conclusions**: Summarize findings with actionable recommendations

## Command Implementation

### Command Design Principles

1. **Predictable Behavior**: Commands should do one thing consistently
2. **Sensible Defaults**: Make common use cases work with minimal input
3. **Interactive Prompts**: Ask for required parameters if not provided
4. **Progress Feedback**: Show what's happening during execution
5. **Clear Output**: Format results for easy scanning

### Command Structure

```markdown
---
name: command-name
description: What this command does
args:
  - name: arg1
    description: First argument description
    required: false
---

# Implementation

Brief description of what this command does.

## Workflow
1. Validate inputs
2. Call MCP tools
3. Process results
4. Display formatted output
```

### Argument Handling

```markdown
<!-- GOOD: Optional args with interactive prompts -->
## Get log group
{{#if args.log_group}}
  LOG_GROUP="{{args.log_group}}"
{{else}}
  List available log groups and prompt user to select one
{{/if}}

<!-- BAD: Fail if argument missing -->
{{#unless args.log_group}}
  Error: log_group required
{{/unless}}
```

## Skill Organization

### Skill Purpose

Skills provide:
- Reference documentation
- Domain knowledge
- Best practices
- Troubleshooting guides
- Common patterns and solutions

### Structure

```
skills/
└── skill-name/
    ├── SKILL.md              # Core knowledge
    └── references/
        ├── patterns.md       # Common patterns
        ├── errors.md         # Error catalog
        └── examples.md       # Code examples
```

### Progressive Disclosure

Organize content from overview to detail:

```markdown
# Skill Name

## Quick Reference
[Most commonly needed info]

## Core Concepts
[Essential knowledge]

## Advanced Topics
[Detailed technical content]

## Troubleshooting
[Problem-solution pairs]
```

### Triggering Patterns

```markdown
---
triggers:
  - "how do I [use feature]"
  - "what does [error] mean"
  - "explain [concept]"
  - "filter pattern syntax"
---
```

## AWS Integration

### Credential Management

1. **Respect AWS Conventions**: Support standard AWS credential chain
2. **Profile Support**: Honor `AWS_PROFILE` environment variable
3. **Region Handling**: Default to `us-east-1`, allow override
4. **Clear Error Messages**: Guide users to fix credential issues

```python
# GOOD: Follow AWS SDK conventions
import boto3

def create_client(service_name: str, region: str = None):
    """
    Create AWS client following standard credential chain:
    1. Environment variables
    2. AWS profile (AWS_PROFILE env var)
    3. ~/.aws/credentials
    4. IAM instance role
    """
    return boto3.client(
        service_name,
        region_name=region or os.getenv('AWS_REGION', 'us-east-1')
    )
```

### IAM Permissions

Document required permissions clearly:

```markdown
## Required IAM Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:DescribeLogGroups",
        "logs:FilterLogEvents"
      ],
      "Resource": "*"
    }
  ]
}
```
```

### API Rate Limiting

```python
# Implement backoff for rate-limited operations
from botocore.exceptions import ClientError
import time

def fetch_with_retry(operation, max_retries=3):
    for attempt in range(max_retries):
        try:
            return operation()
        except ClientError as e:
            if e.response['Error']['Code'] == 'ThrottlingException':
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
            raise
```

### Pagination Handling

```python
# GOOD: Handle pagination automatically
def list_all_log_groups(client, prefix: str = ""):
    log_groups = []
    paginator = client.get_paginator('describe_log_groups')

    for page in paginator.paginate(logGroupNamePrefix=prefix):
        log_groups.extend(page['logGroups'])

    return log_groups

# BAD: Return only first page
def list_log_groups(client):
    response = client.describe_log_groups()
    return response['logGroups']
```

## Code Quality

### Python Style

Follow PEP 8 with these specifics:
- Use type hints for function signatures
- Docstrings for all public functions/classes
- Max line length: 100 characters
- Use f-strings for formatting
- Prefer dataclasses over dictionaries for structured data

```python
# GOOD
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class LogEvent:
    timestamp: int
    message: str
    severity: str
    log_stream: str

def parse_log_events(events: List[dict]) -> List[LogEvent]:
    """
    Parse raw CloudWatch events into structured format.

    Args:
        events: Raw event dictionaries from CloudWatch API

    Returns:
        List of parsed LogEvent objects
    """
    return [
        LogEvent(
            timestamp=event['timestamp'],
            message=event['message'],
            severity=detect_severity(event['message']),
            log_stream=event['logStreamName']
        )
        for event in events
    ]
```

### Error Messages

```python
# GOOD: Actionable error messages
if not log_groups:
    raise ValueError(
        f"No log groups found with prefix '{prefix}'. "
        f"Check that the log groups exist and you have "
        f"logs:DescribeLogGroups permission."
    )

# BAD: Vague errors
if not log_groups:
    raise ValueError("No log groups found")
```

### Logging

```python
import logging

# Configure logging appropriately
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Log important operations
logger.info(f"Fetching logs for {log_group} (last {hours} hours)")
logger.debug(f"Using filter pattern: {filter_pattern}")
logger.error(f"Failed to fetch logs: {error}", exc_info=True)
```

## Testing Strategy

### Unit Tests

```python
# Test core logic independently
import pytest
from cloudwatch_troubleshooter.log_parser import detect_severity, parse_error

def test_detect_severity_error():
    message = "ERROR: Connection failed"
    assert detect_severity(message) == "ERROR"

def test_detect_severity_warning():
    message = "WARN: Deprecated API call"
    assert detect_severity(message) == "WARNING"

def test_parse_error_timeout():
    message = "Task timed out after 30.00 seconds"
    result = parse_error(message)
    assert result['type'] == 'timeout'
    assert result['duration'] == '30.00'
```

### Integration Tests

```python
# Test AWS integration with mocks
from moto import mock_logs
import boto3

@mock_logs
def test_list_log_groups():
    client = boto3.client('logs', region_name='us-east-1')
    client.create_log_group(logGroupName='/aws/lambda/test')

    from cloudwatch_troubleshooter.aws_client import CloudWatchClient
    cw_client = CloudWatchClient()
    groups = cw_client.list_log_groups()

    assert len(groups) == 1
    assert groups[0]['logGroupName'] == '/aws/lambda/test'
```

### Manual Testing

Document manual test procedures:

```markdown
## Manual Testing Checklist

### MCP Server
- [ ] Server starts without errors
- [ ] Tools are registered correctly
- [ ] AWS connection successful

### Commands
- [ ] `/analyze-logs` with log group name
- [ ] `/analyze-logs` without args (prompts for selection)
- [ ] `/find-errors` with prefix
- [ ] `/find-errors` without args

### Agent
- [ ] Triggers on "check the logs"
- [ ] Doesn't trigger on unrelated queries
- [ ] Completes full investigation workflow

### Error Handling
- [ ] Invalid log group name
- [ ] No AWS credentials
- [ ] Insufficient permissions
- [ ] No logs in time range
```

## Documentation Standards

### README.md

Must include:
1. **Clear description** of what the plugin does
2. **Prerequisites** (dependencies, credentials, permissions)
3. **Installation steps** (copy-paste ready)
4. **Configuration** (environment variables, settings)
5. **Usage examples** (commands, agent triggers, skills)
6. **Troubleshooting** (common issues and solutions)
7. **File structure** (orientation guide)

### Inline Documentation

```python
# GOOD: Explains why, not just what
# Cache log groups to avoid repeated API calls which can be slow
# and may hit rate limits. TTL of 5 minutes is reasonable since
# log groups don't change frequently.
self._cache_ttl = 300

# BAD: States the obvious
# Set cache TTL to 300
self._cache_ttl = 300
```

### Markdown Files

```markdown
<!-- GOOD: Scannable structure -->
# Topic

## Quick Start
[Minimal example that works]

## Common Use Cases
### Use Case 1
[Example and explanation]

### Use Case 2
[Example and explanation]

## Reference
[Detailed technical information]

<!-- BAD: Wall of text -->
# Topic
Long paragraph explaining everything...
```

## Security Considerations

### Credential Handling

```python
# GOOD: Never log credentials
logger.info(f"Using AWS profile: {profile_name}")
logger.info(f"AWS region: {region}")

# BAD: Credentials in logs
logger.debug(f"AWS credentials: {access_key}")  # NEVER DO THIS
```

### Input Validation

```python
# GOOD: Validate and sanitize inputs
def validate_log_group_name(log_group: str) -> str:
    """Validate log group name format."""
    if not log_group:
        raise ValueError("Log group name cannot be empty")

    if not log_group.startswith('/'):
        raise ValueError("Log group name must start with '/'")

    # Prevent path traversal attempts
    if '..' in log_group:
        raise ValueError("Invalid log group name")

    return log_group

# BAD: Use input directly
client.filter_log_events(logGroupName=user_input)
```

### Permissions

Document principle of least privilege:

```markdown
## Security Best Practices

1. **Read-Only Operations**: This plugin only reads logs, never writes
2. **Minimum Permissions**: Request only necessary IAM permissions
3. **No Credential Storage**: Uses AWS credential chain, never stores keys
4. **Audit Trail**: All AWS API calls appear in CloudTrail
```

### Secrets in Logs

```python
# GOOD: Mask sensitive data
def sanitize_log_message(message: str) -> str:
    """Remove potential secrets from log messages."""
    # Mask AWS keys
    message = re.sub(
        r'AKIA[0-9A-Z]{16}',
        'AKIA****************',
        message
    )
    # Mask passwords in URLs
    message = re.sub(
        r'://[^:]+:[^@]+@',
        '://***:***@',
        message
    )
    return message
```

## Maintenance

### Versioning

Follow semantic versioning:
- **Major**: Breaking changes to commands/agents/MCP tools
- **Minor**: New features, backward compatible
- **Patch**: Bug fixes, documentation updates

### Changelog

Maintain CHANGELOG.md:

```markdown
# Changelog

## [1.1.0] - 2024-01-15

### Added
- Support for filtering by log stream name
- Pagination for large result sets

### Changed
- Improved error message formatting
- Updated dependencies

### Fixed
- Cache invalidation bug in list_log_groups
```

### Dependencies

```python
# Keep dependencies minimal and pinned
# requirements.txt
boto3>=1.34.0,<2.0.0
mcp>=0.9.0,<1.0.0

# Pin to specific versions for production
boto3==1.34.27
mcp==0.9.0
```

### Deprecation

```python
# Warn about deprecated features
import warnings

def old_function():
    warnings.warn(
        "old_function is deprecated, use new_function instead",
        DeprecationWarning,
        stacklevel=2
    )
    return new_function()
```

## Performance Optimization

### Lazy Loading

```python
# GOOD: Import heavy dependencies only when needed
def analyze_logs(log_group: str):
    # Pandas is heavy, only import if we need it
    import pandas as pd

    events = fetch_logs(log_group)
    df = pd.DataFrame(events)
    return df.describe()
```

### Batch Operations

```python
# GOOD: Batch API calls
def get_logs_from_multiple_groups(log_groups: List[str]):
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [
            executor.submit(fetch_logs, group)
            for group in log_groups
        ]
        return [f.result() for f in futures]

# BAD: Sequential calls
def get_logs_from_multiple_groups(log_groups: List[str]):
    return [fetch_logs(group) for group in log_groups]
```

### Memory Management

```python
# GOOD: Stream large result sets
def fetch_all_logs(log_group: str):
    """Generator to stream logs without loading all into memory."""
    paginator = client.get_paginator('filter_log_events')

    for page in paginator.paginate(logGroupName=log_group):
        for event in page['events']:
            yield event

# BAD: Load everything into memory
def fetch_all_logs(log_group: str):
    all_events = []
    paginator = client.get_paginator('filter_log_events')

    for page in paginator.paginate(logGroupName=log_group):
        all_events.extend(page['events'])

    return all_events  # Could be gigabytes
```

## Contributing

When contributing to this plugin:

1. **Read this guide** before making changes
2. **Test thoroughly** - both unit tests and manual testing
3. **Update documentation** - README, inline docs, CHANGELOG
4. **Follow conventions** - match existing code style
5. **Keep it simple** - avoid over-engineering

## Resources

- [Claude Code Documentation](https://github.com/anthropics/claude-code)
- [MCP Protocol Specification](https://modelcontextprotocol.io/)
- [AWS SDK for Python (Boto3)](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
- [CloudWatch Logs Documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/)
