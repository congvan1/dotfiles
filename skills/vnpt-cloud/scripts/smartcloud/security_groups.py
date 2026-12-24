"""SmartCloud security-group operations."""

from urllib.parse import urlencode

from .client import SmartCloudClient


def list_security_groups(client: SmartCloudClient) -> list | dict:
    """List security groups for the configured user, project, and region."""
    config = client.config
    query = urlencode(
        {
            "userId": config.user_id,
            "projectId": config.project_id,
            "regionId": config.region_id,
        }
    )
    return client.request("GET", "/provisions/security_group/getall", query=query)


def create_security_group(
    client: SmartCloudClient,
    *,
    name: str,
    description: str = "",
) -> dict:
    """Create a security group in the configured project and region."""
    if not name.strip():
        raise ValueError("Security-group name must not be empty")

    config = client.config
    payload = {
        "userId": int(config.user_id),
        "name": name.strip(),
        "description": description,
        "regionId": int(config.region_id),
        "projectId": int(config.project_id),
    }
    return client.request("POST", "/provisions/security_group", body=payload)


def delete_security_group(client: SmartCloudClient, *, name: str) -> dict:
    """Delete one group by exact name after resolving its ID from the list API."""
    groups = list_security_groups(client)
    if not isinstance(groups, list):
        raise TypeError("Unexpected security-group list response; expected a JSON array")

    matches = [group for group in groups if group.get("name") == name]
    if not matches:
        raise ValueError(f"No security group named {name!r} was found")
    if len(matches) > 1:
        raise ValueError(f"More than one security group is named {name!r}; refusing to delete")

    group_id = matches[0].get("id") or matches[0].get("securityGroupId")
    if not group_id:
        raise ValueError(f"Security group {name!r} has no recognizable ID in the list response")

    config = client.config
    payload = {
        "id": group_id,
        "userId": int(config.user_id),
        "regionId": int(config.region_id),
        "projectId": int(config.project_id),
    }
    return client.request("DELETE", "/provisions/security_group", body=payload)
