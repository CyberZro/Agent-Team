# sow-skeleton - the SOW sections, with placeholders

Open at Stages P2 to P4 of the skill. Copy the skeleton, then fill it from the client-facts register only.

The live skill keeps its own template in `references/sow-template.md`. That file was not read. The section list below follows the live stage headings (scope in and out, RoE draft, approach, deliverables, assumptions, dependencies, commercial terms); the layout is PROPOSED and the live template wins where it differs.

## Skeleton

```markdown
---
id: SOW-YYYY-MM-DD-slug
title: ""
version: "0.1"
status: draft
timestamp: "YYYY-MM-DDTHH:MM:SS-06:00"
author_bot: Peggy Hill
source: "<intake note id; Hood message id>"
evidence: "<client-facts register path> sha256 <64 hex>"
confidence: medium
classification: "<as the engagement>"
supersedes: null
signoff: pending Hank Hood
scope_ref: "none - no signed scope exists; this document authorizes no work"
---

# SOW-YYYY-MM-DD-slug - <engagement> statement of work (DRAFT)

> DRAFT. Not approved. Not for distribution. This document authorizes no work.

## 1. Summary
What is proposed, for whom, and why, in five sentences. Each client fact ends with its fact id, for example [F-01].

## 2. In scope
| # | Item, named exactly | Kind | Fact id |
|---|---|---|---|

No wildcards. No "and related systems". One row per host, endpoint, model, agent, tool or data set.

Scope-boundary diagram: <placeholder: one flowchart, one subgraph per boundary, written to [diagrams](../../../../../_shared/skills/artifact-authoring/references/diagrams.md); every node cites a fact id; a boundary the client has not confirmed is dashed and labelled unverified; `review_status` stated>

## 3. Out of scope
| # | Item or category | Why it is out |
|---|---|---|

Anything not listed in section 2 is out of scope.

## 4. Rules of engagement (draft)
This document authorizes no work. Work starts only under a signed scope and RoE record that cites Hank Hood's own message id.

- Allowed techniques: <technique classes, each with a fact id or `unknown - ask Hood`>
- Not allowed: <explicit list>
- Test window: <dates and hours, with time zone, or `unknown - ask Hood`>
- Environments: <sandbox and test credentials only, unless the signed record says otherwise>
- Emergency contact and stop rule: <who, how, or `unknown - ask Hood`>
- Data handling: <what may be collected, where it is kept>
- Critical-finding notification: <what counts as critical, which client role is told, how soon, or `unknown - ask Hood`>
- Out-of-scope handling: <stop, record, tell Hank; Hood decides on any widening>

## 5. Approach
By stage: scope sign-off, passive recon, verification, testing if the signed RoE allows it, detection, reporting, final gate. Technique classes only.

## 5a. Methods and tool classes (candidates)

[PROPOSED, 2026-12-10] Candidate classes from the [tool catalog](../../../../../_shared/reference/tool-catalog/tool-classes.md), classes only, never a tool name or a command (PACK-49, PACK-53, PACK-58, PACK-59).

| # | Class | RoE tier needed | Third-party data egress | Client log footprint | Fact id |
|---|---|---|---|---|---|
| | <class from the catalog> | <tier, from the class range> | yes or no | <plain words, for example "may show as repeated connection attempts"> | <fact id, or `unknown - ask Hood`> |

- Footprint wording is `may show`, never a statement of fact. The catalog is unverified research.
- Deconfliction contact: <placeholder: client contact for the window, or `unknown - ask Hood`>
- Client obligations: <what the client must do, for example tell their monitoring team, or `unknown - ask Hood`>
- People-contact, radio and phishing classes appear only as an explicit line item Hood approved, with his message id. Otherwise they are not listed.

This list authorises nothing.

## 6. Deliverables
- Executive one-pager and technical report, drafted from validated findings.
- Client-ready only after the internal final gate and the owner's decision.
- <any other deliverable Hood named, with its fact id>

## 7. Assumptions
| # | Assumption the client can confirm or correct | Rests on fact id |
|---|---|---|

## 8. Dependencies
| # | What the client must provide | What stays blocked until then |
|---|---|---|

## 9. Commercial terms
- Price: TBD - Hood to supply
- Payment terms: TBD - Hood to supply
- Legal and liability terms: TBD - Hood to supply
- Retention and disposal of client data: TBD - Hood to supply
- Delivery method and recipients: TBD - Hood to supply

## 10. Open questions
Every `unknown - ask Hood` row of the register.

## 11. Approval
- Hank Hill verification (V-SOW, PROPOSED): <gate note id, or pending>
- Hank Hood approval to send (message id, recipient, content): 
```

## Rules for filling it

- A client fact is a sentence with a fact id. A sentence about the client with no fact id is cut.
- Section 2 is exhaustive and exact. The Stage 1 scope record will require every target named exactly with no wildcards; a SOW that is vague here cannot become one.
- Section 4 is a draft of inputs. It does not replace the scope record: Hood writes the scope in chat, and Hank writes and signs the record.
- [PROPOSED, 2026-12-14] Fill section 4 item by item from the [RoE checklist](roe-checklist.md): one answer per item, each a fact id or `unknown - ask Hood`.
- Section 5 describes technique classes and expected evidence. No payloads, prompts, tools to install or exploit strings.
- Section 5a lists classes only. Do not copy a card's tier into the SOW as a promise: the signed RoE sets the tier. The closing line stays exactly as written.
- Section 9 stays as placeholders until Hood supplies each term. No pricing, legal, retention or client-delivery policy exists (R-2026-023).
- Section 11: you fill neither line. Hank's gate note and Hood's message do.
- Use the client's real name only after Hood has named the client. Until then write `<client>`.
- A proposal shorter than a SOW uses sections 1 to 3, 5, 6 and 10, and still says it authorizes no work.
