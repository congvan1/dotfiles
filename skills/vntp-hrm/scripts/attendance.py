"""VNPT HRM time and attendance commands."""

import math

from hrm_client import call_rpc, positive_id

MODEL = "vnpt.hr.import.timesheet.data.line"
FIELDS = """
state employee_id department_id vitricongviec_id dayofweek work_date
type_error time_in_2 time_out_2 in_late out_soon calendar_id time_in_plan
time_out_plan total_time_plan calendar_id_temp time_in time_out total_time
kyhieucc_id ngay_congtinh_luong kyhieucc_pheduyet_id lydo nguoixacnhan
lydo_tuchoi message_follower_ids message_ids message_attachment_count display_name
""".split()


def attendance_context(uid):
    return {
        "tz": "Asia/Ho_Chi_Minh",
        "lang": "vi_VN",
        "uid": uid,
        "human_resource": "HR",
        "action_process": "canhan_gui_pheduyet",
        "view_from_action": "vnpt_hr_import_timesheet_data_line",
    }


def call_hrm(method, line_id, fields_or_values, cookie, uid):
    context = attendance_context(uid)
    if method == "read":
        context["bin_size"] = True
    result = call_rpc(
        f"/web/dataset/call_kw/{MODEL}/{method}",
        {
            "args": [[line_id], fields_or_values],
            "model": MODEL,
            "method": method,
            "kwargs": {"context": context},
        },
        cookie,
    )
    if method == "write" and result is not True:
        raise RuntimeError("HRM did not confirm the update.")
    if method == "read" and not isinstance(result, list):
        raise RuntimeError("HRM returned an invalid attendance record list.")
    return result


def add_commands(commands):
    views = commands.add_parser("attendance-views", help="Load attendance view metadata")
    views.add_argument("--action-id", type=positive_id, default=1756)
    for view_type, view_id in (("calendar", 4388), ("list", 4380),
                               ("form", 4387), ("search", 4382)):
        views.add_argument(f"--{view_type}-id", type=positive_id, default=view_id)
    read = commands.add_parser("read")
    read.add_argument("line_id", type=positive_id)
    write = commands.add_parser("write")
    write.add_argument("line_id", type=positive_id)
    write.add_argument("--attendance-code-id", type=positive_id, default=39, help="Attendance code ID (default: 39)")
    write.add_argument("--paid-workdays", type=float, default=1, help="Paid workdays (default: 1)")
    write.add_argument("--reason", default="đi làm theo ca 8h30",
                       help="Explanation (default: đi làm theo ca 8h30)")


def prepare(args, parser):
    fields_or_values = FIELDS
    if args.method == "write":
        if not math.isfinite(args.paid_workdays) or args.paid_workdays < 0:
            parser.error("--paid-workdays must be finite and nonnegative")
        fields_or_values = {
            "kyhieucc_id": args.attendance_code_id,
            "ngay_congtinh_luong": args.paid_workdays,
            "lydo": args.reason,
        }
    return fields_or_values


def run(args, fields_or_values, cookie, uid):
    if args.method == "attendance-views":
        return call_rpc(
            f"/web/dataset/call_kw/{MODEL}/load_views",
            {
                "args": [],
                "model": MODEL,
                "method": "load_views",
                "kwargs": {
                    "views": [[args.calendar_id, "calendar"], [args.list_id, "list"],
                              [args.form_id, "form"], [args.search_id, "search"]],
                    "options": {"action_id": args.action_id, "toolbar": True,
                                "load_filters": True},
                    "context": attendance_context(uid),
                },
            },
            cookie,
        )
    else:
        return call_hrm(args.method, args.line_id, fields_or_values, cookie, uid)


if __name__ == "__main__":
    from hrm import main

    raise SystemExit(main(attendance_only=True))
