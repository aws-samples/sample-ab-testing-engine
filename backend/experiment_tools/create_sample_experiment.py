#!/usr/bin/env python3
"""
Script to create sample experiment data in DynamoDB.
Run after deploying DynamoDB tables.
"""

import boto3
import json
import time
import os
import sys


def create_sample_experiment():
    """Create a sample product page CTA experiment."""

    # Initialize DynamoDB client
    dynamodb = boto3.client("dynamodb")

    # Get table name from environment or use default
    environment = os.getenv("ENVIRONMENT", "dev")
    table_name = f"ab-testing-experiments-{environment}"

    # Sample experiment data
    experiment_item = {
        "experiment_id": {"S": "product-page-cta-test"},
        "name": {"S": "Product Page CTA Button Test"},
        "status": {"S": "active"},
        "product_id": {"S": "premium-headphones"},
        "description": {"S": "Testing different CTA button styles and messaging"},
        "variants": {
            "S": json.dumps(
                [
                    {
                        "variant_id": "A",
                        "name": "Control - Simple CTA",
                        "description": "Simple buy now button without additional messaging",
                        "weight": 0.33,
                        "config": {
                            "cta_button": {
                                "text": "Buy Now",
                                "color": "#007bff",
                                "has_emoji": False,
                            },
                            "messaging": {
                                "show_free_shipping": False,
                                "incentive_text": None,
                            },
                            "layout": {"button_size": "medium", "position": "bottom"},
                        },
                        "performance": {
                            "impressions": 1000,
                            "clicks": 85,
                            "conversions": 12,
                            "conversion_rate": 0.012,
                            "confidence": 0.85,
                            "last_updated": int(time.time()),
                        },
                    },
                    {
                        "variant_id": "B",
                        "name": "Emoji CTA",
                        "description": "Buy now button with shopping cart emoji",
                        "weight": 0.33,
                        "config": {
                            "cta_button": {
                                "text": "Buy Now 🛒",
                                "color": "#28a745",
                                "has_emoji": True,
                            },
                            "messaging": {
                                "show_free_shipping": False,
                                "incentive_text": None,
                            },
                            "layout": {"button_size": "medium", "position": "bottom"},
                        },
                        "performance": {
                            "impressions": 1000,
                            "clicks": 95,
                            "conversions": 18,
                            "conversion_rate": 0.018,
                            "confidence": 0.92,
                            "last_updated": int(time.time()),
                        },
                    },
                    {
                        "variant_id": "C",
                        "name": "Free Shipping CTA",
                        "description": "Buy now button with free shipping messaging",
                        "weight": 0.34,
                        "config": {
                            "cta_button": {
                                "text": "Buy Now - Free Shipping!",
                                "color": "#dc3545",
                                "has_emoji": False,
                            },
                            "messaging": {
                                "show_free_shipping": True,
                                "incentive_text": "Free shipping on all orders!",
                            },
                            "layout": {"button_size": "large", "position": "bottom"},
                        },
                        "performance": {
                            "impressions": 1000,
                            "clicks": 110,
                            "conversions": 22,
                            "conversion_rate": 0.022,
                            "confidence": 0.95,
                            "last_updated": int(time.time()),
                        },
                    },
                ]
            )
        },
        "created_at": {"N": str(int(time.time()) - 86400)},  # 1 day ago
        "updated_at": {"N": str(int(time.time()))},
        "ttl": {"N": str(int(time.time()) + (30 * 24 * 3600))},  # 30 days from now
    }

    try:
        # Put item in DynamoDB
        response = dynamodb.put_item(TableName=table_name, Item=experiment_item)

        print("✅ Successfully created experiment: product-page-cta-test")
        print("📊 Experiment has 3 variants (A, B, C)")
        print("🎯 Current leader: Variant C (2.2% conversion rate)")
        print("📈 Total test impressions: 3,000")

        return True

    except Exception as e:
        print(f"❌ Failed to create experiment: {e}")
        return False


def verify_experiment():
    """Verify the experiment was created successfully."""

    dynamodb = boto3.client("dynamodb")
    environment = os.getenv("ENVIRONMENT", "dev")
    table_name = f"ab-testing-experiments-{environment}"

    try:
        response = dynamodb.get_item(
            TableName=table_name, Key={"experiment_id": {"S": "product-page-cta-test"}}
        )

        if "Item" in response:
            print(f"✅ Experiment verified in table: {table_name}")
            return True
        else:
            print(f"❌ Experiment not found in table: {table_name}")
            return False

    except Exception as e:
        print(f"❌ Failed to verify experiment: {e}")
        return False


if __name__ == "__main__":
    print("🚀 Creating sample A/B testing experiment...")

    if create_sample_experiment():
        print("\n🔍 Verifying experiment creation...")
        verify_experiment()

        print("\n📋 Experiment Details:")
        print("   ID: product-page-cta-test")
        print("   Purpose: Test CTA button variations")
        print("   Variants: 3 (Control, Emoji, Free Shipping)")
        print("   Status: Active")

        print("\n🎯 Usage:")
        print("   Frontend will call /api/v1/select-variant")
        print("   AI will analyze user context and select optimal variant")
        print("   User assignments stored in assignments table")
        print("   Events tracked in events table")
    else:
        print("\n❌ Failed to create experiment")
        sys.exit(1)
