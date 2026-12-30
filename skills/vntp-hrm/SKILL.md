---
name: vntp-hrm
description: Work with VNPT HRM. Load personal KPI assignment and evaluation views or UI action metadata by ID or check time and attendance (chấm công) records by line ID and update their attendance details when requested.
---

# VNPT HRM

Read-only HRM calls may run without confirmation. Before any HRM write, read back the target when possible, show the date or record ID and the exact values to be written, then wait for the user to explicitly confirm that write. Treat an initial request to make an update as authorization to prepare it.

## Action metadata

`python3 scripts/hrm.py action-load 1756` loads the action ID observed in the HRM browser request. Pass the ID from the relevant browser request. When present, use the returned `name`, `type`, and `res_model` to identify the action. The action ID identifies UI configuration and is separate from a timesheet line ID.

## Time and attendance

Run `python3 scripts/attendance.py attendance-views` to load the calendar, list, form, and search view definitions, with toolbar and filters requested. The defaults come from the captured browser request. If HRM changes them, use `action-load` to inspect the new action and pass `--action-id`, `--calendar-id`, `--list-id`, `--form-id`, or `--search-id` as needed.

Run the bundled Python 3 tool with a VNPT HRM timesheet line ID.

```sh
python3 scripts/attendance.py read LINE_ID
python3 scripts/attendance.py write LINE_ID
```

Paths above are relative to this skill directory. Create a local `scripts/.env` file. Set `VNPT_HRM_COOKIE='SESSIONID=…; frontend_lang=vi_VN; session_id=…'` on one line. Attendance commands look up the user ID from the authenticated session. To supply it explicitly, add `VNPT_HRM_UID` using the numeric `context.uid` from the browser request. Refresh the session locally if it expires.

Use `read` for attendance checks. If the line ID is missing, ask for the record ID from the HRM page or its read request. Report the work date, planned and recorded check-in and check-out times, lateness or early departure, attendance code, paid workdays, and status as relevant. Preserve the original wording of reasons where it matters.

For explanations, first list the dates and statuses, then identify the line IDs for the dates marked `Chờ giải trình` (awaiting explanation). Use `write` after the line IDs are verified and the proposed update is confirmed. Its defaults are attendance code `39` (Đi làm), `1` paid workday, and reason `đi làm theo ca 8h30`. Override them with `--attendance-code-id`, `--paid-workdays`, or `--reason`. The captured write updates those three fields. After a successful write, read the same line to verify the result. If the write outcome is uncertain, read back before considering another write.

## KPI assignments

```sh
python3 scripts/hrm.py kpi-action
python3 scripts/hrm.py kpi-views
```

These read-only commands use action `878` and the captured list, form, and search views for `kpicanhan.phieugiao`. Use `--help` to see ID overrides.

## KPI evaluations

```sh
python3 scripts/hrm.py kpi-evaluation-action
python3 scripts/hrm.py kpi-evaluation-views
```

These read-only commands use action `902` and the captured list and search views for `kpicanhan.danhgiacanhan`.

Use `python3 scripts/hrm.py kpi-evaluation-find --period-id 16 --cycle-id 12` to look up the evaluation record ID for BSC 2026, December. Use the period and cycle IDs for other evaluations. If multiple records match, verify the intended record before using it. Use the record ID with the form and KRI commands.

```sh
python3 scripts/hrm.py kpi-evaluation-form 1609015
python3 scripts/hrm.py kpi-evaluation-kri-views 1609015
```

The detail commands default to month `12` (`chuky`) and application period ID `16` (`kyapdung`). Use `--month` and `--period-id` for other captures. These commands retrieve view definitions.
