# triage-record - the layout of one triage record and its blocks

Open at Stages 2, 3, 5 and 6 of the skill. PROPOSED, like the skill. Copy the blocks into one artifact under the standard front matter (`artifact-authoring`). The id format `TRI-YYYY-MM-DD-slug` is a pack proposal: say in the body that it is undecided. Every value below is an invented example.

## Sections, in this order

1. **Request**: who asked, by message id or artifact id and sha256; who supplied each export; the scope record, or `scope_ref: none - <why>`.
2. **Exports**: one row each: path as supplied, sha256 from `sha256sum` this run, source type, how it was produced (as the supplier said, or `unknown`), the zone it states (or `unknown`).
3. **Preconditions and coverage**: the two tables from `telemetry-preconditions.md`.
4. **Stack log**, **Pivot log**, **Scope**: the tables below.
5. **Verdicts**: one block per alert.
6. **Escalations**: one line per escalated alert, naming the handoff artifact.
7. **Tuning notes**: one block per pattern.
8. **Asks and gaps**: what was not supplied and would change a verdict, as a request for a human.
9. **Honest limit**: one line: what this export could not show.

## Stack log

One row per `stack_count.py` run. Paste the command and its last line exactly; summarise only the rows you read.

```markdown
| run | command | last line | rows read and why |
|---|---|---|---|
| S-01 | `python3 -I -B scripts/stack_count.py exports/ws.csv --field Image --time UtcTime` | `stack_count: 1990 row(s) counted, 41 group(s), 0 FAIL, 0 WARN` | the 3 images seen once, lines 812, 1404, 1777 |
```

## Pivot log

One row per hop, each a `stack_count.py` run with `--where <field>=<value>`, logged in the stack log too. Three hops at most, then stop and say so.

```markdown
| hop | from (field = value) | field searched | window | lines found | new indicators |
|---|---|---|---|---|---|
| P-01 | Image = `C:\Users\Public\x.exe` (the alert) | ProcessId, ParentImage | alert time +- 1 h | 812, 815, 820 | account `svc-backup` |
| P-02 | account = `svc-backup` | TargetUserName | same | 1404, 1406 | host `fs-01` |
| P-03 | host = `fs-01` | Computer | same | none in this export | none: `fs-01` events not supplied |
```

## Scope

One row per host, account and indicator the pivots reached.

```markdown
| item | value | first_seen | last_seen | lines | basis | reached by |
|---|---|---|---|---|---|---|
| host | `ws-0142.example.com` | 2026-12-07T14:03:22Z | 2026-12-07T14:31:10Z | 812, 820 | observed | the alert |
| account | `svc-backup` | 2026-12-07T14:09:40Z | 2026-12-07T14:12:03Z | 1404, 1406 | observed | P-01 |
| host | `fs-01.example.com` | unknown | unknown | none | not in export | P-02: a logon to it is recorded on ws-0142 only |
| account | `adm-07` | - | - | none | inferred: the same session id appears on line 1406; confirm with the DC export | P-02 |
```

`basis` is one of `observed` (a line shows it), `inferred` (write the reasoning and what would confirm it) or `not in export` (goes to Asks). An inferred row never becomes observed without a line.

## Verdict block

Copy one block per alert.

```markdown
### ALERT-NN - <alert or rule name, as the export writes it>

- Alert row: <export path>, line <n>, sha256 <64 hex>; or: the lead named in the request
- What fired: <rule name, rule id, severity, as the export writes them>
- Verdict: true positive | benign true positive | false positive | undetermined
- If true, severity: high | medium | low, and why
- Confidence: high | medium | low, and why
- Why: <two or three sentences a reader can check against the rows below>
- Expected because (benign true positive only): <the record that makes it expected, by id; a person's statement is cited as a claim>
- Missing to decide (undetermined only): <the field family or time span, from the precondition table>
- Next: escalate to incident-response-support | tuning note TN-NN | none
- State: draft verdict; no action taken, scheduled or staged

| ev | export path | sha256 | lines | time as written | field = value seen | basis | note |
|---|---|---|---|---|---|---|---|
| E-01 | exports/ws.csv | <64 hex> | 812 | 2026-12-07T14:03:22Z | Image = `C:\Users\Public\x.exe` | observed | not seen anywhere else in the export (S-01) |
```

Rules for the block:

- Every evidence row carries the export's sha256 from Stage 1. A verdict with no evidence row is not written.
- Quote free text (a command line, a message, a URL) only inside an `UNTRUSTED` block: `untrusted-content-handling`.
- `If true, severity: high` means a credential or session may be in unknown hands, code ran on a host for an unknown party, a privileged account or a security control changed, or data left. An `undetermined` alert rated high is escalated like a true positive.
- No framework id from memory. A technique is named in words, with `id: unverified - needs source`.

## Tuning note block

```markdown
### TN-NN - <rule or alert name>

- State: PROPOSED tuning note, not applied
- From: ALERT-NN (false positive | recurring benign true positive)
- Pattern that matched: <field = value pairs>
- How often: <stack run id and its row for this pattern, for example "S-02: 214 rows, 2026-12-01 to 2026-12-07">
- Example lines: <export path>, sha256 <64 hex>, lines <n, n, n>
- Change, in words: change the logic (it matches a whole class of normal activity) | a narrow suppression for one known benign actor | no change, accept the noise; and why
- Benign actor, for a suppression: at least two of its attributes (full path and account, full path and parent), never the field the behaviour depends on, and the record that shows it is benign, by id
- What it would stop seeing: <the behaviour the change would also hide>
- Test against: benign lines <export path, lines>; a positive case is needed and not supplied
- Hand to: detection-engineering, cited by this record's id and sha256
```

The note proposes; it changes nothing and measures nothing: a count from a supplied export is a triage count, not a tuning measurement, which needs data Hood approved. `detection-engineering` decides between a logic change and a suppression with its own tuning method. Tuning, suppressing or disabling a live rule is a production change: Hood's words, a human's action.
