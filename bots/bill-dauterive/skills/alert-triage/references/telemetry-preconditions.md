# telemetry-preconditions - what an export must hold before a verdict

Open at Stage 1 of the skill. PROPOSED, like the skill. The field families and source types below are the pack's own words. No row is a vendor's schema: every export names its fields its own way, so write down the export's own field name beside each family, and never rename a field in the record.

## Field families

A verdict draws on these families. Stage 1 records which ones each export carries.

| Family | What it answers | Typical shape in an export |
|---|---|---|
| when | when the event happened, and in which zone | a timestamp, and a zone or offset stated in the value, a header or the supplier's note |
| where | which host or service saw it | a host name or id, sometimes an address |
| who | which account acted, or was acted on | a user or service account, with its domain or tenant |
| what | what happened, and did it work | an event type or code, an action name, an outcome (success, failure, denied) |
| how | what ran to make it happen | a process image, its parent, its command line, its file hash |
| network | where it talked to | source and destination address and port, a domain, a direction |
| what fired | which detection raised it (alert exports only) | a rule or alert name, a rule id, a severity, the alert's own id |
| link | what ties one event to the next | a logon id, session id, request id, process id with its start time |

## Source types

What each common export usually carries, and what to ask for when a verdict needs more. "Usually" means a typical export; read the export, not this table.

| Source type | Usually carries | Often missing | Ask the supplier for |
|---|---|---|---|
| Windows Security event log | when, where, who, what, link (logon id); network for network logons | how (the process behind a logon) unless process auditing was on | the audit settings in force, and the time zone of the export |
| Sysmon event log | when, where, how (image, parent, command line, hashes), network, link (process ids) | who for some events; anything Sysmon's own configuration excluded | the Sysmon configuration in force for the window |
| Endpoint detection (EDR) alert export | what fired, when, where, how | the raw events around the alert; network; the analyst notes inside the tool | the raw event export for the alert window, per host |
| Linux authentication and system log | when (often with no zone or year), where, who, what | how; network beyond the source address of a login | the host's time zone and year, and the rotated files for the window |
| Identity provider sign-in log | when, who, what (result, method), network (source address, client) | where (no host); how | the conditional-access or policy outcome fields, and the tenant id |
| Cloud control-plane audit log | when, who (principal, access key id), what (API action, result), network (source address, agent string) | where (no host); data-plane reads and writes unless that logging was on | which trails or log categories were on for the window |
| Web proxy, DNS or firewall log | when, network, what (allowed or blocked) | who unless the proxy authenticates; how | the user-to-address mapping (a DHCP or VPN log) for the window |
| Email gateway log | when, who (sender, recipient), what (delivered, quarantined), network | how; what the user did next | the message trace for the named messages |
| SIEM alert export, alerts only | what fired, when, a summary of where and who | the raw events the rule matched | the matched raw events, or the query that produced the alert and its time window |

## Event identifiers

Recalled, not checked against a fetched source: no vendor documentation was read for this pack. Treat each meaning as `unverified - needs source` until a fetched vendor source or the supplier confirms it. Read every row's own fields and description; never rest a verdict on what an id is supposed to mean.

| Source | Id | Usually means |
|---|---|---|
| Windows Security | 4624, 4625 | a logon succeeded, a logon failed (the logon type field says how) |
| Windows Security | 4648 | a logon used credentials supplied explicitly |
| Windows Security | 4672 | special privileges were assigned at logon |
| Windows Security | 4688 | a process was created (only with process auditing on) |
| Windows Security | 4768, 4769, 4776 | a Kerberos ticket-granting ticket, a Kerberos service ticket, an NTLM credential check |
| Windows Security | 1102 | the security audit log was cleared |
| Windows logon type | 2, 3, 5, 9, 10 | interactive, network, service, new credentials, remote interactive |
| Sysmon | 1, 3, 10, 11, 22 | process created, network connection, one process opened another, file created, DNS query |

## Time coverage

1. The window the alerts need: from a lead-in before the first alert to a tail after the last. PROPOSED default: one hour each side, or the window the requester names. Write the window you used.
2. Read coverage from the stack: `stack_count.py` with the host field and `--time` gives first and last seen per host, and `--gap` names each span with no row across the rows counted. Across the whole export, other hosts' rows fill one host's hole: add `--where <host field>=<host>` to see it. A host whose first row comes after the window starts, or whose last row comes before it ends, has a coverage gap too.
3. A hole is a gap, never a quiet period. Record its start, its end, the lines on each side and the cause if the supplier knows it (log rotation, an agent stopped, an export limit). `incident-response-support` turns each one into a gap row.
4. Record the zone as the export states it. No stated zone: write `unknown`, and the script WARNs SC08. Never guess a zone, and never convert a zone-less time.

## Precondition table

Copy into the triage record, one table per export.

```markdown
| family | field name(s) in this export | present in | missing or partial | needed for |
|---|---|---|---|---|
| when | `TimeCreated`, zone: UTC stated in the supplier's note | every row | none | every verdict |
| who | `TargetUserName` | 1,812 of 1,990 rows | absent on lines 40-61 (SC06) | ALERT-02 |
| how | none | - | not in this export | ALERT-01: undetermined until supplied |
```

```markdown
| scope | first_seen | last_seen | window needed | gap |
|---|---|---|---|---|
| whole export | 2026-12-07T13:00:02Z | 2026-12-07T16:59:41Z | 2026-12-07T13:00Z to 2026-12-07T16:30Z | hole 14:05:00Z (line 812) to 14:40:00Z (line 813) |
```

The rows are invented examples.

## Rules

- Gaps are reported, never filled. Do not take a missing value from another field, another export, memory or a guess.
- A family a verdict needs and the export lacks caps that verdict at `undetermined`.
- Stop before any verdict when the export has no time field, no field for what fired or what happened, or no field for where or who. Send the gap list as a request through `delegation-and-relay`.
