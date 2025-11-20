"""
Base repository class with common DynamoDB operations.
"""

import boto3
import os
from typing import Dict, Any, Optional, List, Type, TypeVar
from botocore.exceptions import ClientError
from pydantic import BaseModel
import json
import logging
from decimal import Decimal

from utils.security import safe_json_parse

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class DynamoDBError(Exception):
    """Custom exception for DynamoDB operations."""

    pass


class BaseRepository:
    """Base repository class for DynamoDB operations."""

    def __init__(self, table_name: str, region_name: str = None):
        """Initialize repository with DynamoDB table."""
        self.table_name = table_name
        # Use AWS_DEFAULT_REGION or AWS_REGION from environment, fallback to us-east-1
        self.region_name = (
            region_name
            or os.getenv("AWS_DEFAULT_REGION")
            or os.getenv("AWS_REGION")
            or "us-east-1"
        )
        self._dynamodb = None
        self._table = None
        logger.info(
            f"Initializing DynamoDB repository for table {table_name} in region {self.region_name}"
        )

    @property
    def dynamodb(self):
        """Lazy initialization of DynamoDB resource."""
        if self._dynamodb is None:
            self._dynamodb = boto3.resource("dynamodb", region_name=self.region_name)
        return self._dynamodb

    @property
    def table(self):
        """Lazy initialization of DynamoDB table."""
        if self._table is None:
            self._table = self.dynamodb.Table(self.table_name)
        return self._table

    def _serialize_item(self, item: BaseModel) -> Dict[str, Any]:
        """Serialize Pydantic model to DynamoDB item."""
        data = json.loads(item.model_dump_json())
        return self._convert_floats_to_decimal(data)

    def _convert_floats_to_decimal(self, obj: Any) -> Any:
        """Convert float values to Decimal for DynamoDB compatibility."""
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: self._convert_floats_to_decimal(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_floats_to_decimal(item) for item in obj]
        return obj

    def _deserialize_item(self, item: Dict[str, Any], model_class: Type[T]) -> T:
        """Deserialize DynamoDB item to Pydantic model."""
        # Convert Decimal back to float for Pydantic models
        converted_item = self._convert_decimal_to_float(item)

        # Parse JSON strings for complex fields using safe parsing
        if "variants" in converted_item and isinstance(converted_item["variants"], str):
            parsed_variants = safe_json_parse(converted_item["variants"], default=[])
            if parsed_variants is not None:
                converted_item["variants"] = parsed_variants
            else:
                logger.warning("Failed to parse variants JSON, using empty list")
                converted_item["variants"] = []

        return model_class(**converted_item)

    def _convert_decimal_to_float(self, obj: Any) -> Any:
        """Convert Decimal values back to float for Pydantic models."""
        if isinstance(obj, Decimal):
            return float(obj)
        elif isinstance(obj, dict):
            return {k: self._convert_decimal_to_float(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_decimal_to_float(item) for item in obj]
        return obj

    def put_item(self, item: BaseModel) -> bool:
        """Put item into DynamoDB table."""
        try:
            serialized_item = self._serialize_item(item)
            self.table.put_item(Item=serialized_item)
            logger.info(f"Successfully put item to {self.table_name}")
            return True
        except ClientError as e:
            logger.warning(f"Error putting item to {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to put item: {e}")

    def get_item(self, key: Dict[str, Any], model_class: Type[T]) -> Optional[T]:
        """Get item from DynamoDB table by key."""
        try:
            response = self.table.get_item(Key=key)
            if "Item" in response:
                return self._deserialize_item(response["Item"], model_class)
            return None
        except ClientError as e:
            logger.warning(f"Error getting item from {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to get item: {e}")

    def update_item(
        self,
        key: Dict[str, Any],
        update_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None,
    ) -> bool:
        """Update item in DynamoDB table."""
        try:
            update_params = {
                "Key": key,
                "UpdateExpression": update_expression,
                "ExpressionAttributeValues": expression_attribute_values,
                "ReturnValues": "UPDATED_NEW",
            }

            if expression_attribute_names:
                update_params["ExpressionAttributeNames"] = expression_attribute_names

            self.table.update_item(**update_params)
            logger.info(f"Successfully updated item in {self.table_name}")
            return True
        except ClientError as e:
            logger.warning(f"Error updating item in {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to update item: {e}")

    def delete_item(self, key: Dict[str, Any]) -> bool:
        """Delete item from DynamoDB table."""
        try:
            self.table.delete_item(Key=key)
            logger.info(f"Successfully deleted item from {self.table_name}")
            return True
        except ClientError as e:
            logger.warning(f"Error deleting item from {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to delete item: {e}")

    def query(
        self,
        key_condition_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None,
        filter_expression: Optional[str] = None,
        index_name: Optional[str] = None,
        limit: Optional[int] = None,
        scan_index_forward: bool = True,
        model_class: Optional[Type[T]] = None,
    ) -> List[Dict[str, Any]]:
        """Query items from DynamoDB table."""
        try:
            query_params = {
                "KeyConditionExpression": key_condition_expression,
                "ExpressionAttributeValues": expression_attribute_values,
                "ScanIndexForward": scan_index_forward,
            }

            if expression_attribute_names:
                query_params["ExpressionAttributeNames"] = expression_attribute_names

            if filter_expression:
                query_params["FilterExpression"] = filter_expression

            if index_name:
                query_params["IndexName"] = index_name

            if limit:
                query_params["Limit"] = limit

            response = self.table.query(**query_params)
            items = response.get("Items", [])

            if model_class:
                return [self._deserialize_item(item, model_class) for item in items]

            return items
        except ClientError as e:
            logger.warning(f"Error querying {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to query items: {e}")

    def scan(
        self,
        filter_expression: Optional[str] = None,
        expression_attribute_values: Optional[Dict[str, Any]] = None,
        expression_attribute_names: Optional[Dict[str, str]] = None,
        limit: Optional[int] = None,
        model_class: Optional[Type[T]] = None,
    ) -> List[Dict[str, Any]]:
        """Scan items from DynamoDB table."""
        try:
            scan_params = {}

            if filter_expression:
                scan_params["FilterExpression"] = filter_expression

            if expression_attribute_values:
                scan_params["ExpressionAttributeValues"] = expression_attribute_values

            if expression_attribute_names:
                scan_params["ExpressionAttributeNames"] = expression_attribute_names

            if limit:
                scan_params["Limit"] = limit

            response = self.table.scan(**scan_params)
            items = response.get("Items", [])

            if model_class:
                return [self._deserialize_item(item, model_class) for item in items]

            return items
        except ClientError as e:
            logger.warning(f"Error scanning {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to scan items: {e}")

    def batch_write(
        self, items: List[BaseModel], delete_keys: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Batch write items to DynamoDB table."""
        try:
            with self.table.batch_writer() as batch:
                # Put items
                for item in items:
                    serialized_item = self._serialize_item(item)
                    batch.put_item(Item=serialized_item)

                # Delete items
                if delete_keys:
                    for key in delete_keys:
                        batch.delete_item(Key=key)

            logger.info(
                f"Successfully batch wrote {len(items)} items to {self.table_name}"
            )
            return True
        except ClientError as e:
            logger.warning(f"Error batch writing to {self.table_name}: {e}")
            raise DynamoDBError(f"Failed to batch write items: {e}")
