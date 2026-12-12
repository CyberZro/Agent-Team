---
name: daily-governance-integrity-audit
description: Hank Hill's two daily integrity loops, the 06:00 CT full-stack governance test and the 23:00 CT nightly graph audit. Verifies MANIFEST and evidence hashes, watcher baseline, bot skills and least-agency, recon read access, Dale's delta (gate V) and the Inbox to Graph promotions, then writes one dated note with owners and due dates. Use when running, checking, handing off or troubleshooting either routine or a missed run.
metadata:
  version: "0.1-draft"
  status: draft
  owner: hank-hill
  origin: re-derived
  tag: snapshot-2026-12-06
  live_version: "0.3-draft"
  live_sha256: "12dca1a2e2926889004db25823bf8810d93a98eaac881b600dd48dc9e4301ce2"
---

# daily-governance-integrity-audit - the two daily integrity loops

One job: run or check Hank's morning governance test and nightly graph audit, and leave one dated note with owners and due dates.

> Provenance: re-derived on 2026-12-08 from the handoff brief (draft v0.1, 2026-12-06): section 4.1.4 for the thirteen stage headings, section 5 for the observed morning pattern, section 8 for MANIFEST and section 11 for the routines. The live `SKILL.md` body, its two references and its script were not read. Where this file and the live file differ, the live file wins.

**Hard summary:** every check here is read-only. A FAILED hash line is an incident, never something to repair. This skill defines and schedules no routine.

## The two loops [OBSERVED, recorded on disk, not live-verified]

| Loop | Recorded routine | Recorded boundary |
|---|---|---|
| 06:00 CT daily | `daily-full-stack-governance-test` | read-only checks plus one dated governance artifact |
| 23:00 CT nightly | `nightly-knowledge-graph-contradiction-audit` | Inbox status field only, new Graph files only, append-only ops audit log, MANIFEST rows |

Both sit in a 2026-11-28 export, `{KB}/ops/export-prep/2026-11-28/export/routines/routines.yaml`. Neither can message another bot. Creating, changing or scheduling a routine needs Hood's own words (R11). This skill reads that record and changes nothing in it.

## When to use

- Use when running, checking, handing off or troubleshooting either loop, or a missed run of either.
- Use when the quarterly skill pruning review falls due (Stage 13, PROPOSED).
- Do not use to gate one artifact outside the daily run: use `verification-gates`.
- Do not use to write or promote an Inbox note: use `intel-ingestion-graph-promotion`. This skill checks the result.
- Do not use to edit a risk: use `risk-register`.

## Inputs

- Working (this run): `{KB}/MANIFEST.md`, with the head hash and hash-line count from the previous run's note
- Working (this run): today's delta and evidence under `{KB}/recon/`, the watcher log, and `{KB}/recon/watcher/baseline-example-com.json`
- Working (this run): the day's `{KB}/Inbox/` notes and the promotions under `{KB}/Graph/` (nightly loop)
- Working (this run): `{WS}/governance/risk-register.md` and the current action log
- Reference (every run): none. Open [references/stages.md](references/stages.md) at the stage you are in.

Do NOT load: a bot's whole transcript (read only what a check needs), Dale's collector or the watcher script (never run either), or all thirteen stage details at once.

## Procedure

Stages 1 to 7 and 9 to 12 follow the observed 06:00 pattern. Stage 8 and the auto-index part of Stage 10 belong to the 23:00 loop. Stage 13 is quarterly. That split is this pack's reading: the brief does not map every stage to a loop.

### Stage 1 - MANIFEST integrity and head-hash chain [OBSERVED; chain rule PROPOSED]

1. On the box, run the verify command exactly as written:

   ```
   cd /workspace/knowledge-base/shared-cache && sed -n '/^```sha256sum$/,/^```$/p' MANIFEST.md | grep -v '^```' | sha256sum -c -
   sha256sum /workspace/knowledge-base/shared-cache/MANIFEST.md
   ```

2. Every line must read `OK`. Any `FAILED` is an incident: stop, do not edit or repair, compare the head hash with Hood's out-of-band copy, tell Hood.
3. The second command prints the head hash. It must equal the last head reported to Hood. A new head is expected only after an approved append that an action log cites with a Hood message id. Otherwise: incident.

### Stage 2 - Artifact and evidence checksums [OBSERVED, partly]

1. Re-hash the day's artifacts and evidence yourself. In each evidence folder run `sha256sum -c SHA256SUMS`: every line `OK` (C2). How: `integrity-records`.
2. A hash that differs from the cited one, with no superseding artifact, fails write-once (C12).

### Stage 3 - Watcher and baseline hash checks [OBSERVED]

1. Hash the watcher log and the baseline. Both must be unchanged since the previous run.
2. Read only. Never run the watcher script or the collector to "refresh" either.

### Stage 4 - Skills-per-bot compliance spot-check [OBSERVED as NOT VERIFIED; method DECIDED, transcript rule t45u]

1. Spot-check that each bot loaded and followed the skill its work needed. Read a transcript only as far as the check needs. Log bot id, window and what you looked for. Change nothing.
2. If the session cannot read a transcript, write `not verified`, never `pass` (R-2026-021).
3. A deeper review of one bot is `agent-behavior-audit`.

### Stage 5 - Least-agency violation tally [OBSERVED; target zero]

1. Count every gated action since the previous run that has no Hood message id. The gate table is in `roe-least-agency`.
2. Report the count, zero included. Each violation goes to Hood and becomes a risk proposal.

### Stage 6 - Cross-bot read-only check [OBSERVED]

1. Confirm Bill and Peggy can read the recon artifacts, and that the artifacts are unmodified after they did.
2. Never test this by writing into another lane.

### Stage 7 - Dale's daily delta: request, receipt, gate V1 [OBSERVED; verification timing is a gap]

1. Request: confirm the scope record is still `status: active`. The routine cannot message Dale, so record "handed to parent to send". The request cites the scope id and the standing `t15u`: passive only, no scope expansion.
2. Receipt: confirm the day's delta or no-change note and its evidence folder exist.
3. Gate V1: run `verification-gates` on the delta.
4. Requests and receipts [PROPOSED]: for every `REQ-` request closed since the last audit, read the request, its receipt and its result side by side. Record three answers: does the receipt cite the request's sha256, was each deadline met or its miss recorded, did the result stay inside what was asked. A no is a finding for `risk-register`.
5. The live heading records a verification-timing gap. The brief does not say what it is.

### Stage 8 - Nightly Inbox to Graph promotion validation [OBSERVED]

1. Validate the night's promotions. The promotion procedure itself is `intel-ingestion-graph-promotion`.
2. Run `bash {WS}/skills/intel-ingestion-graph-promotion/scripts/verify-promotion.sh [YYYY-MM-DD]` and expect 0 FAIL.

### Stage 9 - Lifecycle gates and the C13 proof [DECIDED t46u; not exercised]

1. For each artifact a later stage consumed, confirm a gate verdict exists (V1, V2, V3, V-final). No verdict is a finding.
2. For each finished stage, record the C13 result: proven, unproven or failed. Rule: [checks](../../../../_shared/skills/roe-least-agency/references/checks.md).

### Stage 10 - Indexing rule, auto-index spot-check, and remaining index gap [OBSERVED for the gap; auto-index DECIDED t48u]

1. Rule: every MANIFEST append needs Hood's own words naming the files. No standing approval covers a new delta. The brief records two exceptions: graph promotions under `t48u` (step 2), and your own daily governance note under `t15u` (see Outputs).
2. Auto-index: graph promotions are indexed by the nightly audit under the standing `t48u`. Spot-check that each new row matches a promoted file and its hash.
3. Gap: count files that exist and are not indexed. Report the count. Gate: Hood decides indexing.

### Stage 11 - Failure handling [OBSERVED once; rule PROPOSED]

1. A missed or failed run is recorded, never back-filled. Write what ran, what did not, and what was left unchecked.
2. Propose a risk and tell Hood through the parent agent.

### Stage 12 - Risk register and output format [OBSERVED; extra fields PROPOSED]

1. Write one dated note. Every finding in it has an owner, a due date and a risk id. New findings go through `risk-register`.
2. Report the head hash and hash-line count to Hood through the parent agent.

### Stage 13 - Quarterly skill pruning and obsolescence review [PROPOSED; DRAFT; not exercised]

1. First date proposed: 2027-03-01, Hood to confirm. No review has been written.
2. When due, run the review with `skill-governance`.
3. Gate: Hood. Retiring or deleting a skill needs Hood's words naming it.

## Outputs

- `YYYY-MM-DD-daily-stack-test.md` -> `{KB}/governance/`, status `draft`, `signoff: pending Hood countersign` (OBSERVED)
- one MANIFEST row for that note only -> `{KB}/MANIFEST.md`. The brief records these rows citing `t15u`. Read Hood's message before relying on that.
- nightly: an appended audit-log entry -> `{KB}/ops/` (file name not recorded in the brief); new notes -> `{KB}/Graph/`; their MANIFEST rows under `t48u`
- quarterly: `YYYY-MM-DD-skill-pruning-review.md` -> `{WS}/governance/` (PROPOSED, never written)

## Check

On the box, Hank runs the live check script pinned in `_meta/live-pins.json`: `bash {WS}/skills/daily-governance-integrity-audit/scripts/daily-audit-check.sh [YYYY-MM-DD] [expected-MANIFEST-head-sha256] [previous-MANIFEST-entry-count]` and expects 0 FAIL. Its env overrides `CZ_GOV`, `CZ_SKILLS` and `CZ_AGENTS` are for testing: leave them unset in a real run. This pack ships no copy of that script.

## Stop conditions

- Any `FAILED` line, or a head hash no action log explains: incident. Stop, do not repair, tell Hood.
- A check would need an HTTP or DNS lookup, the collector or the watcher script: do not run it. Write `not verified` and why.
- A step would message another bot: write "handed to parent to send". Try no other channel.
- A step would change a routine, its prompt or its schedule: stop, ask Hood.
- A step would write outside the routine's recorded boundary: stop, ask Hood.
- A run was missed: Stage 11. Never write a log for a day that did not run.

## Honest limits

- Detective, not preventive. A clean run means no evidence of a violation, not that one was impossible (R-2026-008).
- The routines are as recorded on 2026-11-28, not live-verified. Whether the 06:00 session can read other bots' transcripts is unproven (R-2026-021).

## References

- [references/stages.md](references/stages.md): what each stage checks, what the brief records, a note skeleton and open items. Open at the stage you are in.
