"""
Input validation and sanitization utilities for security.

Provides comprehensive input validation to prevent injection attacks,
XSS, and other security vulnerabilities.
"""

import re
import json
from typing import Any, Optional, Union
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors."""

    pass


class InputValidator:
    """Validates and sanitizes user inputs to prevent security vulnerabilities."""

    # Regex patterns for validation
    USER_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,128}$")
    EXPERIMENT_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,128}$")
    SESSION_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,256}$")
    JOB_ID_PATTERN = re.compile(r"^batch_[a-zA-Z0-9]{8}$")

    # Allowed characters for different field types
    ALPHANUMERIC_PATTERN = re.compile(r"^[a-zA-Z0-9_\-\s\.]+$")

    # Maximum lengths
    MAX_STRING_LENGTH = 10000
    MAX_ARRAY_LENGTH = 1000
    MAX_OBJECT_DEPTH = 10

    @staticmethod
    def validate_user_id(user_id: str) -> str:
        """
        Validate user ID format.

        Args:
            user_id: User identifier to validate

        Returns:
            Validated user ID

        Raises:
            ValidationError: If user ID is invalid
        """
        if not user_id or not isinstance(user_id, str):
            raise ValidationError("User ID must be a non-empty string")

        if not InputValidator.USER_ID_PATTERN.match(user_id):
            raise ValidationError(
                "User ID must contain only alphanumeric characters, "
                "hyphens, and underscores (max 128 chars)"
            )

        return user_id

    @staticmethod
    def validate_experiment_id(experiment_id: str) -> str:
        """
        Validate experiment ID format.

        Args:
            experiment_id: Experiment identifier to validate

        Returns:
            Validated experiment ID

        Raises:
            ValidationError: If experiment ID is invalid
        """
        if not experiment_id or not isinstance(experiment_id, str):
            raise ValidationError("Experiment ID must be a non-empty string")

        if not InputValidator.EXPERIMENT_ID_PATTERN.match(experiment_id):
            raise ValidationError(
                "Experiment ID must contain only alphanumeric characters, "
                "hyphens, and underscores (max 128 chars)"
            )

        return experiment_id

    @staticmethod
    def validate_session_id(session_id: str) -> str:
        """
        Validate session ID format.

        Args:
            session_id: Session identifier to validate

        Returns:
            Validated session ID

        Raises:
            ValidationError: If session ID is invalid
        """
        if not session_id or not isinstance(session_id, str):
            raise ValidationError("Session ID must be a non-empty string")

        if not InputValidator.SESSION_ID_PATTERN.match(session_id):
            raise ValidationError(
                "Session ID must contain only alphanumeric characters, "
                "hyphens, and underscores (max 256 chars)"
            )

        return session_id

    @staticmethod
    def validate_string(
        value: str,
        field_name: str,
        max_length: int = MAX_STRING_LENGTH,
        allow_empty: bool = False,
        pattern: Optional[re.Pattern] = None,
    ) -> str:
        """
        Validate string input.

        Args:
            value: String to validate
            field_name: Name of the field for error messages
            max_length: Maximum allowed length
            allow_empty: Whether to allow empty strings
            pattern: Optional regex pattern to match

        Returns:
            Validated string

        Raises:
            ValidationError: If string is invalid
        """
        if not isinstance(value, str):
            raise ValidationError(f"{field_name} must be a string")

        if not allow_empty and not value:
            raise ValidationError(f"{field_name} cannot be empty")

        if len(value) > max_length:
            raise ValidationError(
                f"{field_name} exceeds maximum length of {max_length}"
            )

        if pattern and not pattern.match(value):
            raise ValidationError(f"{field_name} contains invalid characters")

        return value

    @staticmethod
    def validate_number(
        value: Union[int, float, Decimal],
        field_name: str,
        min_value: Optional[Union[int, float]] = None,
        max_value: Optional[Union[int, float]] = None,
    ) -> Union[int, float, Decimal]:
        """
        Validate numeric input.

        Args:
            value: Number to validate
            field_name: Name of the field for error messages
            min_value: Minimum allowed value
            max_value: Maximum allowed value

        Returns:
            Validated number

        Raises:
            ValidationError: If number is invalid
        """
        if not isinstance(value, (int, float, Decimal)):
            raise ValidationError(f"{field_name} must be a number")

        if min_value is not None and value < min_value:
            raise ValidationError(f"{field_name} must be at least {min_value}")

        if max_value is not None and value > max_value:
            raise ValidationError(f"{field_name} must be at most {max_value}")

        return value

    @staticmethod
    def validate_array(
        value: list[Any],
        field_name: str,
        max_length: int = MAX_ARRAY_LENGTH,
        item_validator: Optional[callable] = None,
    ) -> list[Any]:
        """
        Validate array input.

        Args:
            value: Array to validate
            field_name: Name of the field for error messages
            max_length: Maximum allowed length
            item_validator: Optional function to validate each item

        Returns:
            Validated array

        Raises:
            ValidationError: If array is invalid
        """
        if not isinstance(value, list):
            raise ValidationError(f"{field_name} must be an array")

        if len(value) > max_length:
            raise ValidationError(
                f"{field_name} exceeds maximum length of {max_length}"
            )

        if item_validator:
            validated_items = []
            for i, item in enumerate(value):
                try:
                    validated_items.append(item_validator(item))
                except ValidationError as e:
                    raise ValidationError(f"{field_name}[{i}]: {str(e)}")
            return validated_items

        return value

    @staticmethod
    def validate_dict(
        value: dict[str, Any],
        field_name: str,
        max_depth: int = MAX_OBJECT_DEPTH,
        current_depth: int = 0,
    ) -> dict[str, Any]:
        """
        Validate dictionary input and check depth.

        Args:
            value: Dictionary to validate
            field_name: Name of the field for error messages
            max_depth: Maximum allowed nesting depth
            current_depth: Current nesting depth

        Returns:
            Validated dictionary

        Raises:
            ValidationError: If dictionary is invalid
        """
        if not isinstance(value, dict):
            raise ValidationError(f"{field_name} must be an object")

        if current_depth >= max_depth:
            raise ValidationError(
                f"{field_name} exceeds maximum nesting depth of {max_depth}"
            )

        # Recursively validate nested dictionaries
        for key, val in value.items():
            if isinstance(val, dict):
                InputValidator.validate_dict(
                    val, f"{field_name}.{key}", max_depth, current_depth + 1
                )

        return value

    @staticmethod
    def sanitize_for_logging(data: Any, max_length: int = 200) -> str:
        """
        Sanitize data for safe logging (remove sensitive info, truncate).

        Args:
            data: Data to sanitize
            max_length: Maximum length of output

        Returns:
            Sanitized string representation
        """
        try:
            if isinstance(data, dict):
                # Remove sensitive keys
                sensitive_keys = {
                    "password",
                    "token",
                    "secret",
                    "api_key",
                    "apikey",
                    "authorization",
                    "auth",
                    "credential",
                    "private_key",
                }
                sanitized = {
                    k: "***REDACTED***" if k.lower() in sensitive_keys else v
                    for k, v in data.items()
                }
                data_str = json.dumps(sanitized, default=str)
            else:
                data_str = str(data)

            # Truncate if too long
            if len(data_str) > max_length:
                return data_str[:max_length] + "...[truncated]"

            return data_str
        except Exception:
            return "[unable to sanitize]"

    @staticmethod
    def validate_tool_input(
        tool_name: str, tool_input: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Validate tool input parameters to prevent injection attacks.

        Args:
            tool_name: Name of the tool
            tool_input: Input parameters for the tool

        Returns:
            Validated tool input

        Raises:
            ValidationError: If input is invalid
        """
        if not isinstance(tool_input, dict):
            raise ValidationError("Tool input must be a dictionary")

        # Validate object depth
        InputValidator.validate_dict(tool_input, "tool_input")

        # Validate common parameters
        if "user_id" in tool_input:
            tool_input["user_id"] = InputValidator.validate_user_id(
                tool_input["user_id"]
            )

        if "experiment_id" in tool_input:
            tool_input["experiment_id"] = InputValidator.validate_experiment_id(
                tool_input["experiment_id"]
            )

        if "session_id" in tool_input:
            tool_input["session_id"] = InputValidator.validate_session_id(
                tool_input["session_id"]
            )

        # Validate numeric parameters
        if "limit" in tool_input:
            tool_input["limit"] = InputValidator.validate_number(
                tool_input["limit"], "limit", min_value=1, max_value=1000
            )

        if "days_back" in tool_input:
            tool_input["days_back"] = InputValidator.validate_number(
                tool_input["days_back"], "days_back", min_value=1, max_value=365
            )

        # Validate array parameters
        if "user_ids" in tool_input:
            tool_input["user_ids"] = InputValidator.validate_array(
                tool_input["user_ids"],
                "user_ids",
                max_length=100,
                item_validator=InputValidator.validate_user_id,
            )

        return tool_input


def safe_divide(
    numerator: Union[int, float], denominator: Union[int, float], default: float = 0.0
) -> float:
    """
    Safely divide two numbers, handling division by zero.

    Args:
        numerator: Numerator value
        denominator: Denominator value
        default: Default value to return if division by zero

    Returns:
        Result of division or default value
    """
    try:
        if denominator == 0:
            logger.warning(f"Division by zero attempted: {numerator} / {denominator}")
            return default
        return float(numerator) / float(denominator)
    except (TypeError, ValueError) as e:
        logger.error(f"Error in division: {e}")
        return default


def safe_json_parse(json_string: str, default: Any = None) -> Any:
    """
    Safely parse JSON string with validation.

    Args:
        json_string: JSON string to parse
        default: Default value to return on error

    Returns:
        Parsed JSON or default value
    """
    try:
        if not isinstance(json_string, str):
            logger.warning(f"Expected string for JSON parsing, got {type(json_string)}")
            return default

        # Limit size to prevent DoS
        if len(json_string) > InputValidator.MAX_STRING_LENGTH:
            logger.warning(f"JSON string too large: {len(json_string)} bytes")
            return default

        parsed = json.loads(json_string)

        # Validate depth if it's a dict
        if isinstance(parsed, dict):
            InputValidator.validate_dict(parsed, "parsed_json")

        return parsed
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON: {e}")
        return default
    except ValidationError as e:
        logger.warning(f"JSON validation failed: {e}")
        return default
    except Exception as e:
        logger.error(f"Unexpected error parsing JSON: {e}")
        return default
