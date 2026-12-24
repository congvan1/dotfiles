"""SmartCloud VLAN network operations."""

from urllib.parse import urlencode
import json

from .client import SmartCloudClient


def list_vlan_networks(
    client: SmartCloudClient,
    *,
    page_size: int = 10,
    page_number: int = 1,
) -> dict | list:
    """List VLAN networks available in the configured project and region."""
    if page_size < 1:
        raise ValueError("page_size must be greater than zero")
    if page_number < 1:
        raise ValueError("page_number must be at least 1")

    config = client.config
    query = urlencode(
        {
            "region": config.region_id,
            "pageSize": page_size,
            "pageNumber": page_number,
            "projectId": config.project_id,
        }
    )
    return client.request("GET", "/provisions/vlans/vlannetworks", query=query)


def create_vlan_network(client: SmartCloudClient, payload: dict) -> dict:
    """Create a VLAN network using the payload shape expected by SmartCloud."""
    required_fields = {
        "networktAddress",
        "name",
        "vpcId",
        "regionId",
        "customerId",
        "subnetName",
        "gatewayIP",
        "allocationPool",
        "enableDHCP",
    }
    missing = sorted(required_fields - payload.keys())
    if missing:
        raise ValueError(f"Missing required VLAN fields: {', '.join(missing)}")
    return client.request("POST", "/provisions/vlans", body=payload)


def check_ip_available_to_subnet(
    client: SmartCloudClient,
    *,
    ip_address: str,
    list_cidr: list[str],
    network_id: str,
) -> dict | list | bool:
    """Check whether an IP is valid/available in the selected VLAN subnet."""
    if not ip_address:
        raise ValueError("ip_address must not be empty")
    if not list_cidr:
        raise ValueError("list_cidr must contain at least one CIDR")
    if not network_id:
        raise ValueError("network_id must not be empty")
    payload = {
        "ipAddress": ip_address,
        "listCIDR": list_cidr,
        "networkId": network_id,
        "regionId": int(client.config.region_id),
    }
    return client.request(
        "POST",
        "/provisions/vlans/CheckIpAvailableToListSubnet",
        body=payload,
    )


def require_ip_available(response: dict | list | bool) -> None:
    """Fail closed unless the availability response explicitly confirms success."""
    result = _availability_value(response)
    if result is True:
        return
    if result is False:
        raise ValueError("SmartCloud reports that the IP is invalid or unavailable; VLAN was not attached")
    rendered = json.dumps(response, ensure_ascii=False)
    raise ValueError(
        "Could not confirm IP availability from SmartCloud response; VLAN was not attached. "
        f"Check response: {rendered}"
    )


def _availability_value(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        for key in (
            "available",
            "isAvailable",
            "valid",
            "isValid",
            "isAvailableToListSubnet",
            "isIpAvailable",
        ):
            if isinstance(value.get(key), bool):
                return value[key]
        for key in ("data", "result", "validation", "ipValidation"):
            if key in value:
                result = _availability_value(value[key])
                if result is not None:
                    return result
    if isinstance(value, list):
        outcomes = [_availability_value(item) for item in value]
        if False in outcomes:
            return False
        if True in outcomes:
            return True
    return None
