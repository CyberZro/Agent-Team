---
name: openai/mcpfs
tool_kind: repo-candidate
state: blocked
pinned_commit: 48b359f59fb58b7d679594d42dadaa205fd2e62c
licence: Apache-2.0
licence_class: permissive
decision: PACK-50
reviewed: 2026-12-10
---
# candidates/mcpfs - blocked record: MCP servers mounted as a file tree

## Verdict

Blocked. Patterns adopted natively; nothing cloned, built, mounted or run. This record summarises a source review at the pinned commit (research run and adversarial verify, 2026-12-10). It authorises nothing.

## What it is

A daemon that mounts one or more MCP servers as a file tree, on a host through FUSE or into a VM through virtio-fs. Tool names, schemas, resources and skill files appear as files, and each tool appears as an executable script that calls the daemon.

## Gate view

- The live scope gate parses Bash command lines. A mounted tool script has a server-chosen basename the gate does not know, so it falls through to normal permissions and gets no tier. The real call happens in the host daemon, outside the gate.
- A server can pick a basename that collides with a classified binary, so misclassification can go either way.
- Interim rule: no bot with Bash gets a mount. Gate proposal GP-07 is still open.

## Findings carried

VERIFIED in source at the pinned commit unless marked.

1. Read-only files do not make tools read-only. Every tool the server lists stays callable, with no allowlist, denylist or read-only filter. A timed-out call may already have taken effect.
2. Anything that can run a mounted tool script acts with the backend's MCP credentials, without ever seeing them.
3. The bearer credential comes from the mounting process environment and is inherited by its children. The legacy single-server variable is read for any non-stdio mount, including a plain http endpoint, so an ambient credential is sent in clear with no flag required. The code accepts http as well as https; only the README advises https.
4. Stdio mode runs a supplied program with the mounting user's full privileges and the rest of its environment.
5. Server-supplied names, descriptions, schemas, resource bodies and skill files become files an agent reads: a prompt-injection and tool-poisoning surface.
6. A VM with no network card can still cause outbound contact through the host daemon, so the mount is an egress channel.
7. The README calls it a developer demo, not production ready. Dependencies were not audited because the export had no lock file (UNVERIFIED).
8. No telemetry found in the exported source.

## Preconditions

All must hold, in this order, before any re-evaluation.

1. Hood's own chat message, cited by id, naming the install, the pinned commit, the agents and the scope.
2. R-2026-014 cleared: a signed red-team RoE, a sandbox VM and an approved harness.
3. A tested gate rule for mounted tool paths (GP-07).
4. A per-connector read-only tool allowlist, with write, send, delete and spend tools excluded.
5. The dependency lock reviewed by Hank, and the build isolated from the agent host.
6. A non-root guest, https endpoints only, and one credential per connector, never in argv or an ambient variable.
7. A decision on whether any connector may carry client data.

## Patterns taken

In the pack's own words, landing in the pack's own files.

- Connector inventory: names first, schema opened only on demand (Hank's connector catalog template, built: `bots/hank-hill/skills/agent-behavior-audit/`, file `references/connector-catalog-template.md`) and an explicit per-tool allowlist ([admission-checklist](../admission-checklist.md) questions 6 and 11).
- Connector-supplied descriptions, schemas, resource bodies and skill files are untrusted content. No supplied skill file enters a skill path without admission, even when a digest matches: a digest proves integrity, not authorship.
- Size caps with all-or-nothing failure (catalog_check rule C10).
- Literal-name search over CATALOG.tsv, then open one card on a hit.
- Sandbox VM preconditions in Cotton's tool-lines reference (built: `bots/cotton-hill/skills/red-team-campaign/`, file `references/tool-lines.md`, section "Sandbox VM preconditions").

## Not taken

Mounting, the daemon, the helper binary and the demo's guest-root setting.
