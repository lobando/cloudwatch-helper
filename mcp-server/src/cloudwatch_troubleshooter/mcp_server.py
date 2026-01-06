#!/usr/bin/env python3
"""MCP server for AWS CloudWatch Logs troubleshooting."""

import json
import sys
from typing import Optional
from mcp.server import Server
from mcp.types import Tool, TextContent
from mcp.server.stdio import stdio_server

from .aws_client import CloudWatchClient
from .log_parser import LogParser


# Initialize server
app = Server("cloudwatch-troubleshooter")

# Global instances (initialized on startup)
aws_client: Optional[CloudWatchClient] = None
log_parser: Optional[LogParser] = None


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="list_log_groups",
            description="List available CloudWatch log groups in your AWS account. "
                       "Optionally filter by prefix to narrow results.",
            inputSchema={
                "type": "object",
                "properties": {
                    "prefix": {
                        "type": "string",
                        "description": "Optional prefix to filter log groups (e.g., '/aws/lambda/')"
                    }
                }
            }
        ),
        Tool(
            name="read_logs",
            description="Read and analyze logs from a CloudWatch log group. "
                       "Automatically detects errors, exceptions, and issues. "
                       "Returns structured data with error analysis and severity breakdown.",
            inputSchema={
                "type": "object",
                "properties": {
                    "log_group": {
                        "type": "string",
                        "description": "CloudWatch log group name (e.g., '/aws/lambda/my-function')"
                    },
                    "hours": {
                        "type": "integer",
                        "description": "Number of hours to look back (default: 1)",
                        "default": 1,
                        "minimum": 1,
                        "maximum": 168  # 1 week
                    },
                    "filter_pattern": {
                        "type": "string",
                        "description": "Optional CloudWatch Logs filter pattern for advanced filtering"
                    }
                },
                "required": ["log_group"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "list_log_groups":
            return await handle_list_log_groups(arguments)
        elif name == "read_logs":
            return await handle_read_logs(arguments)
        else:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Unknown tool: {name}"
                })
            )]
    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": str(e),
                "tool": name
            })
        )]


async def handle_list_log_groups(arguments: dict) -> list[TextContent]:
    """Handle list_log_groups tool call."""
    prefix = arguments.get("prefix")

    try:
        log_groups = aws_client.list_log_groups(prefix=prefix)

        result = {
            "success": True,
            "count": len(log_groups),
            "log_groups": log_groups
        }

        if len(log_groups) == 0:
            result["message"] = "No log groups found."
            if prefix:
                result["message"] += f" Try without the prefix filter '{prefix}'."

        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2)
        )]

    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": str(e)
            })
        )]


async def handle_read_logs(arguments: dict) -> list[TextContent]:
    """Handle read_logs tool call."""
    log_group = arguments.get("log_group")
    hours = arguments.get("hours", 1)
    filter_pattern = arguments.get("filter_pattern")

    if not log_group:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": "log_group parameter is required"
            })
        )]

    try:
        # Fetch logs from CloudWatch
        log_events = aws_client.filter_log_events(
            log_group=log_group,
            hours=hours,
            filter_pattern=filter_pattern
        )

        # Parse and analyze logs
        analysis = log_parser.parse_logs(log_events)

        result = {
            "success": True,
            "log_group": log_group,
            "hours_analyzed": hours,
            **analysis
        }

        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2)
        )]

    except Exception as e:
        return [TextContent(
            type="text",
            text=json.dumps({
                "success": False,
                "error": str(e),
                "log_group": log_group
            })
        )]


async def main():
    """Main entry point for MCP server."""
    global aws_client, log_parser

    # Initialize AWS client and log parser
    aws_client = CloudWatchClient()
    log_parser = LogParser()

    # Test connection on startup
    try:
        connection_test = aws_client.test_connection()
        if connection_test['status'] == 'error':
            print(f"Warning: AWS connection test failed: {connection_test['error']}", file=sys.stderr)
        else:
            print(
                f"Connected to AWS account {connection_test['account_id']} "
                f"in region {connection_test['region']}",
                file=sys.stderr
            )
    except Exception as e:
        print(f"Warning: Could not test AWS connection: {e}", file=sys.stderr)

    # Start MCP server
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


def run():
    """Synchronous entry point for the MCP server."""
    import asyncio
    asyncio.run(main())


if __name__ == "__main__":
    run()
