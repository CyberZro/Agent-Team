# front-matter-template - the blank twelve-field block and what each field takes

Open at Stage 2 of `artifact-authoring`. The field list and order are OBSERVED (handoff brief, section 12.4, repeated in its Part 2, section 7). The value notes mix what the brief shows with PROPOSED guidance, marked per row. A type's own live template wins where it differs.

## The blank block

Copy this to the top of the new file. Fill every field. Keep the order.

```yaml
---
id:
title: ""
version: "0.1-draft"
status: draft
timestamp: ""
author_bot:
source: ""
evidence: ""
confidence: ""
classification:
supersedes: null
signoff: pending Hank Hood
scope_ref:
---
```

Also fill `scope_ref` (see [Fields outside the twelve](#fields-outside-the-twelve)): the scope id, or `none - <why>`. It is not one of the twelve, but a file that is not a README needs it (C7): without a filled value the lint FAILs A11.

Quote any value that holds a colon, a hash sign or a leading bracket. Keep each value on its own line: older live check scripts read an empty value as the next line (R-2026-027, not approved for a fix), so never leave a field blank.

What `scripts/artifact_lint.py` reads (A01, A04, A05) [PROPOSED]:

- The file is plain UTF-8 text. A hidden or line-breaking character anywhere (zero-width space, a bidi mark, U+2028, a lone carriage return) FAILs, and so does a word that mixes Latin letters with a look-alike letter from another script. The lint names the line.
- One `key: value` per line, a space after the colon. A key written twice (also `Signoff` beside `signoff`), `key : value` and a quoted key FAIL. A quoted value may be followed by a ` # comment`; the comment is dropped.
- Dates, times and ids use ASCII digits 0-9. A fullwidth or Arabic-Indic digit is not a digit to the lint.
- The timestamp offset has minutes 00 to 59 and is at most 14:00. The `date` command below always writes it that way.

## What each field takes

| Field | Write | Seen in the brief | Tag |
|---|---|---|---|
| `id` | the format for the type, from [id-formats.md](id-formats.md) | `CZ-HANDOFF-CLAUDE`, `REC-2026-12-05-example-com-delta` | OBSERVED |
| `title` | what the artifact is, in plain words | a quoted sentence | OBSERVED that it exists; wording is yours |
| `version` | a version string | `0.1-draft`, `0.3-draft`, `0.11` | OBSERVED |
| `status` | `draft` for new work | `draft`; `active` on a scope record in force; a detection stays `draft` until tested | OBSERVED values; the full set is not recorded in the brief |
| `timestamp` | output of `TZ=America/Chicago date +%Y-%m-%dT%H:%M:%S%:z`. No shell (Cotton, Dale): the parent's `date` value from the task message, or `"pending, no shell"`, which the lint FAILs (A05) and Hank's gate note settles ([SKILL.md](../SKILL.md), Stage 2, step 2) | `2026-12-06T03:34:05-06:00` | format OBSERVED; command and no-shell route PROPOSED |
| `author_bot` | your name as the roster writes it | `Hank Hill` | OBSERVED |
| `source` | what you read, and when | "Read from disk on 2026-12-06 (America/Chicago): ..." | OBSERVED |
| `evidence` | each item by path plus sha256, or the id and sha256 of the artifact that holds it | "Hashes in section 1.3 and in STATUS.md; action log ..." | OBSERVED that it cites paths and hashes; the exact layout is not recorded in the brief |
| `confidence` | how sure, and of which parts | "high for facts quoted from disk; medium for anything marked PROPOSED" | OBSERVED as free text; no fixed scale is recorded in the brief |
| `classification` | the handling level | `internal`; `restricted` on a scope record | OBSERVED values; the full set is not recorded in the brief |
| `supersedes` | `null`, or the id of the artifact this one replaces | `null` | OBSERVED for `null`; the replacing form is PROPOSED |
| `signoff` | `pending Hank Hood` | "pending Hank Hood. Authored by Hank Hill, so Hood countersigns."; `pending Hood countersign` on Hank's daily note | OBSERVED |

## Fields outside the twelve

| Field | When | Source |
|---|---|---|
| `scope_ref` | every artifact that is not a README (C7). A scope record writes `scope_ref: self`. Outside any engagement: `none - <why>` [PROPOSED; the brief gives no value for that case]. The lint FAILs A11 on a non-README file when no filled `scope_ref` is found in the front matter or on a visible body line (not in an HTML comment or a code fence): missing, empty, `null` or `~` in any case, or a `<placeholder>` left from a template. It WARNs on a bare `none`. | C7 and R4 in `roe-least-agency`; brief section 5, Stage 1 |
| `roe_ref` | every engagement artifact that depends on an RoE (red-team work) | R4; brief section 5, Stage 5 |
| `authorization` | the brief's own front matter names the Hood message that asked for the file | OBSERVED in the brief's front matter; not one of the twelve |
| anything a type template adds | as that template says | the owning skill |

Extra fields never replace one of the twelve.

## When the artifact supersedes another [PROPOSED form]

```yaml
supersedes: REC-2026-12-05-example-com-delta
```

Then, in the body, one short section:

```
## Supersedes

- Prior: <prior id>, <prior path>, sha256 <hash recomputed now>
- What changed: <one or two lines>
- Why: <one line>
```

The prior hash also goes in the action log (`integrity-records`).

## Signoff, said plainly

- New work is always `pending Hank Hood` (Hank's daily note: `pending Hood countersign`). An agent never signs off its own work (R10).
- After Hood countersigns in chat, the one other value is `countersigned by Hank Hood, tNNu`, where `tNNu` stands for his real message id: in ASCII digits and nothing more. Never copy an id from an example; take it from the message you read. It is written only after reading that message in chat. The id in the file is still a claim to the next reader (R3), so the lint gives it a WARN (A08).
- Any other value FAILs A08, also one that holds a t-form id somewhere in other words ("approved by Hank Hill t1u", "self-approved, no review needed t1u"). A parent reminder id (`pt12u`) never counts.
- Hank signing a record attests that it matches Hood's message. It does not replace Hood's approval (brief 11.2).
