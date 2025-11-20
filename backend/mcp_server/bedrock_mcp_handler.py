"""
Bedrock MCP Handler for tool execution and conversation management.

Handles multi-turn conversations with Bedrock when tools are involved.
"""

import logging
from typing import Dict, Any, List, Optional
from botocore.exceptions import ClientError

from mcp_server.mcp_tool_registry import MCPToolRegistry
from utils.security import InputValidator, ValidationError

logger = logging.getLogger(__name__)


def sanitize_for_logging(data: Any, max_length: int = 200) -> str:
    """
    Sanitize data for safe logging (remove sensitive info, truncate).

    Args:
        data: Data to sanitize
        max_length: Maximum length of output

    Returns:
        Sanitized string representation
    """
    return InputValidator.sanitize_for_logging(data, max_length)


class BedrockMCPHandler:
    """Handles Bedrock conversations with MCP tool integration."""

    def __init__(
        self,
        bedrock_client,
        model_id: str,
        tool_registry: MCPToolRegistry,
        guardrail_config: Optional[Dict[str, str]] = None,
    ):
        """
        Initialize handler.

        Args:
            bedrock_client: Boto3 Bedrock runtime client
            model_id: Bedrock model identifier
            tool_registry: Registry of available MCP tools
            guardrail_config: Optional Bedrock guardrails configuration
        """
        self.bedrock_client = bedrock_client
        self.model_id = model_id
        self.tool_registry = tool_registry
        self.guardrail_config = guardrail_config
        self.max_iterations = 15  # Allow Bedrock to call multiple tools as needed

    async def converse_with_tools(
        self,
        initial_prompt: str,
        system_prompts: Optional[List[Dict[str, Any]]] = None,
        inference_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute a conversation with Bedrock that may involve multiple tool calls.

        Args:
            initial_prompt: Initial user prompt
            system_prompts: Optional system prompts
            inference_config: Optional inference configuration

        Returns:
            Final response from Bedrock with tool execution results
        """
        # Initialize conversation
        messages = [{"role": "user", "content": [{"text": initial_prompt}]}]

        # Default inference config
        if inference_config is None:
            inference_config = {
                "maxTokens": 2000,
                "temperature": 0.1,
                "topP": 0.9,
            }

        iteration = 0
        tool_results_summary = []

        while iteration < self.max_iterations:
            iteration += 1
            logger.info(
                f"Bedrock conversation iteration {iteration}/{self.max_iterations}"
            )

            try:
                # Call Bedrock with tool configuration
                request = {
                    "modelId": self.model_id,
                    "messages": messages,
                    "toolConfig": {"tools": self.tool_registry.get_tools()},
                    "inferenceConfig": inference_config,
                    "system": system_prompts if system_prompts else [],
                }

                # Add guardrails if configured
                if self.guardrail_config:
                    request["guardrailConfig"] = self.guardrail_config

                response = self.bedrock_client.converse(**request)

                # Extract response details
                stop_reason = response.get("stopReason")
                output_message = response["output"]["message"]

                logger.info(f"Bedrock stop reason: {stop_reason}")

                # Add assistant's response to conversation
                messages.append(output_message)

                # Check if Bedrock wants to use tools
                if stop_reason == "tool_use":
                    # Execute requested tools
                    tool_results = await self._execute_tools(output_message)
                    tool_results_summary.extend(tool_results)

                    # Add tool results to conversation
                    messages.append(
                        {
                            "role": "user",
                            "content": [
                                {
                                    "toolResult": {
                                        "toolUseId": result["toolUseId"],
                                        "content": result["content"],
                                        "status": result.get("status", "success"),
                                    }
                                }
                                for result in tool_results
                            ],
                        }
                    )

                    # Continue conversation loop
                    continue

                elif stop_reason == "end_turn":
                    # Conversation complete
                    logger.info("Bedrock conversation completed successfully")

                    # Extract final text response
                    final_text = self._extract_text_from_message(output_message)

                    return {
                        "response": final_text,
                        "stop_reason": stop_reason,
                        "tool_calls": len(tool_results_summary),
                        "tool_results": tool_results_summary,
                        "iterations": iteration,
                        "messages": messages,
                    }

                else:
                    # Unexpected stop reason
                    logger.warning(f"Unexpected stop reason: {stop_reason}")
                    final_text = self._extract_text_from_message(output_message)

                    return {
                        "response": final_text,
                        "stop_reason": stop_reason,
                        "tool_calls": len(tool_results_summary),
                        "tool_results": tool_results_summary,
                        "iterations": iteration,
                        "messages": messages,
                        "warning": f"Unexpected stop reason: {stop_reason}",
                    }

            except ClientError as e:
                logger.error(f"Bedrock API error: {e}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error in conversation: {e}")
                raise

        # Max iterations reached
        logger.warning(f"Max iterations ({self.max_iterations}) reached")
        return {
            "response": "Max iterations reached without completion",
            "stop_reason": "max_iterations",
            "tool_calls": len(tool_results_summary),
            "tool_results": tool_results_summary,
            "iterations": iteration,
            "messages": messages,
            "error": "Max iterations reached",
        }

    async def _execute_tools(
        self, assistant_message: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Execute tools requested by Bedrock.

        Args:
            assistant_message: Assistant message containing tool use requests

        Returns:
            List of tool execution results
        """
        tool_results = []
        content = assistant_message.get("content", [])

        for content_block in content:
            if "toolUse" in content_block:
                tool_use = content_block["toolUse"]
                tool_name = tool_use["name"]
                tool_use_id = tool_use["toolUseId"]
                tool_input = tool_use["input"]

                # Sanitize input for logging
                sanitized_input = sanitize_for_logging(tool_input)
                logger.info(
                    f"Executing tool: {tool_name} with input: {sanitized_input}"
                )

                try:
                    # Validate tool input to prevent injection attacks
                    try:
                        validated_input = InputValidator.validate_tool_input(
                            tool_name, tool_input
                        )
                    except ValidationError as ve:
                        raise ValueError(f"Invalid tool input: {ve}")

                    # Get tool handler from registry
                    if not self.tool_registry.has_handler(tool_name):
                        raise ValueError(f"No handler for tool: {tool_name}")

                    handler = self.tool_registry.get_handler(tool_name)

                    # Ensure handler is not None
                    if handler is None:
                        raise ValueError(f"Handler for tool {tool_name} is None")

                    # Execute tool with validated input
                    result = await handler(**validated_input)

                    # Sanitize result for logging
                    sanitized_result = sanitize_for_logging(result)
                    logger.info(
                        f"Tool {tool_name} executed successfully: {sanitized_result}"
                    )

                    # Format result for Bedrock
                    tool_results.append(
                        {
                            "toolUseId": tool_use_id,
                            "content": [{"json": result}],
                            "status": "success",
                            "tool_name": tool_name,
                            "tool_input": tool_input,
                        }
                    )

                except Exception as e:
                    logger.error(f"Tool {tool_name} execution failed: {e}")

                    # Return error to Bedrock
                    tool_results.append(
                        {
                            "toolUseId": tool_use_id,
                            "content": [
                                {
                                    "json": {
                                        "error": str(e),
                                        "error_type": type(e).__name__,
                                    }
                                }
                            ],
                            "status": "error",
                            "tool_name": tool_name,
                            "tool_input": tool_input,
                        }
                    )

        return tool_results

    def _extract_text_from_message(self, message: Dict[str, Any]) -> str:
        """
        Extract text content from a message.

        Args:
            message: Message from Bedrock

        Returns:
            Extracted text content
        """
        content = message.get("content", [])
        text_parts = []

        for content_block in content:
            if "text" in content_block:
                text_parts.append(content_block["text"])

        return "\n".join(text_parts) if text_parts else ""

    def get_conversation_summary(
        self, messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate a summary of the conversation.

        Args:
            messages: List of conversation messages

        Returns:
            Conversation summary
        """
        user_messages = sum(1 for m in messages if m.get("role") == "user")
        assistant_messages = sum(1 for m in messages if m.get("role") == "assistant")

        tool_uses = []
        for message in messages:
            if message.get("role") == "assistant":
                for content in message.get("content", []):
                    if "toolUse" in content:
                        tool_uses.append(content["toolUse"]["name"])

        return {
            "total_messages": len(messages),
            "user_messages": user_messages,
            "assistant_messages": assistant_messages,
            "tools_used": tool_uses,
            "unique_tools": list(set(tool_uses)),
        }
