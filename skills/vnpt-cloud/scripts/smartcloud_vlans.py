"""Command-line interface for SmartCloud VLAN networks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from smartcloud.client import SmartCloudClient
from smartcloud.config import get_config
from smartcloud.state import record_created_resource
from smartcloud.vlans import create_vlan_network, list_vlan_networks


def main() -> None:
    parser = argparse.ArgumentParser(description="Query SmartCloud VLAN networks")
    commands = parser.add_subparsers(dest="command")

    list_parser = commands.add_parser("list", help="List VLAN networks")
    list_parser.add_argument("--page-size", type=int, default=10)
    list_parser.add_argument("--page-number", type=int, default=1)

    create_parser = commands.add_parser("create", help="Create a VLAN network from a JSON payload")
    create_parser.add_argument("payload", type=Path, help="Path to the VLAN JSON payload")
    args = parser.parse_args()

    client = SmartCloudClient(get_config())
    if args.command == "create":
        with args.payload.open(encoding="utf-8") as file:
            payload = json.load(file)
        result = create_vlan_network(client, payload)
        record_created_resource(client, "vlan", result, request_payload=payload)
    else:
        page_size = args.page_size if args.command == "list" else 10
        page_number = args.page_number if args.command == "list" else 1
        result = list_vlan_networks(client, page_size=page_size, page_number=page_number)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
