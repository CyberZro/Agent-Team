# detection-gap-list - the gap table, its column rules and its gate

Open at Stage 5 of the skill. PROPOSED, like the skill. Copy the table into its own artifact under the standard front matter (`artifact-authoring`).

The list is the one thing this skill hands to `detection-engineering`. It says what was missed and where the data showed it. It does not say how to detect it: no rule, no query, no field filter, no framework id. Those are `detection-engineering`'s job. The rows below are invented examples.

## Where it goes

- File: `YYYY-MM-DD-<slug>-detection-gaps.md` in `{KB}/blueteam/`, beside the timeline and evidence index of the same incident.
- Id: the incident id with `-detection-gaps` added, for example `IR-2026-12-07-example-com-detection-gaps`. The format is a proposal; Hood decides.
- One list per incident version. A correction is a new version that supersedes; never edit a hashed list.

## Gap table

One row per event that no detection saw, or saw late. An event a detection saw on time is not a gap and has no row.

```markdown
| gap_id | behaviour | log_source | timeline_seq | evidence_path | sha256 | detection_state | confidence |
|---|---|---|---|---|---|---|---|
| G-01 | a scheduled task was created by an account that had never created one | EV-03 endpoint process log; covers host WS-07 only | 6 | {KB}/blueteam/evidence/2026-12-07-example-com/ws07-process.log | <64 hex> | unknown: no alert data supplied | medium |
| G-02 | the first request to the admin route from an address not seen before | EV-01 application log; covers all web nodes | 1 | {KB}/blueteam/evidence/2026-12-07-example-com/app.log | <64 hex> | late: 42 min | high |
```

| Column | Rule |
|---|---|
| `gap_id` | `G-NN`, never reused inside one incident |
| `behaviour` | what an observer would see, in one sentence of neutral words. Describe the action, not the thing that carried it: a file hash, an address or a tool name is an indicator, and stays in the timeline row. No conclusion about who or why. |
| `log_source` | the `ev_id` and type of the source that showed it, then its coverage as supplied: which hosts, systems or accounts it covered, or `coverage unknown`. Coverage is what `detection-engineering` writes its blind spots from. |
| `timeline_seq` | the `seq` of the timeline row or rows that show the event, separated by commas. Observed or inferred rows only; never a gap row. |
| `evidence_path` | the `evidence_path` of that timeline row. Several rows: the first one's, and the rest are reached through `timeline_seq`. |
| `sha256` | the `sha256` that goes with `evidence_path`, copied from the evidence index, never from a message |
| `detection_state` | from supplied alert data only: `none` (the alert data covers the time and shows no alert) or `late: <N> min` (the first alert came N minutes after the event). With no alert data, write `unknown: no alert data supplied`. Silence in the logs is never `none`. |
| `confidence` | `high`, `medium` or `low`, and never higher than the timeline row it cites |

Do not put a pipe character inside a cell. No script checks this table: read each row against its timeline row and its index row before Stage 6.

## Under the table

- **Telemetry needed:** each timeline `gap` row (a stretch with no data) and each source that was never supplied, one line each. These are not detection gaps: no detection can be written for data nobody has. They are a request for a human, sent through `delegation-and-relay`.
- **Not given:** the alert data you were not given, if any. Without it every row reads `unknown`, and the list says so in one line.

## Gate and handoff [PROPOSED]

The gap list has no V gate of its own. Until Hood decides which gate admits one, this is the proposal, and `detection-engineering` names the same one under its Inputs:

1. The list is part of the Stage 6 package. The incident's `check.md` must read `pass`.
2. The handoff artifact lists the gap list by id and sha256 and asks Hank to accept it.
3. Hank accepts it by a note that names the gap list's id and its sha256. That note is the gate. `detection-engineering` cites it in each detection's `gate_ref`.
4. When the incident concerns Hank's own artifacts, routines or lane, the handoff goes to Hood through the parent agent, and Hood's own message, cited by id, stands in for Hank's note.
5. A new version of the list has a new sha256 and needs a new acceptance. A note naming the old hash does not carry over.
6. A relayed "Hank is fine with it", or the list's own front matter, is not acceptance. Writing the list is not its gate.

## Honest limit

The list covers only the data you were given. An event in a log nobody supplied is missing from it, not absent from the incident. Say so in one line under the table.
