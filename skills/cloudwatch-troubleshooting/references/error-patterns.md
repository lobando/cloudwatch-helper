# CloudWatch Error Patterns Reference

Comprehensive catalog of error patterns across AWS services with resolution steps.

## Lambda Error Patterns

### Runtime Errors

#### Task Timed Out
```
Task timed out after X.XX seconds
```
**Cause**: Function execution exceeded configured timeout.

**Resolution**:
1. Check function duration in CloudWatch metrics
2. Identify slow operations (database, API calls)
3. Options:
   - Increase timeout (max 15 minutes)
   - Optimize code paths
   - Use async patterns for long operations
   - Consider Step Functions for workflows

#### Import Module Error
```
Runtime.ImportModuleError: Unable to import module 'handler'
```
**Cause**: Python/Node.js cannot find the handler module or dependencies.

**Resolution**:
1. Verify handler path matches function configuration
2. Check deployment package structure
3. Ensure all dependencies are included
4. For layers: verify layer ARN and compatibility

#### Handler Not Found
```
Runtime.HandlerNotFound: handler is undefined or not exported
```
**Cause**: Exported function name doesn't match handler configuration.

**Resolution**:
1. Verify export statement: `module.exports.handler = ...` or `exports.handler = ...`
2. Check handler configuration format: `filename.functionName`
3. Ensure file extension matches runtime (.js, .mjs, .py)

### Memory Errors

#### Out of Memory
```
Runtime exited with error: signal: killed
REPORT ... Max Memory Used: 128 MB
```
**Cause**: Function exceeded allocated memory.

**Resolution**:
1. Review memory usage in REPORT lines
2. Profile memory-intensive operations
3. Increase memory allocation
4. Consider streaming for large data

#### Memory Allocation Failed
```
Cannot allocate memory
ENOMEM
```
**Cause**: Memory request exceeds available memory.

**Resolution**:
1. Increase function memory
2. Reduce concurrent memory usage
3. Process data in smaller batches

### Network Errors

#### Connection Refused
```
ECONNREFUSED 127.0.0.1:3306
connect ECONNREFUSED
```
**Cause**: Target service not accepting connections.

**Resolution**:
1. Verify target service is running
2. Check security group rules
3. Confirm VPC configuration
4. Verify endpoint URL/port

#### Connection Timeout
```
ETIMEDOUT
connect ETIMEDOUT
Connection timed out
```
**Cause**: Network path blocked or target unresponsive.

**Resolution**:
1. Check VPC has NAT Gateway (for internet)
2. Verify security group outbound rules
3. Check target service health
4. Increase connection timeout

#### DNS Resolution Failed
```
ENOTFOUND hostname
getaddrinfo ENOTFOUND
```
**Cause**: Cannot resolve hostname to IP address.

**Resolution**:
1. Verify endpoint URL spelling
2. Check VPC DNS settings
3. Verify private DNS for VPC endpoints
4. Check Route 53 resolver rules

### Permission Errors

#### Access Denied
```
AccessDeniedException
User: arn:aws:sts::...assumed-role/... is not authorized to perform
```
**Cause**: Lambda execution role lacks required permissions.

**Resolution**:
1. Identify the required action from error message
2. Add permission to Lambda execution role
3. Check resource-based policies on target
4. Verify any KMS key policies

#### Invalid Security Token
```
InvalidSecurityToken
The security token included in the request is invalid
```
**Cause**: Credentials expired or invalid.

**Resolution**:
1. For assumed roles: check session duration
2. Verify Lambda execution role exists
3. Check for credential caching issues

## Python-Specific Errors

### Exception Patterns

#### Traceback
```
Traceback (most recent call last):
  File "/var/task/handler.py", line 10, in lambda_handler
    result = process_data(event)
  File "/var/task/handler.py", line 25, in process_data
    raise ValueError("Invalid input")
ValueError: Invalid input
```
**Reading**: Bottom line shows actual error, lines above show call stack.

**Resolution**:
1. Read bottom-up for call chain
2. Identify the originating line
3. Check input validation
4. Add error handling

#### ModuleNotFoundError
```
ModuleNotFoundError: No module named 'requests'
```
**Cause**: Python package not in deployment.

**Resolution**:
1. Add to requirements.txt
2. Rebuild deployment package with dependencies
3. Consider Lambda layers for common packages

#### JSONDecodeError
```
json.decoder.JSONDecodeError: Expecting value: line 1 column 1
```
**Cause**: Invalid JSON input.

**Resolution**:
1. Log raw input before parsing
2. Check content-type headers
3. Verify upstream is sending valid JSON

## Node.js-Specific Errors

### Unhandled Rejections
```
UnhandledPromiseRejectionWarning
Unhandled promise rejection
```
**Cause**: Promise rejected without catch handler.

**Resolution**:
1. Add `.catch()` to all promises
2. Use try/catch with async/await
3. Add global rejection handler

### Syntax Errors
```
SyntaxError: Unexpected token
SyntaxError: Cannot use import statement outside a module
```
**Cause**: Invalid JavaScript or ES module issues.

**Resolution**:
1. Check Node.js version compatibility
2. Use .mjs extension or set type: module
3. Verify transpilation if using TypeScript

## API Gateway Errors

### 502 Bad Gateway
```
Execution failed due to configuration error: Malformed Lambda proxy response
```
**Cause**: Lambda response format doesn't match proxy integration.

**Resolution**:
Required response format:
```json
{
  "statusCode": 200,
  "headers": {"Content-Type": "application/json"},
  "body": "{\"message\": \"success\"}"
}
```

### 504 Gateway Timeout
```
Endpoint request timed out
```
**Cause**: Lambda exceeded API Gateway timeout (29 seconds max).

**Resolution**:
1. Optimize Lambda for faster response
2. Use async patterns (return immediately, process later)
3. Consider WebSocket API for long operations

### 403 Forbidden
```
Missing Authentication Token
Forbidden
```
**Cause**: Request not authorized.

**Resolution**:
1. Check API key requirement
2. Verify authorization configuration
3. Check resource policy
4. Confirm IAM permissions for IAM auth

## DynamoDB Errors

### Throughput Exceeded
```
ProvisionedThroughputExceededException
The level of configured provisioned throughput for the table was exceeded
```
**Cause**: Request rate exceeded capacity.

**Resolution**:
1. Enable auto-scaling
2. Implement exponential backoff
3. Use on-demand capacity mode
4. Review access patterns

### Conditional Check Failed
```
ConditionalCheckFailedException
The conditional request failed
```
**Cause**: Condition expression evaluated to false.

**Resolution**:
1. Expected behavior for optimistic locking
2. Implement retry logic if appropriate
3. Check condition expression logic

## S3 Errors

### Access Denied
```
AccessDenied
Access Denied
```
**Cause**: Missing S3 permissions.

**Resolution**:
1. Check bucket policy
2. Verify IAM role permissions
3. Check object ACLs
4. Verify KMS key access for encrypted objects

### No Such Key
```
NoSuchKey
The specified key does not exist
```
**Cause**: Object doesn't exist at path.

**Resolution**:
1. Verify object key (case-sensitive)
2. Check bucket name
3. Confirm object was created
4. Check for URL encoding issues

## SQS Errors

### Message Too Long
```
InvalidParameterValue
Message must be shorter than 262144 bytes
```
**Cause**: Message exceeds 256KB limit.

**Resolution**:
1. Store payload in S3, send reference
2. Compress message content
3. Split into multiple messages

### Queue Does Not Exist
```
AWS.SimpleQueueService.NonExistentQueue
The specified queue does not exist
```
**Cause**: Queue URL invalid or queue deleted.

**Resolution**:
1. Verify queue URL
2. Check region in URL
3. Confirm queue exists

## General AWS SDK Errors

### Throttling
```
ThrottlingException
Rate exceeded
Throttling
```
**Cause**: API rate limit reached.

**Resolution**:
1. Implement exponential backoff
2. Use batch operations where available
3. Request limit increase
4. Cache results where possible

### Service Unavailable
```
ServiceUnavailable
Service Unavailable
```
**Cause**: AWS service temporarily unavailable.

**Resolution**:
1. Implement retry with backoff
2. Check AWS status page
3. Consider multi-region for critical services

## Error Pattern Search Queries

### Find All Exceptions
```
filter_pattern: ?Exception ?Error ?Traceback ?panic
```

### Find Timeouts
```
filter_pattern: ?timeout ?ETIMEDOUT ?"timed out"
```

### Find Permission Issues
```
filter_pattern: ?AccessDenied ?Forbidden ?Unauthorized ?"not authorized"
```

### Find Memory Issues
```
filter_pattern: ?"out of memory" ?ENOMEM ?killed
```

### Find Connection Issues
```
filter_pattern: ?ECONNREFUSED ?ETIMEDOUT ?ENOTFOUND ?"connection refused"
```
