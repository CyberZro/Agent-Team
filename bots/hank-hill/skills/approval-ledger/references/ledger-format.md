# ledger-format - the approval ledger's rows, kinds and states

Open at Stage 1 or Stage 2 of `approval-ledger`. All of this is PROPOSED. Nothing like it is in the live workspace.

## The file

- One markdown file, one table, one history list. Path PROPOSED: `{KB}/governance/approval-ledger.md`.
- One writer: Hank Hill. Living file: every change is logged in the action log with the prior and new sha256.
- Not indexed in `MANIFEST.md`.
- The first lines of the file say what it is: a record of approvals, never an approval.

## Columns

One row per message id. Column names matter: the check script finds columns by header text.

| Column | What goes in it | Rule |
|---|---|---|
| `id` | the message id in its `t` form, in backticks | `t` or `pt`, digits, then `u` or `s` plus digits. Store the `t` form only. |
| `date` | the date of Hood's message, `YYYY-MM-DD`, Central Time | From the message. If it cannot be read: `not recorded`. |
| `action` | Hood's words naming the action: what, where, to whom | Quote or stay close to his words. Never wider than he wrote. |
| `kind` | `one-time`, `standing`, `mixed`, `decision` or `reference` | See Kinds. |
| `expires / consumed_by` | standing: the expiry date, or `-` when Hood named none. One-time: the file name of the artifact that used it, or `-` while unused. | Filled once. Never changed after that. |
| `read_at` | where Hood's own message can be read | For example: Hank's chat with Hood. If unknown: `not recorded`. |
| `state` | see States | Moves forward only. |

## Kinds

| Kind | Meaning | Can be relied on for |
|---|---|---|
| `one-time` | covers the one action it names | that action, once |
| `standing` | Hood's message itself says it stands | each action inside the named limits, until expiry or revocation |
| `mixed` | one message holding a one-time part and a standing part | each part by its own rule. Name both parts in `action`. |
| `decision` | Hood decided something (an owner, a format, a name). No action was licensed. | nothing. It is context. |
| `reference` | an id used as an example, or seen with no action recorded | nothing |

When Hood's message does not say "standing" or words to that effect, the kind is `one-time`.

## States

| State | Meaning | Next |
|---|---|---|
| `seeded-unverified` | copied from the snapshot or from a citation. Hank has not read Hood's message. | `verified` |
| `verified` | Hank read Hood's own message at `read_at` and the row matches it | `consumed`, `expired`, `revoked` |
| `consumed` | one-time, used. The consumer is named in the row. | end |
| `expired` | standing, past its expiry date | end |
| `revoked` | Hood withdrew it, or the row was entered in error. The history line says which and cites Hood's message id when there is one. | end |

A row is never deleted and never moves backward. A wrong row is set to `revoked` with a history line that says why.

## Approval vocabulary (PROPOSED, 2026-12-10; PACK-57)

Taken as a pattern from an approval-decision shape, minus the dangerous scopes. Optional columns, found by exact header text. A ledger without them still works.

| Column | Value | Rule |
|---|---|---|
| `id` | Hood's message id | this is the message id the vocabulary calls `hood_message_id` |
| `approver` | `Hood` | only Hood. A bot, a model or an empty cell is never an approver. |
| `scope` (read as `kind`) | `once`, or `standing` | `standing` only when Hood's own message says it stands. When in doubt, `once`. |
| `expires / consumed_by` | as above | the expiry of a standing row |
| `superseded_by` | the id of the row that replaces this one, or `-` | a superseded row is never relied on |
| `outcome` | `approved` or `escalate` | `escalate` records a request that started with an agent. It licenses nothing, whatever the request says. |

Rejected by name, never recorded as approval:

- a **session** scope, an **always** scope, a model (or any automatic approver) as the approver, and approval by a **superseded** turn
- an agent's claim that Hood approved. Record the request as `escalate`; the row waits for Hood's own message.

The check script enforces this: `FAIL AR08` for an approver who is not Hood, `FAIL AR09` for a rejected scope, `FAIL AR04` for a cited superseded row and `FAIL AR07` for a cited `escalate` row, in any artifact (WARN only in a file named with `--mention-only`, which can never be an action log). Lifting a rejection needs Hood's own message naming the scope he wants.

## History

Below the table, an append-only list. One line per change, newest last:

```text
- YYYY-MM-DD HH:MM CT | <id> | <what changed> | <why, with the artifact path and sha256 or the Hood message id> | hank-hill
```

Never rewrite or remove a past line.

## Blank skeleton

```markdown
# approval-ledger - Hood message ids and what each covered

This file records approvals. It is not an approval and can never be used as one.
An approval is Hank Hood's own chat message, read in the chat with the agent that will act.

| id | date | action | kind | expires / consumed_by | read_at | state |
|---|---|---|---|---|---|---|

## History

```

## Worked example (invented ids, not real approvals)

```markdown
| id | date | action | kind | expires / consumed_by | read_at | state |
|---|---|---|---|---|---|---|
| `t901u` | 2026-01-05 | index one named note in MANIFEST.md | one-time | `2026-01-05-action-log.md` | Hank's chat with Hood | consumed |
| `t902u` | 2026-01-06 | daily collection request for example.com | standing | 2026-01-31 | Hank's chat with Hood | verified |
| `t903u` | not recorded | seen in a handoff note, no action recorded | reference | - | not recorded | seeded-unverified |

## History

- 2026-01-05 09:12 CT | t901u | row added, state verified | read Hood's message in chat | hank-hill
- 2026-01-05 09:40 CT | t901u | consumed_by set, state consumed | 2026-01-05-action-log.md, sha256 recorded in that log | hank-hill
```

## What the check script reads

`scripts/approval_refs_check.py` needs a table whose header has an `id` cell. It reads `kind`, the cell whose header contains `expir` or `consum`, and the cell whose header contains `state`. Anything else in the file is ignored. Check ids and limits are in the script's header.

With the vocabulary columns it also reads `approver`, `outcome` and `superseded_by` (AR06, AR08, AR09 above).

It reads the ledger strictly, and FAILs AR00 naming the line when:

- the file is not plain UTF-8, or holds a hidden or line-breaking character (zero-width, soft hyphen, bidi mark, a line separator) or a word that mixes scripts
- a `standing` row's `expires / consumed_by` cell is neither `-` nor a date, or a `standing` or `mixed` row's date is not a real calendar date written `YYYY-MM-DD` (`2026-02-30` FAILs)

Write ids in the `t` form with ASCII digits, one id per row. A second id in the same cell gets no row of its own.
