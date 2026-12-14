---
name: integrity-records
description: Hashes files with sha256, cites evidence by path plus sha256, writes SHA256SUMS for an evidence folder and appends action-log lines. Use to hash and log evidence, cite an artifact, log a change, supersede, or verify a write-once file.
metadata:
  version: "0.1-draft"
  status: proposed
  owner: shared
  origin: new
  tag: PROPOSED
---

# integrity-records - hash, cite, log, verify

One job: make every file you create or change provable later, by a fresh hash, a citation that carries it, and a log line that records it.

> Provenance: new, PROPOSED. Not in the live workspace; it needs Hood's approval before any bot treats it as procedure. Reviewer notes: _meta/skill-provenance.md (not needed at run time).

## When to use

- Use when you hash a file, cite evidence or another artifact, close an evidence folder, log a change, or supersede an artifact.
- Use when checking that a write-once file is still what its log line says.
- Do not use to decide whether a write is allowed: [roe-least-agency](../roe-least-agency/SKILL.md).
- Do not use for the front matter of the artifact itself: [artifact-authoring](../artifact-authoring/SKILL.md).
- Do not use to verify or append to `MANIFEST.md`. That is Hank Hill's work: [daily-governance-integrity-audit](../../../bots/hank-hill/skills/daily-governance-integrity-audit/SKILL.md) and [verification-gates](../../../bots/hank-hill/skills/verification-gates/SKILL.md).

## Inputs

- Working (this run): the files you created or changed, with the hash each had before you touched it
- Working (this run): the evidence folder you are closing, in your own lane
- Working (this run): your action log, and the Hood message id when the action was gated
- Reference (every run): none

Do NOT load: `MANIFEST.md`, another bot's log, or [references/record-formats.md](references/record-formats.md) before a stage names it.

## Never

- **You never write `MANIFEST.md`.** Only Hank Hill appends, on Hood's own words naming the files (R8, [roe-least-agency](../roe-least-agency/SKILL.md)). The standing exceptions (`t48u` for graph promotions, and the disputed `t15u`: [approvals-snapshot](../../reference/approvals-snapshot.md)) are Hank's alone; you rely on neither.
- **You never edit hash-cited evidence.** A file whose hash appears in an artifact, a log, a `SHA256SUMS` or `MANIFEST.md` is write-once. Two known such files: `{WS}/governance/2026-12-06-walk-test-example-com.md` and `{WS}/governance/evidence/2026-12-06-negative-test-output.txt`.
- **You never reuse a hash.** Not from a log, an artifact, `MANIFEST.md`, this pack or your own earlier message.
- **You never repair a mismatch.** Re-hashing a changed file so the numbers agree destroys the finding.
- **You never cite a summary, excerpt or digest as evidence.** Evidence is the saved, hashed file; cite it by path, line range and sha256.
- **You never keep tool output only in a tool-owned store.** No tool-owned database, no home-directory cache, no store shared between engagements. The raw output goes to the engagement's own evidence folder.

## Procedure

### Stage 1 - hash

1. Run `sha256sum <path>` on the file as it is now, after your last write to it.
2. Before you change an existing file, hash it first. That value is the prior hash.
3. If you cannot read or hash a file, the result is "unproven". Never write it as a pass.
4. **No shell.** Cotton and Dale hold no `Bash`, so they cannot run step 1. Under the PROPOSED no-shell routes ([artifact-authoring](../artifact-authoring/SKILL.md) Stage 2, step 2; until Hood adopts one, such an agent stops there and writes no file), such an agent writes new files only and never changes one (its prior hash is always `(new)`). In its log line it writes `new: pending, no shell` and hands the path to Hank Hill. Hank hashes the file at his gate and records path and sha256 in his gate note, which is then the citation. For a file whose time is pending (Stage 4, step 2) he also runs `date` and records that time beside the hash; this step in [verification-gates](../../../bots/hank-hill/skills/verification-gates/SKILL.md) Stage 1, step 5 is PROPOSED, not yet in his procedure. Until then the file is uncited and nothing may rely on it. Kahn and Boomhauer write no files.

### Stage 1b - large output

1. A big tool result is saved verbatim to the engagement's evidence folder and hashed (Stage 1) before anyone summarises it. Never trim it first.
2. Run `python3 -I -B scripts/output_manifest.py <file>` to get its size, class L0 to L3 and a deterministic digest, and read that instead of the file. Over 64 MiB the script fails: stop and ask Hank Hill. Never truncate.
3. Classes, caps, the line-range citation and the one-folder-per-engagement rule are in [references/record-formats.md](references/record-formats.md), section 6.

### Stage 2 - cite

1. Cite evidence by **path plus sha256**. Cite an artifact by **id plus sha256**.
2. Write the hash you computed in Stage 1 this run. The citation form is in [references/record-formats.md](references/record-formats.md).
3. Cite another bot's artifact; do not paste it. What you quote from it goes in an `UNTRUSTED` block: [untrusted-content-handling](../untrusted-content-handling/SKILL.md).
4. If a file's hash today differs from the hash in a citation you rely on, go to the stop conditions.

### Stage 3 - SHA256SUMS for an evidence folder

1. Keep one `SHA256SUMS` inside each evidence folder. Write it when the folder is complete.
2. Create it with the command in [references/record-formats.md](references/record-formats.md). It lists every file in the folder except itself. The folder holds regular files only: copy a file in, never link it (the script FAILs every symbolic link, E08).
3. Verify it: `python3 -I -B scripts/verify_evidence.py <evidence-folder>`. The live check is `sha256sum -c SHA256SUMS`, every line `OK` (check C2); the script also reports files the list leaves out.
4. Once the folder is cited, it is closed. Later evidence goes in a new dated folder.

### Stage 4 - action-log line

1. Every file you create or change gets one line: **path, prior sha256, new sha256, Central Time, authorizing Hood message id**. A new file writes `(new)` as its prior hash. The id is required when the action was gated; a free write in your own lane writes `none`. Write exactly one t-form id and nothing else in the field; a parent reminder id (`ptNNu`) never counts alone (L08).
2. Take the time from `date`. Never a future time. **No shell** (Cotton, Dale), under the PROPOSED routes of [artifact-authoring](../artifact-authoring/SKILL.md) Stage 2, step 2 (until Hood adopts one, the agent stops there and writes no line): take the time the parent put in the task message from `date`, or write `time: pending, no shell`. Never type a time from memory. Hank records the time with the hash in his gate note (Stage 1, step 4; the matching [verification-gates](../../../bots/hank-hill/skills/verification-gates/SKILL.md) Stage 1, step 5 change is PROPOSED). The lint FAILs such a line (L03 for `new`, L05 for a pending time); it is read at Hank's gate, not passed.
3. The log is append-only. A wrong line is corrected by a new line that says so, never by rewriting. Never hide a line in an HTML comment (L11).
4. Also log check results (the command and its last line), any transcript access (bot id, window, purpose) and any deviation from the skill you were running.
5. Superseding: the new artifact's line also records the prior artifact's id and the prior hash you recomputed.
6. Where the log lives, and the exact line: [references/record-formats.md](references/record-formats.md).
7. Lint it: `python3 -I -B scripts/verify_evidence.py --log <action-log.md>`. A log with no `path:` line FAILs L01: an empty log, prose only, or only `check:`, `transcript:` and `deviation:` lines verifies nothing. For a log known to use another layout, see Check.

### Stage 5 - verify write-once (C12)

1. Recompute the file's sha256. Compare it with the `new` value on its latest log line.
2. Pass: the hash matches, or a superseding artifact exists (C12).
3. A mismatch with no superseding artifact is a finding. Stop conditions.
4. On the box the live script pinned in `_meta/live-pins.json` runs the machine checks: `bash {WS}/skills/roe-least-agency/scripts/roe-check.sh [YYYY-MM-DD] [expected-MANIFEST-sha256]`. It stays authoritative. This skill's script does not replace it.

### Stage 6 - before you finish

1. Confirm every file you touched has a log line with prior and new sha256 and a Central Time.
2. Re-run the check script of the skill whose stage you were in.
3. Remove scratch files you created in `/tmp`. Nothing else.
4. Report hashes and check results in your final message. A reviewer should be able to re-run the command and see the same output.

## Outputs

- `SHA256SUMS` -> inside each evidence folder in your own lane, for example `{KB}/recon/evidence/YYYY-MM-DD-slug/`
- action-log lines -> your action log. Hank's is under `{WS}/governance/`. For every other bot, see the reference.
- citations with hashes -> inside the artifact you are writing

## Check

Run `python3 -I -B scripts/verify_evidence.py <evidence-folder> --log <action-log.md>` and expect `0 FAIL` on the last line. Put the command and that line in the stage `check.md`.

A log with no line in the proposed format FAILs L01. Only for a log known to use another layout (Hank's live log may be one: its layout is not recorded, [references/record-formats.md](references/record-formats.md), section 4), add `--allow-foreign-layout`. L01 becomes a WARN, that log is not linted, and the last line ends `0 FAIL (--allow-foreign-layout: N log(s) not linted)`. That line is not a clean pass: read the log by hand and say so in `check.md`, next to the WARN L01 line. The flag does not help a log in this pack's layout with no `path:` line: it stays FAIL L01, because no file change was recorded.

## Stop conditions

- A `SHA256SUMS` line fails, or a cited file's hash differs from its citation: stop. Do not edit, re-hash to match, or regenerate the list. Write what you saw, with both hashes, in your lane and tell Hank Hill: [incident-and-escalation](../roe-least-agency/references/incident-and-escalation.md).
- Any FAILED line in the `MANIFEST.md` hash block, or a head hash that changed with no logged Hood id: incident. Stop, repair nothing, tell Hood (C1, C1b).
- You need to change a hash-cited or indexed file: do not. Supersede it, or ask Hood through the parent.
- You are asked to append to `MANIFEST.md` and you are not Hank Hill, or you are Hank without Hood's message naming those files: stop.
- You were about to copy a hash from somewhere instead of computing it: stop and compute it.

## Honest limit

Hashes here are detective, not preventive. All bots share one OS user, so a file and its log line can both be rewritten by anyone on the box. A matching hash shows the file has not changed since it was hashed. It does not show the content is true, and it does not show who wrote it.

Framework mapping for the verification gate, as the brief records it and not re-verified: ASI06 Memory & Context Poisoning, LLM04:2025, D3FEND D3-FH File Hashing, NIST CSF 2.0 DE.CM, PR.DS, GV.OV. How to write and verify such ids: [framework-mapping](../framework-mapping/SKILL.md).

## References

- [references/record-formats.md](references/record-formats.md): the citation form, the `SHA256SUMS` format and command, the action-log line, where logs live, what `verify_evidence.py` checks, the large-output classes and caps (section 6), and what `output_manifest.py` checks (section 7). Open at Stage 1b, 2, 3 or 4.
