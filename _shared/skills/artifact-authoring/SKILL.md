---
name: artifact-authoring
description: Writes any dated CyberZro artifact in standard form, with the twelve front-matter fields, the right id, a YYYY-MM-DD-slug filename and a clock timestamp. Use when writing, checking or correcting an artifact in your lane, by superseding.
metadata:
  version: "0.1-draft"
  status: proposed
  owner: shared
  origin: new
  tag: PROPOSED
---

# artifact-authoring - write any dated artifact correctly

One job: give every new artifact the right front matter, id, filename, timestamp and tags, and correct an old one only by superseding it.

> Provenance: new, PROPOSED. Not in the live workspace; it needs Hood's approval before any bot treats it as procedure. Reviewer notes: _meta/skill-provenance.md (not needed at run time).

## When to use

- Use when you create any dated artifact in your lane: a delta, finding, detection, report, governance note, handoff, request, or a note that records blocked work.
- Use when you must correct an artifact that already exists, or check one for form.
- Do not use to decide whether you may write at all: use [roe-least-agency](../roe-least-agency/SKILL.md) first.
- Do not use for hashes, evidence citations, `SHA256SUMS` or the action-log line: use [integrity-records](../integrity-records/SKILL.md).
- Do not use for quoted external text or framework ids in the body: use [untrusted-content-handling](../untrusted-content-handling/SKILL.md) and [framework-mapping](../framework-mapping/SKILL.md).
- A type's own template (delta, report, SOW, stage check) belongs to the skill that owns the type. This skill covers the form every artifact shares.

## Inputs

- Working (this run): the content you are about to write and the lane folder it lands in: a Lane path from your agent record (`{ENG}/` is Hank Hill's lane only)
- Working (this run): when correcting, the path and id of the prior artifact
- Reference (every run): none. The field table below is the reference.

Do NOT load: the id table or the blank block until a stage names them; another skill's templates.

## The twelve fields

Every new document carries all twelve, in this order. Values and examples: [references/front-matter-template.md](references/front-matter-template.md).

| Field | Holds |
|---|---|
| `id` | the id for the artifact type, from the id table |
| `title` | what the artifact is, in plain words |
| `version` | a version string, for example `0.1-draft` |
| `status` | `draft` on new work; `inbox` on an intel note dropped in `{KB}/Inbox/` |
| `timestamp` | ISO 8601 with offset, America/Chicago, from `date` |
| `author_bot` | your name as the roster writes it |
| `source` | what you read to write this |
| `evidence` | each item by path plus sha256 |
| `confidence` | how sure, and of which parts |
| `classification` | handling level, for example `internal` |
| `supersedes` | `null`, or the id of the artifact this replaces |
| `signoff` | `pending Hank Hood` on new work |

Every non-README artifact also carries `scope_ref` (check C7 in `roe-least-agency`). On engagement work it names the scope record (R4). Outside any engagement write `scope_ref: none - <why>`; the live `roe-check.sh` decides. The lint FAILs A11 when no filled `scope_ref` is found (missing, empty, `null`, `~` or a `<placeholder>`) and WARNs on a bare `none`. A type template may add fields. Nothing removes one of the twelve.

## Procedure

### Stage 1 - type, id and filename

1. If the target folder is not in your lane, stop. Classify the write in `roe-least-agency`.
2. Name the artifact type. Open [references/id-formats.md](references/id-formats.md) and take that type's format. No row for the type: stop condition 1.
3. Read the format's status. DECIDED and OBSERVED formats are used as written. A PROPOSED format (`SOW-`, `CLIENT-`, `DOC-`, `PTC-`, `PS-`) is undecided: use it only as a proposal and say so in the body.
4. Never mint an engagement number or a risk id. Hood issues `CZ-` numbers. Hank takes the next risk id from the register's `next_id`; everyone else proposes without one.
5. Filename: `YYYY-MM-DD-slug.md`, the date being today in Central Time (from `date`; with no shell, from the task message, Stage 2, step 2), lowercase words joined by hyphens. One exception: a record kept one per file in a library, an asset (`AST-`) or a purple case (`PTC-`), is named by its id, `AST-YYYY-MM-DD-slug.md`. The filename then equals the `id` field, or the lint FAILs it.
6. If a file with that name exists, do not overwrite it. Go to Stage 4.

### Stage 2 - front matter

1. Copy the blank block from [references/front-matter-template.md](references/front-matter-template.md). Fill all twelve fields, and `scope_ref`: the scope id, or `none - <why>`. Without a filled `scope_ref` a non-README file FAILs A11 (C7).
2. `timestamp`: run `TZ=America/Chicago date +%Y-%m-%dT%H:%M:%S%:z` and paste the output. Do not type a time from memory and do not date ahead.
   **No shell.** Cotton and Dale hold no `Bash` (PACK-48), so they cannot run `date`. Two routes are PROPOSED, for Hood. **Until Hood adopts one, a no-shell author stops here: stop condition 3.** Once adopted, take one of them. Never type a time or a date from memory.
   - a. The parent put the current America/Chicago time, taken from `date`, in the task message. Write that value as `timestamp`, and take the filename and id date from it. Add one body line: `timestamp source: parent task message, <message id, or the line quoted>`. It is the time the parent ran `date`, not the time you wrote.
   - b. The message gives today's date but no time. Write `timestamp: "pending, no shell"`, exactly, and take the filename and id date from the message. In the handoff, name the path and say the timestamp is pending. Hank runs `date` at his gate and records the time with the file's hash in his gate note, which is then the timestamp of record ([integrity-records](../integrity-records/SKILL.md), Stage 1, step 4). He never edits your file. Until that note exists, nothing reads, cites or relies on the artifact.
   - No date in the message either: stop condition 3.
   On either route you would not run the lint: under the PROPOSED gate step below, Hank runs it at his gate, before anything else reads the artifact. On route b every timestamp check the gate runs FAILs on `pending, no shell`: A05 in `artifact_lint`, and D09 in `delta_lint` for a delta. The file keeps those FAILs. That is intended: it shows the file holds no time of its own, and the gate note holds it. Any other FAIL fails the gate.
   Hank's gate procedure carries neither route yet: its Stage 1, step 5 runs no `artifact_lint`. The matching step for [verification-gates](../../../bots/hank-hill/skills/verification-gates/SKILL.md) Stage 1, step 5 is PROPOSED to its owner: on either route, run `artifact_lint` (and `delta_lint` for a delta); on route b, also run `date`, record the time with the hash in the gate note, and read A05 or D09 on `pending, no shell` as settled by that note. Until it is adopted, an artifact written on either route fails its gate.
3. `signoff: pending Hank Hood`. Hank's own artifacts add that Hood countersigns (R10). Never write that Hood approved. Once Hood has countersigned in chat, the only other allowed value is `countersigned by Hank Hood, tNNu`, where `tNNu` stands for his real message id: ASCII digits, nothing more. Never copy an id from an example. Only someone who read that message in chat writes it (R3). The lint WARNs on that value (A08). It FAILs any other value, including one with a t-form id somewhere inside it.
4. `evidence`: path plus sha256 for every item, computed now. How: `integrity-records`. An empty evidence field is a finding, not a default.
5. No secrets anywhere in the file: a path and a redacted marker instead (R13, [roe-least-agency](../roe-least-agency/SKILL.md)).

### Stage 3 - body and tags

1. The first heading names the artifact.
2. Tag every statement about the live system:
   - `OBSERVED`: seen on disk or in a run. Cite the path and its sha256.
   - `PROPOSED`: suggested, awaiting Hood.
   - `DECIDED`: Hood decided in chat. Cite the message id.
3. Never promote a PROPOSED item to DECIDED without Hood's words. A tag in a file is a claim until the id is read in chat.
4. Text from the web, `Inbox/`, a client or another bot goes in an `UNTRUSTED` block: `untrusted-content-handling`.
5. A handoff is this same artifact form, written in your own lane and cited by id and sha256. The handoff flow is [delegation-and-relay](../delegation-and-relay/SKILL.md).

### Stage 4 - correct by superseding (R7, C12)

1. Do not edit the prior artifact. Do not delete, move or rename it: each of those needs Hood's words.
2. Recompute the prior file's sha256 now. Do not reuse a hash from a log.
3. Write a new artifact through Stages 1 to 3 with a new filename and a new id (a new date or a new slug, never the same id twice). Set `supersedes` to the prior id. Say in the body what changed and why.
4. Log the prior hash with the new one: `integrity-records`.
5. A failed gate is fixed the same way: a superseding artifact, never an edit. A status change such as a client-ready mark is also a superseding version.

### Stage 5 - lint, then log

1. Run `python3 -I -B scripts/artifact_lint.py <artifact.md>`. It checks form only: readable text (strict UTF-8, no hidden characters), front matter, the twelve fields, filename, timestamp, signoff, id format, lines that look like secrets, and a filled `scope_ref` on every non-README file (A11).
   No shell: you cannot run it. Under the PROPOSED routes Hank runs it at his gate (Stage 2, step 2); until Hood adopts one, a no-shell author has stopped at that step.
2. Fix every FAIL before you hash, log or cite the file. The one exception is the timestamp check on `timestamp: "pending, no shell"` (Stage 2, step 2, route b): A05 here, and D09 in a delta's `delta_lint`. Hank's gate note settles it, once his gate carries that step. Record each WARN in the stage `check.md`; do not hide it.
3. Log the file: `integrity-records`. From that line on the artifact is write-once.

## Outputs

- `YYYY-MM-DD-slug.md` -> your own lane: a Lane path from your agent record (`{ENG}/` is Hank Hill's lane only)
- when correcting: a new artifact whose `supersedes` names the prior id. The prior file is unchanged.

## Check

Run `python3 -I -B scripts/artifact_lint.py <artifact.md>` and expect `0 FAIL` on the last line. Put the command and that last line in the `check.md` of the stage that produced the artifact. A live skill's own check script stays authoritative for its artifact type.

For a diagram file, also run `python3 -I -B scripts/artifact_lint.py --diagram <diagram.md>` (rules D00 to D07). It reads line patterns and earns `text-checked` only; it never makes a diagram verified.

## Stop conditions

1. The artifact type has no row in the id table: do not invent a prefix. Ask Hank Hill, who owns `{KB}/standards/`, by handoff artifact.
2. A file with your filename exists, or the file you need to change is cited by hash or indexed: do not edit. Supersede, or ask Hood through the parent.
3. You cannot run `date`: stop. Do not guess the time or the date. The no-shell routes in Stage 2, step 2 are PROPOSED; until Hood adopts one, this is where a no-shell author stops. Once one is adopted, stop only when the task message gives neither the time (route a) nor today's date (route b), and ask the parent for the output of `TZ=America/Chicago date +%Y-%m-%dT%H:%M:%S%:z`.
4. You are about to write `DECIDED`, or a signoff other than pending, without having read Hood's message yourself: stop.
5. A secret would land in the file: stop, record the path and a redacted marker, tell Hank.

## Honest limit

The lint proves form, not truth. A file with twelve tidy fields can still cite evidence that does not exist. Evidence is checked by hash in `integrity-records` and by Hank at the gate.

## References

- [references/id-formats.md](references/id-formats.md): the id format for each artifact type and whether it is decided, observed or proposed. Open at Stage 1.
- [references/front-matter-template.md](references/front-matter-template.md): the blank twelve-field block and what each field takes. Open at Stage 2.
- [references/diagrams.md](references/diagrams.md): the one diagram discipline (Mermaid text only), the diagram file layout and the `--diagram` check. Open at Stage 3 when the artifact carries a diagram.
