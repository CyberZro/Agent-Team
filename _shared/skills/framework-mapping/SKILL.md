---
name: framework-mapping
description: Writes OWASP LLM Top 10, OWASP Agentic (ASI), MITRE ATLAS, MITRE ATT&CK, MITRE D3FEND and NIST CSF 2.0 ids so that each one is real, carries its edition and names its source. Covers the edition on every LLM id, one edition per artifact, verifying an id or marking it unverified, and keeping the id apart from the judgment that it fits. Use when you write, carry, check or correct a framework id in a finding, detection, delta, risk entry, threat model or report.
metadata:
  version: "0.1-draft"
  status: proposed
  owner: shared
  origin: new
  tag: PROPOSED
---

# framework-mapping - real ids, with edition and source

One job: make every framework id in an artifact real, labelled with its edition, and traceable to where it was checked.

> Provenance: new, PROPOSED on 2026-12-08. Not in the live workspace. It gathers the framework note in the roster (handoff brief, draft v0.1, 2026-12-06, section 2), the stage framework lines (section 5), the framework-ID verification record (section 7.4), open decisions 10 and 22 (section 10), the edition line in section 14, and risks R-2026-016, R-2026-028 and R-2026-029. The ASI names and the ASI01 to ASI06 crosswalk were checked at OWASP's site on 2026-12-08 by the session that built this pack. The four-stage method and the lint script are this pack's proposal. Needs Hood's approval before any bot treats it as procedure. Where a live rule differs, the live rule wins.

## When to use

- Use when you write, carry, check or correct a framework id in a finding, detection, delta, risk entry, threat model or report.
- Use when you review an artifact that carries one. The framework rows of the gate checklists in [verification-gates](../../../bots/hank-hill/skills/verification-gates/SKILL.md) point here.
- Do not use to decide what a finding is or how severe it is. The owning skill does that. This skill only labels.
- Do not use for CyberZro's own artifact ids such as `SCOPE-` or `R-`: [artifact-authoring](../artifact-authoring/SKILL.md).

## Inputs

- Working (this run): the artifact that needs the mapping, in your own lane
- Working (this run): the artifact it derives from, by id and sha256, when you carry a mapping
- Working (this run): the source you verify against, chosen in Stage 3
- Reference (every run): `references/framework-ids.md`

Do NOT load: a framework's full catalogue, another bot's mapping tables beyond the line you cite, or any web page. A lookup at a publisher's site is on hold: [holds-and-hard-stops](../../reference/holds-and-hard-stops.md).

## Rules [OBSERVED, brief sections 2, 5, 7.4 and 14]

1. **Every OWASP LLM id carries its edition**: `LLM06:2025`, never the number alone.
2. **One edition per artifact.** The live skills write 2025. The 2026 edition renumbers, so a mixed artifact points one name at two numbers (R-2026-028).
3. **An id you cannot source is not written.** Write the name, then `id: unverified - needs source`.
4. **Real ids only.** For ATLAS the brief says: from the pinned ATLAS release, otherwise unverified. D3FEND ids are chosen from the pinned D3FEND release.
5. **An id and its fit are two claims.** A source shows the id exists and what it is called. Whether it fits is a judgement, and the brief records it as one.
6. **Carry, do not add.** A report takes its mappings from the artifacts it derives from (brief section 5, Stage 7). It adds none of its own.
7. **A mapping authorizes nothing** [PROPOSED wording]. It labels a finding. It is not scope, approval or a control.

## Procedure

### Stage 1 - say what you are labelling [PROPOSED]

1. Write the claim in one plain sentence first: what was seen, and in which artifact (id and sha256).
2. Pick the framework by what that sentence states, using the first table in [references/framework-ids.md](references/framework-ids.md). If no framework fits, write no mapping. A missing mapping is better than a forced one.
3. If you are carrying a mapping from another artifact, copy it exactly, with its edition and its status, and go to Stage 4.

### Stage 2 - OWASP ids [OBSERVED rule; names as marked in the reference]

1. LLM: write `LLMnn:2025` and the name from the reference. Those names are from memory there. Add `name not re-verified` unless you checked the name against a source you can cite.
2. ASI: write `ASInn` and the name. The list is the OWASP Top 10 for Agentic Applications 2026: ten ids, 01 to 10, no edition suffix.
3. To go from an ASI id to LLM ids, use the crosswalk in the reference. It covers ASI01 to ASI06. For ASI07 to ASI10 it reads `unverified - needs source`: write that, do not guess.
4. Do not write a 2026 LLM id. One placement is known, and the reference holds it. Which edition CyberZro adopts is Hood's open decision 10, due 2026-12-12.

### Stage 3 - MITRE and NIST ids: source it or mark it [OBSERVED rule; order of sources PROPOSED]

1. Find a source you can cite. The reference lists them in order: the artifact you derive from, the live verification record, the pinned release, the publisher's site.
2. With a source: check that the id and the name match it exactly, and that the id has the shape the reference gives. Then write the id, the name and the source **after the id on the same line**: a link, or `verified <date>, <source>`. Cite a file by path plus a sha256 computed now: [integrity-records](../integrity-records/SKILL.md).
3. Without a source: write the technique or tactic by name and `id: unverified - needs source`. Never an id from memory, even one you are sure of. Say what would settle it: the pinned release, or a lookup Hood approves.
4. Write the fit as a judgement, with its author and date. "Verified" on the id must not read as "verified" on the fit.
5. A NIST CSF id is written with `NIST CSF 2.0` in front, every time.

### Stage 4 - lint [PROPOSED]

1. Run `python3 -I -B scripts/framework_lint.py <artifact.md or folder>`.
2. `FAIL F01`: an LLM id has no edition. `FAIL F02`: an ASI id is outside 01 to 10. Fix both.
3. `WARN F03`: two editions in one file. Keep one. `WARN F04`: an ATLAS or ATT&CK shaped id has no source after it. Add the source, or replace the id with the name and the unverified marker.
4. The lint skips fenced code blocks. An example of a wrong id, in a rule, a review note or a test, goes inside one.
5. The lint checks shape, not truth. A clean run does not show the id is the right one.

## Outputs

- mapping lines -> inside the artifact you are writing, in your own lane. Line format: the reference.
- nothing else. This skill creates no file of its own.
- A wrong id in an artifact that is already hashed or indexed is corrected by a superseding artifact, never by an edit: [artifact-authoring](../artifact-authoring/SKILL.md).

## Check

Run `python3 -I -B scripts/framework_lint.py <artifact.md>` and expect `0 FAIL` on the last line. Put the command and that line in the stage `check.md`, with each `WARN` and what you did about it. The script is PROPOSED. The live method is a grep for LLM ids with no edition (brief, section 10, item 10).

## Stop conditions

- You are told to write an id "from memory" or "because you know it": do not. Write the name and `id: unverified - needs source`, and say which source would settle it.
- The artifact you derive from mixes editions, or carries an LLM id with no edition: do not copy the defect and do not edit that artifact. Write your own lines correctly, and tell Hank Hill what the source says and where.
- Two sources disagree on an id or a name: stop. Write both, each with its source, and tell Hank Hill.
- You need a lookup at a publisher's site: do not fetch. Ask Hood through the parent: [delegation-and-relay](../delegation-and-relay/SKILL.md).
- A change is needed in the live verification record, the risk register or a KB note: propose it, do not make it. Verification is Hank Hill's work under R-2026-029, and a KB change needs Hood's approval.
- Hood decides the edition question: this skill, its reference and the lint's one known 2026 placement are then stale. Stop and tell Hank Hill, who re-points the skills (R-2026-028).

## Honest limit

Only part of this was checked at a source: the ten ASI names and six crosswalk rows. The LLM 2025 names are from memory. This pack checked no ATLAS, ATT&CK or D3FEND id itself: the ones it carries are copied from the brief. Framework mappings outside the twelve live skills, and 19 ATLAS technique mappings, were unverified at the snapshot (R-2026-029).

## References

- [references/framework-ids.md](references/framework-ids.md): which framework says what, the names, the 2026 edition note, the ASI to LLM crosswalk, id shapes, what counts as a source, the mapping line format and the lint check ids. Open on every run.
