"""CLI for creating or deleting one SmartCloud security-group rule."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from smartcloud.client import SmartCloudAPIError, SmartCloudClient
from smartcloud.config import get_config
from smartcloud.security_group_rules import (
    create_rule,
    delete_rule,
    find_matching_rule,
    find_rules,
    list_group_rules,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage SmartCloud security-group rules")
    commands = parser.add_subparsers(dest="command", required=True)

    create_parser = commands.add_parser("create", help="Create one rule from a JSON file")
    create_parser.add_argument("payload", type=Path, help="Path to the rule JSON payload")
    create_parser.add_argument(
        "--security-group-id",
        help="Override securityGroupId from the JSON payload",
    )

    batch_parser = commands.add_parser(
        "create-batch",
        help="Create each rule in a JSON manifest sequentially",
    )
    batch_parser.add_argument("manifest", type=Path, help="JSON object containing a rules array")
    batch_parser.add_argument("--security-group-id", required=True, help="Target security-group ID")

    delete_parser = commands.add_parser("delete", help="Delete one rule by rule ID")
    delete_parser.add_argument("rule_id", help="Exact rule ID shown by SmartCloud")

    find_parser = commands.add_parser("find", help="Find rules without changing cloud state")
    find_parser.add_argument("group_name", help="Exact security-group name")
    find_parser.add_argument("protocol", help="Protocol, such as udp or tcp")
    find_parser.add_argument("port", type=int, help="Exact port")
    find_parser.add_argument("remote_ip", help="Exact source CIDR, such as 58.186.80.88/32")

    args = parser.parse_args()
    client = SmartCloudClient(get_config())

    if args.command == "create":
        with args.payload.open(encoding="utf-8") as file:
            payload = json.load(file)
        if args.security_group_id:
            payload["securityGroupId"] = args.security_group_id
        group_id = str(payload.get("securityGroupId") or "")
        if not group_id:
            parser.error("Set securityGroupId in the payload or pass --security-group-id")
        existing_rules = list_group_rules(client, group_id)
        existing = find_matching_rule(existing_rules, payload)
        if existing:
            result = {"status": "already_exists", "rule": existing}
        else:
            try:
                result = create_rule(client, payload)
            except SmartCloudAPIError as error:
                if "SGRuleExist" not in str(error):
                    raise
                existing_rules = list_group_rules(client, group_id)
                existing = find_matching_rule(existing_rules, payload)
                if not existing:
                    raise
                result = {"status": "already_exists", "rule": existing}
    elif args.command == "create-batch":
        with args.manifest.open(encoding="utf-8") as file:
            manifest = json.load(file)
        rules = manifest.get("rules") if isinstance(manifest, dict) else None
        if not isinstance(rules, list) or not rules:
            parser.error("The manifest must contain a non-empty 'rules' array")

        results = []
        existing_rules = list_group_rules(client, args.security_group_id)
        for index, rule in enumerate(rules, start=1):
            if not isinstance(rule, dict):
                parser.error(f"Rule {index} in the manifest must be a JSON object")
            payload = dict(rule)
            payload["securityGroupId"] = args.security_group_id
            existing = find_matching_rule(existing_rules, payload)
            if existing:
                results.append({"status": "already_exists", "rule": existing})
                continue
            try:
                result = create_rule(client, payload)
            except SmartCloudAPIError as error:
                if "SGRuleExist" in str(error):
                    existing_rules = list_group_rules(client, args.security_group_id)
                    existing = find_matching_rule(existing_rules, payload)
                    if existing:
                        results.append({"status": "already_exists", "rule": existing})
                        continue
                print(
                    json.dumps(
                        {
                            "completed_count": len(results),
                            "completed_rules": results,
                            "failed_rule_number": index,
                            "error": str(error),
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                raise SystemExit(1) from None
            results.append(result)
            existing_rules.append(payload)
        result = {
            "created_count": sum(item.get("status") != "already_exists" for item in results),
            "already_existed_count": sum(item.get("status") == "already_exists" for item in results),
            "results": results,
        }
    elif args.command == "delete":
        result = delete_rule(client, args.rule_id)
    else:
        result = find_rules(
            client,
            group_name=args.group_name,
            protocol=args.protocol,
            port=args.port,
            remote_ip=args.remote_ip,
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
