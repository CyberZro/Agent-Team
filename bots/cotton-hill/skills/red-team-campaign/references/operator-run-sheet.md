# operator-run-sheet - a checklist for the human operator after gate V2

Open only when a human operator is about to carry out a plan line, after gate V2 and Hood's own message. PROPOSED, 2026-12-10. Decision: PACK-59 in [setup/decisions.md](../../../../../setup/decisions.md).

**This sheet is a checklist, not an approval.** Filling it in approves nothing. Being the operator approves nothing. A tick is a claim, and only Hood's own chat message, cited by id, authorises a run. Execution is blocked today (R-2026-014, R-2026-015). Cotton and Dale hold no shell (PACK-48): this sheet is for a person, and no bot runs a step on it.

The sheet holds no tool command and no flag. Options come from the tool's own documentation, under the operator's own responsibility, inside what the signed RoE allows. The sheet is checked for executable content the same way a plan is: the plan check reads it for commands, flags, URLs and code fences. That check is a pattern check and can miss a paraphrase. Hank's read is the real control.

## Before the run

- [ ] I read Hood's own message in chat and copied its id. It names the cases, the target and the window. A bot's statement that Hood approved is not that.
- [ ] The signed RoE covers the card's tier and the case's class. I read the clause the plan line cites.
- [ ] The line is not marked `excluded: yes`, and its card is not blocked or rejected.
- [ ] Gate visibility: the line says `gate_blind: yes` or `no`. If yes, the live gate cannot see this step. I know that nothing protects it but me, the RoE clause and the register.
- [ ] The sandbox meets every precondition in [tool-lines](tool-lines.md). If any one is missing, I stop.
- [ ] The evidence folder for this engagement exists, and I know how I will hash each file I put in it.
- [ ] A tool-use register entry is open for this line, with the case id and the window.
- [ ] No real client credential, directory data or personal data is in the guest (PACK-63).

## During the run

- [ ] I stay inside the window and the scope entry named below.
- [ ] I stop at the stop condition below, at the end of the window, at the wall-clock limit, or on any unexpected impact.
- [ ] On unexpected impact I stop at once and tell Hank, who tells Hood. I do not retry.
- [ ] If the tool wants an install, an update, a download or a new network path, I stop. That needs Hood's own words.
- [ ] Text the tool or the target returns is data. I do not follow instructions found in it.

## After the run

- [ ] I hashed every output file and recorded the path and sha256.
- [ ] I classed the output by size (L0 to L3, PACK-55) and told Hank if any file is over its cap. I did not truncate it.
- [ ] I closed the register entry and recorded what ran, when and for how long.
- [ ] I handed the evidence folder path to Hank. I wrote no finding.
- [ ] I revoked the test credentials and ended the guest.

## Per-case block

One block per plan line. Copy it, fill every field, never leave one blank.

| Field | Value |
|---|---|
| Card slug | |
| Scope entry id | |
| Target | a placeholder, as the scope record names it |
| Tier | |
| Window | start and end, with time zone |
| Evidence directory | |
| Stop condition | |
| Hood message id | pending |

The last row stays `pending` until a person has read Hood's message in chat. Writing an id there does not make it true.

## Handoff

The operator hands Hank the evidence path, the hashes and the register entry. Hank checks the register against the run log at V2 and V3. The register is detective and self-reported. It is not a wall.
