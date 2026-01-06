# CloudWatch Helper

A Claude Code plugin for CloudWatch log analysis and troubleshooting, designed for application developers.

## Features

- **Log Analysis**: Quickly analyze CloudWatch logs to find errors and patterns
- **Error Discovery**: Scan log groups for recent errors with severity breakdown
- **Autonomous Troubleshooting**: Agent that investigates issues when you mention errors or logs
- **Error Pattern Knowledge**: Comprehensive reference of common AWS error patterns and resolutions

## Prerequisites

This plugin requires the `cloudwatch-troubleshooter` MCP server to be configured with access to your AWS CloudWatch logs. The MCP server provides:
- `list_log_groups` - List available CloudWatch log groups
- `read_logs` - Read and analyze logs with automatic error detection

## Installation

```bash
# Option 1: Test with --plugin-dir flag
claude --plugin-dir /path/to/cloudwatch-helper

# Option 2: Symlink to local plugins
ln -s /path/to/cloudwatch-helper ~/.claude/plugins/cloudwatch-helper

# Option 3: Copy to project
cp -r cloudwatch-helper /your-project/.claude-plugin/
```

## Components

### Commands

| Command | Description |
|---------|-------------|
| `/analyze-logs [log-group]` | Analyze logs with sensible defaults (1 hour lookback, error focus) |
| `/find-errors [prefix]` | Quick scan for recent errors across log groups |

### Agent

| Agent | Triggers On |
|-------|-------------|
| **log-troubleshooter** | "Why is my Lambda failing?", "Check the logs", "Debug this error" |

### Skill

| Skill | Purpose |
|-------|---------|
| **cloudwatch-troubleshooting** | Best practices, error patterns, filter syntax, troubleshooting workflows |

## Usage Examples

### Commands

```bash
# Analyze a specific Lambda's logs
/analyze-logs /aws/lambda/my-function

# Analyze logs (will prompt for log group selection)
/analyze-logs

# Find all recent errors across Lambda functions
/find-errors /aws/lambda/

# Find errors across all log groups
/find-errors
```

### Natural Language (Triggers Agent)

```
"Why is my Lambda function timing out?"
"Check the logs for any errors in the last hour"
"Debug this authentication failure"
"What's causing the 500 errors in production?"
"Investigate why the payment processor is failing"
```

### Skill Triggers

```
"How do I filter CloudWatch logs for errors?"
"What does AccessDeniedException mean?"
"Explain Lambda timeout errors"
"What's the filter pattern syntax for CloudWatch?"
```

## How It Works

1. **Commands** provide structured workflows for common tasks
2. **Agent** triggers automatically when you describe issues or ask about logs
3. **Skill** provides knowledge about error patterns and troubleshooting techniques
4. All components use the CloudWatch MCP server to query your actual logs

## File Structure

```
cloudwatch-helper/
├── .claude-plugin/
│   └── plugin.json           # Plugin manifest
├── agents/
│   └── log-troubleshooter.md # Autonomous troubleshooting agent
├── commands/
│   ├── analyze-logs.md       # /analyze-logs command
│   └── find-errors.md        # /find-errors command
├── skills/
│   └── cloudwatch-troubleshooting/
│       ├── SKILL.md          # Core troubleshooting knowledge
│       └── references/
│           └── error-patterns.md  # Comprehensive error catalog
└── README.md
```

## Troubleshooting

### Plugin not loading
- Verify plugin path is correct
- Check that `.claude-plugin/plugin.json` exists
- Restart Claude Code

### Commands not appearing
- Run `/help` to see available commands
- Ensure plugin is in the plugins directory

### Agent not triggering
- Use explicit phrases like "check the logs" or "debug this error"
- Try asking "Why is [service] failing?"

### MCP tools not working
- Verify `cloudwatch-troubleshooter` MCP server is configured
- Check AWS credentials are available
- Ensure you have CloudWatch Logs read permissions

## License

MIT
