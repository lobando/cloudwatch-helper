---
description: Analyze CloudWatch logs with sensible defaults (1 hour lookback, error focus)
argument-hint: [log-group-name]
---

Analyze CloudWatch logs to find errors and issues.

If log group provided ($ARGUMENTS):
  Use `mcp__cloudwatch-troubleshooter__read_logs` with:
  - log_group: $ARGUMENTS
  - hours: 1 (default lookback)

If no log group provided:
  1. Use `mcp__cloudwatch-troubleshooter__list_log_groups` to show available log groups
  2. Focus on Lambda log groups (prefix: /aws/lambda/) as they are most common
  3. Ask user which log group to analyze

After reading logs:

1. **Error Summary**: Report total errors found by severity (CRITICAL, ERROR, WARNING)

2. **Top Issues**: List the 3-5 most frequent error messages with counts

3. **Root Cause Analysis**: For each major error pattern:
   - Explain what the error means
   - Identify likely root cause
   - Suggest investigation steps or fixes

4. **Timeline**: Note if errors are clustered at specific times (indicates incident vs ongoing issue)

5. **Recommendations**: Provide actionable next steps based on findings

If no errors found, confirm the log group is healthy and suggest checking a longer time range if the user suspects issues.
