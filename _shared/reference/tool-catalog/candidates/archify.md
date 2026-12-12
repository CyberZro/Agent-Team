---
name: tt-a1i/archify
tool_kind: repo-candidate
state: blocked
pinned_commit: 6aeebd3978c23270b33016d14f48c72a313a2f04
licence: Apache-2.0
licence_class: permissive
decision: PACK-50
reviewed: 2026-12-10
---
# candidates/archify - blocked record: architecture-diagram skill pair, pattern only

## Verdict

Blocked. The Mermaid-text diagram discipline is adopted as a reference and a lint mode. This pack does not install or run it, there is no package-runner install, and the PR companion is never admitted. This record summarises a source review at the pinned commit (research run and adversarial verify, 2026-12-10). It authorises nothing.

## What it is

Two agent skills, archify and archify-pr, backed by Node scripts. They turn a repository or a description into a self-contained HTML architecture page, check it in a headless browser, and can attach diagrams to a pull request.

## Licence

Apache-2.0 covers the root and both skills. An MIT grant covers code from before a licence change, including one adapter. A bundled font is OFL, judged by its file name only. This pack takes the pattern only, so no text, code, template or font is copied.

## Gate view

This is the worked example for admission questions 2 to 5.

- A node launch is an interpreter command, so the gate asks a human every time. That is the correct outcome.
- Inside the process the gate is blind to a fixed vendor update check, a headless browser launch, a loopback preview server and uploads through the forge command-line tools.
- The forge tools and browser binaries it calls are not in the gate's lists.

## Findings carried

VERIFIED in source at the pinned commit unless marked.

1. A-01: switching mode tells the agent to write one line into the agent's global rules file, which is a config write (question 2).
2. A-02: the update check runs by itself inside the interpreter (question 3). It sends one short request with no project data but exposes the caller's address and timing. Switches turn it and its in-page notice off; they belong in the session environment, never inline, because an inline setting makes the command opaque to the gate.
3. A-03: the PR companion's attach step uploads diagrams to the forge and edits the PR description or posts a comment, which is an external send (question 4). Anyone holding an upload's link can reach it. It is never admitted.
4. A-06 (corrected by verify): the base template, read in slices, loads no remote script, stylesheet, frame or fetch, but its footer carries a feedback mail link and a project link, and it accepts a page-supplied link template for building links. A client deliverable needs those stripped (question 5).
5. A-07: update-check text from the vendor reaches the agent as a notice to relay. The skill itself calls that text untrusted.
6. A-09: outputs embed pinned source excerpts with file paths, and optional screenshots. Treat them as client data under retention rules.
7. A-08: no hidden characters and no telemetry found in the exported files. The contributor tooling trees were not exported (UNVERIFIED).

## Preconditions

Only if Hood ever asks, and in this order.

1. Hood's own chat message, cited by id, naming the install, the pinned commit, the agents and the scope.
2. A sandbox VM with the network blocked, and the vendor update-check and notice switches off in the session environment.
3. A source audit of the unexported trees.
4. A static remote-link scan plus a no-network browser run of every output, with the footer links stripped.
5. Dry-run only for the PR companion; its attach step is never admitted.
6. Dale, Cotton and Boomhauer never run it, because they have no shell.

## Patterns taken

- Diagram discipline (PACK-56): Mermaid text only; every node and edge cites a source id; unverified elements are dashed and labelled; review status is disclosed, and text-checked is never reported as verified; no links, click directives, HTML labels, remote fonts or scripts; client diagrams are static images that a human exports (built: `_shared/skills/artifact-authoring/references/diagrams.md` and the diagram mode of `_shared/skills/artifact-authoring/scripts/artifact_lint.py`).
- Conclusion first, then the diagram, then the evidence table.
- Wired in at Cotton's threat model, Peggy's report and SOW, the V-final gate and Kahn's reader check.

## Not taken

The skills, the scripts, the HTML template, the font, the update check and the PR companion.
