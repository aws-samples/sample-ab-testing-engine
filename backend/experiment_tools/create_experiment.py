#!/usr/bin/env python3
"""
Experiment Creation Script - CLI tool for creating A/B testing experiments.
This script provides an easy way to create experiments until a UI is built.
"""

import json
import sys
import argparse
from typing import Dict, Any, List
import uuid
from datetime import datetime

# Add current directory to path for imports
sys.path.append(".")

from models.experiment import (
    Experiment,
    Variant,
    ExperimentGoal,
    VariantTheme,
    MessagingTone,
)
from repositories.experiment_repository import ExperimentRepository


class ExperimentCreator:
    """Interactive experiment creation tool."""

    def __init__(self):
        self.repo = ExperimentRepository()

    def create_interactive(self):
        """Create experiment through interactive prompts."""
        print("Interactive Experiment Creator")
        print("=" * 50)

        # Basic experiment info
        name = input("Experiment Name: ").strip()
        if not name:
            print("ERROR: Experiment name is required!")
            return False

        description = input("Description: ").strip()
        if not description:
            print("ERROR: Description is required!")
            return False

        # Goal selection
        print("\nAvailable Goals:")
        goals = list(ExperimentGoal)
        for i, goal in enumerate(goals, 1):
            print(f"  {i}. {goal.value}")

        try:
            goal_choice = int(input("Select goal (number): ")) - 1
            goal = goals[goal_choice]
        except (ValueError, IndexError):
            print("ERROR: Invalid goal selection!")
            return False

        hypothesis = input("Hypothesis: ").strip()
        if not hypothesis:
            print("ERROR: Hypothesis is required!")
            return False

        target_audience = input("Target Audience (optional): ").strip() or None

        # Variants
        print("\nCreating Variants")
        print("You need at least 2 variants (Control + Test)")

        variants = []
        variant_count = 0

        while (
            len(variants) < 2 or input("\nAdd another variant? (y/n): ").lower() == "y"
        ):
            variant_count += 1
            variant_id = chr(64 + variant_count)  # A, B, C, etc.

            print(f"\n--- Variant {variant_id} ---")
            variant_name = input(f"Variant {variant_id} Name: ").strip()
            if not variant_name:
                print("ERROR: Variant name is required!")
                continue

            variant_desc = input(f"Variant {variant_id} Description: ").strip()
            if not variant_desc:
                print("ERROR: Variant description is required!")
                continue

            is_control = len(variants) == 0  # First variant is control
            if not is_control:
                is_control = (
                    input("Is this the control variant? (y/n): ").lower() == "y"
                )

            # Optional configuration
            config = {}
            if input("Add variant configuration? (y/n): ").lower() == "y":
                config = self._get_variant_config()

            variant = Variant(
                variant_id=variant_id,
                name=variant_name,
                description=variant_desc,
                is_control=is_control,
                config=config,
            )
            variants.append(variant)

            if len(variants) >= 10:  # Max variants
                print("Maximum 10 variants reached.")
                break

        # Traffic split (optional)
        traffic_split = {}
        if input("\nCustom traffic split? (y/n): ").lower() == "y":
            traffic_split = self._get_traffic_split(variants)

        # Create experiment
        experiment_id = f"exp-{uuid.uuid4().hex[:8]}"

        experiment = Experiment(
            experiment_id=experiment_id,
            name=name,
            description=description,
            goal=goal,
            hypothesis=hypothesis,
            target_audience=target_audience,
            variants=variants,
            traffic_split=traffic_split,
        )

        # Save to database
        print(f"\nSaving experiment: {experiment_id}")
        try:
            success = self.repo.create_experiment(experiment)
            if success:
                print("SUCCESS: Experiment created successfully!")
                print(f"Experiment ID: {experiment_id}")
                print(f"Goal: {goal.value}")
                print(f"Variants: {len(variants)}")
                print(f"Traffic Split: {experiment.traffic_split}")
                return True
            else:
                print("ERROR: Failed to save experiment to database")
                return False
        except Exception as e:
            print(f"ERROR: Error saving experiment: {e}")
            return False

    def create_from_json(self, json_file: str):
        """Create experiment from JSON file."""
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Generate experiment ID if not provided
            if "experiment_id" not in data:
                data["experiment_id"] = f"exp-{uuid.uuid4().hex[:8]}"

            # Parse goal
            if isinstance(data["goal"], str):
                data["goal"] = ExperimentGoal(data["goal"].lower())

            # Create variants
            variants = []
            for i, variant_data in enumerate(data["variants"]):
                variant = Variant(
                    variant_id=variant_data.get("variant_id", chr(65 + i)),
                    name=variant_data["name"],
                    description=variant_data["description"],
                    is_control=variant_data.get("is_control", i == 0),
                    config=variant_data.get("config", {}),
                )
                variants.append(variant)

            data["variants"] = variants

            # Create experiment
            experiment = Experiment(**data)

            # Save to database
            success = self.repo.create_experiment(experiment)
            if success:
                print(
                    f"SUCCESS: Experiment created from JSON: {experiment.experiment_id}"
                )
                return True
            else:
                print("ERROR: Failed to save experiment")
                return False

        except Exception as e:
            print(f"ERROR: Error creating experiment from JSON: {e}")
            return False

    def create_quick_test(self, name: str, description: str):
        """Create a quick test experiment with default settings."""
        experiment_id = f"exp-{uuid.uuid4().hex[:8]}"

        variants = [
            Variant(
                variant_id="A",
                name="Control",
                description="Control variant",
                is_control=True,
            ),
            Variant(variant_id="B", name="Test", description="Test variant"),
        ]

        experiment = Experiment(
            experiment_id=experiment_id,
            name=name,
            description=description,
            goal=ExperimentGoal.INCREASE_CONVERSIONS,
            hypothesis="Test variant will perform better than control",
            variants=variants,
        )

        try:
            success = self.repo.create_experiment(experiment)
            if success:
                print(f"SUCCESS: Quick test experiment created: {experiment_id}")
                return True
            else:
                print("ERROR: Failed to create experiment")
                return False
        except Exception as e:
            print(f"ERROR: {e}")
            return False

    def list_experiments(self):
        """List all experiments."""
        try:
            experiments = self.repo.list_experiments(limit=50)

            if not experiments:
                print("No experiments found")
                return

            print(f"Found {len(experiments)} experiments:")
            print("-" * 80)

            for exp in experiments:
                status_emoji = {
                    "draft": "📝",
                    "active": "🟢",
                    "paused": "⏸️",
                    "completed": "✅",
                }.get(exp.status.value, "❓")

                created_date = datetime.fromtimestamp(exp.created_at).strftime(
                    "%Y-%m-%d %H:%M"
                )

                print(f"{status_emoji} {exp.experiment_id}")
                print(f"   Name: {exp.name}")
                print(f"   Goal: {exp.goal.value}")
                print(f"   Status: {exp.status.value}")
                print(f"   Variants: {len(exp.variants)}")
                print(f"   Created: {created_date}")
                print()

        except Exception as e:
            print(f"ERROR: Error listing experiments: {e}")

    def get_experiment(self, experiment_id: str):
        """Get and display experiment details."""
        try:
            experiment = self.repo.get_experiment(experiment_id)
            if not experiment:
                print(f"ERROR: Experiment not found: {experiment_id}")
                return

            print(f"Experiment Details: {experiment_id}")
            print("=" * 50)
            print(f"Name: {experiment.name}")
            print(f"Description: {experiment.description}")
            print(f"Goal: {experiment.goal.value}")
            print(f"Status: {experiment.status.value}")
            print(f"Hypothesis: {experiment.hypothesis}")
            if experiment.target_audience:
                print(f"Target Audience: {experiment.target_audience}")

            print(f"\nVariants ({len(experiment.variants)}):")
            for variant in experiment.variants:
                control_marker = " (CONTROL)" if variant.is_control else ""
                print(f"  {variant.variant_id}: {variant.name}{control_marker}")
                print(f"    Description: {variant.description}")
                if variant.config:
                    print(f"    Config: {variant.config}")

            print(f"\nTraffic Split: {experiment.traffic_split}")

            created_date = datetime.fromtimestamp(experiment.created_at).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            updated_date = datetime.fromtimestamp(experiment.updated_at).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            print(f"\nCreated: {created_date}")
            print(f"Updated: {updated_date}")

        except Exception as e:
            print(f"ERROR: Error getting experiment: {e}")

    def _get_variant_config(self) -> Dict[str, Any]:
        """Get variant configuration interactively."""
        config = {}

        # Style theme
        print("\nStyle Themes:")
        themes = list(VariantTheme)
        for i, theme in enumerate(themes, 1):
            print(f"  {i}. {theme.value}")

        try:
            theme_choice = int(input("Select style theme (number, or 0 to skip): "))
            if theme_choice > 0:
                config["style_theme"] = themes[theme_choice - 1].value
        except (ValueError, IndexError):
            pass

        # Messaging tone
        print("\nMessaging Tones:")
        tones = list(MessagingTone)
        for i, tone in enumerate(tones, 1):
            print(f"  {i}. {tone.value}")

        try:
            tone_choice = int(input("Select messaging tone (number, or 0 to skip): "))
            if tone_choice > 0:
                config["messaging_tone"] = tones[tone_choice - 1].value
        except (ValueError, IndexError):
            pass

        # Custom text
        cta_text = input("Custom CTA text (optional): ").strip()
        if cta_text:
            config["cta_text"] = cta_text

        headline = input("Custom headline (optional): ").strip()
        if headline:
            config["headline"] = headline

        return config

    def _get_traffic_split(self, variants: List[Variant]) -> Dict[str, float]:
        """Get traffic split configuration."""
        traffic_split = {}
        remaining = 1.0

        for i, variant in enumerate(variants):
            if i == len(variants) - 1:  # Last variant gets remaining traffic
                traffic_split[variant.variant_id] = remaining
                print(f"Variant {variant.variant_id}: {remaining:.2f} (remaining)")
            else:
                while True:
                    try:
                        split = float(
                            input(
                                f"Traffic % for Variant {variant.variant_id} (0.0-{remaining:.2f}): "
                            )
                        )
                        if 0.0 <= split <= remaining:
                            traffic_split[variant.variant_id] = split
                            remaining -= split
                            break
                        else:
                            print(
                                f"Invalid split. Must be between 0.0 and {remaining:.2f}"
                            )
                    except ValueError:
                        print("Invalid number. Please enter a decimal (e.g., 0.5)")

        return traffic_split


def create_sample_json_files():
    """Create sample JSON files for reference."""

    # Simple experiment
    simple_experiment = {
        "name": "CTA Color Test",
        "description": "Test different CTA button colors for conversion optimization",
        "goal": "increase_conversions",
        "hypothesis": "Red CTA buttons will outperform blue buttons by 10%",
        "target_audience": "All website visitors",
        "variants": [
            {
                "variant_id": "A",
                "name": "Control Blue",
                "description": "Standard blue CTA button",
                "is_control": True,
                "config": {"style_theme": "minimal", "messaging_tone": "neutral"},
            },
            {
                "variant_id": "B",
                "name": "Test Red",
                "description": "Red CTA button for urgency",
                "config": {
                    "style_theme": "bold",
                    "messaging_tone": "urgent",
                    "cta_text": "Buy Now - Limited Time!",
                },
            },
        ],
        "traffic_split": {"A": 0.5, "B": 0.5},
    }

    # Complex experiment
    complex_experiment = {
        "name": "Holiday Messaging Campaign",
        "description": "Multi-variant test for holiday season messaging optimization",
        "goal": "increase_conversions",
        "hypothesis": "Holiday-themed messaging with urgency will increase conversions by 20%",
        "target_audience": "Holiday shoppers aged 25-45",
        "variants": [
            {
                "variant_id": "A",
                "name": "Control Standard",
                "description": "Standard messaging without holiday theme",
                "is_control": True,
            },
            {
                "variant_id": "B",
                "name": "Holiday Friendly",
                "description": "Friendly holiday messaging",
                "config": {
                    "style_theme": "friendly",
                    "messaging_tone": "friendly",
                    "cta_text": "Get Your Holiday Gift! 🎁",
                    "headline": "Perfect Holiday Gifts for Everyone",
                },
            },
            {
                "variant_id": "C",
                "name": "Holiday Urgent",
                "description": "Urgent holiday messaging with scarcity",
                "config": {
                    "style_theme": "urgent",
                    "messaging_tone": "urgent",
                    "cta_text": "Last Chance for Holiday Delivery!",
                    "headline": "Only 2 Days Left for Holiday Shipping!",
                },
            },
        ],
        "traffic_split": {"A": 0.4, "B": 0.3, "C": 0.3},
    }

    # Save sample files
    with open("sample_simple_experiment.json", "w", encoding="utf-8") as f:
        json.dump(simple_experiment, f, indent=2)

    with open("sample_complex_experiment.json", "w", encoding="utf-8") as f:
        json.dump(complex_experiment, f, indent=2)

    print("SUCCESS: Sample JSON files created:")
    print("  - sample_simple_experiment.json")
    print("  - sample_complex_experiment.json")


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(description="A/B Testing Experiment Creator")
    parser.add_argument(
        "command",
        choices=["interactive", "json", "quick", "list", "get", "samples"],
        help="Command to execute",
    )
    parser.add_argument("--file", "-f", help="JSON file for json command")
    parser.add_argument("--name", "-n", help="Experiment name for quick command")
    parser.add_argument(
        "--description", "-d", help="Experiment description for quick command"
    )
    parser.add_argument("--id", help="Experiment ID for get command")

    args = parser.parse_args()

    creator = ExperimentCreator()

    if args.command == "interactive":
        creator.create_interactive()

    elif args.command == "json":
        if not args.file:
            print("ERROR: JSON file required. Use --file or -f")
            sys.exit(1)
        creator.create_from_json(args.file)

    elif args.command == "quick":
        if not args.name or not args.description:
            print("ERROR: Name and description required. Use --name and --description")
            sys.exit(1)
        creator.create_quick_test(args.name, args.description)

    elif args.command == "list":
        creator.list_experiments()

    elif args.command == "get":
        if not args.id:
            print("ERROR: Experiment ID required. Use --id")
            sys.exit(1)
        creator.get_experiment(args.id)

    elif args.command == "samples":
        create_sample_json_files()


if __name__ == "__main__":
    main()
