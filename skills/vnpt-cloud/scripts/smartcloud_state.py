"""Inspect the local SmartCloud resource state."""

from __future__ import annotations

import argparse
import json

from smartcloud.state import load_state


def main() -> None:
    parser = argparse.ArgumentParser(description="Show locally tracked SmartCloud resources")
    parser.add_argument("--type", dest="resource_type", help="Filter by resource type, e.g. vlan or vm_order")
    args = parser.parse_args()

    state = load_state()
    resources = state["resources"]
    if args.resource_type:
        resources = [item for item in resources if item.get("resource_type") == args.resource_type]
    print(json.dumps({"schema_version": state["schema_version"], "resources": resources}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
