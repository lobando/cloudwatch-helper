---
description: Quick scan for recent errors across CloudWatch log groups
argument-hint: [prefix-filter]
---

Quickly scan CloudWatch log groups for recent errors.

1. **List Log Groups**:
   Use `mcp__cloudwatch-troubleshooter__list_log_groups` to get available log groups.

   If prefix provided ($ARGUMENTS):
     Filter by prefix: $ARGUMENTS
   Otherwise:
     Focus on common AWS service prefixes: /aws/lambda/, /aws/ecs/

2. **Scan for Errors**:
   For each relevant log group (prioritize Lambda functions):
   - Use `mcp__cloudwatch-troubleshooter__read_logs` with hours: 1
   - Note error counts and severity breakdown

3. **Report Findings**:

   Create a summary table:

   | Log Group | Errors | Warnings | Top Issue |
   |-----------|--------|----------|-----------|

   List log groups sorted by error count (highest first).

4. **Highlight Critical Issues**:
   - Flag any log groups with CRITICAL severity errors
   - Note any sudden spikes or patterns
   - Identify services that may be affecting others

5. **Recommendations**:
   - Suggest which log group to investigate first
   - Offer to run `/analyze-logs` on specific log group for deeper analysis
   - Note any healthy services with zero errors

Keep the output concise and actionable. Focus on helping the user quickly identify where problems exist.
