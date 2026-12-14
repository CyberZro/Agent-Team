# rule-quality-and-tuning - quality criteria, tuning, suppressions, retirement

Open at section 4 of the skill (quality criteria, before the lint) and at section 5 (tuning and retirement). PROPOSED, 2026-12-13: a pack addition to a re-derived skill. Where the live skill differs, the live skill wins.

## Rule quality: Q1 to Q7

A rule meets every line before it goes to V3. A line it cannot meet is written in the record, in section 5 (blind spots) or 6 (false positives), never hidden.

| Id | Criterion | Meets it when |
|---|---|---|
| Q1 | Behaviour over brittle indicators | the match rests on what the behaviour has to do (a kind of access, a kind of logon, a parent and child relation, a change of a setting), not on a value an actor changes at no cost (a file hash, a file name, an address, a domain). An indicator may narrow a rule, never be all of it. A rule that can only be an indicator match is a CTI note or a lookup, not a detection: say so. |
| Q2 | Precision versus recall stated | section 3 says which the rule favours and why, and gives the expected volume or `unknown: no baseline supplied`. A recall-first rule is `low` or `informational` (section 8). |
| Q3 | Required telemetry named | section 4 names the log source, the event, each field the rule reads and the setting that must be on, each `observed` (artifact id) or `assumed`. No such source today: `log_source: not available today`, and the rule is a hypothesis. |
| Q4 | Fields come from evidence | each field name and value in the rule appears in a cited evidence sample, or is marked `assumed` in section 4. |
| Q5 | One behaviour, one sentence | the condition reads aloud as one sentence about one behaviour. A rule that needs "or, separately" is two rules. |
| Q6 | Filters are narrow and recorded | every filter is a named selection (`filter_<reason>`) used as `and not filter_<reason>`, with a row in the suppression table (T3). |
| Q7 | Testable | a positive and a benign case can be written for it (section 7). A rule nobody can test stays a hypothesis. |

Then run `scripts/sigma_lint.py` (section 4 of the skill). It checks structure, not these criteria: a person reads Q1 to Q7.

## Tuning: T1 to T5

Tuning changes what a rule matches. It happens on paper and on approved data only. Turning a filter on in a live system is a deploy: Hood decides, a human acts.

### T1 - what is measured

On one named data set, hashed and approved by Hood (test data needs his words), for one rule version:

- matches on the benign set: count, and the distinct hosts, accounts and processes that produced them;
- matches on the positive set against the count expected;
- for alert history a human supplied: how many alerts a person triaged as true and as false.

Record each number with the data set's path and sha256 and the rule's `DET-` id. With no approved data, write `not measured` and measure nothing. An estimate is labelled an estimate.

### T2 - change one thing, compare like with like

1. A tuning change is a new rule version: a new record that supersedes the old one and starts at `candidate`.
2. Measure the new version on the same data as the old one, and put both results side by side in section 6.
3. A change that loses a positive-case match is rejected, whatever it saves in noise.
4. A target false-positive rate is set by Hood or the client, never by this skill. None set: write `none set`.

### T3 - suppression or logic change, and how a suppression is written

Decide first:

- **The benign cause is one known actor** (a named product's binary at a fixed path, a named service account, a named host role): write a suppression.
- **The rule matches the wrong thing in general** (the logic catches a whole class of normal activity): change the logic. A suppression would hide the design fault.

A suppression is narrow when:

- it combines at least two attributes the benign actor has, such as the full path and the account, or the full path and the parent process. One attribute alone, a folder wildcard, a whole user or a whole host group is too broad;
- it never filters on the field the behaviour itself depends on, so it cannot hide the behaviour it exists to catch;
- it rests on evidence that the actor is benign (artifact id and sha256), not on its name alone.

Every suppression has one row in section 6 of the record:

| filter | reason | evidence of benign cause | added (date, version) | reviewed by | review by |
|---|---|---|---|---|---|
| `filter_<reason>` | why this actor is benign | artifact id, path, sha256 | YYYY-MM-DD, `DET-` id | Hank, at V3 | a date, or the next retest |

A suppression is reviewed at V3 like the rule. One added after a pass is a new version, so it goes through V3 again. A review date that passes is reported to Hank as a risk proposal, like a test date (R-2026-017).

### T4 - when a rule is retired

Propose retirement when one of these holds, with the evidence:

- the telemetry it needs is no longer collected, and nobody plans to collect it again;
- another record covers the same behaviour with results at least as good on the same data (T2), so this one is superseded;
- its positive case no longer matches after a change to the source or schema, and no fix keeps Q1 to Q7;
- its suppressions have grown until they explain most of its matches: the logic needs a new design (T3), not more filters.

A rule that rarely fires is not a reason to retire it. A rule for a rare behaviour may stay quiet for months and still be right.

### T5 - how to record a retirement

- Write a dated note in your lane that names the `DET-` id and its sha256, the reason (T4) and the evidence. Never edit or delete the record.
- The status words are `candidate`, `tested` and `superseded`; there is no `retired` word. Propose one to Hank if it is needed. Hood decides the vocabulary (R-2026-018).
- Turning a rule off where it runs is a production change: Hood decides, a human acts.
