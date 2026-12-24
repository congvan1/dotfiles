"""Command-line interface for SmartCloud security groups."""

from __future__ import annotations

import json
import argparse
from smartcloud.client import SmartCloudClient
from smartcloud.config import get_config
from smartcloud.state import mark_resource_deleted, record_created_resource
from smartcloud.security_groups import (
    create_security_group,
    delete_security_group,
    list_security_groups,
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage SmartCloud security groups")
    parser.add_argument("name", nargs="?", help="List only the group with this exact name")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--create", metavar="NAME", help="Create a security group")
    action.add_argument("--delete", metavar="NAME", help="Delete the exact matching security-group name")
    parser.add_argument("--description", default="", help="Description for a new group")
    args = parser.parse_args()
    client = SmartCloudClient(get_config())

    if args.create or args.delete:
        if args.name:
            parser.error("Do not pass the optional list name together with --create or --delete")
        if args.create:
            result = create_security_group(
                client,
                name=args.create,
                description=args.description,
            )
            record_created_resource(
                client,
                "security_group",
                result,
                request_payload={"name": args.create, "description": args.description},
            )
        else:
            if args.description:
                parser.error("--description can only be used with --create")
            result = delete_security_group(client, name=args.delete)
            mark_resource_deleted("security_group", args.delete)
    else:
        if args.description:
            parser.error("--description can only be used with --create")
        result = list_security_groups(client)
        if args.name:
            result = [group for group in result if group.get("name") == args.name]

    print(json.dumps(result, ensure_ascii=False, indent=2))
