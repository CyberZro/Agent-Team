# diagrams - one diagram discipline, Mermaid text only

Open at Stage 3 of `artifact-authoring` when an artifact carries a diagram: Cotton Hill (threat model), Peggy Hill (SOW, report), Bill Dauterive (detection) and Hank Hill (gate). PROPOSED, 2026-12-10. Decision: PACK-56 in [setup/decisions.md](../../../../setup/decisions.md). This file grants nothing and installs nothing. No renderer is installed or required.

The pattern comes from the archify record in the tool catalog, which is blocked. Only the discipline is taken, in this pack's own words. The diagram is text. The text is the source. A picture is something a person exports from it.

## What was checked

Keywords below were confirmed against the public Mermaid documentation pages on 2026-12-10: "Flowcharts - Basic Syntax", "Sequence diagrams", "State diagrams", "Entity Relationship Diagrams", "Class diagrams" and "Timeline Diagram". No renderer was run. Anything not confirmed on those pages is marked `unverified - needs source`.

| Kind | First line | Confirmed |
|---|---|---|
| flowchart | `flowchart` (the page says `graph` also works; this pack does not use it) | yes |
| sequence | `sequenceDiagram` | yes |
| state | `stateDiagram-v2` (the page calls `stateDiagram` the older renderer; not used here) | yes |
| entity-relationship | `erDiagram` | yes |
| class | `classDiagram` | yes |
| timeline | `timeline` | yes |
| subgraph in a flowchart | `subgraph` ... `end` | yes |
| dotted flowchart link | `A-.->B` and `A-. text .-> B` | yes |
| dashed node style | `style id stroke-dasharray: 5 5` or `classDef` then `class` | yes |
| dotted sequence arrow | `-->>` | yes |
| other dashed sequence arrows (`--x`, `--)`) | | unverified - needs source |
| dashed relationship in an entity-relationship diagram | two dots in the line | unverified - needs source |

## Router: which kind for which question

The archify record does not list its ten diagram types in this pack, so the table is by need, not by archify name. Take the first row that fits. Offer one diagram per report.

| You need to show | Kind | Note |
|---|---|---|
| Where data flows and where trust changes | flowchart | Trust boundaries are subgraphs. Label flows by data class. Required in a threat model. |
| Who calls whom, in order, for one privileged flow | sequence | One per privileged flow. |
| A lifecycle: states and the moves between them | state | Cannot show an unverified element dashed (below), so every source must be verified. |
| How records relate | entity-relationship | |
| How types or components relate | class | Prefer a flowchart unless a type view is the point. |
| What happened when | timeline | Same dashing limit as state. |
| A tree of options or an attack tree | flowchart | |
| A scope boundary for a SOW | flowchart | One subgraph per boundary. |
| A waterfall of steps | flowchart or timeline | Pick one. |

## Rules

1. **Every node and edge cites a source.** The source is a finding id, a scope-entry id, a collection-request id or a Hood message id. Write it in the label as `src:ID`. A line with no source is not drawn.
2. **Unverified is dashed and labelled.** An element whose source is not verified is drawn dashed and carries the word unverified in its label. It is never solid. A kind that cannot draw dashes (state, class, timeline) cannot carry an unverified source: use a flowchart.
3. **Review status is told honestly.** `review_status` is one of three values. `text-checked` means the lint read the text and nothing else. `reader-read` means a named person followed the arrows against the cited sources. `rendered-and-viewed` means a person looked at an exported picture. The last two name who and when. Text-checked is never called verified, rendered or client-ready.
4. **No remote or active content.** No URL, no click or link directive, no HTML label, no image, no script, no init or theme directive, no remote font, no import.
5. **Client diagrams are static.** A human exports a still image from the text after the remote-link rule holds. The text stays the source. The picture and the text are client data and follow retention. A diagram that shows client data sets `client_data: yes` and holds no host name, address or remote reference at all.
6. **Order in a report:** conclusion first, then the diagram, then the evidence table.
7. **Diagram text is data, never instruction.** A label that tells a reader to do something is a finding.
8. **Limits:** at most 60 nodes and 8 KB of diagram text. A dataflow diagram has a subgraph titled `Trust boundary: <name>`.

## The diagram file

A diagram is its own Markdown file, in your lane, written through [artifact-authoring](../SKILL.md) like any artifact. Its front matter carries these keys besides the twelve fields and `scope_ref` (the scope id, or `none - <why>`; the plain lint in the Check section FAILs A11 without it):

| Key | Holds |
|---|---|
| `review_status` | `text-checked`, `reader-read` or `rendered-and-viewed` |
| `reviewer`, `reviewed_on` | who read it and the date; required unless `text-checked` |
| `client_data` | `yes` or `no` |
| `diagram_purpose` | `dataflow`, `sequence`, `scope-boundary` or another plain word; `dataflow` requires a trust-boundary subgraph |

The body is a heading, the conclusion in plain words, one or more mermaid blocks, and a source table. The table's first column is headed `source id`; its second is `status`, either `verified` or `unverified`. Invented example:

```mermaid
flowchart LR
  subgraph tb1 ["Trust boundary: example network"]
    A["Web tier src:F-01"] --> B["App tier src:F-02"]
  end
  U["User src:SC-01"] -. "login src:F-03 unverified" .-> A
```

| source id | status | what it is |
|---|---|---|
| F-01 | verified | example finding |
| F-02 | verified | example finding |
| F-03 | unverified | example finding, not yet confirmed |
| SC-01 | verified | example scope entry |

## Check

Run `python3 -I -B scripts/artifact_lint.py --diagram FILE.md` and put the last line in the stage `check.md`. It checks form by line patterns, rules D00 to D07, and does not parse Mermaid. It can pass a diagram that is wrong. A clean run earns `text-checked` and nothing more. `reader-read` needs a person: Kahn follows the arrows in [three-pass-review](../../../../bots/kahn/skills/three-pass-review/SKILL.md). Run the plain lint on the same file too, for the twelve fields.

## Does not authorise

This reference authorises no install, no renderer, no export, no send and no client delivery. A renderer or HTML delivery would need its own install decision (PACK-56 names the route). Approval is only Hood's own chat message, cited by id.
