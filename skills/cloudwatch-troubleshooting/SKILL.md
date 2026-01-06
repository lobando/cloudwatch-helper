---
name: CloudWatch Troubleshooting
description: This skill should be used when the user asks about "CloudWatch logs", "analyze AWS logs", "debug Lambda errors", "find application errors", "troubleshoot AWS", "read log groups", "check CloudWatch", "why is my Lambda failing", "trace request errors", or needs guidance on interpreting AWS service logs and error patterns.
version: 0.1.0
---

# CloudWatch Log Troubleshooting

Guidance for analyzing CloudWatch logs to troubleshoot application issues, find errors, and identify root causes.

## Overview

CloudWatch Logs is the centralized logging service for AWS applications. Effective troubleshooting requires understanding log group structure, crafting appropriate filter patterns, and interpreting error messages in context.

## Available Tools

This plugin uses the `cloudwatch-troubleshooter` MCP server with these tools:

| Tool | Purpose |
|------|---------|
| `mcp__cloudwatch-troubleshooter__list_log_groups` | List available log groups, optionally filtered by prefix |
| `mcp__cloudwatch-troubleshooter__read_logs` | Read and analyze logs with automatic error detection |

## Troubleshooting Workflow

### 1. Identify the Log Group

Log groups follow AWS naming conventions:

| Service | Log Group Pattern | Example |
|---------|-------------------|---------|
| Lambda | `/aws/lambda/<function-name>` | `/aws/lambda/my-api-handler` |
| ECS | `/aws/ecs/<cluster>/<service>` | `/aws/ecs/prod/web-app` |
| API Gateway | `/aws/api-gateway/<api-name>` | `/aws/api-gateway/my-rest-api` |
| AppRunner | `/aws/apprunner/<service>` | `/aws/apprunner/backend` |
| Custom | Application-defined | `/myapp/production/logs` |

To find log groups, use `list_log_groups` with a prefix filter:
- Lambda functions: `prefix: "/aws/lambda/"`
- All AWS services: `prefix: "/aws/"`
- Custom application: Use application-specific prefix

### 2. Query Logs

The `read_logs` tool accepts:
- `log_group`: Full log group name (required)
- `hours`: Lookback period, 1-168 hours (default: 1)
- `filter_pattern`: CloudWatch Logs filter syntax (optional)

Default behavior analyzes logs and automatically detects errors, exceptions, and issues.

### 3. Interpret Results

The `read_logs` tool returns structured analysis:
- **Error count by severity**: CRITICAL, ERROR, WARNING
- **Top error messages**: Most frequent errors with counts
- **Sample log entries**: Context around errors
- **Patterns detected**: Common failure modes

## Common Error Patterns

### Lambda-Specific Errors

| Error Pattern | Likely Cause | Investigation Steps |
|--------------|--------------|---------------------|
| `Task timed out after X seconds` | Function exceeded timeout | Check execution duration, optimize code, increase timeout |
| `Runtime.ImportModuleError` | Missing dependency | Verify deployment package includes all dependencies |
| `ECONNREFUSED` | Network/VPC issue | Check VPC configuration, security groups, NAT gateway |
| `AccessDeniedException` | IAM permissions | Review Lambda execution role permissions |
| `Out of memory` | Memory limit exceeded | Increase memory allocation or optimize memory usage |

### Application Exception Patterns

| Pattern | Type | Action |
|---------|------|--------|
| `Traceback (most recent call last)` | Python exception | Read full stack trace for root cause |
| `Error: ` or `ERROR ` | Generic error | Check message for specifics |
| `Exception in thread` | Java/JVM exception | Review thread dump and stack trace |
| `Unhandled rejection` | Node.js promise error | Check async error handling |
| `panic:` | Go panic | Review stack trace for cause |

### Integration Failures

| Error Contains | Likely Issue | Check |
|---------------|--------------|-------|
| `ETIMEDOUT` | Connection timeout | Target service availability, timeouts |
| `ENOTFOUND` | DNS resolution failed | Endpoint URL, VPC DNS settings |
| `403 Forbidden` | Authorization failed | API keys, IAM roles, resource policies |
| `429 Too Many Requests` | Rate limited | Implement backoff, request quota increase |
| `Connection refused` | Service unreachable | Security groups, target service status |

## Filter Pattern Syntax

CloudWatch Logs filter patterns enable precise log queries:

### Basic Patterns

```
# Find exact word
ERROR

# Find phrase
"Connection refused"

# Find either term
?ERROR ?WARN

# Exclude pattern (after inclusion)
ERROR -"health check"
```

### JSON Log Patterns

```
# Match JSON field value
{ $.level = "ERROR" }

# Numeric comparison
{ $.duration > 1000 }

# Nested field
{ $.error.code = "TIMEOUT" }

# Exists check
{ $.errorMessage EXISTS }
```

### Space-Delimited Patterns

```
# Match by position (w1 = first word)
[w1="ERROR", w2, w3, ...]

# With wildcards
[timestamp, level="ERROR", ...]
```

## Best Practices

### Effective Investigation

1. **Start broad, then narrow**: Begin with 1 hour of all errors, then filter to specific patterns
2. **Check multiple log groups**: Issues often span services (API Gateway → Lambda → downstream)
3. **Note timestamps**: Correlate errors across services using precise timestamps
4. **Look for patterns**: Multiple similar errors indicate systematic issues vs. one-off failures

### Common Pitfalls

- **Wrong time range**: Error may have occurred earlier than expected
- **Missing log group**: Some services require explicit logging configuration
- **Log level filtering**: Application may not log at ERROR level by default
- **JSON parsing**: Structured logs need JSON-aware filter patterns

## Quick Reference

### Find Recent Errors

```
Tool: read_logs
log_group: /aws/lambda/my-function
hours: 1
```

### Search for Specific Error

```
Tool: read_logs
log_group: /aws/lambda/my-function
filter_pattern: "Connection refused"
hours: 4
```

### Find Lambda Timeouts

```
Tool: read_logs
log_group: /aws/lambda/my-function
filter_pattern: "Task timed out"
hours: 24
```

## Additional Resources

### Reference Files

For detailed error patterns by AWS service, consult:
- **`references/error-patterns.md`** - Comprehensive error pattern catalog with resolution steps
