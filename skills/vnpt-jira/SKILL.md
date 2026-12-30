---
name: vnpt-jira
description: Draft or create VNPT Jira issues, link them to Epics, log daily work, and prepare or submit weekly timesheets on one-ai.vnpt.vn. Use for VNPT task creation, SPDA fields, and Log time requests.
---

# VNPT Jira

Run the bundled Python 3 helper from `~/dotfiles/skills/vnpt-jira` through
Varlock. The skill's schema loads `JIRA_PERSONAL_TOKEN` from macOS Keychain.
Use the Jira REST API at `https://one-ai.vnpt.vn`.

```sh
cd ~/dotfiles/skills/vnpt-jira
varlock run -- python3 scripts/jira.py GET /rest/api/2/myself
```

See [setup and REST commands](references/connection.md) for Keychain setup
and examples of metadata lookup, issue creation, and work logging.

Draft fields or worklogs when asked for writing help. Make Jira changes only
when the user asks to create, link, log, or submit, and only for the supplied
project, issue, and dates. After a write, verify it and report the issue key,
worklog IDs or totals, or submission status as applicable.

## Create an issue

1. Resolve the project and issue type. Use the user's project when specified.
   For work common to the AI Platform Center, use the **Trung tâm nền tảng AI**
   project and resolve its key in Jira. `INTAI360` is the key for **VNPT AI Nội bộ 360**.
2. Read create metadata for that project and issue type. Fill Summary,
   Description, SPDA (Mã SPDA), Priority, Due Date, Assignee, Labels, and other
   fields required by the form. For Epics and Tasks, default **Mã SPDA** to
   `AI_Chung` and **Công đoạn** to `Tùy chỉnh, POC, triển khai riêng`.
   Use explicit user selections when provided, and verify both options in
   Jira create metadata for the target project and issue type. Use the agreed
   deadline as Due Date. Default the assignee for Epics and Tasks to
   **Trương Công Văn**. Resolve his Jira username and verify it is assignable
   in the target project. Honor explicit assignee or unassigned requests.
   Resolve **Assign to me** to the authenticated user. For client-specific tasks,
   use the summary format `[Client] Action`, including the site in the client
   label when applicable. Example: `[Fubon HNI] Set up C06/RAR connectivity`. Use relevant labels such as
   `Backend` or `AI` when requested. In `INTAI360`, `AI_Chung` and
   **Đơn vị nhập yêu cầu: VNPT AI** are known choices. Verify their availability.
3. If requested, resolve the Epic key and use the Epic relationship field
   exposed by Jira. The **blocks** issue link represents a dependency.
4. Create the issue with the confirmed facts and report its key and URL. If a
   create request times out, search for the issue before retrying.

## Schedule consecutive task due dates

When the user asks to schedule one task per working day after existing worklogs,
review their Tempo **My Work** entries for the requested period. Use the work
date of the latest saved entry, in Asia/Ho_Chi_Minh. If you cannot verify the
entries, state that and use a last work date only if the user confirms it.

Set the first task due on the next working day. Skip Saturdays, Sundays,
Vietnam public holidays, and other days off in the user's VNPT work schedule.
Assign one task per working day in the agreed order. If the Epic requires a
due date and the user gives no separate deadline, use the last task's due date.

For example, if the last worklog is Friday, 4 December 2026, skip 5 and
6 December. The first task is due Monday, 7 December 2026.

## Log daily work

1. Resolve the issue key from the user's selection or the relevant Recent or
   Assigned issue. Use the actual work date and duration in Asia/Ho_Chi_Minh.
   Write a short comment on what was completed that day. Ask for missing
   durations or dates. Use dates and hours supported by the user's records.
2. Check the [Vietnam holiday calendar](references/vietnam-holidays.md) and
   the user's VNPT work schedule. Omit days off from routine worklogs.
3. Review existing worklogs and the totals in **Log time** across all tasks.
   Check for an existing entry before writing or retrying. The normal limit is
   **8 hours per day and 40 hours per week**. Apply an overtime exception only
   for actual out-of-hours work on an authorized project campaign.
4. Save the entries and verify their dates, durations, issue keys, and totals.

## Submit the week

Check the week and totals in **Log time**. Use **Submit** for that week only
when the user asks to submit. A Jira worklog write does not establish that the
week was submitted. Verify the status in the VNPT timesheet UI or through a
documented VNPT timesheet integration. If submission is unavailable, report
that the logs were saved and the week still needs submission.
