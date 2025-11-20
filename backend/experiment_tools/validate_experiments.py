#!/usr/bin/env python3
"""
Experiment Validation Script
Validate experiment configurations and check for common issues.
"""

import sys
import json
from pathlib import Path
from typing import List, Dict, Any

# Add current directory to path for imports
sys.path.append(".")

from models.experiment import (
    ExperimentGoal,
    VariantTheme,
    MessagingTone,
)
from repositories.experiment_repository import ExperimentRepository


class ExperimentValidator:
    """Validate experiments and configurations."""

    def __init__(self):
        self.repo = ExperimentRepository()

    def validate_json_file(self, json_file: str) -> Dict[str, Any]:
        """Validate an experiment JSON file."""

        result = {"valid": False, "errors": [], "warnings": [], "file": json_file}

        try:
            # Load JSON
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Basic structure validation
            required_fields = ["name", "description", "goal", "hypothesis", "variants"]
            for field in required_fields:
                if field not in data:
                    result["errors"].append(f"Missing required field: {field}")

            if result["errors"]:
                return result

            # Validate goal
            try:
                ExperimentGoal(data["goal"].lower())
            except ValueError:
                result["errors"].append(f"Invalid goal: {data['goal']}")

            # Validate variants
            if not isinstance(data["variants"], list):
                result["errors"].append("Variants must be a list")
            elif len(data["variants"]) < 2:
                result["errors"].append("At least 2 variants required")
            elif len(data["variants"]) > 10:
                result["errors"].append("Maximum 10 variants allowed")
            else:
                # Validate each variant
                variant_ids = []
                control_count = 0

                for i, variant in enumerate(data["variants"]):
                    # Required variant fields
                    variant_required = ["name", "description"]
                    for field in variant_required:
                        if field not in variant:
                            result["errors"].append(f"Variant {i+1}: Missing {field}")

                    # Check variant ID uniqueness
                    variant_id = variant.get("variant_id", chr(65 + i))
                    if variant_id in variant_ids:
                        result["errors"].append(f"Duplicate variant ID: {variant_id}")
                    variant_ids.append(variant_id)

                    # Count control variants
                    if variant.get("is_control", i == 0):
                        control_count += 1

                    # Validate config if present
                    config = variant.get("config", {})
                    if config:
                        self._validate_variant_config(
                            config, result, f"Variant {variant_id}"
                        )

                # Check control variant count
                if control_count == 0:
                    result["warnings"].append(
                        "No control variant specified (first variant will be used)"
                    )
                elif control_count > 1:
                    result["errors"].append("Only one control variant allowed")

            # Validate traffic split if present
            if "traffic_split" in data:
                self._validate_traffic_split(data["traffic_split"], variant_ids, result)

            # Check for common issues
            self._check_common_issues(data, result)

            # If no errors, it's valid
            if not result["errors"]:
                result["valid"] = True

        except json.JSONDecodeError as e:
            result["errors"].append(f"Invalid JSON: {e}")
        except Exception as e:
            result["errors"].append(f"Validation error: {e}")

        return result

    def _validate_variant_config(
        self, config: Dict[str, Any], result: Dict[str, Any], prefix: str
    ):
        """Validate variant configuration."""

        # Validate style theme
        if "style_theme" in config:
            try:
                VariantTheme(config["style_theme"])
            except ValueError:
                result["errors"].append(
                    f"{prefix}: Invalid style_theme '{config['style_theme']}'"
                )

        # Validate messaging tone
        if "messaging_tone" in config:
            try:
                MessagingTone(config["messaging_tone"])
            except ValueError:
                result["errors"].append(
                    f"{prefix}: Invalid messaging_tone '{config['messaging_tone']}'"
                )

        # Check text length limits
        if "cta_text" in config and len(config["cta_text"]) > 100:
            result["warnings"].append(
                f"{prefix}: CTA text is very long ({len(config['cta_text'])} chars)"
            )

        if "headline" in config and len(config["headline"]) > 200:
            result["warnings"].append(
                f"{prefix}: Headline is very long ({len(config['headline'])} chars)"
            )

    def _validate_traffic_split(
        self,
        traffic_split: Dict[str, float],
        variant_ids: List[str],
        result: Dict[str, Any],
    ):
        """Validate traffic split configuration."""

        # Check all variants have splits
        for variant_id in variant_ids:
            if variant_id not in traffic_split:
                result["errors"].append(
                    f"Traffic split missing for variant {variant_id}"
                )

        # Check splits sum to 1.0
        total = sum(traffic_split.values())
        if abs(total - 1.0) > 0.01:
            result["errors"].append(
                f"Traffic splits must sum to 1.0 (current: {total:.3f})"
            )

        # Check individual splits are valid
        for variant_id, split in traffic_split.items():
            if not 0.0 <= split <= 1.0:
                result["errors"].append(
                    f"Invalid traffic split for {variant_id}: {split}"
                )

    def _check_common_issues(self, data: Dict[str, Any], result: Dict[str, Any]):
        """Check for common experiment issues."""

        # Check name length
        if len(data["name"]) > 200:
            result["warnings"].append("Experiment name is very long")

        # Check description length
        if len(data["description"]) > 1000:
            result["warnings"].append("Description is very long")

        # Check hypothesis quality
        hypothesis = data["hypothesis"].lower()
        if "will" not in hypothesis and "should" not in hypothesis:
            result["warnings"].append(
                "Hypothesis should include prediction (will/should)"
            )

        if not any(char.isdigit() for char in hypothesis):
            result["warnings"].append(
                "Consider adding specific metrics to hypothesis (e.g., '15% increase')"
            )

        # Check variant naming
        variant_names = [v["name"] for v in data["variants"]]
        if len(set(variant_names)) != len(variant_names):
            result["warnings"].append("Variant names should be unique")

        # Check for test vs control naming
        has_control_name = any("control" in name.lower() for name in variant_names)
        if not has_control_name:
            result["warnings"].append(
                "Consider naming one variant 'Control' for clarity"
            )

    def validate_existing_experiments(self):
        """Validate all existing experiments in the database."""

        try:
            experiments = self.repo.list_experiments(limit=100)

            if not experiments:
                print("📭 No experiments found in database")
                return

            print(f"🔍 Validating {len(experiments)} existing experiments")
            print("=" * 60)

            valid_count = 0
            invalid_count = 0

            for exp in experiments:
                print(f"\n📋 {exp.experiment_id}: {exp.name}")

                # Basic validation
                issues = []

                # Check required fields
                if not exp.name or not exp.description or not exp.hypothesis:
                    issues.append("Missing required text fields")

                # Check variants
                if len(exp.variants) < 2:
                    issues.append("Less than 2 variants")

                control_count = sum(1 for v in exp.variants if v.is_control)
                if control_count != 1:
                    issues.append(
                        f"Should have exactly 1 control variant (has {control_count})"
                    )

                # Check traffic split
                if exp.traffic_split:
                    total_split = sum(exp.traffic_split.values())
                    if abs(total_split - 1.0) > 0.01:
                        issues.append(
                            f"Traffic split doesn't sum to 1.0 ({total_split:.3f})"
                        )

                # Report results
                if issues:
                    invalid_count += 1
                    print("   ❌ Issues found:")
                    for issue in issues:
                        print(f"      - {issue}")
                else:
                    valid_count += 1
                    print("   ✅ Valid")

            print("\n" + "=" * 60)
            print("📊 Validation Results:")
            print(f"✅ Valid: {valid_count}")
            print(f"❌ Invalid: {invalid_count}")
            print(f"📋 Total: {len(experiments)}")

        except Exception as e:
            print(f"❌ Error validating experiments: {e}")

    def validate_directory(self, directory: str):
        """Validate all JSON files in a directory."""

        directory_path = Path(directory)

        if not directory_path.exists():
            print(f"❌ Directory not found: {directory}")
            return

        json_files = list(directory_path.glob("*.json"))

        if not json_files:
            print(f"📭 No JSON files found in {directory}")
            return

        print(f"🔍 Validating {len(json_files)} JSON files in {directory}")
        print("=" * 60)

        valid_count = 0
        invalid_count = 0

        for json_file in json_files:
            result = self.validate_json_file(str(json_file))

            print(f"\n📄 {json_file.name}")

            if result["valid"]:
                valid_count += 1
                print("   ✅ Valid")

                if result["warnings"]:
                    print("   ⚠️  Warnings:")
                    for warning in result["warnings"]:
                        print(f"      - {warning}")
            else:
                invalid_count += 1
                print("   ❌ Invalid")

                for error in result["errors"]:
                    print(f"      - {error}")

                if result["warnings"]:
                    print("   ⚠️  Warnings:")
                    for warning in result["warnings"]:
                        print(f"      - {warning}")

        print("\n" + "=" * 60)
        print("📊 Validation Results:")
        print(f"✅ Valid: {valid_count}")
        print(f"❌ Invalid: {invalid_count}")
        print(f"📋 Total: {len(json_files)}")


def main():
    """Main validation interface."""

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python validate_experiments.py file <json_file>")
        print("  python validate_experiments.py directory <path>")
        print("  python validate_experiments.py database")
        sys.exit(1)

    validator = ExperimentValidator()
    command = sys.argv[1]

    if command == "file":
        if len(sys.argv) < 3:
            print("❌ JSON file path required")
            sys.exit(1)

        result = validator.validate_json_file(sys.argv[2])

        print(f"🔍 Validating: {result['file']}")
        print("=" * 50)

        if result["valid"]:
            print("✅ Valid experiment configuration")
        else:
            print("❌ Invalid experiment configuration")
            print("\nErrors:")
            for error in result["errors"]:
                print(f"  - {error}")

        if result["warnings"]:
            print("\nWarnings:")
            for warning in result["warnings"]:
                print(f"  - {warning}")

    elif command == "directory":
        if len(sys.argv) < 3:
            print("❌ Directory path required")
            sys.exit(1)
        validator.validate_directory(sys.argv[2])

    elif command == "database":
        validator.validate_existing_experiments()

    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: file, directory, database")
        sys.exit(1)


if __name__ == "__main__":
    main()
