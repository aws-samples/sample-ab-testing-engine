"""
MCP Tool Registry for Bedrock Integration.

Defines tool schemas and provides registry for mapping tool names to MCP server methods.
"""

from typing import Dict, Any, List, Callable
import logging

logger = logging.getLogger(__name__)


class MCPToolRegistry:
    """Registry for MCP tools with Bedrock-compatible schemas."""

    def __init__(self):
        """Initialize tool registry with all available MCP tools."""
        self._tools = self._define_tools()
        self._tool_handlers: Dict[str, Callable] = {}

    def _define_tools(self) -> List[Dict[str, Any]]:
        """Define all MCP tools with Bedrock-compatible schemas."""
        return [
            {
                "toolSpec": {
                    "name": "get_user_profile",
                    "description": "Retrieves comprehensive user personalization profile including engagement score, conversion likelihood, behavioral signals, preferences, and performance data. Use this when you need to understand user behavior patterns, preferences, or past performance to make personalized decisions.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "Unique user identifier",
                                }
                            },
                            "required": ["user_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_similar_users",
                    "description": "Finds users with similar behavioral patterns and preferences for collaborative filtering. Returns similarity scores, shared characteristics, and performance metrics of similar users. Use this to leverage patterns from users with similar behavior.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User ID to find similar users for",
                                },
                                "limit": {
                                    "type": "integer",
                                    "description": "Maximum number of similar users to return",
                                    "default": 5,
                                },
                            },
                            "required": ["user_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_experiment_context",
                    "description": "Retrieves experiment configuration including variants, goals, targeting rules, and current performance metrics. Use this to understand experiment setup and variant performance before making assignment decisions.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "experiment_id": {
                                    "type": "string",
                                    "description": "Experiment identifier",
                                }
                            },
                            "required": ["experiment_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_session_context",
                    "description": "Analyzes current session behavior including duration, pages visited, intent signals, engagement level, and scroll depth. Use this to understand real-time user behavior in the current session.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                },
                                "session_id": {
                                    "type": "string",
                                    "description": "Current session identifier",
                                },
                            },
                            "required": ["user_id", "session_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_user_journey",
                    "description": "Retrieves user's interaction history and journey through the site including events, conversions, and engagement patterns. Use this to understand user's path and behavior over time.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                },
                                "session_id": {
                                    "type": "string",
                                    "description": "Session identifier",
                                },
                                "limit": {
                                    "type": "integer",
                                    "description": "Maximum number of events to return",
                                    "default": 20,
                                },
                            },
                            "required": ["user_id", "session_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_user_assignment",
                    "description": "Checks if user has an existing variant assignment for this experiment. Returns assignment details including variant ID, assignment method, and confidence score. CRITICAL: Always call this first to check for existing assignments before making new assignment decisions.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                },
                                "experiment_id": {
                                    "type": "string",
                                    "description": "Experiment identifier",
                                },
                            },
                            "required": ["user_id", "experiment_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_variant_performance",
                    "description": "Retrieves real-time performance metrics for a specific variant including conversion rates, impressions, clicks, and confidence scores. Use this to understand which variants are performing best.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "experiment_id": {
                                    "type": "string",
                                    "description": "Experiment identifier",
                                },
                                "variant_id": {
                                    "type": "string",
                                    "description": "Variant identifier",
                                },
                                "days": {
                                    "type": "integer",
                                    "description": "Number of days of historical data to include",
                                    "default": 7,
                                },
                            },
                            "required": ["experiment_id", "variant_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "analyze_user_behavior",
                    "description": "Analyzes user behavior patterns from event history to derive insights about engagement, conversion likelihood, interaction style, and attention span. Use this for deep behavioral analysis when making personalization decisions.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                },
                                "days_back": {
                                    "type": "integer",
                                    "description": "Number of days of history to analyze",
                                    "default": 7,
                                },
                            },
                            "required": ["user_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "update_user_profile",
                    "description": "Updates user personalization profile with AI-derived insights. Use this to apply behavioral insights and improve profile accuracy based on analysis results.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                },
                                "updates": {
                                    "type": "object",
                                    "description": "Profile updates to apply (engagement_score, conversion_likelihood, interaction_style, attention_span)",
                                    "properties": {
                                        "engagement_score": {
                                            "type": "number",
                                            "description": "Updated engagement score (0.0-1.0)",
                                        },
                                        "conversion_likelihood": {
                                            "type": "number",
                                            "description": "Updated conversion likelihood (0.0-1.0)",
                                        },
                                        "interaction_style": {
                                            "type": "string",
                                            "description": "Updated interaction style (focused, explorer, decisive, casual)",
                                        },
                                        "attention_span": {
                                            "type": "string",
                                            "description": "Updated attention span (long, medium, short)",
                                        },
                                    },
                                },
                            },
                            "required": ["user_id", "updates"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "get_profile_learning_status",
                    "description": "Gets learning status and confidence for a user's profile. Use this to understand profile data quality and determine if more behavioral data is needed.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_id": {
                                    "type": "string",
                                    "description": "User identifier",
                                }
                            },
                            "required": ["user_id"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "batch_update_profiles",
                    "description": "Batch updates multiple user profiles using AI analysis. Use this when you need to update profiles for multiple users efficiently. Returns update results for each user.",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "user_ids": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "List of user IDs to update",
                                },
                                "days_back": {
                                    "type": "integer",
                                    "description": "Number of days of history to analyze",
                                    "default": 7,
                                },
                            },
                            "required": ["user_ids"],
                        }
                    },
                }
            },
        ]

    def get_tools(self) -> List[Dict[str, Any]]:
        """Get all tool definitions for Bedrock toolConfig."""
        return self._tools

    def register_handler(self, tool_name: str, handler: Callable):
        """Register a handler function for a tool."""
        self._tool_handlers[tool_name] = handler
        logger.info(f"Registered handler for tool: {tool_name}")

    def get_handler(self, tool_name: str) -> Callable:
        """Get handler function for a tool."""
        if tool_name not in self._tool_handlers:
            raise ValueError(f"No handler registered for tool: {tool_name}")
        return self._tool_handlers[tool_name]

    def has_handler(self, tool_name: str) -> bool:
        """Check if a handler is registered for a tool."""
        return tool_name in self._tool_handlers


def create_tool_registry(mcp_server) -> MCPToolRegistry:
    """
    Create and configure tool registry with MCP server handlers.

    Args:
        mcp_server: MCP server instance with tool methods

    Returns:
        Configured MCPToolRegistry
    """
    registry = MCPToolRegistry()

    # Register all MCP server methods as tool handlers
    registry.register_handler("get_user_profile", mcp_server.get_user_profile)
    registry.register_handler("get_similar_users", mcp_server.get_similar_users)
    registry.register_handler(
        "get_experiment_context", mcp_server.get_experiment_context
    )
    registry.register_handler("get_session_context", mcp_server.get_session_context)
    registry.register_handler("get_user_journey", mcp_server.get_user_journey)
    registry.register_handler("get_user_assignment", mcp_server.get_user_assignment)
    registry.register_handler(
        "get_variant_performance", mcp_server.get_variant_performance
    )
    registry.register_handler(
        "analyze_user_behavior", mcp_server._tool_functions.get("analyze_user_behavior")
    )
    registry.register_handler(
        "update_user_profile", mcp_server._tool_functions.get("update_user_profile")
    )
    registry.register_handler(
        "get_profile_learning_status",
        mcp_server._tool_functions.get("get_profile_learning_status"),
    )

    # Register batch update handler if ai_profile_updater is available
    if hasattr(mcp_server, "ai_profile_updater") and mcp_server.ai_profile_updater:
        registry.register_handler(
            "batch_update_profiles", mcp_server.ai_profile_updater.batch_update_profiles
        )
        logger.info("Registered batch_update_profiles tool with AI Profile Updater")

    logger.info(f"Tool registry created with {len(registry.get_tools())} tools")
    return registry
