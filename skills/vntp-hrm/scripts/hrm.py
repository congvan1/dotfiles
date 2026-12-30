#!/usr/bin/env python3
"""VNPT HRM command line tool."""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError

import attendance
import kpi
from hrm_client import call_rpc, load_session, positive_id


def main(attendance_only=False):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="method", required=True)
    if not attendance_only:
        action = commands.add_parser("action-load", help="Load action metadata by ID")
        action.add_argument("action_id", type=positive_id)
        kpi.add_commands(commands)
    attendance.add_commands(commands)
    args = parser.parse_args()
    fields_or_values = attendance.prepare(args, parser)
    require_uid = args.method not in ("action-load", *kpi.ACTION_COMMANDS)

    try:
        cookie, uid = load_session(require_uid=require_uid)
    except (OSError, UnicodeError):
        print("Could not read the skill's local .env file.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    try:
        if require_uid and uid is None:
            session = call_rpc("/web/session/get_session_info", {}, cookie)
            uid = session.get("uid") if isinstance(session, dict) else None
            if type(uid) is not int or uid <= 0:
                raise RuntimeError("HRM did not return an authenticated user ID. Refresh the session or set VNPT_HRM_UID.")
        if args.method == "action-load":
            result = call_rpc("/web/action/load", {"action_id": args.action_id}, cookie)
        elif args.method in (*kpi.ACTION_COMMANDS, *kpi.VIEW_COMMANDS, *kpi.DETAIL_COMMANDS, kpi.LOOKUP_COMMAND):
            result = kpi.run(args, cookie, uid)
        else:
            result = attendance.run(args, fields_or_values, cookie, uid)
    except HTTPError as error:
        print(f"HRM returned HTTP {error.code}.", file=sys.stderr)
        return 1
    except (OSError, URLError, ValueError):
        print("HRM request failed or returned invalid JSON.", file=sys.stderr)
        return 1
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
