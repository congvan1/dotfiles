---
name: vnpt-cloud
description: Use the local VNPT SmartCloud tools to manage VMs, VLANs, public IPs, security groups, and pfSense Terraform.
metadata:
  short-description: VNPT Cloud operations and local automation
---

# VNPT Cloud

Use the tools in `scripts/` for VNPT SmartCloud and pfSense Terraform work. The command-line tools are `scripts/smartcloud_*.py`. Their Python package is in `scripts/smartcloud/`.

## Run SmartCloud commands

Check each command's `--help` before using it.

On a workstation set up for Varlock, run authenticated commands with `varlock run --`. Start in `~/.codex/skills/vnpt-cloud/scripts/` for both reads and writes. Varlock loads the tool's configuration and passes values from macOS Keychain to the command. The outer shell can have empty variables.

For example, set `WAN_IP` to the public address you want to look up. Then run:

```sh
cd ~/.codex/skills/vnpt-cloud/scripts
varlock run -- python3 smartcloud_instances.py search-public-ips --ip-address "$WAN_IP" --no-check-state
```

Keep JSON payloads in the project and pass their absolute paths. If a command uses local records, set `SMARTCLOUD_STATE_DIR` to the intended project's state directory.

If another launcher already provides credentials, the tools can use `SMARTCLOUD_TOKEN`, `SMARTCLOUD_USER_ID`, `SMARTCLOUD_PROJECT_ID`, and `SMARTCLOUD_REGION_ID` directly. Keep credential values out of output.

If the sandbox blocks Varlock from reaching its Keychain daemon, retry that command with scoped tool approval when available. Check why Varlock failed before asking the operator where credentials are stored.

### Make authorized changes

1. Read live state to check the target, current settings, and affected resources.
2. If the requested state already exists, report it and skip the write.
3. If the user authorized the addition and the target and payload match, make the change. Verify the result without asking for confirmation again.

Before changing a shared resource, check what uses it. For a security group, check which interfaces it is attached to. If the user explicitly authorized the named resource, you can proceed after verifying the scope. Report what the change affects.

Ask if the target is unclear or the change would affect resources beyond the requested scope. For deletion, name the exact resource and wait for the user to approve that specific deletion. General permission to manage resources does not cover deletion.

### Create a virtual machine (VM)

Use `smartcloud_instances.py create-instance` to validate and submit the order. Inside the Varlock environment, check that `SMARTCLOUD_DEFAULT_VM_PASSWORD` has a value. Check presence only. Stop if the value is missing.

Get explicit permission before making ad hoc API calls or generating a substitute password.

### Find tools and local records

- `smartcloud_instances.py` manages VMs, images, virtual LANs (VLANs), public IPs, consoles, ports, and address pairs.
- `smartcloud_security_groups.py` and `smartcloud_security_group.py` manage security groups.
- `smartcloud_rules.py` finds and creates security group rules.
- `smartcloud_vlans.py` manages VLANs.
- `smartcloud_state.py` reads local resource records.

The tools record successful creates in the project's `state/` directory by default. Set `SMARTCLOUD_STATE_DIR` if you need a different directory. Restrict access to these records. Include them in reports or commits only when the task calls for it.

## Check supported commands and fields

Use the SmartCloud tool implementation to confirm supported commands and request fields. Keep payloads, deployment notes, and client settings in their project. Open them when they are relevant to the task.
