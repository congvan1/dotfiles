"""Create and delete SmartCloud security-group rules."""

from .client import SmartCloudClient
from .security_groups import list_security_groups


RULE_PATH = "/provisions/security_group/rule"


def create_rule(client: SmartCloudClient, payload: dict) -> dict:
    """Create one rule from the API payload captured from the console."""
    if not isinstance(payload, dict):
        raise TypeError("Rule payload must be a JSON object")
    body = dict(payload)
    body.setdefault("userId", int(client.config.user_id))
    body.setdefault("projectId", int(client.config.project_id))
    body.setdefault("region", client.config.region_id)
    return client.request("POST", RULE_PATH, body=body)


def delete_rule(client: SmartCloudClient, rule_id: str) -> dict:
    """Delete exactly one rule by its rule ID."""
    if not rule_id:
        raise ValueError("A rule ID is required")
    body = {
        "id": rule_id,
        "userId": int(client.config.user_id),
        "regionId": int(client.config.region_id),
        "projectId": int(client.config.project_id),
    }
    return client.request("DELETE", RULE_PATH, body=body)


def list_group_rules(client: SmartCloudClient, security_group_id: str) -> list[dict]:
    """Read current rules for one exact security-group ID."""
    groups = list_security_groups(client)
    if not isinstance(groups, list):
        raise TypeError("Unexpected security-group response; expected a JSON array")
    matches = [
        group
        for group in groups
        if str(group.get("id") or group.get("securityGroupId")) == security_group_id
    ]
    if not matches:
        raise ValueError(f"Security group ID {security_group_id!r} was not found")
    if len(matches) > 1:
        raise ValueError(f"Security group ID {security_group_id!r} matched more than one group")
    rules = matches[0].get("rulesInfo", [])
    return rules if isinstance(rules, list) else []


def find_matching_rule(rules: list[dict], desired: dict) -> dict | None:
    """Find an existing provider rule semantically equivalent to a create payload."""
    desired_shape = _normalized_rule(desired)
    for rule in rules:
        if _normalized_rule(rule) == desired_shape:
            return rule
    return None


def _normalized_rule(rule: dict) -> tuple:
    rule_code = str(rule.get("rule") or "").lower()
    ether_type = str(rule.get("etherType") or "").lower()
    if "ipv4" in rule_code:
        ether_type = "ipv4"
    elif "ipv6" in rule_code:
        ether_type = "ipv6"

    protocol = str(rule.get("protocol") or "").lower()
    if rule_code.startswith("udp-"):
        protocol = "udp"
    elif rule_code.startswith("tcp-"):
        protocol = "tcp"
    elif rule_code.startswith("esp-"):
        protocol = "50"
    elif rule_code.startswith("-") or protocol in {"any", "-1"}:
        protocol = "any"

    if protocol == "any":
        ports = (None, None)
    else:
        minimum = _as_int(rule.get("portRangeMin"))
        maximum = _as_int(rule.get("portRangeMax"))
        if minimum is None and maximum is None:
            port_range = str(rule.get("portRange") or "").strip()
            if port_range.lower() != "any" and port_range:
                pieces = port_range.split(":", 1)
                minimum = _as_int(pieces[0])
                maximum = _as_int(pieces[-1])
        ports = (minimum, maximum)

    remote_ip = rule.get("remoteIpPrefix") or rule.get("remoteIp") or ""
    return (
        str(rule.get("direction") or "").lower(),
        ether_type,
        protocol,
        ports,
        str(remote_ip),
        str(rule.get("remoteGroupId") or ""),
    )


def _as_int(value) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def find_rules(
    client: SmartCloudClient,
    *,
    group_name: str,
    protocol: str,
    port: int,
    remote_ip: str,
) -> list[dict]:
    """Find exact ingress rules by group, protocol, port, and source CIDR."""
    groups = list_security_groups(client)
    matching_groups = [group for group in groups if group.get("name") == group_name]
    matches = []
    for group in matching_groups:
        for rule in group.get("rulesInfo", []):
            if (
                rule.get("direction") == "ingress"
                and rule.get("etherType") == "IPv4"
                and rule.get("protocol", "").lower() == protocol.lower()
                and rule.get("portRangeMin") == port
                and rule.get("portRangeMax") == port
                and rule.get("remoteIpPrefix") == remote_ip
            ):
                matches.append({"group": group_name, **rule})
    return matches
