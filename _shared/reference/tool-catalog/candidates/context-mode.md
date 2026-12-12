---
name: mksglu/context-mode
tool_kind: repo-candidate
state: blocked
pinned_commit: 24790d6bf4d1e2c93294c8c6d7afd261ae4bc5bf
licence: Elastic-2.0
licence_class: custom
decision: PACK-50
reviewed: 2026-12-10
---
# candidates/context-mode - blocked record: context-window manager plugin, patterns only

## Verdict

Blocked. Elastic-2.0 is not on the PACK-41 copy list, so this pack takes patterns only: no upstream text or code is copied or quoted, and a person reviews any later change to this record for echoed text. This record summarises a source review at the pinned commit, release 2.2.11 (research run and adversarial verify, 2026-12-10). It authorises nothing.

## What it is

A Claude Code plugin with an MCP server of nine ctx tools and five hooks. It runs commands and code in a sandboxed subprocess, indexes large output and fetched pages into a local search store, replaces large tool output with short excerpts, and recalls stored text after compaction.

## Gate view

- Its execute and batch tools run shell commands and interpreters through an MCP tool. The live gate parses only Bash command lines, so a network tool launched this way never reaches the gate (CM-01, CM-02, VERIFIED in code).
- Its URL indexing is an HTTP fetch by the MCP server's own client, outside the gate and outside any WebFetch logging. Installing it denies native WebFetch and redirects fetches there (CM-04).
- For subagents it can hand the model an interpreter command carrying an encoded argument in place of the original. The gate asks a human, who then sees only encoded text: an approval-quality failure (CM-10).

## Findings carried

VERIFIED in source at the pinned commit unless marked.

1. CM-05 (corrected by verify): a post-tool hook replaces Bash, Read, Grep, WebFetch, Write, Edit and other-MCP output over 4096 bytes with an excerpt of about 96 bytes plus a handle. Its own ctx results and some other cases are exempt. The model sees a selection, not the artefact, which breaks evidence integrity. The post-tool matcher covers every MCP server while the pre-tool deny-or-ask matcher does not, so it rewrites output from tools it never vetted.
2. CM-06: prompts, whole command outputs, edits and errors are stored verbatim in a local SQLite file, unencrypted, with no secret redaction and no hash of stored output.
3. CM-07 (corrected by verify): recall after compaction reads rows from earlier sessions of the same worktree directory, and the search tool's project scope crosses worktrees of one repository. Engagements sharing a directory or a repository can leak into each other.
4. CM-08: indexed target-controlled content is served back into the main agent's context later, with no quarantine reader in between.
5. CM-09: user deny rules are mirrored only for Bash and Read, and an unreadable settings file fails open.
6. Hooks time out after 5 seconds and the dispatcher states that failures fail open. A constant also defines a deny-with-redirect path; which one wins was not reconciled (UNVERIFIED).
7. CM-11 (corrected by verify): its upgrade tool touches host configuration. For Claude Code it changes only its own entries, but any install or registration still needs Hood's words.
8. CM-12: the shipped plugin is a set of prebuilt bundles that were not reviewed; the review covered source only.
9. No analytics client found in the exported source. Its separate gateway and command-line packages were not reviewed (UNVERIFIED).

## Preconditions

All must hold, in this order, before any re-evaluation.

1. Hood's own chat message, cited by id, naming the install, the pinned commit, the agents and the scope.
2. The gate extended and tested by capability for its tool names: code and command arrays parsed, unknown languages denied, URL indexing treated as ACTIVE.
3. Denied for Dale and Cotton outright.
4. Sandbox only, with the bundles hash-checked against the reviewed source.
5. Output replacement off, or proven not to touch evidence tools.
6. One data directory and one repository per engagement.
7. The WebFetch deny neutralised and Dale's research path re-planned.
8. A licence review of Elastic-2.0 for paid client work, decided by Hood.

## Patterns taken

Ideas only, in the pack's own words.

- Large-output classes with a manifest and digest in place of replacement: the full artefact is kept and hashed, and any summary names its source and hash (built: `_shared/skills/integrity-records/references/record-formats.md` and `_shared/skills/integrity-records/scripts/output_manifest.py`).
- Recalled or stored text is untrusted content that carries source, hash, date and engagement id, and never injects text (built: `_shared/skills/untrusted-content-handling/SKILL.md`).
- Per-engagement isolation of any store.
- A bounded STATE.md block for resuming work without a recall store.

## Not taken

The plugin, its MCP server, its hooks, its store, its upgrade tool, and all of its text and code.
