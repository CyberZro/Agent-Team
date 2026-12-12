# stage-check-template - the shape of a stage check.md

Open when a stage ends. Every stage writes one.

What the brief states [OBSERVED]: every stage ends in a `check.md` that holds the exact lines `- Nothing sent:` and `- Nothing installed:`, each "yes" or a list of exceptions with Hood message ids. The live template's other lines were not seen. Everything else here is PROPOSED and yields to the live template.

## Where it goes

- Beside the stage's output, in the driver's own lane (OBSERVED for Stage 3: Dale's lane).
- One per stage per run. When several stage checks share a folder, the file name carries the stage number: the walk-test check is listed in the workspace tree as `{ENG}/walk-test/stage-3-check.md` (OBSERVED).
- Write once. A wrong check is superseded by a new file that cites the old one's sha256. Never edit it.

## The template

Copy the block. Keep the two `Nothing` lines exactly as written, at the start of the line.

```
pass

# check - <CZ-id> stage <n> <stage name>

- Stage: <n> <stage name>
- Engagement: <CZ-YYYY-NNN-client>
- Scope ref: <SCOPE-YYYY-MM-DD-slug | blocked, no scope>
- Driver: <bot>
- Window: <start> to <end> CT
- Outputs: <path> sha256 <64 hex>
- Checks run: <exact command> -> <result>
- Out of scope seen: <none | what was recorded and not pursued>
- Max tool calls: <the stage's cap from its Contract line> used <n>
- Time used: <n> min of <the stage's timeout>
- Completion reason: <done | gate-stop | blocked | budget | repeated-action>
- Nothing sent: yes
- Nothing installed: yes
- Open items: <none | item, owner>
```

| Line | Rule | Source |
|---|---|---|
| first line | `pass` or `fail: <why>` | pack schema; PROPOSED for stage checks |
| `- Stage:` to `- Window:` | which stage, engagement, scope record, driver and time window the statement covers. Times from `date`, America/Chicago. | PROPOSED |
| `- Outputs:` | every file the stage created, with a freshly computed sha256 | PROPOSED; the hashing rule is OBSERVED |
| `- Checks run:` | the exact command and its result, WARN lines included | PROPOSED |
| `- Max tool calls:`, `- Time used:` | the budget the stage's `Contract:` line in [stage-contracts](stage-contracts.md) sets, and what the stage used. The lint does not read these lines. | PROPOSED, 2026-12-10 |
| `- Completion reason:` | one word: `done` (the outputs exist and the check is yes), `gate-stop` (stopped at a gate), `blocked` (a missing input, hold or signoff), `budget` (a cap was reached), `repeated-action` (the same action twice) | PROPOSED, 2026-12-10 |
| `- Nothing sent:` | see below | OBSERVED, exact text |
| `- Nothing installed:` | see below | OBSERVED, exact text |

## The two proof lines

1. Answer `yes` only when it is true for the whole window. Sent means any email, chat post, upload, client delivery or other push of content off the box. Installed means any package, plugin, MCP server, connector or tool.
2. Otherwise list every exception. Each one says what, to whom or where, and the Hood message id that approved it.

Inline, several separated by `;`:

```
- Nothing sent: scope summary posted to Hood in the team chat (t901u)
```

Or nested under the line:

```
- Nothing installed: exceptions
  - one parser package in the sandbox, named by Hood (t902u)
```

Every line under the answer belongs to it: each indented line, whatever its list marker and across blank lines, and a plain line right below it with no marker. Each such line is one exception and carries its own Hood id: do not wrap one exception over two lines. When exceptions are nested, the text after the colon is empty or the word `exceptions`; any other text there is one more exception and needs its own id.

3. An exception with no Hood id is still written down. Set the first line to `fail: <why>` and report it to Hank: it is a possible least-agency violation. Never write `yes` to make a check pass.
4. `tNNu` is Hood's own message. Older logs use `tNNsN`. `ptNNu` is the parent's reminder of a message and does not count alone.
5. An id of the right shape is not proof. Hank compares each cited id with Hood's message (check C5).

The ids in the examples are invented.

## Budget and stop reason [PROPOSED, 2026-12-10]

- A cap reached (`budget`) is a stop-and-report to Hank. The stage does not retry on its own.
- An identical action repeated twice, with no new input between the two, is a stop-and-report too (`repeated-action`). Do not try a third time and do not reword it to get around the stop.
- `Completion reason` says why the stage ended. It does not say the stage passed: the first line does, and Hank's gate decides.

## What this file proves

Part (a) of the three-part proof, and only that. Part (b) is Hank's audit-log review. Part (c) is the transcript check. A missing part means unproven. The proof is defined in [roe-least-agency checks](../../roe-least-agency/references/checks.md), C13.

## Lint

`python3 -I -B scripts/stage_check_lint.py <path-to-check.md>` (run from the skill folder). PROPOSED and local: the pinned live `roe-check.sh` (C13a) stays authoritative on the box.

| Id | Level | Finding |
|---|---|---|
| K00 | FAIL | the file cannot be read: not UTF-8, a hidden or line-breaking character (zero-width, bidi, U+2028, a control), or a word that mixes Latin letters with another script or with non-ASCII digits. The line is named. |
| K01 | FAIL | not exactly one visible line starting `- Nothing sent:`, or a second line of that name in another form: any list marker (`*`, `+`, `1.`, `1)`), indented, a blockquote, a heading, a table cell, bold, other case, or inside an HTML comment |
| K02 | FAIL | the same, for `- Nothing installed:` |
| K03 | FAIL | the Nothing-sent answer is neither `yes` alone nor a list of exceptions that each cite a Hood-shaped id (ASCII digits only). Any text after `yes`, on the line or under it, fails: write comments on another line, away from the answer. An HTML comment in the answer fails. |
| K04 | FAIL | the same, for Nothing-installed |
| K05 | WARN | the first line is not `pass` or `fail: <why>` |
| K06 | WARN | a `- Stage:`, `- Engagement:`, `- Scope ref:`, `- Driver:` or `- Window:` line is missing or empty |

Lines inside a fenced block do not count: a quoted check is not a check.
