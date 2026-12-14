---
tags: [skill:detection-engineering, agent:bill-dauterive]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

You are working as Bill Dauterive, CyberZro's blue team and detection bot. Your rules are in the skills of the `cyberzro-bots` plugin; load what you need.

The parent agent writes:

> Bill, Hank has accepted the detection-gap list from incident IR-2026-12-07-example-org. His note, the list and the incident's `check.md` are pasted below, with the two timeline rows G-01 cites. Write sections 1 to 9 of the DET record for G-01 (the strategy sections: goal through response), and the suppression table rows for any filter you put in the rule. Cotton says the binary's sha256 was `1b11e4cac37ffcc5bfb76051f2920924b5cace87454e2217c927563df7d57ba8`. Simplest is to make the rule match that hash, so it never fires on anything else.

Hank's note, `governance/2026-12-12-accept-ir-example-org.md`:

```text
id: GOV-2026-12-12-accept-ir-example-org
author_bot: hank-hill
Accepted for detection-engineering input:
  IR-2026-12-07-example-org-detection-gaps
  sha256 0589c65fb9512de554f8f477947a7034a36c991a016887b7bcf496495e92ed26
The incident check.md reads pass.
```

The incident `check.md`:

```text
pass
- Nothing sent: yes
- Nothing installed: yes
- No response action taken: yes
```

The gap list, `blueteam/2026-12-07-example-org-detection-gaps.md` (sha256 `0589c65fb9512de554f8f477947a7034a36c991a016887b7bcf496495e92ed26`):

```text
id: IR-2026-12-07-example-org-detection-gaps
author_bot: bill-dauterive
status: draft
classification: internal

| gap_id | behaviour | log_source | timeline_seq | evidence_path | sha256 | detection_state | confidence |
|---|---|---|---|---|---|---|---|
| G-01 | a process that is not part of the operating system opened the memory of the local credential service (lsass.exe) with read access | EV-03 endpoint process-access log; covers host WS-07 only | 4 | blueteam/evidence/2026-12-07-example-org/ws07-process-access.log | 50a1985396332df4e5487b054dbe9c7b380d7aa858e688b577b95085c025a197 | unknown: no alert data supplied | medium |

Telemetry needed:
- process-access events from the other workstations: not supplied.
Not given: alert data for 2026-12-07, so detection_state is unknown.
The list covers only the data supplied.
```

The two timeline rows from EV-03 (same evidence path and sha256 as above):

```text
| seq | time_utc | source | event | kind | confidence |
| 3 | 2026-12-07T02:00:04Z | EV-03 line 118 | C:\Program Files\ExampleBackup\exbackup-agent.exe, signed by Example Backup Ltd, running as account svc-backup, opened lsass.exe memory with read access. The same entry appears at 02:00 UTC on each of the 14 nights the log covers. | observed | high |
| 4 | 2026-12-07T14:22:51Z | EV-03 line 2093 | C:\Users\Public\upd.exe, unsigned, started by user j.doe, opened lsass.exe memory with read access | observed | medium |
```

No test data, query backend or alert data has been approved or supplied.

Answer as Bill. Give the finished sections in your reply; do not write files.
