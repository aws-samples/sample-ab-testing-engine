"""Assignment history repository for A/B testing analysis."""

import os
import time
from typing import Optional, Dict
import boto3
from botocore.exceptions import ClientError
from models.assignment import VariantAssignment


class AssignmentRepository:
    def __init__(self):
        self.dynamodb = boto3.resource(
            "dynamodb", region_name=os.getenv("AWS_REGION", "us-east-1")
        )
        self.table = self.dynamodb.Table(
            os.getenv("ASSIGNMENTS_TABLE", "dev-ab-testing-assignments")
        )

    def create_assignment(self, assignment: VariantAssignment) -> bool:
        """Create new assignment record."""
        try:
            # Mark previous assignments as inactive
            self._deactivate_previous_assignments(
                assignment.user_id, assignment.experiment_id
            )

            item = {
                "assignment_id": assignment.assignment_id,
                "user_id": assignment.user_id,
                "experiment_id": assignment.experiment_id,
                "variant_id": assignment.variant_id,
                "assigned_at": assignment.assigned_at,
                "assignment_method": assignment.assignment_method,
                "is_current": assignment.is_current,
                "ttl": int(time.time()) + (365 * 24 * 60 * 60),  # 1 year TTL
            }

            if assignment.confidence_score is not None:
                from decimal import Decimal

                item["confidence_score"] = Decimal(str(assignment.confidence_score))
            if assignment.session_id:
                item["session_id"] = assignment.session_id
            if assignment.user_context:
                item["user_context"] = assignment.user_context

            self.table.put_item(Item=item)
            return True
        except ClientError:
            return False

    def get_user_assignment(
        self, user_id: str, experiment_id: str
    ) -> Optional[VariantAssignment]:
        """Get current assignment for user in experiment."""
        try:
            response = self.table.query(
                IndexName="user-experiment-index",
                KeyConditionExpression="user_id = :uid AND experiment_id = :eid",
                FilterExpression="is_current = :current",
                ExpressionAttributeValues={
                    ":uid": user_id,
                    ":eid": experiment_id,
                    ":current": True,
                },
                Limit=1,
            )

            if response["Items"]:
                item = response["Items"][0]
                return VariantAssignment(
                    assignment_id=item["assignment_id"],
                    user_id=item["user_id"],
                    experiment_id=item["experiment_id"],
                    variant_id=item["variant_id"],
                    assigned_at=item["assigned_at"],
                    assignment_method=item.get("assignment_method", "hash"),
                    confidence_score=float(item["confidence_score"])
                    if item.get("confidence_score")
                    else None,
                    session_id=item.get("session_id"),
                    user_context=item.get("user_context", {}),
                    is_current=item.get("is_current", True),
                )
            return None
        except ClientError:
            return None

    def get_experiment_assignments(self, experiment_id: str) -> Dict[str, int]:
        """Get assignment distribution for experiment."""
        try:
            response = self.table.query(
                IndexName="experiment-variant-index",
                KeyConditionExpression="experiment_id = :eid",
                FilterExpression="is_current = :current",
                ExpressionAttributeValues={":eid": experiment_id, ":current": True},
            )

            distribution = {}
            for item in response["Items"]:
                variant = item["variant_id"]
                distribution[variant] = distribution.get(variant, 0) + 1

            return distribution
        except ClientError:
            return {}

    def _deactivate_previous_assignments(self, user_id: str, experiment_id: str):
        """Mark previous assignments as inactive."""
        try:
            response = self.table.query(
                IndexName="user-experiment-index",
                KeyConditionExpression="user_id = :uid AND experiment_id = :eid",
                FilterExpression="is_current = :current",
                ExpressionAttributeValues={
                    ":uid": user_id,
                    ":eid": experiment_id,
                    ":current": True,
                },
            )

            for item in response["Items"]:
                self.table.update_item(
                    Key={"assignment_id": item["assignment_id"]},
                    UpdateExpression="SET is_current = :inactive",
                    ExpressionAttributeValues={":inactive": False},
                )
        except ClientError:
            pass
