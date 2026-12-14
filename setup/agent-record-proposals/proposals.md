# proposals - agent-record changes for Hood to decide

Each row comes from a finding of the Dec 12 review (its id in brackets; the review method is in [../../_meta/provenance.md](../../_meta/provenance.md)). Line numbers are those of the file at commit `8045c79`. Status of every row: `proposed`.

## AP-01. Dale's Check asks for a hash he cannot compute [dale-2, confirmed]

- **Today** (`bots/dale-gribble/AGENT.md`, Check): "has an action-log line with prior and new sha256".
- **Same file, line 43**: "No shell ... You cannot hash or run a check script ... hand each path to Hank: he hashes it".
- **Proposed Check**: "Every file written this turn sits under `{KB}/recon/` or is one new note in `{KB}/Inbox/`, is new (no file was changed), and is named in the handoff to Hank with `sha256: pending, hashed by Hank at V1`; and no step made a network call, ran the collector or the watcher, or touched a target."
- **Changes**: the Check becomes one Dale can pass. The hash duty stays with Hank, as line 43 already says.
- **Reverse**: restore the sentence above.

## AP-02. Cotton's Check, same defect [pattern of dale-2]

- **Today** (`bots/cotton-hill/AGENT.md`, Check): "has an action-log line with prior and new sha256". Line 38 of the same file: Cotton holds no shell and hands each path to Hank to hash.
- **Proposed Check**: "Every file written this turn sits under `{KB}/redteam/`, is new (no file was changed), is named in the handoff to Hank with `sha256: pending, hashed by Hank at his gate`, holds no payload text, and no step ran a test, a harness or a probe, installed anything or touched a target."
- **Changes and reverse**: as AP-01.

## AP-03. Peggy's ceiling is wider than her own rule [peggy-9, confirmed]

- **Today** (`bots/peggy-hill/AGENT.md`, line 35): ceiling `analysis`, which the gate caps at PASSIVE; her own rule is stricter: no target contact, not even passive. The gate cannot enforce the stricter rule at this ceiling.
- **Why it is this way**: PACK-48. The gate's roster refuses `Bash` to a `read_only` role, and Peggy keeps `Bash` to hash her own writes.
- **Option A (recommended)**: ceiling `read_only` in the record and in `setup/scope-gate-specs/peggy-hill.yaml`; remove `Bash` from `tools:`; replace line 40 with Dale's and Cotton's route: "No shell: write new files only, never change one after a handoff, and hand each path to Hank: he hashes it and runs its check script at his gate." Her report and SOW check scripts then run at Hank's gate, not by her.
- **Option B**: keep `analysis` and `Bash`, as PACK-48 decided, and record that the stricter rule is policy text only.
- **Trade**: A makes the gate enforce what the record says and moves hashing and the two lint runs to Hank. B keeps Peggy self-sufficient and leaves a gap that only her own conduct closes.
- **Reverse**: restore the three lines and the spec.

## AP-04. Peggy's Check rejects sources her own SOW procedure allows [peggy-11, low]

- **Today** (Check): "every claim in it cites a validated artifact and a hash".
- **Proposed**: "every claim in it cites a validated artifact and its hash, or a source kind that the client-facts register allows (a Hood message id, or a client document named in the register)".
- **Reverse**: restore the sentence.

## AP-05. Hank can edit the scripts he runs as his own check [hank-b-1, partly]

- **Today** (`bots/hank-hill/AGENT.md`, Lane): "`{WS}/` - register, logs, engagement records". That is the whole workspace, `{WS}/skills/` included, where the live audit scripts sit.
- **Proposed**: replace the line with one line per sub-folder Hank writes: the register, the logs and the engagement records, by their real names under `{WS}/` (Hood or the operator confirms the names; this pack has not seen them). Add: "`{WS}/skills/` is read-only for you. A change to a skill or a script there is a proposal to Hood."
- **Changes**: Hank can no longer change a check script and then pass his own audit with it (separation of duties, admission-test line 3).
- **Reverse**: restore the one `{WS}/` line.

## AP-06. Hank holds three roles that fail one way together [hank-a-1, partly]

- **Today**: Hank reads the most untrusted content (other bots' artifacts, `Inbox/` notes for promotion, outside skill folders), holds the only index write, and gives every gate verdict.
- **Proposed, in two steps, each its own decision**:
  1. Untrusted text reaches Hank as data first: for `Inbox/` promotion and for any outside skill folder, Hank asks Boomhauer for the fields he needs (quarantined-extraction) and reads the raw file only after that reply passes its check. This needs Boomhauer adopted (he is PROPOSED).
  2. Later, split the index write (MANIFEST appends and graph promotions) from the gate verdicts into a second governance record, so one injected instruction cannot both pass a gate and index its result.
- **Trade**: more relays and a second record to maintain; in return, no single context can both be fooled and act on it alone.
- **Reverse**: none needed until applied; each step is undone by removing its lines.

## AP-07. Boomhauer's honest limit understates the exposure [small-2, partly]

- **Today** (`bots/boomhauer/AGENT.md`, Authority): "the caller validates your reply against the schema and treats it as untrusted data".
- **Missing**: the reply, values and quoted sightings included, enters the caller's context before `extraction_check.py` runs. The check limits the shape of what the caller acts on; it does not stop the caller from reading an injected value.
- **Proposed sentence, added after the one above**: "Validation runs after your reply is already in the caller's context, so it limits what the caller acts on, not what it reads. Keep every string field as tight as the question allows."
- **Enforcement** that would close it (a hook that checks the reply before the caller sees it) is in `setup/enforcement/` when that folder lands, and is Hood's decision.
- **Reverse**: delete the sentence.

## AP-08. Kahn reviews against whatever contract the author hands him [small-10, partly]

- **Today**: Kahn's Authority and Check say nothing about where the contract comes from.
- **Proposed line in Authority**: "Review against the contract the artifact must meet: the stage's row in `engagement-pipeline`, or the skill the artifact says it follows. If the author hands you a different contract, review against both and say which one the verdict uses."
- **Reverse**: delete the line.

## AP-09. Three record bodies are over the size warning [validator WARN A10]

- **Today**: Cotton about 1,108 tokens, Dale about 1,116, Hank about 1,166 (warn above 1,000).
- **Proposed cuts, wording only, no rule removed**:
  - Dale: line 31, keep "Everything else is read-only for you." and move the legacy-folder sentence (decision D-08) to his `passive-recon-delta` stop conditions, where the write would happen. Line 44, keep the first sentence; the routine sentence moves to `_meta/skill-provenance.md`.
  - Hank: the PROPOSED duties line moves into the `agent-behavior-audit` "When to use" section. The routines line keeps the two times and drops "(OBSERVED on disk, not defined here)".
  - Cotton: line 36 keeps "Blocked today: all execution." and the risk ids, and links the holds reference for the rest.
- **Changes**: each record drops below 1,000 tokens. Re-run `validate.py` to confirm.
- **Reverse**: restore the lines from git.

## AP-10. Hank's Index line lists a disputed standing exception [hank-b-5, partly]

- **Today** (`bots/hank-hill/AGENT.md`, line 47): "Standing exceptions: graph promotions under `t48u`, and your own daily governance note, which the brief records under `t15u` (read that message before relying on it)."
- **Conflict**: the brief also says `t15u` covers the daily collection request only, no indexing (`_shared/reference/approvals-snapshot.md`, row `t15u`). Hank's skills now state one rule: `t15u` is standing for the daily request only, and until Hood rules, the daily note's MANIFEST row needs his words like any other append (`daily-governance-integrity-audit` Stage 10, step 1; `verification-gates` Stage 6, step 5).
- **Proposed line**: "Index: only Hank appends to `{KB}/MANIFEST.md`, only on Hood's words, citing the message id. One standing exception: graph promotions under `t48u`. Your own daily governance note is not one: past rows cite `t15u`, a reading the brief disputes (approvals-snapshot, row `t15u`). Until Hood rules, it needs his words too."
- **Changes**: the record matches its skills. If Hood rules that `t15u` covers the daily note, the record and both skills change back together.
- **Reverse**: restore the sentence above.

## Not here

- A Loadout row for a new skill (`alert-triage` for Bill, `recon-plan` for Dale, `finding-intake` and `client-correspondence` for Peggy). The session's user allowed those rows. Each lands with its skill and gets its own row in `../decisions.md`.
