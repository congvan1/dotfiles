"""Command-line interface for SmartCloud VM instance operations."""

from __future__ import annotations

import argparse
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import webbrowser

from smartcloud.client import SmartCloudClient
from smartcloud.config import get_config
from smartcloud.orders import create_order_after_validation, validate_order
from smartcloud.state import record_created_resource
from smartcloud.instances import (
    list_customer_images,
    list_marketplace_images,
    list_vlan_networks,
    image_record_id,
    attach_vlan_interface,
    public_ip_record_id,
    response_records,
    search_public_ips,
    vlan_record_id,
    get_instance_ports,
    add_security_group_to_instance_ports,
    list_instances,
    change_instance_password,
    delete_instance,
    get_instance_by_id,
    get_allowed_address_pairs,
    update_allowed_address_pairs,
    get_instance_console,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Query SmartCloud VM instances")
    commands = parser.add_subparsers(dest="command", required=True)

    vlan_parser = commands.add_parser(
        "vlan-networks",
        help="List VLAN networks associated with VM instances",
    )
    vlan_parser.add_argument("--vlan-name", default="", help="Filter by VLAN name")
    vlan_parser.add_argument("--page-size", type=int, default=9999)
    vlan_parser.add_argument("--page-number", type=int, default=0)

    ip_parser = commands.add_parser(
        "search-public-ips",
        help="Search public IP allocations associated with VM instances",
    )
    ip_parser.add_argument("--customer-id", help="Defaults to SMARTCLOUD_USER_ID")
    ip_parser.add_argument("--ip-address", default="", help="Filter by exact IP address")
    ip_parser.add_argument("--page-size", type=int, default=9999)
    ip_parser.add_argument("--current-page", type=int, default=1)
    ip_parser.add_argument("--no-check-state", dest="check_state", action="store_false")
    ip_parser.set_defaults(check_state=True)

    marketplace_parser = commands.add_parser(
        "marketplace-images",
        help="List VM images from the marketplace",
    )
    marketplace_parser.add_argument("--page", type=int, default=1)
    marketplace_parser.add_argument("--page-size", type=int, default=999)

    customer_images_parser = commands.add_parser(
        "customer-images",
        help="List customer-provided VM images, such as pfSense images",
    )
    customer_images_parser.add_argument("--service-type", type=int, default=1)

    resize_parser = commands.add_parser(
        "resize-instance",
        help="Validate a VM resize order and optionally submit it",
    )
    resize_parser.add_argument("payload", type=Path, help="JSON resize order payload")
    resize_parser.add_argument("--submit", action="store_true", help="Submit after validation")

    create_parser = commands.add_parser(
        "create-instance",
        help="Validate an instance order, then submit it to create the VM",
    )
    create_parser.add_argument("payload", type=Path, help="JSON file containing the order payload")
    ip_selection = create_parser.add_mutually_exclusive_group()
    ip_selection.add_argument(
        "--choose-public-ip",
        action="store_true",
        help="Choose a public IP with fzf; by default the first result is used",
    )
    create_parser.add_argument(
        "--choose-image",
        "--choose-marketplace-image",
        dest="choose_marketplace_image",
        action="store_true",
        help="Choose from marketplace and customer images with fzf (for example Ubuntu or pfSense)",
    )
    create_parser.add_argument(
        "--private-network",
        action="store_true",
        help="Attach the first VLAN network returned by SmartCloud",
    )
    create_parser.add_argument(
        "--choose-vlan",
        action="store_true",
        help="Choose a VLAN with fzf (also enables private networking)",
    )

    image_parser = commands.add_parser(
        "select-image",
        help="Choose from marketplace and customer images, then save the image ID into an order JSON",
    )
    image_parser.add_argument("payload", type=Path, help="Order JSON file to update")

    attach_parser = commands.add_parser(
        "attach-vlan",
        help="Validate a private IP, then attach a VLAN interface to a VM",
    )
    attach_parser.add_argument("instance_id", type=int, help="SmartCloud VM ID")
    attach_parser.add_argument("--network-id", required=True, help="VLAN cloudId")
    attach_parser.add_argument("--cidr", action="append", required=True, help="VLAN subnet CIDR; repeat if needed")
    attach_parser.add_argument("--ip-address", required=True, help="Private IP to attach")
    attach_parser.add_argument("--port-id", help="Existing port ID, if required")

    ports_parser = commands.add_parser(
        "instance-ports",
        help="Show the ports/interfaces attached to a VM",
    )
    ports_parser.add_argument("instance_id", help="SmartCloud VM ID")

    console_parser = commands.add_parser(
        "instance-console",
        help="Request a VM console session; use --open to open its URL in a browser",
    )
    console_parser.add_argument("instance_id", type=int, help="SmartCloud VM ID")
    console_parser.add_argument(
        "--open",
        dest="open_console",
        action="store_true",
        help="Open the returned HTTP(S) console URL without printing its ticket",
    )

    pairs_parser = commands.add_parser(
        "allow-address-pairs",
        help="Get, add, or remove allowed address pairs on a VM port",
    )
    pairs_commands = pairs_parser.add_subparsers(dest="pairs_action", required=True)

    pairs_get_parser = pairs_commands.add_parser(
        "get", help="List allowed address pairs for a port"
    )
    pairs_get_parser.add_argument("port_id", help="VM port UUID")
    pairs_get_parser.add_argument("--page-size", type=int, default=10)
    pairs_get_parser.add_argument("--current-page", type=int, default=1)

    for operation in ("add", "delete"):
        pairs_change_parser = pairs_commands.add_parser(
            operation,
            help=("Create allowed address pairs" if operation == "add" else "Delete allowed address pairs"),
        )
        pairs_change_parser.add_argument("port_id", help="VM port UUID")
        pairs_change_parser.add_argument(
            "--ip-address",
            action="append",
            required=True,
            help="IP address or CIDR; repeat for multiple pairs",
        )
        pairs_change_parser.add_argument(
            "--mac-address",
            default="",
            help="MAC for the pairs; blank lets the cloud use the port MAC",
        )

    delete_parser = commands.add_parser(
        "delete-instance",
        help="Delete one VM without requesting attached volume or IP deletion",
    )
    delete_parser.add_argument("instance_id", type=int, help="SmartCloud VM ID")
    delete_parser.add_argument("--confirm-id", type=int, required=True, help="Repeat the same VM ID")

    password_parser = commands.add_parser(
        "change-password",
        help="Change a VM password (entered privately, not stored in shell history)",
    )
    password_parser.add_argument("instance_id", type=int, help="SmartCloud VM ID")

    sg_parser = commands.add_parser(
        "add-security-group-to-instance",
        help="Add SGs to every VM port while preserving each port's current SGs",
    )
    sg_parser.add_argument("instance_id", help="SmartCloud VM ID")
    sg_parser.add_argument(
        "security_group_ids",
        nargs="+",
        help="One or more security-group UUIDs to add",
    )
    sg_parser.add_argument(
        "--apply",
        action="store_true",
        help="Send PUT updates; without this flag, only print the proposed changes",
    )

    instances_parser = commands.add_parser(
        "list-instances",
        help="List live VMs in the configured project and region",
    )
    instances_parser.add_argument("--page-number", type=int, default=1)
    instances_parser.add_argument("--page-size", type=int, default=10)
    instance_lookup = instances_parser.add_mutually_exclusive_group()
    instance_lookup.add_argument(
        "--search-value",
        default="",
        help="Search the VM list by name or another value supported by SmartCloud",
    )
    instance_lookup.add_argument(
        "--instance-id",
        type=int,
        help="Fetch one VM directly by its SmartCloud instance ID",
    )
    instances_parser.add_argument("--status", default="")

    args = parser.parse_args()
    client = SmartCloudClient(get_config())
    if args.command == "vlan-networks":
        result = list_vlan_networks(
            client,
            vlan_name=args.vlan_name,
            page_size=args.page_size,
            page_number=args.page_number,
        )
    elif args.command == "search-public-ips":
        result = search_public_ips(
            client,
            customer_id=args.customer_id,
            ip_address=args.ip_address,
            page_size=args.page_size,
            current_page=args.current_page,
            check_state=args.check_state,
        )
    elif args.command == "marketplace-images":
        result = list_marketplace_images(
            client,
            page=args.page,
            page_size=args.page_size,
        )
    elif args.command == "customer-images":
        result = list_customer_images(client, service_type=args.service_type)
    elif args.command == "select-image":
        with args.payload.open(encoding="utf-8") as file:
            payload = json.load(file)
        image_record = _choose_catalog_image(client)
        _set_payload_image(payload, image_record)
        args.payload.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = {
            "updated_file": str(args.payload),
            "image": _image_label(image_record),
        }
    elif args.command == "attach-vlan":
        validation, attachment = attach_vlan_interface(
            client,
            instance_id=args.instance_id,
            network_id=args.network_id,
            ip_address=args.ip_address,
            list_cidr=args.cidr,
            port_id=args.port_id,
        )
        state_record = record_created_resource(
            client,
            "instance_vlan_attachment",
            {"validation": validation, "attachment": attachment},
            request_payload={
                "name": f"instance-{args.instance_id}:{args.ip_address}",
                "instance_id": args.instance_id,
                "network_id": args.network_id,
                "ip_address": args.ip_address,
                "cidrs": args.cidr,
                "port_id": args.port_id,
            },
        )
        result = {
            "validation": _redact(validation),
            "attachment": _redact(attachment),
            "state_record": {
                "resource_type": state_record["resource_type"],
                "resource_id": state_record["resource_id"],
                "name": state_record["name"],
            },
        }
    elif args.command == "instance-ports":
        result = get_instance_ports(client, instance_id=args.instance_id)
    elif args.command == "instance-console":
        response = get_instance_console(client, instance_id=args.instance_id)
        console_url = _find_console_url(response)
        if args.open_console:
            if not console_url:
                parser.error("SmartCloud response did not include a browser console URL")
            opened = webbrowser.open(console_url, new=2)
            result = {"instanceId": args.instance_id, "opened": bool(opened)}
        else:
            result = _redact_console_response(response)
    elif args.command == "allow-address-pairs":
        if args.pairs_action == "get":
            result = get_allowed_address_pairs(
                client,
                port_id=args.port_id,
                page_size=args.page_size,
                current_page=args.current_page,
            )
        else:
            result = update_allowed_address_pairs(
                client,
                port_id=args.port_id,
                ip_addresses=args.ip_address,
                mac_address=args.mac_address,
                delete=args.pairs_action == "delete",
            )
    elif args.command == "delete-instance":
        if args.instance_id < 1 or args.confirm_id != args.instance_id:
            parser.error("--confirm-id must match the positive instance ID")
        response = delete_instance(client, instance_id=args.instance_id)
        result = {"instanceId": args.instance_id, "response": _redact(response)}
    elif args.command == "change-password":
        new_password = getpass.getpass("Mật khẩu mới (nhập ẩn): ")
        confirmation = getpass.getpass("Nhập lại mật khẩu mới: ")
        if not new_password:
            parser.error("Mật khẩu mới không được để trống")
        if new_password != confirmation:
            parser.error("Hai lần nhập mật khẩu không khớp")
        response = change_instance_password(
            client,
            instance_id=args.instance_id,
            new_password=new_password,
        )
        result = {"instanceId": args.instance_id, "response": _redact(response)}
    elif args.command == "add-security-group-to-instance":
        result = add_security_group_to_instance_ports(
            client,
            instance_id=args.instance_id,
            security_group_ids=args.security_group_ids,
            apply=args.apply,
        )
    elif args.command == "resize-instance":
        payload = json.loads(args.payload.read_text())
        items = payload.get("orderItems") if isinstance(payload, dict) else None
        if (
            not isinstance(items, list)
            or len(items) != 1
            or not isinstance(items[0], dict)
            or items[0].get("specificationType") != "instance_resize"
            or items[0].get("orderItemQuantity") != 1
        ):
            parser.error("resize-instance requires exactly one instance_resize order item")
        try:
            specification = json.loads(items[0]["specification"])
        except (KeyError, TypeError, ValueError):
            parser.error("resize specification must be a JSON-encoded object")
        if not isinstance(specification, dict) or any(
            type(specification.get(field)) is not int or specification[field] <= 0
            for field in ("serviceInstanceId", "currentFlavorId", "cpu", "ram", "storage")
        ):
            parser.error("resize specification requires positive instance, flavor, CPU, RAM and storage values")
        if args.submit:
            validation, order = create_order_after_validation(client, payload)
            result = {"validation": validation, "order": order}
        else:
            result = validate_order(client, payload)
    elif args.command == "list-instances":
        if args.instance_id is not None:
            result = _redact(
                get_instance_by_id(client, instance_id=args.instance_id)
            )
        else:
            result = list_instances(
                client,
                page_number=args.page_number,
                page_size=args.page_size,
                search_value=args.search_value,
                status=args.status,
            )
    else:
        with args.payload.open(encoding="utf-8") as file:
            payload = json.load(file)
        _set_instance_networks(
            client,
            payload,
            choose_public_ip=args.choose_public_ip,
            choose_marketplace_image=args.choose_marketplace_image,
            use_private_network=args.private_network or args.choose_vlan,
            choose_vlan=args.choose_vlan,
        )
        _set_vm_password(payload, _get_vm_password())
        validation, order = create_order_after_validation(client, payload)
        state_record = record_created_resource(
            client,
            "vm_order",
            order,
            request_payload=payload,
        )
        result = {
            "validation": _redact(validation),
            "order": _redact(order),
            "state_record": {
                "resource_type": state_record["resource_type"],
                "resource_id": state_record["resource_id"],
                "name": state_record["name"],
            },
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _set_instance_networks(
    client: SmartCloudClient,
    payload: dict,
    *,
    choose_public_ip: bool,
    choose_marketplace_image: bool,
    use_private_network: bool,
    choose_vlan: bool,
) -> None:
    """Resolve fresh public-IP and optional VLAN selections before validation."""
    items = payload.get("orderItems")
    if not isinstance(items, list) or not items:
        raise ValueError("Order payload must contain a non-empty orderItems array")

    specs = []
    for item in items:
        if item.get("specificationType") != "instance_create":
            continue
        specification = item.get("specification")
        if isinstance(specification, str):
            specification = json.loads(specification)
        if not isinstance(specification, dict):
            raise ValueError("Each instance specification must be a JSON object or encoded JSON object")
        specs.append((item, specification))
    if not specs:
        raise ValueError("Order payload has no instance_create item")

    image_id = None
    image_is_marketplace = None
    if choose_marketplace_image:
        image_record = _choose_catalog_image(client)
        image_id = image_record_id(image_record)
        image_is_marketplace = image_record.get("_image_source") == "Marketplace"

    use_public_ip = choose_public_ip or any(
        _spec_requests_public_ip(specification)
        for _, specification in specs
    )
    selected_ip_ids = []
    if use_public_ip:
        ip_response = search_public_ips(client, check_state=True)
        available_ips = response_records(ip_response)
        if len(available_ips) < len(specs):
            raise ValueError(
                f"Need {len(specs)} distinct public IPs, but SmartCloud returned only {len(available_ips)}"
            )
        for index, (_, specification) in enumerate(specs, start=1):
            vm_name = specification.get("serviceName") or f"instance {index}"
            ip_record = _select_record(
                available_ips,
                interactive=choose_public_ip,
                prompt=f"Public IP for {vm_name}",
                labeler=_public_ip_label,
            )
            selected_ip_ids.append(public_ip_record_id(ip_record))
            available_ips.remove(ip_record)
    else:
        selected_ip_ids = [specification.get("ipPublic", 0) for _, specification in specs]

    vlan_id = None
    if use_private_network:
        vlan_response = list_vlan_networks(client)
        vlan_records = response_records(vlan_response)
        vlan_record = _select_record(
            vlan_records,
            interactive=choose_vlan,
            prompt="VLAN",
            labeler=_vlan_label,
        )
        vlan_id = vlan_record_id(vlan_record)

    for (item, specification), ip_id in zip(specs, selected_ip_ids):
        if image_id is not None:
            specification["imageId"] = image_id
            specification["isMarketplaceImage"] = image_is_marketplace
        specification["ipPublic"] = ip_id
        if not use_public_ip:
            specification["isUseWanNetwork"] = False
            specification["wanNetId"] = None
            specification["wanPortId"] = None
        if use_private_network:
            specification["isUsePrivateNetwork"] = True
            specification["privateNetId"] = vlan_id
        item["specification"] = json.dumps(specification, ensure_ascii=False)


def _spec_requests_public_ip(specification: dict) -> bool:
    """Honor explicit private-only JSON settings; otherwise keep public-IP lookup enabled."""
    if specification.get("isUseWanNetwork") is True:
        return True
    if "ipPublic" not in specification:
        return True
    return specification.get("ipPublic") not in (None, 0, "0")


def _choose_catalog_image(client: SmartCloudClient) -> dict:
    marketplace_records = response_records(
        list_marketplace_images(client, page=1, page_size=999)
    )
    customer_images = response_records(list_customer_images(client, service_type=1))
    customer_records = []
    for image in customer_images:
        versions = image.get("versions") or []
        for version in versions:
            customer_records.append(
                {
                    **version,
                    "name": version.get("displayName")
                    or f"{image.get('name', 'Customer image')} {version.get('name', '')}".strip(),
                    "_image_source": "Customer",
                }
            )
        if not versions:
            customer_records.append({**image, "_image_source": "Customer"})
    image_records = [
        {**record, "_image_source": "Marketplace"}
        for record in marketplace_records
    ] + customer_records
    return _select_record(
        image_records,
        interactive=True,
        prompt="Image (type Ubuntu or pfSense to filter)",
        labeler=_image_label,
    )


def _set_payload_image(payload: dict, image_record: dict) -> None:
    image_id = image_record_id(image_record)
    is_marketplace = image_record.get("_image_source") == "Marketplace"
    items = payload.get("orderItems")
    if not isinstance(items, list) or not items:
        raise ValueError("Order payload must contain a non-empty orderItems array")
    found_instance = False
    for item in items:
        if item.get("specificationType") != "instance_create":
            continue
        found_instance = True
        specification = item.get("specification")
        was_string = isinstance(specification, str)
        if was_string:
            specification = json.loads(specification)
        if not isinstance(specification, dict):
            raise ValueError("Each instance specification must be a JSON object or encoded JSON object")
        specification["imageId"] = image_id
        specification["isMarketplaceImage"] = is_marketplace
        item["specification"] = (
            json.dumps(specification, ensure_ascii=False)
            if was_string
            else specification
        )
    if not found_instance:
        raise ValueError("Order payload has no instance_create item")


def _select_record(records, *, interactive: bool, prompt: str, labeler):
    if not records:
        raise ValueError(f"SmartCloud returned no {prompt} options")
    labels = [labeler(record) for record in records]
    if interactive:
        try:
            selected = subprocess.run(
                ["fzf", "--prompt", f"{prompt}> "],
                input="\n".join(labels) + "\n",
                text=True,
                capture_output=True,
                check=False,
            )
        except FileNotFoundError:
            raise RuntimeError("fzf is required for interactive selection but was not found") from None
        if selected.returncode != 0:
            raise RuntimeError(f"No {prompt} selected; order was not submitted")
        try:
            record = records[labels.index(selected.stdout.rstrip("\n"))]
        except ValueError:
            raise RuntimeError(f"fzf returned an unknown {prompt} selection") from None
    else:
        record = records[0]
    print(f"{prompt} selected: {labeler(record)}", file=sys.stderr)
    return record


def _public_ip_label(record: dict) -> str:
    address = next(
        (record[key] for key in ("ipAddress", "publicIp", "publicIP", "ip", "address") if record.get(key)),
        "IP address unavailable",
    )
    return f"{address}  (id={public_ip_record_id(record)})"


def _image_label(record: dict) -> str:
    name = next(
        (record[key] for key in ("name", "imageName", "displayName", "osName", "description") if record.get(key)),
        "unnamed image",
    )
    version = record.get("version") or record.get("osVersion")
    suffix = f" {version}" if version else ""
    source = record.get("_image_source", "Image")
    return f"[{source}] {name}{suffix}  (id={image_record_id(record)})"


def _vlan_label(record: dict) -> str:
    subnet = record.get("subnetAddressRequired") or ""
    subnets = record.get("subnets") or []
    if not subnet and subnets:
        subnet = subnets[0].get("networkAddress", "")
    return f"{record.get('name', 'unnamed VLAN')}  {subnet}  (id={vlan_record_id(record)})".strip()


def _set_vm_password(payload: dict, password: str) -> None:
    """Insert a prompted password into each instance specification in memory."""
    if not password:
        raise ValueError("VM password must not be empty")
    items = payload.get("orderItems")
    if not isinstance(items, list) or not items:
        raise ValueError("Order payload must contain a non-empty orderItems array")

    for item in items:
        if item.get("specificationType") != "instance_create":
            continue
        specification = item.get("specification")
        if isinstance(specification, str):
            specification = json.loads(specification)
        if not isinstance(specification, dict):
            raise ValueError("Each instance specification must be a JSON object or encoded JSON object")
        specification["password"] = password
        item["specification"] = json.dumps(specification, ensure_ascii=False)


def _get_vm_password() -> str:
    """Use the configured VM-password environment variable or prompt privately."""
    password = os.environ.get("SMARTCLOUD_DEFAULT_VM_PASSWORD")
    if password:
        return password
    return getpass.getpass("Mật khẩu VM (nhập ẩn): ")


def _redact(value):
    """Redact passwords from API responses before printing them."""
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, dict):
        return {
            key: "[REDACTED]"
            if any(marker in key.lower() for marker in ("password", "token", "authorization", "secret"))
            else _redact(item)
            for key, item in value.items()
        }
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
        if isinstance(decoded, (dict, list)):
            return json.dumps(_redact(decoded), ensure_ascii=False)
    return value


def _find_console_url(value):
    """Find a browser URL in common SmartCloud console response shapes."""
    if isinstance(value, dict):
        for key, item in value.items():
            normalized_key = "".join(char for char in key.lower() if char.isalnum())
            if normalized_key in {"url", "consoleurl", "novncurl", "vncurl", "remoteconsoleurl"}:
                if isinstance(item, str) and item.startswith(("https://", "http://")):
                    return item
        for item in value.values():
            found = _find_console_url(item)
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_console_url(item)
            if found:
                return found
    elif isinstance(value, str):
        if value.startswith(("https://", "http://")):
            return value
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None
        if isinstance(decoded, (dict, list)):
            return _find_console_url(decoded)
    return None


def _redact_console_response(value):
    """Keep console URLs and tickets out of terminal output."""
    if isinstance(value, dict):
        safe = {}
        for key, item in value.items():
            normalized_key = "".join(char for char in key.lower() if char.isalnum())
            if any(marker in normalized_key for marker in ("password", "token", "authorization", "secret")):
                safe[key] = "[REDACTED]"
            elif "url" in normalized_key or "link" in normalized_key:
                safe[key] = "[CONSOLE URL REDACTED]"
            else:
                safe[key] = _redact_console_response(item)
        return safe
    if isinstance(value, list):
        return [_redact_console_response(item) for item in value]
    if isinstance(value, str):
        if value.startswith(("https://", "http://", "wss://", "ws://")):
            return "[CONSOLE URL REDACTED]"
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
        if isinstance(decoded, (dict, list)):
            return json.dumps(_redact_console_response(decoded), ensure_ascii=False)
    return value


if __name__ == "__main__":
    main()
