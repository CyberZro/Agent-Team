# timeline-and-evidence-index - the two tables and their column rules

Open at Stages 2 and 3 of the skill. PROPOSED, like the skill. Copy a table into its own artifact under the standard front matter.

`scripts/timeline_lint.py` reads these exact column names. Keep them. Do not put a pipe character inside a cell. It reads both files with the pack's shared strict reader: a table, row or cell inside an HTML comment does not count, and a hidden or line-breaking character (a zero-width space, U+2028), a word that mixes scripts (a Cyrillic letter in a path) or front matter that does not parse makes the file unreadable (I00 for the timeline, I06 for the index).

The rows below are invented examples. An `evidence/` folder under `{KB}/blueteam/` is PROPOSED here: the brief records one only under `{KB}/recon/`.

## Evidence index

One row per supplied file. Build this before the timeline: timeline rows cite it.

```markdown
| ev_id | path | sha256 | supplied_by | received_ct | type | covers_utc | source_tz | handling |
|---|---|---|---|---|---|---|---|---|
| EV-01 | {KB}/blueteam/evidence/2026-12-07-example-com/app.log | <64 hex> | Hank Hill | 2026-12-07T09:10:00-06:00 | application log | 2026-12-07T13:00:00Z to 2026-12-07T15:00:00Z | UTC | restricted |
```

| Column | Rule |
|---|---|
| `ev_id` | `EV-NN`, never reused inside one incident |
| `path` | where the file was supplied. Do not move it to make the path tidy. |
| `sha256` | computed by you, this run, 64 lowercase hex |
| `supplied_by` | the person or bot who gave it to you, and the artifact or message that says so |
| `received_ct` | Central Time from `date`, when you first read it |
| `type` | log, export, screenshot, note, artifact |
| `covers_utc` | first and last event time in the file, or `unknown` |
| `source_tz` | the zone the source states. `unknown` if it does not. |
| `handling` | classification, and `contains secret: path only` when it applies |

Under the table, add a `SHA256SUMS` over any evidence folder in your own lane. Evidence that sits in another bot's lane is cited, never re-hashed into their folder.

## Timeline

One row per event. A gap is a row.

```markdown
| seq | time_utc | time_ct | source | event | kind | evidence_path | sha256 | confidence |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-07T14:03:22Z | 2026-12-07T08:03:22-06:00 | EV-01 line 4412 | first request to the admin route from an address not seen before | observed | {KB}/blueteam/evidence/2026-12-07-example-com/app.log | <64 hex> | high |
| 2 | unknown | unknown | EV-02 page 1 | screenshot shows the setting already changed | observed | {KB}/blueteam/evidence/2026-12-07-example-com/shot.png | <64 hex> | low |
```

| Column | Rule |
|---|---|
| `seq` | 1, 2, 3 in time order. Rows with an unknown time go where the evidence best places them, and say why in `event`. |
| `time_utc` | `YYYY-MM-DDTHH:MM:SSZ`, or `unknown` |
| `time_ct` | the same instant with its Central Time offset: `-06:00` in standard time, `-05:00` in daylight time. `unknown` only when `time_utc` is `unknown`. |
| `source` | the `ev_id` and a locator: line, record id, page, timestamp in the file |
| `event` | what the source shows, in neutral words. No conclusion about who or why. |
| `kind` | `observed` (the source shows it) or `inferred` (you conclude it from other rows; name them in `event`) |
| `evidence_path` | the `path` of the index row |
| `sha256` | the `sha256` of the index row |
| `confidence` | `high`, `medium` or `low`. An unknown time is always `low`. |

## Rules for both tables

- Both times are required because sources are usually in UTC and the team works in Central Time. A row with one time is incomplete.
- State the conversion once above the table: the source zone, the offset used, and whether daylight time applied on that date.
- Clock skew between sources is real. If two sources disagree, keep both rows and say so. Do not average.
- Never paste raw log text into a cell. Summarise in `event`; quote under the table in an `UNTRUSTED` block if the exact text matters.
- End the timeline with three short lists: what is established, what is inferred, what is unknown.
- Say in one line which sources were not supplied. A missing log reads as a quiet period unless you say otherwise.
