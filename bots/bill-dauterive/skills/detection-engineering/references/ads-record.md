# ads-record - the nine strategy sections of a DET record

Open at section 3 of the skill, after copying the blank record from [detection-record.md](detection-record.md). PROPOSED, 2026-12-13: a pack addition to a re-derived skill. Where the live template on the box differs, the live template wins.

A rule says what to match. These nine sections say why it exists, what it cannot see, how it was checked and what a person does when it fires. They are sections 1 to 9 of every DET record, in this order, under these headings. Write every one. Where nothing is known, write `unknown` and what would settle it; never leave a heading empty.

Sections 10 to 13 of the record (the rule, other formats, input and evidence, handoff) are in [detection-record.md](detection-record.md).

## The sections

```markdown
## 1. Goal
## 2. Categorisation
## 3. Strategy
## 4. Technical context
## 5. Blind spots and assumptions
## 6. False positives and tuning
## 7. Validation
## 8. Priority
## 9. Response
```

### 1. Goal

- One or two sentences: the behaviour this rule is meant to catch, and the harm it would stop or shorten.
- Name the input it came from: the finding, delta, note or gap row, by id. A goal no input supports is a hypothesis: say so.
- One behaviour per record. Two behaviours are two records.

### 2. Categorisation

- The framework table (ATT&CK technique, D3FEND countermeasure, NIST CSF 2.0 function, ATLAS when AI-specific), each with the technique or countermeasure **name** and its id.
- An id is carried only from a sourced, verified mapping (`framework-mapping`). Otherwise the id cell reads `unverified - needs source`. Never write an id from memory, and never put one in the rule's `tags`.
- NIST CSF 2.0 Detect, `DE.CM` or `DE.AE`, as the brief records for pipeline Stage 6.

### 3. Strategy

- In plain words, how the rule works: which events it reads, what makes an event match, what the filters remove and why.
- State what the rule favours: **precision** (few alerts, may miss variants) or **recall** (catches variants, more noise). Say why that is the right trade for this behaviour. The criteria: [rule-quality-and-tuning.md](rule-quality-and-tuning.md), Q2.
- The expected alert volume on the named source, with the data it comes from, or `unknown: no baseline supplied`.

### 4. Technical context

- What a responder must know to read an alert: the log source, the event type, the fields the rule reads, what a normal event of that type looks like, and what this behaviour changes about it.
- Name the required telemetry exactly (Q3): product or category, the event the rule needs, the setting that must be on for it to be recorded, and whether evidence shows it on (`observed`, with the artifact id) or it is `assumed`.
- Each field name in the rule appears in a cited evidence sample, or is marked `assumed`. Sigma field names in this pack are recalled, not re-verified: say so here when the rule leaves the lane.

### 5. Blind spots and assumptions

- What the rule cannot see. At least: hosts, accounts or systems where the required telemetry is not collected; time windows with no data (the timeline's gap rows, when the input is an incident); variants of the behaviour that would not match, described as a class of change, never as a working method.
- From an incident gap list, start with each cited row's `log_source` coverage and the list's "telemetry needed" lines: a source that covered one host is a blind spot on every other host.
- What must be true for the rule to work: the setting is on, the field is filled, the clocks agree, the filter's named actor stays where it is.
- An assumption that fails turns into a gap, and the rule says nothing about that gap. Write the assumption so a reviewer can check it.

### 6. False positives and tuning

- Each known benign cause: what it is, how you know (the artifact id and sha256 that shows it, or `expected, not observed`), and the decision: a narrow named filter, a logic change, or accept the alert.
- Every filter in the rule has a row in the suppression table from [rule-quality-and-tuning.md](rule-quality-and-tuning.md) (T3). A filter with no row is a finding at V3.
- What was measured, on which data, or `not measured: no approved data`. The method: T1 and T2.

### 7. Validation

- The test plan: a positive case (the events that must match), a benign case (look-alikes that must not match), the data for each (path and sha256 once approved, or `none: awaits Hood's approval`), and the pass criteria, such as the expected match count on each set.
- Test data, a backend, an install or any run on a client or production system needs Hood's own words (section 5 of the skill). Until then the record says `test_status: untested` and this section says so in its first line.
- After an approved run: the result file by path and sha256, the date, what matched and what did not. A failed case keeps the detection a `candidate`.
- `scripts/sigma_lint.py` 0 FAIL is a form check, not validation. Do not list it here as a test.

### 8. Priority

- The rule's `level`, and why: how bad the behaviour is if real, how sure an alert is to be real (from section 3 and 6), and how fast a person must look.
- Say what would raise or lower it, for example a measured false-positive count, or the behaviour seen on a high-value system.
- A recall-first or hunting rule is `low` or `informational`: it feeds a review queue, not a page.

### 9. Response

- What a person does when it fires: the first questions to answer, the sources to look at, the evidence to preserve before anything changes.
- Containment and recovery are a human's decision, drafted as options in `incident-response-support` and decided by Hood. This section names that route. It never describes an automatic action, and never a command to paste.
- Who is told, through the parent agent. An external notice is an external send: Hood decides.

## Wording rules

- The pack's own words, short sentences, no payloads, no attack strings copied from a finding.
- Every claim traces to the record's evidence table, section 12 (the skill's evidence rule, section 8; R-2026-002).
- A record that cannot fill sections 4, 5 and 7 is not ready for V3: hand it to Hank as a lead with the gaps named.
