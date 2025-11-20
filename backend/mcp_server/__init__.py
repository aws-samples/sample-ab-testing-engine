"""
MCP Server integration for A/B Testing Engine.
Provides rich context to Amazon Bedrock for intelligent variant selection.
"""

from .server import ABTestingMCPServer

__all__ = ["ABTestingMCPServer"]
