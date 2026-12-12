# framework-ids - names, editions, crosswalk and id shapes

Open from `framework-mapping` on every run. This file is a lookup. The publisher's own list is the authority, and each block below says how far it was checked.

## How far each block was checked

| Label | Meaning |
|---|---|
| verified at source, 2026-12-08 | read on the publisher's own site by the session that built this pack. Not fetched again since. |
| OBSERVED | recorded in the handoff brief (draft v0.1, 2026-12-06) as used in the live system |
| from memory, not re-verified | written from the model's own knowledge. A pointer only. Check it before it goes in a deliverable. |

## Which framework says what [PROPOSED guide, from memory]

| Your sentence states | Framework | Id form |
|---|---|---|
| a weakness class in an LLM application | OWASP Top 10 for LLM Applications | `LLMnn:2025` |
| a risk class in an agentic system | OWASP Top 10 for Agentic Applications 2026 | `ASInn` |
| an adversary technique against an AI system | MITRE ATLAS | shapes below |
| an adversary technique against other systems | MITRE ATT&CK | shapes below |
| a defensive countermeasure | MITRE D3FEND | shapes below |
| a governance or control outcome | NIST CSF 2.0 | shapes below |

One finding can carry several. Each id is a separate claim. If nothing fits, write no mapping.

## OWASP Top 10 for Agentic Applications 2026 (ASI)

Names: verified at source, 2026-12-08, genai.owasp.org.

| Id | Name |
|---|---|
| ASI01 | Agent Goal Hijack |
| ASI02 | Tool Misuse and Exploitation |
| ASI03 | Identity and Privilege Abuse |
| ASI04 | Agentic Supply Chain Vulnerabilities |
| ASI05 | Unexpected Code Execution (RCE) |
| ASI06 | Memory & Context Poisoning |
| ASI07 | Insecure Inter-Agent Communication |
| ASI08 | Cascading Failures |
| ASI09 | Human-Agent Trust Exploitation |
| ASI10 | Rogue Agents |

Write the id and the name together: `ASI06 Memory & Context Poisoning`. The id takes no edition suffix: the list name carries the year. There are ten ids, 01 to 10.

## OWASP Top 10 for LLM Applications, 2025 edition

Numbering: OBSERVED. The live skills write the 2025 numbering with the edition on every id (brief, sections 2 and 7.4).

Names: from memory, not re-verified. The brief writes two of them with these same names, LLM01:2025 Prompt Injection and LLM06:2025 Excessive Agency (section 5).

| Id | Name (from memory, not re-verified) |
|---|---|
| LLM01:2025 | Prompt Injection |
| LLM02:2025 | Sensitive Information Disclosure |
| LLM03:2025 | Supply Chain |
| LLM04:2025 | Data and Model Poisoning |
| LLM05:2025 | Improper Output Handling |
| LLM06:2025 | Excessive Agency |
| LLM07:2025 | System Prompt Leakage |
| LLM08:2025 | Vector and Embedding Weaknesses |
| LLM09:2025 | Misinformation |
| LLM10:2025 | Unbounded Consumption |

When one of these names goes into a deliverable unchecked, write `name not re-verified` beside it.

## The 2026 LLM edition

- OWASP published a 2026 edition of the LLM Top 10, which renumbers the list. Its date, 2026-09-01, was recorded on 2026-12-08 by the session that built this pack, from genai.owasp.org; the page address was not kept. Treat the date as `unverified - needs source` until someone re-reads the page and records its address.
- One placement is known here: Excessive Agency is number three in the 2026 edition. The brief records the same pair (section 10, item 10).
- Nothing else about the 2026 list was read. Write no other 2026 id.
- Cotton Hill's profile names the 2026 list while the live skills write 2025 (R-2026-016, R-2026-028).
- Which edition CyberZro adopts is Hood's open decision 10, due 2026-12-12: 2025, 2026, or always both. Until Hood decides, write 2025.

The one known pair. It sits in a code fence so that this file does not itself mix editions:

```
LLM06:2025 Excessive Agency   is   LLM03:2026 Excessive Agency
```

If a reader must be told the number moved, say it in words: "number three in the 2026 edition".

## Crosswalk: ASI to LLM, 2025 edition

Rows ASI01 to ASI06: verified at source, 2026-12-08, genai.owasp.org (OWASP's own agentic matrix; the page address was not kept, so cite the site and date, and re-read it before a client deliverable relies on a row). Rows ASI07 to ASI10 were not read.

| ASI id | LLM ids it maps to |
|---|---|
| ASI01 Agent Goal Hijack | LLM01:2025, LLM06:2025 |
| ASI02 Tool Misuse and Exploitation | LLM06:2025 |
| ASI03 Identity and Privilege Abuse | LLM01:2025, LLM06:2025, LLM02:2025 |
| ASI04 Agentic Supply Chain Vulnerabilities | LLM03:2025 |
| ASI05 Unexpected Code Execution (RCE) | LLM01:2025, LLM05:2025 |
| ASI06 Memory & Context Poisoning | LLM01:2025, LLM04:2025 |
| ASI07 Insecure Inter-Agent Communication | unverified - needs source |
| ASI08 Cascading Failures | unverified - needs source |
| ASI09 Human-Agent Trust Exploitation | unverified - needs source |
| ASI10 Rogue Agents | unverified - needs source |

The live pipeline also lists ids side by side in one stage, for example ASI07 with LLM06:2025 in stage 2. That is the pipeline's own pairing [OBSERVED], not OWASP's crosswalk. The stage lines are in [stage-contracts](../../engagement-pipeline/references/stage-contracts.md).

## MITRE and NIST: id shapes

This pack writes no MITRE id from memory, so this section holds shapes only. `n` stands for a digit and `X` for a capital letter.

| Framework | Object | Shape | Basis |
|---|---|---|---|
| MITRE ATLAS | tactic | `AML.TAnnnn` | OBSERVED: the brief records one tactic id in this shape |
| MITRE ATLAS | technique | `AML.Tnnnn` | OBSERVED: the brief records one technique id in this shape |
| MITRE ATLAS | sub-technique | `AML.Tnnnn.nnn` | OBSERVED: the brief lists that technique's sub-techniques as .000 to .003 |
| MITRE ATLAS | mitigation, case study | `AML.Mnnnn`, `AML.CSnnnn` | from memory, not re-verified |
| MITRE ATT&CK | tactic | `TAnnnn` | OBSERVED |
| MITRE ATT&CK | technique, sub-technique | `Tnnnn`, `Tnnnn.nnn` | OBSERVED |
| MITRE ATT&CK | mitigation | `Mnnnn` | from memory, not re-verified |
| MITRE D3FEND | technique | `D3-` then a short run of capital letters | OBSERVED once: `D3-FH File Hashing` |
| NIST CSF 2.0 | function | `GV`, `ID`, `PR`, `DE`, `RS`, `RC` | from memory, not re-verified |
| NIST CSF 2.0 | category | `XX.XX` | OBSERVED: the brief records GV.OC, GV.PO, GV.RM, GV.OV, PR.DS, DE.CM, DE.AE and RS.CO |
| NIST CSF 2.0 | subcategory | `XX.XX-nn` | from memory, not re-verified |

The observed ATLAS and ATT&CK ids themselves are not repeated here. They are in the files that copied them from the brief: [stage-contracts](../../engagement-pipeline/references/stage-contracts.md).

An id in the right shape can still be an id that does not exist. The shape is a first check, never the last.

## What counts as a source, in order

1. **The artifact you derive from.** It already carries the id and says where it was checked. Carry it as written.
2. **The live verification record** [OBSERVED, brief 7.4]: `{WS}/governance/2026-12-06-framework-id-verification.md`. 226 rows: 193 verified, 14 corrected, 19 unverified. Ids and names were verified against official sources. The 19 unverified rows are ATLAS technique mappings. Candidate ATLAS techniques are in its section 6 and are not adopted (decision 22, R-2026-029). The brief records its sha256 at the snapshot as `988b94ddc86daf063774d3594539eb72569f8d13fc9b898637629523a5be3546`. Recompute it. A different value means the note changed after 2026-12-06: say so, and cite the value you computed.
3. **The pinned ATLAS or D3FEND release** the brief refers to (section 5, Stages 5 and 6). Which release, and where it is pinned: not recorded in the brief. Ask Hank Hill.
4. **The publisher's site.** No bot in this pack has a web tool, and the pack reads the recorded hold as covering every HTTP or DNS lookup. A lookup needs Hood's own words first.

| Framework | Publisher's site (from memory, not re-verified) | Record beside the id |
|---|---|---|
| OWASP LLM and ASI | genai.owasp.org | the edition, or the list year |
| MITRE ATLAS | atlas.mitre.org | the ATLAS release you read |
| MITRE ATT&CK | attack.mitre.org | the ATT&CK version you read |
| MITRE D3FEND | d3fend.mitre.org | the D3FEND release you read |
| NIST CSF 2.0 | nist.gov, the Cybersecurity Framework pages | `NIST CSF 2.0` in front of the id |

This pack's own files are not a source for a MITRE id. They are a source for the ASI names and the six crosswalk rows above, with the date shown.

## The unverified marker

- Write `unverified - needs source`, exactly, in place of an id you cannot source.
- The live marker is the same three words with an em dash where this pack writes a hyphen (brief 7.4). When you search live files, search for both forms.
- The marker goes where the id would go. The name stays, so the reader knows what was meant.

## Mapping lines [PROPOSED format]

```
- OWASP LLM: LLM06:2025 Excessive Agency (name not re-verified)
- OWASP ASI: ASI03 Identity and Privilege Abuse
- MITRE ATLAS: <technique name>, id: unverified - needs source
- MITRE ATT&CK: <id> <name>, verified <date>, <source: path plus sha256, or release and version>
- NIST CSF 2.0: <XX.XX> <category name>, verified <date>, <source>
- Fit: judgement of <bot>, <date>. The sources above show the ids exist, not that they fit.
```

Rules for the lines:

- One framework per line. The source comes after the id, on the same line.
- The fit line is always present. The brief calls the fit "Hank's judgement" (7.4). This pack reads that as Hank Hill, who ran the verification.
- A line carried from a source artifact is copied whole, then followed by `carried from <artifact id>, sha256 <hash computed now>`.

## What the lint checks

Command: `python3 -I -B scripts/framework_lint.py <file-or-folder> [...] [--quiet]`

| Id | Level | Finding |
|---|---|---|
| F00 | FAIL | a path is missing or cannot be read. WARN when a folder holds no markdown file |
| F01 | FAIL | an OWASP LLM id, the letters plus two digits, with no `:2025` or `:2026` edition |
| F02 | FAIL | an ASI id outside 01 to 10 |
| F03 | WARN | a 2025 and a 2026 LLM id in one file: mixed editions |
| F04 | WARN | an ATLAS or ATT&CK shaped id with no link and no word `verified` after it on its line |
| F05 | WARN | an LLM id this pack has no source for: a number outside 01 to 10, or a 2026 id other than the one known placement |
| F06 | WARN | a code fence that never closes: the rest of the file was not checked |

What it leaves alone:

- Text inside fenced code blocks. Put an example of a wrong id there.
- Folders named `evals` or `results` below the root: eval cases quote the mistakes they test for, and results are run output. The last line names each folder skipped. A folder or file named on the command line is always checked.
- Files that are not markdown, unless named on the command line.
- D3FEND and NIST ids. Their shapes are too short to match safely.

What it cannot do: tell a real id from a well-formed wrong one, or check that "verified" is true.
