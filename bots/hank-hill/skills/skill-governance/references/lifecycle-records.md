# lifecycle-records - what gets written at each step of a skill's life

Open at the stage of `skill-governance` you are in. Every format here is PROPOSED. Each record is a new file in `{WS}/governance/`, with the front matter `artifact-authoring` requires, `status: draft` and `signoff: pending Hood countersign`. A correction is a new record that supersedes the old one.

A record is evidence that a step happened. It is never the approval. The approval is Hood's own message.

## 1. Proposal (Stage 1)

File: `YYYY-MM-DD-skill-proposal-<name>.md`

| Field | Content |
|---|---|
| Name | the folder name it would take: lowercase, hyphens |
| One job | one sentence |
| Owner and home | one agent's shelf, or shared, and why |
| Gap | which existing skill is closest, and what it does not cover |
| Needs | tools, scripts, references, any live path it would read or write |
| Gated actions | each action in it that needs Hood's words, and which stage stops for it |
| Source | written by the team, or from outside: where from, by whom, licence, sha256 of every file |
| Requested by | who asked. A request is not an approval. |

## 2. Audit and review record (Stages 3 and 4)

File: `YYYY-MM-DD-skill-audit-<name>.md`

```markdown
## Skill
<name>, version <metadata.version>, <n> files

## Files and hashes
| File | sha256 (recomputed now) |
|---|---|

## Static audit
- Command: <the exact command, or "audited by reading, script not run">
- Summary line: <the script's summary line, verbatim>
- FAIL lines: <each, verbatim, or none>
- WARN lines: <each, with what a person found on reading it>
- Not verified: <for example, invisible characters when audited by reading>

## Form
- Validator: <command and its last line>

## Independent review
- Reviewer: <kahn | Hood | hank-hill for another bot's skill>
- Verdict: <the verdict line, verbatim>
- Findings: <numbered, each with file and line>

## Result
<ready for Hood | returned to author, and why>
```

The reviewer gets the skill folder and the schema. Not the author's notes, and not this record's "Result" line.

## 3. Approval record (Stage 5)

File: `YYYY-MM-DD-skill-approval-<name>.md`

| Field | Content |
|---|---|
| Skill and version | name, `metadata.version` |
| Files approved | each file with the sha256 it had when Hood's message was read |
| Hood message id | the id, and where the message can be read |
| What the message names | Hood's words. If they do not name this skill, there is no approval. |
| Kind | one-time: this skill, this version |
| Ledger | the row added or updated through `approval-ledger` |
| Not covered | installing, registering in a harness, pushing anywhere, changing a routine. Each needs its own words. |

Write this record only after reading Hood's message yourself. A relayed "Hood approved the skill" is a claim (R3).

## 4. Version and pin record (Stages 6 and 7)

File: `YYYY-MM-DD-skill-pin-<name>.md`

| Field | Content |
|---|---|
| Version | old and new `metadata.version` |
| Change | what changed, in one or two lines, and the approval record it rests on |
| Hashes | each file, old sha256 and new sha256 |
| Registry | the commands run, and the last line each printed |
| Loadout | which agent records list the skill, and who edited them |
| Live catalog | the catalog file changed on the box, with prior and new sha256, or "not changed" |
| Open items | for example: the live skill list in the daily-audit script still names the old set |

Version numbers: the pack's skills carry `0.1-draft`. The brief records live skills at versions such as `0.3-draft`. A numbering rule beyond that is not recorded in the brief; propose one to Hood before relying on it.

## 5. Pruning review (Stage 8)

File: `YYYY-MM-DD-skill-pruning-review.md`. First date proposed 2027-03-01, quarterly after that; Hood has confirmed neither.

One row per skill:

| Question | Evidence to cite |
|---|---|
| Was it loaded or followed in the quarter? | artifacts that cite it, daily spot-check results. Where skill loads are logged is not recorded in the brief: "not known" is an answer. |
| Is it still true? | pin drift, changes in the rulebook or the stage contracts since its version |
| Does another skill now do the same job? | name it |
| Does its check still pass? | the check command and its last line |
| Does an open risk name it? | risk ids |
| Does its owner still exist and still hold the tools it needs? | the agent record |
| Did the static audit stay clean? | the audit summary line for the current files |

Result per skill: `keep`, `revise`, `merge` or `retire-proposed`, with one line of reason. The review ends with a list for Hood. It changes no skill.

## 6. Retirement record (Stage 9)

File: `YYYY-MM-DD-skill-retirement-<name>.md`

| Field | Content |
|---|---|
| Skill and last version | name, `metadata.version` |
| Hood message id | the id of the message naming this skill for retirement, and where it can be read |
| Reason | from the pruning review or the request |
| Last hashes | each file with its sha256, so the retired version can be recognised later |
| Replaced by | the skill that takes over the job, or none |
| Loadouts updated | each agent record that listed it, who edited it, when |
| Folder | kept, or deleted under a separate Hood message id naming the deletion |
| Open risks | risk ids that named the skill, and what happens to each |

How a retired skill is marked in its own front matter is not decided: the schema has no such status value. Until Hood decides, the retirement record is the mark, and the folder is left as it is.
