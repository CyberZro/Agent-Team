# observed-flow-notes - what the brief records about the Inbox to Graph flow

Open when troubleshooting or auditing the flow.

Facts from the brief (snapshot 2026-12-06), sections 2, 3, 6, 7, 8, 10 and 11. "Observed" means as recorded there. This is **not** the live reference `observed-process-trace.md`: that file was not seen, and no run trace is reconstructed here.

## The three routines

Recorded in `{KB}/ops/export-prep/2026-11-28/export/routines/routines.yaml`, a 2026-11-28 export. Recorded on disk, not live-verified.

| Routine | Bot | Status, as recorded | Trigger, as recorded |
|---|---|---|---|
| `bill-cti-feed-to-inbox` | Bill Dauterive | active-unverified-approval | weekdays about 6:00 PM America/Chicago; exact saved cron unknown |
| `dale-recon-intel-to-inbox` | Dale Gribble | active-unverified-approval | reported by Dale as weekdays 8:00 PM America/Chicago; a design doc proposes daily; actual saved schedule unknown |
| `nightly-knowledge-graph-contradiction-audit` | Hank Hill | active | 23:00 America/Chicago daily, flexible by 15 minutes |

- The nightly audit's recorded approval boundary: Inbox status field only, new Graph files only, append-only ops audit log, MANIFEST rows.
- "Unverified approval" means no recorded Hood approval of the routine itself. Treat it as an open governance item, not as permission.
- Creating, changing, scheduling or deleting a routine needs Hood's words (R11). This pack defines no routine.
- Routines cannot message other bots. A request to another bot goes through the parent: `delegation-and-relay`.

## Who writes where

| Path | Writer, as recorded |
|---|---|
| `{KB}/Inbox/` | any bot authors; Hank promotes. In this pack it is a shared drop for Dale and Bill: add a new file, never edit. |
| `{KB}/Graph/` | Hank, promotion only, through the nightly audit. `{KB}/Graph/Engagements/` is empty. |
| `{KB}/ops/` | Bobby's lane. Hank's nightly audit also appends there: a recorded exception. |
| `{KB}/MANIFEST.md` | append-only, Hank only, on Hood's words, except graph promotions under t48u. |

## t48u

Hood's standing approval for automatic indexing of graph promotions by the nightly audit. It covers that and nothing else. The risk it relates to, R-2026-001 (69 promoted Graph notes not in `MANIFEST.md`), is closed. The message text is not in the brief: read it in chat before relying on it.

## Open risks that touch this flow

| Risk | Owner | Due | Title |
|---|---|---|---|
| R-2026-002 | Bill (cleanup); Hood (approves a routine change) | 2026-12-09 | Bill's 60 Inbox/Graph notes have empty evidence fields |
| R-2026-003 | Hank Hill | 2026-12-12 | 2026-12-01 audit log says 15 promotions but lists 14 |
| R-2026-004 | Bill (one CVE note); Dale (three INT notes) | 2026-12-08 | Four ttl_review items due or overdue |
| R-2026-005 | Hood (decides); Hank Hill (the audit routine would apply it) | 2026-12-12 | Inbox originals keep status inbox after promotion |
| R-2026-006 | Bill | 2026-12-12 | Five 12-04 CVE notes copy-forward an unrelated PingIDM link |
| R-2026-009 | Hank Hill | 2026-12-12 | Nightly graph-audit log missing for 2026-12-02 |
| R-2026-011 | Hood | 2026-12-12 | Bill's CTI prompt v2 approval is a relayed claim, not Hood's own words |
| R-2026-013 | Hood (approves); Dale (would fix) | 2026-12-12 | Dale's intel collector bugs await approval to fix |

The live register at `{WS}/governance/risk-register.md` is the source of truth. This table is a dated copy. A fix to any of these that writes the KB, changes a routine or runs a collector needs Hood's words.

## Last recorded check

`verify-promotion.sh 2026-12-05`: 0 FAIL, 0 WARN, from the checks run on 2026-12-06 at 03:24 CT.

## Not recorded in the brief

Do not fill these from memory. Read them on the box, or ask Hank.

- the allowed source list of either collector
- the tier scheme, and the cap on notes per run
- the Inbox note template and any field beyond the standard front matter
- the list of `Graph/<Type>/` folders, and the graph id prefixes beyond CVE, INT, THR, TEC and DET
- the name of the ops audit log file
- the live contradiction and supersede rules, and which parts of Stage 7 were observed
- what `verify-promotion.sh` checks
