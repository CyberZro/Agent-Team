# field-schema - what a risk entry holds

Re-derived from the brief, section 7.1 and 7.2. Open at Stage 2 of [risk-register](../SKILL.md).

Field names, the category values, the status values and the id format are OBSERVED (verbatim from the brief). The "Meaning" column is this pack's reading unless it says "brief". The live register wins.

## File shape [OBSERVED]

- One file: `{WS}/governance/risk-register.md`.
- Front matter holds `next_id`. It was 30 at the snapshot. Read the live value, never this one.
- One block per risk follows. The block syntax was not seen: see [blank-entry.md](blank-entry.md).
- Id format: `R-YYYY-NNN`. A new id always comes from `next_id`.

## Required fields [OBSERVED]

| Field | Meaning |
|---|---|
| `id` | `R-YYYY-NNN`, taken from `next_id` (brief) |
| `title` | one line that names the risk |
| `category` | one of `agent`, `skill`, `engagement`, `kb` (brief) |
| `description` | what can go wrong, and why it matters |
| `severity` | values seen in the snapshot: `high`, `medium`, `low`. The full list is not recorded in the brief. |
| `owner` | who must act. Seen form: a name with the role in brackets, several owners split by semicolons, for example `Hank Hood (approves); Hank Hill (proposes and appends)`. |
| `due` | a date, `YYYY-MM-DD`. Required on every risk (brief). |
| `status` | one of `open`, `mitigating`, `accepted`, `closed` (brief) |
| `evidence` | path plus sha256, or equivalent. Closure is not allowed without it (brief). |
| `history` | dated lines, append-only. A past line is never rewritten (brief). |

## Optional fields [OBSERVED names]

| Field | Meaning |
|---|---|
| `label` | not recorded in the brief |
| `previous_due` | the due date before a re-date |
| `due_source` | where the due date came from, for example a proposed date that Hood has not confirmed |
| `mitigation_plan` | what will reduce the risk, and who does it |
| `verification_plan` | how the mitigation will be proven |
| `engagement` | the `CZ-YYYY-NNN-client` id, when the risk belongs to one engagement |
| `related` | other risk ids |
| `prior_ids` | ids the item had before it entered the register. The snapshot titles carry older ids such as `G-2026-11-29-01` and `T-01`. Whether the live entries hold them in this field is not recorded in the brief. |
| `framework` | framework ids, each with its edition. Rules: `framework-mapping`. Framework fields in the register were unverified at the snapshot (R-2026-029). |

## The proposed-date label [OBSERVED]

A due date Hood has not confirmed is labelled in the live register as a proposed date for Hood to confirm. The brief quotes the label as `proposed date - Hood to confirm`, written there with a long dash. It stays a proposal until Hood re-dates it. Copy the label from a live entry, not from this file.

## Status transitions

The four values are OBSERVED. The table is PROPOSED from the usage rules in the brief.

| From | To | Needs |
|---|---|---|
| (new) | `open` | all required fields, owner and due date |
| `open` | `mitigating` | a `mitigation_plan` and a history line |
| `open`, `mitigating` | `closed` | evidence: path plus sha256 or equivalent |
| `open`, `mitigating` | `accepted` | Hood's own message, cited by id in the history line |
| `closed`, `accepted` | anything | not recorded in the brief. PROPOSED: do not reopen in place. Add a new entry and link the old one with `related`. |

## History line [PROPOSED form]

The brief says history is append-only and does not show a line. Use the form of the newest line in the live register. If there is none to copy:

`YYYY-MM-DD HH:MM CT | <who> | <what changed and why> | <evidence path and sha256, or Hood message id>`

Take the time from `date`. Never write a future time.

## What the live check covers

The brief records only the result line: block count, a count per status, and `next_id`. Its tree also lists negative-test copies of the register whose names point at an accepted risk with no Hood id, a low `next_id` and a missing owner. What else the script checks is not recorded in the brief. Run it. Do not guess its rules.
