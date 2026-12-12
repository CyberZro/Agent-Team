# observed-run-notes - what the example.com test run exercised

Open when auditing the pipeline, or when a stage needs a precedent.

Every fact here is copied from section 5 of the brief (snapshot 2026-12-06). "Observed" means as recorded there, not re-observed. This is **not** the live reference `example-com-trace.md`: that file was not seen, and no step-by-step trace is reconstructed here. If a fact you need is missing, it is not recorded in the brief.

## What ran

- Stages 1 to 3 and gate V1 ran daily from 2026-11-29 to 2026-12-05 on the internal example.com test scope.
- Stage 6 and Stage 7 each ran once: a 2026-11-28 sample detection and a draft summary.
- Stage 4b indexing happened only under specific Hood messages.
- Never exercised: Stage 0, Stage 5, Stage 8, and gates V2, V3 and V-final. No delivery has happened.

## Per stage

| Stage | Recorded fact |
|---|---|
| 0 | Skipped. Hood's t4u message stated the scope directly. |
| 1 | Scope record `{KB}/recon/2026-11-28-scope-test-example-com.md`, id `SCOPE-2026-11-28-test-example-com`. Authored by Dale, before the t46u ownership decision. Its MANIFEST row cites "Hood approval t4u"; it was indexed under t12u. It authorizes no testing. |
| 2 | Standing authority t15u: a daily fresh delta or no-change note, "do not expand scope". Hank's routine `daily-full-stack-governance-test` is recorded in `{KB}/ops/export-prep/2026-11-28/export/routines/routines.yaml`. It recorded "handed to parent to send" in `{KB}/governance/2026-12-05-daily-stack-test.md` under "Dale delta status". The parent then sent Dale an agent message. The request's verbatim wording is in a live `passive-recon-delta` reference, taken from Dale's transcript under t45u. It is not in the brief. |
| 3 | Sources used: crt.sh JSON, DNS-over-HTTPS for the two named hosts, public RDAP. Outputs: `{KB}/recon/YYYY-MM-DD-example-com-delta.md` and `{KB}/recon/evidence/YYYY-MM-DD-example-com/`. The watcher baseline `{KB}/recon/watcher/baseline-example-com.json` was not rewritten. The handoff section read "Bill: none, Cotton: none" when nothing was new. |
| 4a | One governance note per day, `{KB}/governance/YYYY-MM-DD-daily-stack-test.md`, status draft, `signoff: pending Hood countersign`. The countersign is open for every daily note so far. The note's own MANIFEST row cites t15u. |
| 4b | The 11-29 delta was indexed "per Hank Hood t34s1", one time. t45u covered the six daily deltas 11-30 to 12-05 and their evidence. After that append the MANIFEST verified 258 OK, 0 FAILED, head `bc97f7f8d1912d4542a7a9c5e88d9e77df47bad3811a7052b5f91e61f87cfe56`. The head has moved since: never take an expected head from this file. |
| 5 | Not observed: the test RoE allows no testing. The only artifact in `{KB}/redteam/` is a sandbox write test, `2026-11-28-sandbox-write-test.md`. |
| 6 | `{KB}/blueteam/2026-11-28-sample-dns-rfc6890-benchmark-prefix-response.md`, status draft, derived only from Dale's 11-28 baseline delta, indexed under t14u. It never went through gate V3. Dale's later deltas list "Bill: none". |
| 7 | `{KB}/reporting/2026-11-28-example-com-test-scope-summary.md`, draft, authorized by t3u, "must not leave the team until approved". |
| 8 | Nothing. |

## The walk-test

Recorded in `{WS}/governance/2026-12-06-walk-test-example-com.md`, authority t52u. That file is hash-cited: do not edit it. Its pin is in `_meta/live-pins.json`.

| Item | Result |
|---|---|
| Stage 1 | PASS, one divergence recorded |
| Stage 2 | PASS for the request content |
| Stage 3 | PASS (12-05 delta, no new collection) |
| Gate V1 | PASS |
| Three-part proof | PASS |
| Stage 0, 4b, 5, 6, 7, 8 | not exercised |

The window closed at 01:11 CT on 2026-12-06. Do not continue work under `CZ-2026-001-internal-sandbox` without Hood's new words.

## Divergences the brief records

- The test scope record was written by Dale, not Hank. Whether Hank re-issues or adopts it is open for Hood.
- Verification ran every day right after recon, not after the report as the v0.1 live `CONTEXT.md` had it.
- The one observed detection skipped gate V3.
- Every daily governance note still awaits Hood's countersign.
- Any delta written after 12-05 stays unindexed until Hood names it.
- Graph promotions are the one exception to per-message indexing: they are auto-indexed under t48u. See `intel-ingestion-graph-promotion`.
