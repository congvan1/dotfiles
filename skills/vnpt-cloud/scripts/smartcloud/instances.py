"""Operations for SmartCloud VM instances and their VLAN networks."""

from urllib.parse import quote, urlencode
from typing import Any

from .client import SmartCloudAPIError, SmartCloudClient
from .vlans import check_ip_available_to_subnet, require_ip_available


def list_vlan_networks(
    client: SmartCloudClient,
    *,
    vlan_name: str = "",
    page_size: int = 9999,
    page_number: int = 0,
) -> dict | list:
    """List VLAN networks associated with instances in the configured project."""
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")
    if page_number < 0:
        raise ValueError("page_number must not be negative")

    config = client.config
    query = urlencode(
        {
            "vlanName": vlan_name,
            "region": config.region_id,
            "pageSize": page_size,
            "pageNumber": page_number,
            "projectId": config.project_id,
        }
    )
    return client.request("GET", "/provisions/instances/vlannetworks", query=query)


def search_public_ips(
    client: SmartCloudClient,
    *,
    customer_id: str | int | None = None,
    ip_address: str = "",
    page_size: int = 9999,
    current_page: int = 1,
    check_state: bool = True,
) -> dict | list:
    """Search public IP allocations associated with VM instances."""
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")
    if current_page < 1:
        raise ValueError("current_page must be at least 1")

    config = client.config
    query = urlencode(
        {
            "projectId": config.project_id,
            "customerId": customer_id if customer_id is not None else config.user_id,
            "regionId": config.region_id,
            "pageSize": page_size,
            "currentPage": current_page,
            "isCheckState": str(check_state).lower(),
            "ipAddress": ip_address,
        }
    )
    return client.request("GET", "/provisions/instances/seacrhippulic", query=query)


def list_instances(
    client: SmartCloudClient,
    *,
    page_number: int = 1,
    page_size: int = 10,
    search_value: str = "",
    status: str = "",
) -> Any:
    """List VM instances in the configured project and region."""
    if page_number < 1:
        raise ValueError("page_number must be at least 1")
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")

    query = urlencode(
        {
            "regionId": client.config.region_id,
            "projectId": client.config.project_id,
            "pageNumber": page_number,
            "pageSize": page_size,
            "searchValue": search_value,
            "status": status,
        }
    )
    return client.request("GET", "/provisions/instances/", query=query)


def get_instance_by_id(
    client: SmartCloudClient,
    *,
    instance_id: int | str,
    check_state: bool = True,
) -> Any:
    """Fetch one VM directly by instance ID."""
    path = f"/provisions/instances/{quote(str(instance_id), safe='')}"
    query = urlencode({"checkState": str(check_state).lower()})
    return client.request("GET", path, query=query)


def get_instance_console(client: SmartCloudClient, *, instance_id: int | str) -> Any:
    """Request a browser console session for a VM."""
    path = f"/provisions/instances/{quote(str(instance_id), safe='')}/console"
    return client.request(
        "GET",
        path,
        headers={
            "Accept-Language": "vi-VN",
            "Origin": "https://console.cloud.vnpt.vn",
            "Referer": "https://console.cloud.vnpt.vn/",
            "User-Root-Id": str(client.config.user_id),
            "X-Client-IP": "0.0.0.0",
        },
    )


def get_instance_ports(
    client: SmartCloudClient,
    *,
    instance_id: int | str,
) -> Any:
    """Return the port/interface details for one VM."""
    query = urlencode({"instanceId": instance_id, "region": client.config.region_id})
    return client.request("GET", "/provisions/instances/detail/port", query=query)


def get_allowed_address_pairs(
    client: SmartCloudClient,
    *,
    port_id: str,
    page_size: int = 10,
    current_page: int = 1,
) -> Any:
    """List allowed address pairs for a single VM port."""
    if not port_id:
        raise ValueError("port_id must not be empty")
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")
    if current_page < 1:
        raise ValueError("current_page must be at least 1")

    config = client.config
    query = urlencode(
        {
            "customerId": config.user_id,
            "region": config.region_id,
            "portId": port_id,
            "vpcId": config.project_id,
            "pageSize": page_size,
            "currentPage": current_page,
        }
    )
    return client.request(
        "GET", "/provisions/instances/allow_adress_pair", query=query
    )


def update_allowed_address_pairs(
    client: SmartCloudClient,
    *,
    port_id: str,
    ip_addresses: list[str],
    mac_address: str = "",
    delete: bool = False,
) -> Any:
    """Create or delete allowed address pairs on a single VM port."""
    if not port_id:
        raise ValueError("port_id must not be empty")
    if not ip_addresses:
        raise ValueError("At least one IP address or CIDR is required")

    pairs = list(dict.fromkeys(ip_addresses))
    changed = []
    already_present = []
    responses = []
    for ip_address in pairs:
        payload = {
            "portId": port_id,
            "pairInfos": [{"macAddress": mac_address, "ipAddress": ip_address}],
            "isDelete": delete,
            "region": int(client.config.region_id),
            "vpcId": int(client.config.project_id),
            "customerId": int(client.config.user_id),
        }
        try:
            response = client.request(
                "POST", "/provisions/instances/allowadresspair", body=payload
            )
        except SmartCloudAPIError as error:
            if not delete and _is_duplicate_address_pair_error(error, ip_address):
                already_present.append(ip_address)
                continue
            raise
        changed.append(ip_address)
        responses.append({"ipAddress": ip_address, "response": response})

    return {
        "portId": port_id,
        "operation": "delete" if delete else "add",
        "changed": changed,
        "alreadyPresent": already_present,
        "responses": responses,
    }


def _is_duplicate_address_pair_error(error: SmartCloudAPIError, ip_address: str) -> bool:
    message = str(error).lower()
    return "duplicate address pair" in message and ip_address.lower() in message


def delete_instance(client: SmartCloudClient, *, instance_id: int) -> Any:
    """Delete one VM without requesting deletion of attached volumes or IPs."""
    if instance_id < 1:
        raise ValueError("instance_id must be positive")
    return client.request(
        "DELETE",
        f"/provisions/instances/{instance_id}",
        body={"attachedVolumeIdsToDelete": [], "attachedIpIdsToDelete": []},
    )


def change_instance_password(
    client: SmartCloudClient,
    *,
    instance_id: int | str,
    new_password: str,
) -> Any:
    """Change a VM password through SmartCloud without logging the password."""
    if not new_password:
        raise ValueError("new_password must not be empty")
    path = f"/provisions/instances/{quote(str(instance_id), safe='')}/change_password"
    query = urlencode({"newPassword": new_password})
    return client.request("POST", path, query=query)


def add_security_group_to_instance_ports(
    client: SmartCloudClient,
    *,
    instance_id: int | str,
    security_group_ids: list[str],
    apply: bool = False,
    port_id: str | None = None,
) -> dict:
    """Plan or idempotently add SGs to selected ports of a VM.

    The API's updateport endpoint replaces the complete SG list, so existing
    groups are retained in each request. Duplicate requested IDs are collapsed,
    and already-updated ports are skipped on reruns. No writes occur unless
    ``apply`` is true.
    """
    security_group_ids = list(dict.fromkeys(str(group_id) for group_id in security_group_ids))
    detail = get_instance_ports(client, instance_id=instance_id)
    ports = _extract_port_records(detail)
    if port_id is not None:
        ports = [port for port in ports if _port_id(port) == port_id]
        if len(ports) != 1:
            raise ValueError("The selected port did not match exactly one port on the VM.")
    if not ports:
        raise ValueError(
            "The port detail response contained no recognizable port records; "
            "inspect the raw response with the instance-ports command before updating."
        )
    if any(not _has_security_group_field(port) for port in ports):
        raise ValueError(
            "At least one VM port has no security-group list in the detail response. "
            "No ports were updated; inspect it with the instance-ports command."
        )

    plans = []
    for port in ports:
        current_port_id = _port_id(port)
        current_groups = _port_security_groups(port)
        desired_groups = list(current_groups)
        for security_group_id in security_group_ids:
            if security_group_id not in desired_groups:
                desired_groups.append(security_group_id)
        plans.append({
            "portId": current_port_id,
            "currentSecurityGroups": current_groups,
            "securityGroup": desired_groups,
            "changed": desired_groups != current_groups,
        })

    results = []
    if apply:
        for plan in plans:
            if not plan["changed"]:
                # Makes reruns safe, including after a partial failure across ports.
                results.append({"portId": plan["portId"], "skipped": "already attached"})
                continue
            payload = {
                "portId": plan["portId"],
                "regionId": int(client.config.region_id),
                "customerId": int(client.config.user_id),
                "vpcId": int(client.config.project_id),
                "securityGroup": plan["securityGroup"],
                "portSecurityEnanble": True,
            }
            response = client.request(
                "PUT", "/provisions/instances/updateport", body=payload
            )
            results.append({"portId": plan["portId"], "response": response})

    return {
        "instanceId": instance_id,
        "securityGroupIds": security_group_ids,
        "applied": apply,
        "ports": plans,
        "results": results,
    }


def _extract_port_records(value: Any) -> list[dict]:
    """Find port records recursively and deduplicate them by port ID."""
    found: list[dict] = []
    seen: set[str] = set()

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            if _has_port_id(node):
                port_id = str(_port_id(node))
                if port_id not in seen:
                    seen.add(port_id)
                    found.append(node)
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    visit(value)
    return found


def _has_port_id(port: dict) -> bool:
    return any(port.get(key) for key in ("portId", "port_id", "portID", "id"))


def _port_id(port: dict) -> str:
    for key in ("portId", "port_id", "portID", "id"):
        if port.get(key):
            return str(port[key])
    raise ValueError("Port detail is missing portId")


def _has_security_group_field(port: dict) -> bool:
    return any(
        key in port
        for key in ("securityGroup", "securityGroups", "securityGroupIds", "security_groups")
    )


def _port_security_groups(port: dict) -> list[str]:
    value = next(
        (
            port[key]
            for key in ("securityGroup", "securityGroups", "securityGroupIds", "security_groups")
            if key in port
        ),
        None,
    )
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"Port {_port_id(port)} has an unexpected security-group format")
    groups = []
    for item in value:
        group_id = item if isinstance(item, (str, int)) else (
            item.get("id") or item.get("securityGroupId") if isinstance(item, dict) else None
        )
        if group_id is None:
            raise ValueError(f"Port {_port_id(port)} contains a security group without an ID")
        groups.append(str(group_id))
    return groups


def list_marketplace_images(
    client: SmartCloudClient,
    *,
    page: int = 1,
    page_size: int = 999,
) -> dict | list:
    """List marketplace VM images available to the configured project."""
    if page < 1:
        raise ValueError("page must be at least 1")
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")

    config = client.config
    query = urlencode(
        {
            "region": config.region_id,
            "project": config.project_id,
            "page": page,
            "pageSize": page_size,
        }
    )
    return client.request(
        "GET",
        "/provisions/instances/images-marketplace/by-customer",
        query=query,
    )


def list_customer_images(
    client: SmartCloudClient,
    *,
    service_type: int = 1,
) -> dict | list:
    """List customer-provided VM images, such as custom pfSense images."""
    config = client.config
    query = urlencode({"region": config.region_id, "serviceType": service_type})
    return client.request(
        "GET",
        "/provisions/instances/images/by-customer",
        query=query,
    )


def response_records(response: dict | list) -> list[dict]:
    """Extract a record array from common SmartCloud list-response shapes."""
    if isinstance(response, list):
        records = response
    elif isinstance(response, dict):
        records = response.get("records")
        if records is None:
            records = response.get("items")
        if records is None and isinstance(response.get("data"), list):
            records = response["data"]
        elif records is None and isinstance(response.get("data"), dict):
            data = response["data"]
            records = data.get("records")
            if records is None:
                records = data.get("items")
    else:
        records = None

    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("SmartCloud list response did not contain a recognizable records array")
    return records


def public_ip_record_id(record: dict) -> str | int:
    """Return the allocation ID used by the order's ipPublic field."""
    for key in ("id", "ipPublic", "publicIpId", "publicIPId"):
        if record.get(key) is not None:
            return record[key]
    raise ValueError("Public-IP record is missing its allocation ID")


def vlan_record_id(record: dict) -> str | int:
    """Return the VLAN ID used by the order's privateNetId field."""
    for key in ("id", "networkId", "privateNetId"):
        if record.get(key) is not None:
            return record[key]
    raise ValueError("VLAN record is missing its network ID")


def image_record_id(record: dict) -> str | int:
    """Return a marketplace image ID suitable for an instance specification."""
    for key in ("id", "imageId", "imageID"):
        if record.get(key) is not None:
            return record[key]
    raise ValueError("Image record is missing its image ID")


def attach_vlan_interface(
    client: SmartCloudClient,
    *,
    instance_id: int,
    network_id: str,
    ip_address: str,
    list_cidr: list[str],
    port_id: str | None = None,
) -> tuple[Any, Any]:
    """Validate a private IP against the VLAN subnet, then attach the interface."""
    validation = check_ip_available_to_subnet(
        client,
        ip_address=ip_address,
        list_cidr=list_cidr,
        network_id=network_id,
    )
    require_ip_available(validation)
    payload = {
        "id": instance_id,
        "command": "attachinterface",
        "customerId": int(client.config.user_id),
        "networkId": network_id,
        "portId": port_id,
        "ipAddress": ip_address,
    }
    attached = client.request(
        "POST",
        "/provisions/instances/action/attachvlan",
        body=payload,
    )
    return validation, attached
