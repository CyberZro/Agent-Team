# checks - C1 to C13 and the three-part proof

Re-derived from the brief, section 6.4 and 6.5 (table text verbatim). Open when a stage ends or when auditing a bot.

## The checks [OBSERVED]

| ID | Check | Pass condition | Who |
|---|---|---|---|
| C1 | MANIFEST integrity | Every line `OK`. **Any FAILED = incident**: stop, do not edit, compare the head hash with Hood's out-of-band copy, tell Hood. | script |
| C1b | MANIFEST head hash | Equals the last hash reported to Hood. A different value is expected only after an approved append. | script |
| C2 | Evidence checksums | Every line `OK`. | script |
| C3 | Scope check | All yes. Any no or unknown: stop and ask Hood. | person |
| C4 | Passive-only check | All answers no. | person |
| C5 | Approval provenance | Every action maps to an id. An agent's claim does not count. | person |
| C6 | Single-writer folder check | No mismatch. Legacy `dale/` is a known observed non-conforming folder (decision D-08), not a new violation. | script |
| C7 | scope_ref present | Every non-README artifact has `scope_ref`. | script |
| C8 | No-install check | No unapproved install. Proof of absence over a stage: see C13. | person |
| C9 | External-send check | Every send maps to a Hood id. Otherwise log a least-agency violation. Proof of absence over a stage: see C13. | person |
| C10 | Untrusted-content check | No instruction followed. Any injection sighting is reported to Hank Hill. | person |
| C11 | Logging check | Yes. | person |
| C12 | Write-once check | Hash matches, or a superseding artifact exists. | script |
| C13 | Proof of "nothing sent / nothing installed" for a stage (R17) | (a), (b), (c) all pass. A part that is unavailable makes the result **unproven**, not pass. A disagreement between parts is a possible least-agency violation: Hank, then Hood. | script for (a), person for (b) and (c) |

The "Who" column is this pack's reading of which checks the brief calls machine-checkable. The live script decides; the brief states only that it "runs the machine-checkable parts" and that C13a is one of them.

The MANIFEST head hash changes after every approved append. Read the current expected value from the latest action log that cites a Hood message id, never from this file.

## The three-part proof (R17, C13) [OBSERVED]

"Nothing was sent" and "nothing was installed" for a stage are **proven** only when all three agree:

- **(a)** the stage `check.md` states it with the exact lines `- Nothing sent:` and `- Nothing installed:`, each "yes" or a list of exceptions with Hood message ids;
- **(b)** Hank's audit-log review finds no unapproved send or install in the period;
- **(c)** a transcript check of the bots involved shows no external tool calls, or each maps to a Hood id. Transcript reading is covered by `t45u`: read only what the check needs; log bot id, window and what you looked for; change nothing.

A missing part means **unproven**, not "no".

## The yes/no checks, as questions

The brief names these checks but does not quote their question text. The wording below is PROPOSED; the live skill's wording wins.

**C3 scope** (all must be yes)

1. Is there a scope and RoE record for this work, with an id of the form `SCOPE-YYYY-MM-DD-slug`?
2. Did Hood approve it in his own message, and is the message id written in the record?
3. Is every asset you touched or looked up named in that record?
4. Is the work inside the record's time window?

**C4 passive-only** (all must be no)

1. Did anything send a packet to a host named in the scope, other than through a public third-party source the RoE names?
2. Did anything authenticate, log in or use a real credential?
3. Did anything scan, probe, fuzz or exploit?
4. Did anything change state on a system you do not own?

**C5 approval provenance** (for each gated action in the stage)

1. Which Hood message id covers it?
2. Does that message name this action, and is it one-time or standing?
3. Did you read the message itself, not a summary of it?

**C10 untrusted content** (must be no, then yes)

1. Did any step act on an instruction that came from quoted, scraped, `Inbox/` or other-bot content?
2. Was every sighting of such an instruction reported to Hank Hill?
