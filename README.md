# CloudWatch Helper

A self-contained Claude Code plugin for CloudWatch log analysis and troubleshooting. Includes both the plugin components (skills, commands, agents) and the MCP server for AWS CloudWatch access.

## Features

- **Log Analysis**: Quickly analyze CloudWatch logs to find errors and patterns
- **Error Discovery**: Scan log groups for recent errors with severity breakdown
- **Autonomous Troubleshooting**: Agent that investigates issues when you mention errors or logs
- **Error Pattern Knowledge**: Comprehensive reference of common AWS error patterns and resolutions
- **Bundled MCP Server**: No external dependencies - MCP server is included

## Prerequisites

- **Python 3.10+** (required by the MCP server)
- **uv** - Python package manager ([installation guide](https://docs.astral.sh/uv/))
- **AWS Credentials** configured via:
  - AWS CLI (`aws configure`)
  - Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
  - `~/.aws/credentials` file
- **IAM Permissions**:
  - `logs:DescribeLogGroups`
  - `logs:FilterLogEvents`
  - `sts:GetCallerIdentity` (for connection testing)

## Installation

### Step 1: Clone/Copy the Plugin

```bash
# Option A: Clone to a location
git clone <repo-url> /path/to/cloudwatch-helper

# Option B: Or copy the folder
cp -r cloudwatch-helper /path/to/cloudwatch-helper
```

### Step 2: Install uv (if not already installed)

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or using pip
pip install uv
```

The MCP server will be automatically installed by `uvx` when first loaded - no manual dependency installation needed!

### Step 3: Configure AWS Credentials

```bash
# Option A: Use AWS CLI
aws configure

# Option B: Set environment variables
export AWS_ACCESS_KEY_ID="your-key"
export AWS_SECRET_ACCESS_KEY="your-secret"
export AWS_REGION="us-east-1"

# Option C: Use AWS profile
export AWS_PROFILE="your-profile"
```

### Step 4: Load the Plugin

```bash
# Test with --plugin-dir flag
claude --plugin-dir /path/to/cloudwatch-helper

# Or symlink to local plugins
ln -s /path/to/cloudwatch-helper ~/.claude/plugins/cloudwatch-helper
```

The first time the plugin loads, `uvx` will automatically create an isolated environment and install the dependencies.

## Components

### MCP Server (Bundled)

The plugin includes a Python-based MCP server that provides:

| Tool | Description |
|------|-------------|
| `list_log_groups` | List available CloudWatch log groups, optionally filtered by prefix |
| `read_logs` | Read and analyze logs with automatic error detection |

Location: `mcp-server/`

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

## File Structure

```
cloudwatch-helper/
├── .claude-plugin/
│   └── plugin.json           # Plugin manifest
├── .mcp.json                 # MCP server configuration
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
├── mcp-server/               # Bundled MCP server
│   ├── src/
│   │   └── cloudwatch_troubleshooter/
│   │       ├── __init__.py
│   │       ├── mcp_server.py     # MCP server implementation
│   │       ├── aws_client.py     # AWS CloudWatch client
│   │       └── log_parser.py     # Error detection logic
│   ├── pyproject.toml
│   └── requirements.txt
└── README.md
```

## How It Works

1. **MCP Server** connects to AWS CloudWatch using your credentials
2. **Commands** provide structured workflows using the MCP tools
3. **Agent** triggers automatically when you describe issues
4. **Skill** provides knowledge about error patterns and techniques

The MCP server automatically:
- Detects errors, exceptions, and issues in logs
- Categorizes by severity (FATAL, ERROR, WARNING)
- Identifies common patterns (timeouts, connection failures, etc.)
- Caches log group lists for 5 minutes to reduce API calls

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AWS_PROFILE` | AWS profile name | `default` |
| `AWS_REGION` | AWS region | `us-east-1` |
| `AWS_ACCESS_KEY_ID` | AWS access key | (from credentials file) |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | (from credentials file) |

## Troubleshooting

### Plugin not loading
- Verify plugin path is correct
- Check that `.claude-plugin/plugin.json` exists
- Restart Claude Code

### MCP server not starting
- Ensure Python 3.10+ is installed: `python --version`
- Ensure uv is installed: `uvx --version`
- Check Claude Code logs for MCP server errors
- Try running standalone: `uvx --from ./mcp-server cloudwatch-troubleshooter`

### AWS connection errors
- Verify credentials: `aws sts get-caller-identity`
- Check region: `echo $AWS_REGION`
- Ensure IAM permissions for CloudWatch Logs

### Commands not appearing
- Run `/help` to see available commands
- Check `/mcp` to verify MCP server is connected

### Agent not triggering
- Use explicit phrases like "check the logs" or "debug this error"
- Try asking "Why is [service] failing?"

## Development

### Testing the MCP Server Standalone

```bash
# Test with uvx (recommended)
uvx --from ./mcp-server cloudwatch-troubleshooter

# Or if you want to install it locally for development
cd mcp-server
pip install -e .
cloudwatch-troubleshooter
```

### Running Tests

```bash
# Test AWS connection
python -c "from cloudwatch_troubleshooter.aws_client import CloudWatchClient; print(CloudWatchClient().test_connection())"
```

## License

MIT
