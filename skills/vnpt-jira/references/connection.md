# VNPT Jira REST helper

Store your Jira personal access token in macOS Keychain. Enter it at the
masked prompt.

```sh
cd ~/dotfiles/skills/vnpt-jira
varlock keychain set JIRA_PERSONAL_TOKEN --project vnpt-jira --profile local
```

Run each command from the same directory. Varlock reads the Keychain entry
through the skill's schema and passes `JIRA_PERSONAL_TOKEN` to the helper.
The helper uses it to authenticate to `https://one-ai.vnpt.vn`.

```bash
varlock run -- python3 scripts/jira.py GET /rest/api/2/myself
varlock run -- python3 scripts/jira.py GET /rest/api/2/issue/createmeta/INTAI360/issuetypes
varlock run -- python3 scripts/jira.py GET "/rest/api/2/issue/createmeta/INTAI360/issuetypes/${issue_type_id}"
varlock run -- python3 scripts/jira.py GET "/rest/api/2/issue/${issue_key}/editmeta"
varlock run -- python3 scripts/jira.py POST /rest/api/2/issue < issue.json
varlock run -- python3 scripts/jira.py PUT "/rest/api/2/issue/${issue_key}" < changes.json
varlock run -- python3 scripts/jira.py GET "/rest/api/2/issue/${issue_key}/worklog"
varlock run -- python3 scripts/jira.py POST "/rest/api/2/issue/${issue_key}/worklog?adjustEstimate=leave" < worklog.json
```

Issue create and update bodies use a `fields` object. Resolve custom field and
option IDs from the instance for SPDA, requesting unit, and Epic relationships.
Use `YYYY-MM-DD` for due dates. Worklog bodies use `started` with the local UTC
offset, `timeSpentSeconds`, and `comment`. Read back the worklog by ID. Check
daily and weekly totals across issues in the VNPT timesheet UI. Weekly **Submit**
uses that UI or a documented VNPT integration.

[Jira Data Center REST examples](https://developer.atlassian.com/server/jira/platform/jira-rest-api-examples/)
and [issue and worklog endpoints](https://developer.atlassian.com/server/jira/platform/rest/v10006/api-group-issue/)
