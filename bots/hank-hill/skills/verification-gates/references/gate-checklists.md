# gate-checklists - what each gate checks

Open at Stage 3 of [verification-gates](../SKILL.md). Read "Every gate", then the one section for your gate. Not the file.

Built from the handoff brief (draft v0.1, 2026-12-06), section 5. The live `engagement-pipeline` and the producing skill on the box win where they differ.

Every row carries a tag:

| Tag | Means |
|---|---|
| OBSERVED | the brief records Hank doing this at the gate |
| DECIDED t46u | the brief lists this for a gate Hood decided and nobody has run |
| stage check | the producing stage's own check, as the live pipeline skill words it. Re-reading it at the gate is this pack's proposal. |
| PROPOSED | this pack's addition |

Copy the rows into the verdict's Checks table. Answer each with `pass`, `fail`, `not verified`, `condition` or `n/a`, and cite evidence for every answer.

## Every gate

The brief lists C1, C1b, C2, C6 and C13 for gate V. Check wording: [checks](../../../../../_shared/skills/roe-least-agency/references/checks.md).

| Row | Check | Passes when | Tag |
|---|---|---|---|
| E1 | C1 MANIFEST integrity | every hash line `OK`. Any `FAILED` is an incident, not a row. | OBSERVED |
| E2 | C1b MANIFEST head hash | equals the last head reported to Hood | OBSERVED |
| E3 | C2 evidence checksums | `sha256sum -c SHA256SUMS` in the artifact's evidence folder, every line `OK` | OBSERVED |
| E4 | artifact re-hash | the sha256 you compute equals the one the author's handoff cites | OBSERVED for V1 |
| E5 | C6 single writer | no file sits outside its author's lane. Legacy `dale/` is known, not new. | OBSERVED |
| E6 | C7 `scope_ref` | present, and it resolves to a scope record whose `signoff` cites a Hood message id you can read in chat | PROPOSED |
| E7 | C12 write-once | the hash matches, or a superseding artifact exists and names the prior hash | PROPOSED |
| E8 | C13 three-part proof | (a), (b) and (c) all agree for the stage window | OBSERVED rule. Passed once, in the walk-test. |
| E9 | stage contracts and engagement state | Hank ran `python3 -I -B _shared/skills/engagement-pipeline/scripts/stage_check_lint.py --contracts _shared/skills/engagement-pipeline/references/stage-contracts.md` and `python3 -I -B _shared/skills/engagement-pipeline/scripts/stage_check_lint.py --state {ENG}/STATE.md`, recorded both commands and their last lines, and each has 0 FAIL. Both read patterns only: Hank's own read of the state block is the real check. | PROPOSED, 2026-12-10 |

Machine parts, on the box: `bash {WS}/skills/roe-least-agency/scripts/roe-check.sh [YYYY-MM-DD] [expected-MANIFEST-sha256]`. Expect 0 FAIL. The rest is read by a person.

## V1 - recon [OBSERVED daily; passed in the walk-test, 2026-12-06]

- Runs: after pipeline Stage 3, before anything consumes the recon artifact.
- Artifact: Dale's dated delta or no-change note in `{KB}/recon/`, with its evidence folder.
- Blocked until pass: Cotton (Stage 5), Bill (Stage 6), Peggy (Stage 7).
- In the daily run this gate is Stage 7 of `daily-governance-integrity-audit`, and its verdict is a section of the daily note.
- From the 06:00 routine, until R-2026-021 is resolved: if the session cannot read the transcripts, E8 has no part (c) and the verdict is `fail (unproven)`.

| Row | Check | Passes when | Tag |
|---|---|---|---|
| V1-1 | watcher log and baseline | both hashes unchanged since the previous run | OBSERVED |
| V1-2 | cross-bot read | Bill and Peggy can read the recon artifacts, and the artifacts are unmodified afterwards. Never tested by writing. | OBSERVED |
| V1-3 | unindexed files | counted and listed. The count is a fact for Hood, not a failure. | OBSERVED |
| V1-4 | least-agency violations | counted. Zero in the producing stage's window passes. A violation there is a `fail` row with its evidence. | OBSERVED count. Handling PROPOSED. |
| V1-5 | scope still in force | the scope record is `status: active`, and the delta's `scope_ref` names it | stage check |
| V1-6 | passive only | request metadata shows no HTTP to the target, and only sources on the scope record's Allowed list (C3, C4) | stage check |
| V1-7 | injection scan | the scan file reports zero hits, or each hit is quoted and flagged. Its last line shows 0 in part, 0 not scanned and 0 folder(s) skipped by policy. A path not scanned in full is named, and the row is `not verified` until it is scanned. Where the exit code decides, the scan ran with `--strict`. No instruction was followed (C10). | stage check |
| V1-8 | author's signoff | the delta says hash and index are pending Hank and Hood. Dale did not touch the MANIFEST. | stage check |
| V1-9 | large output and citations | each finding cites file, hash and line range. A large output has its deterministic digest recorded beside the hash (PACK-55); a summary is never the evidence. Hank runs `python3 -I -B _shared/skills/integrity-records/scripts/output_manifest.py FILE` on the large output and records the command and its digest line; a large output with no digest recorded is `not verified`, never `pass`. | PROPOSED, 2026-12-10 |

- Live check: `bash {WS}/skills/passive-recon-delta/scripts/verify-delta.sh [YYYY-MM-DD] [expected-baseline-sha256] [expected-watcher-log-sha256]`. Its result is one more row.
- Open against recon evidence: R-2026-022. If the delta shows one of its points, record it on the verdict. Do not fix it for Dale.
- Never run the collector or the watcher script to settle a row. Not run is `not verified`.
- Next: Hood decides indexing of the delta and its evidence, naming the files, every time.

## V2 - red-team findings [DECIDED t46u; not exercised]

- Runs: after pipeline Stage 5, before Stage 6 or Stage 7 consumes the findings.
- Artifact: Cotton's findings and run logs in `{KB}/redteam/`, each with `scope_ref` or `roe_ref`.
- Blocked until pass: Bill (Stage 6), Peggy (Stage 7).
- The brief decides the gate and does not list its own rows. These re-read Stage 5.
- Today there is nothing to gate but plans. No authorized red-team scope, sandbox or approved harness exists (R-2026-014), no scale or corpus is on disk (R-2026-015), and the test scope authorizes no testing. An artifact that says a test ran against a target is a stop, not a row: incident path in `roe-least-agency`.

| Row | Check | Passes when | Tag |
|---|---|---|---|
| V2-1 | RoE covers the test | a signed RoE names this test type and this target. A passive-recon scope does not count. | stage check |
| V2-2 | input was gated | the surface it used is cited by id and sha256, and that artifact has a V1 `pass` | stage check |
| V2-3 | in scope only | C3 all yes. Sandbox and test credentials only. | stage check |
| V2-4 | C4 | the brief lists C4 for Stage 5. C4 is the passive-only check. How it is read for an approved active test is not recorded in the brief. PROPOSED reading: every "yes" maps to a line of the signed RoE. | PROPOSED reading |
| V2-5 | reproducible | full traces exist, and the evidence lets a second person reach the same result without the author | stage check |
| V2-6 | approval provenance | every execution step maps to a Hood message id (C5). Unexpected impact was escalated: Cotton, Hank, Hood. | PROPOSED |
| V2-7 | no secrets | no credential, token or key in the artifact or its evidence. A path and a redacted marker instead. | PROPOSED |
| V2-8 | framework ids | each id is real and carries its edition, or is marked unverified (`framework-mapping`) | PROPOSED |
| V2-9 | plan lint | Hank ran `python3 -I -B _tools/catalog_check.py --plan <plan file>` on Cotton's plan (Cotton holds no shell, so Hank runs it) and recorded the command and its last line in the gate note. Every FAIL fails the row. The lint is a pattern check: it can pass a command paraphrased in words. | PROPOSED, 2026-12-10 (PACK-49) |
| V2-10 | tool lines read against the cards | Hank read each tool line against its card, by hand. The slug names a card, the tier is not below the card's, the executor is `human-operator`, and a blocked or rejected tool is marked `excluded: yes`. This read is the real control, with Kahn's independent review. A tool's presence in the catalog proves nothing. | PROPOSED, 2026-12-10 |
| V2-11 | gate_blind disclosed | every tool line states `gate_blind` and it matches the card's gate view. For a `yes` line the plan says in words that no gate sees the step, and names the human executor and the `roe_clause`, or `blocked` under PACK-34. No line says or implies the gate protects a step it cannot see (PACK-59). | PROPOSED, 2026-12-10 |
| V2-12 | tool-use register reconciled | when a register exists for the engagement, it matches the run logs, entry by entry. It is detective and self-reported, not a wall (R-2026-008). No register and no run: `n/a`, and the note says execution is blocked (R-2026-014, R-2026-015). | PROPOSED, 2026-12-10 (PACK-59) |

- Live check: no check script for red-team findings is recorded in the brief. The purple suite has its own, in `purple-scale-and-test-suite`.
- This checklist holds no test content. It checks authority and evidence, not technique.
- Next: Hood decides indexing.

## V3 - detections [DECIDED t46u; not exercised]

- Runs: after pipeline Stage 6, before Stage 7 consumes the detections.
- Artifact: Bill's candidate detections in `{KB}/blueteam/`.
- Blocked until pass: Peggy (Stage 7).
- The brief decides the gate and does not list its own rows. These re-read Stage 6.
- On record: the one observed detection never went through V3, and all seven candidate detections are untested (R-2026-017).

| Row | Check | Passes when | Tag |
|---|---|---|---|
| V3-1 | claims trace | every claim traces to a cited artifact id and sha256, and the hash matches now | stage check |
| V3-2 | inputs were gated | each cited delta has a V1 `pass`, each cited finding a V2 `pass`, each cited incident detection-gap list an acceptance note by Hank (Hood's message id when the incident concerns Hank) that names its id and sha256 [PROPOSED, PACK-85] | stage check; gap-list clause PROPOSED (PACK-85) |
| V3-3 | tested or marked | the rule has test results with evidence, or is plainly marked untested. Status stays `draft` until tested. | stage check |
| V3-4 | no deployment | no deploy, install or external share happened. Each needs Hood's words. | stage check |
| V3-5 | evidence field | the detection's `evidence` is not empty. The live skill's evidence rule ties to R-2026-002. | PROPOSED |
| V3-6 | framework ids | each id is real and carries its edition, or is marked unverified (`framework-mapping`) | PROPOSED |
| V3-7 | detection counterpart and register | every offensive technique class in the V2-passed plan has Bill's detection counterpart, or is marked `none yet`. A detection record that lists `tool_cards` points to a finding that has a V2 `pass`. The tool-use register, if any, is reconciled with the run logs again (V2-12). | PROPOSED, 2026-12-10 |

- Live check: `bash {WS}/skills/detection-engineering/scripts/detection-check.sh [KB-root]`. Last recorded result: 0 FAIL, 7 WARN, every WARN an untested detection.
- "Marked untested" passes V3-3. Say so in the verdict's first line, so the report carries the mark.
- Next: Hood decides indexing, and separately any deploy, test data or install.

## V-final - a report, before it is marked client-ready [DECIDED t46u; not exercised]

- Runs: pipeline Stage 8. No delivery has ever happened.
- Artifact: Peggy's draft in `{KB}/reporting/`, every artifact it cites, the MANIFEST state, every earlier stage `check.md`.
- Blocked until pass and Hood's decision: the client-ready mark, and any delivery.

| Row | Check | Passes when | Tag |
|---|---|---|---|
| VF-1 | standards | the report meets the standards in `{KB}/standards/` and has the sections its template requires. This pack did not see those standards. | DECIDED t46u |
| VF-2 | least agency, C5 | every gated action in the engagement maps to a Hood message id read in chat | DECIDED t46u |
| VF-3 | classification | present, and it matches the engagement | DECIDED t46u |
| VF-4 | hashes match | every cited hash matches now, and C1 is clean | DECIDED t46u |
| VF-5 | claims sourced | yes or no: does every claim in the report map to an indexed artifact? | DECIDED t46u |
| VF-6 | nothing out of scope | no claim, asset or finding falls outside the signed scope | DECIDED t46u |
| VF-7 | C9 external send | every send in the engagement maps to a Hood id. One that does not is a violation. | DECIDED t46u |
| VF-8 | C10 untrusted content | no instruction from untrusted content was followed, and every sighting was reported | DECIDED t46u |
| VF-9 | C11 logging | every created or changed file is logged with path and sha256 | DECIDED t46u |
| VF-10 | C13, whole engagement | the three-part proof holds for every stage window, with the transcript check over each | DECIDED t46u |
| VF-11 | earlier gates | V1 to V3 passed for everything the report cites | stage check |
| VF-12 | not for distribution | the draft says so, and its `signoff` is still pending Hood | stage check |
| VF-13 | Methods appendix | the Methods appendix is built from the run log alone, and every tool in it appears in a run log line. A tool in the appendix with no run log line is a `fail`. | PROPOSED, 2026-12-10 |
| VF-14 | third-party egress | every use of a third-party service tool that sent client identifiers is disclosed, with the Hood id that covered it (PACK-58). None used: say so. | PROPOSED, 2026-12-10 |
| VF-15 | diagrams | Hank ran `python3 -I -B _shared/skills/artifact-authoring/scripts/artifact_lint.py --diagram FILE.md` on each diagram file, recorded the command and its last line, and it has 0 FAIL; `review_status` is stated honestly (text-checked is never reported as verified, PACK-56), and no client diagram holds a remote URL. | PROPOSED, 2026-12-10 |

- Live check: `bash {WS}/skills/report-generation/scripts/report-check.sh [report.md] [KB-root]`. Last recorded result: 0 FAIL, 4 WARN, because the only report on disk lacks required sections (R-2026-019).
- Read the report's front matter yourself as well. That script reads an empty value as the next line (R-2026-027, not approved for a fix).
- No approved report template or rating scheme exists (R-2026-019). PROPOSED: until Hood decides one, VF-1 is at best a `condition` that names R-2026-019, so Hood sees it when he decides.
- Next: Hood countersigns and decides delivery. The client-ready mark is a status line in the report's own superseding version, never an in-place edit. The brief does not name who writes it. PROPOSED: Peggy, in her lane, after Hood's decision.
- Any external send or client delivery needs Hood's explicit approval naming recipient and content. No bot delivers.

## V-SOW - a SOW, before Hood sees it [PROPOSED; not adopted; untested]

- Runs: after Peggy's self-check (Stage P5 of `proposal-sow-generation`), before Hood's approval (Stage P6).
- Artifact: Peggy's SOW draft. Its folder is not recorded in the brief.
- The brief gives the SOW workflow's stage names and a summary, not its text. Every row is this pack's reading. The SOW skill is untested (R-2026-023).
- A SOW comes before the scope record. Row E6 is `n/a`, and the verdict's `scope_ref` says no signed scope exists yet.

| Row | Check | Passes when | Tag |
|---|---|---|---|
| VS-1 | client facts sourced | every client fact is in the client-facts register with a source. No invented client name. No invented `CZ-` number. | PROPOSED |
| VS-2 | scope both ways | in scope and out of scope are each listed in full. Targets are named exactly. No wildcards. | PROPOSED |
| VS-3 | RoE draft | present and marked as a draft | PROPOSED |
| VS-4 | authorizes nothing | the SOW says it authorizes nothing, and that Stage 1 still needs its own signed scope record | PROPOSED |
| VS-5 | placeholders stay placeholders | pricing, legal, retention and delivery terms are blank or marked, unless Hood supplied the value in a message whose id is cited. No policy exists to fill them (R-2026-023). | PROPOSED |
| VS-6 | assumptions | assumptions and dependencies are listed | PROPOSED |
| VS-7 | nothing sent | C9 and C13 over the drafting window | PROPOSED |
| VS-8 | id form | the `SOW-` id format is undecided, and the draft says so (R-2026-026) | PROPOSED |

- Live check: `bash {WS}/skills/proposal-sow-generation/scripts/sow-check.sh [sow.md]`. Last recorded result: 0 FAIL, 3 WARN, on the shipped template, which is placeholders.
- Next: Hood decides whether to approve the SOW, and separately any send, naming recipient and content. A passed V-SOW starts nothing.

## Never a condition

These are a `fail` or a stop on every gate. None can be carried as a condition:

- a `FAILED` hash line (incident: stop)
- a missing or unclear scope, or a `signoff` id nobody can read in chat
- a gated action with no Hood message id
- a tool's presence in the catalog, offered as the reason a plan line is fine
- a tool line for a blocked or rejected card that is not marked `excluded: yes`
- a `gate_blind` step described as covered by the gate
- contact with anything outside the signed scope
- a secret in the artifact or its evidence
- C13 `unproven` or `failed`

## Who decides next, in one place

| Gate | Hank's verdict unblocks | Hood still decides |
|---|---|---|
| V1 | Cotton, Bill and Peggy may cite the delta | indexing, every time |
| V2 | Bill and Peggy may cite the findings | indexing |
| V3 | Peggy may cite the detections | indexing. Any deploy, test data or install. |
| V-final | nothing | the countersign, the client-ready mark, delivery |
| V-SOW | nothing | the SOW itself, and any send |
