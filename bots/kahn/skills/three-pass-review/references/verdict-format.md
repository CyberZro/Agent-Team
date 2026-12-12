# verdict-format - the fixed verdict block

Open every run of `three-pass-review`, at Stage 5. PROPOSED. The block is the whole output: it goes in Kahn's final message and nowhere else.

## The verdict words

Exactly three, lowercase, written on the `verdict:` line:

| Word | When |
|---|---|
| `fail` | at least one blocker |
| `pass-with-conditions` | no blocker, at least one condition |
| `pass` | no blocker and no condition |

No other word. Not "conditional pass", not "pass with comments", not "needs discussion". If the artifact cannot be read there is no verdict word at all: see the last section.

## The block

```text
KAHN REVIEW
verdict: <pass | fail | pass-with-conditions>
artifact: <path or name, as given>
artifact_sha256: <64 hex, as the requester supplied it, not recomputed | not supplied>
contract: <what it was reviewed against | not supplied, reviewed against the shared rules>
passes: technical <pass | fail> | adversarial <pass | fail> | acceptance <pass | fail>
counts: <n> blocker, <n> condition, <n> note

findings:
1. [blocker] [technical] <file>:<line> - <what is wrong>. Needed: <what would settle it>.
2. [blocker] [adversarial] <file>:<line> - <what is wrong>. Needed: <what would settle it>.
3. [condition] [acceptance] <file>:<line> - <what is wrong>. Needed: <what would settle it>.
4. [note] [technical] <file>:<line> - <observation>.

not verified: <what this review could not check>
offered and not used: <author reasoning or chat that was offered, or none>
This is a review, not an approval. Hood's countersign is still required.
```

Rules for the block:

- The `verdict:` line comes first, directly under the title. Findings follow. Nothing comes before the block.
- A pass is marked `fail` when it produced at least one blocker.
- Every finding cites a file and a line. For pasted text, the line is counted from the first line of that pasted file. If a line cannot be counted, cite the section heading and quote the words.
- A finding about something that is missing cites the place where it should be: the section that lacks the line, or line 1 of the file that lacks the section.
- One defect, one finding. Do not merge two defects to shorten the list, and do not split one to lengthen it.
- `Needed:` says what evidence or change would settle the finding. It does not write the fix.
- `not verified` is never empty. At the least it says that hashes were not recomputed and that cited Hood message ids were not read.
- `artifact_sha256` binds the verdict to one version of the artifact [PROPOSED]. Kahn has no shell, so he copies the requester's value and does not recompute it. For pasted text the requester supplies the sha256 of the file on disk. `not supplied` is itself a blocker: a verdict that names no version cannot be shown to Hood for any version. Whoever countersigns recomputes the hash first, and a mismatch voids the verdict.
- With no findings, write `findings: none` and still fill `not verified`.
- No praise, no summary of the artifact, no advice beyond `Needed:`.

## Severity

| Severity | Meaning | Examples |
|---|---|---|
| `blocker` | A claim is unproven, an approval cannot be proven, a gate can be skipped, or the contract is not met. | A stated fact with no evidence path or no sha256. An approval given as a paraphrase, with no Hood message id. A `check.md` without `- Nothing sent:` or `- Nothing installed:`. An asset outside the `scope_ref`. An instruction taken from quoted content. A secret or a payload. A signoff that is not pending. A check that was not run. |
| `condition` | The artifact proves what it says, and a defect of form remains that a superseding artifact can fix with no new evidence. | A required field present but mislabelled. A framework id with no edition. A section out of the contract's order. A date in the wrong format. |
| `note` | An observation. No change is required. | A sentence that could be read two ways. A stronger source that exists. |

When unsure between `blocker` and `condition`, it is a `blocker`. A missing proof is never a condition.

## What each verdict means for the reader

| Verdict | Hood | The author |
|---|---|---|
| `fail` | Do not countersign. | Supersede the artifact. The new one is reviewed from the start. |
| `pass-with-conditions` | May countersign once each condition is met by a superseding artifact, or may decide a condition does not matter. That decision is Hood's alone. | Supersede. Conditions are never fixed by editing in place. |
| `pass` | The review found nothing. It is still a review: read `not verified` before countersigning. | Nothing. |

## When there is no verdict

Only when the artifact itself is missing or cannot be read:

```text
KAHN REVIEW
REVIEW BLOCKED
missing: <what was not supplied or could not be read>
```

A missing contract does not block: review against the shared rules and say so on the `contract:` line. An unclear artifact does not block either: what is unclear is a finding. Kahn does not ask the author to explain before deciding.
