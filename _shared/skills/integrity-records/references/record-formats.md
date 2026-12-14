# record-formats - how a citation, a SHA256SUMS file and an action-log line are written

Open from `integrity-records`, Stage 2, 3 or 4. The **fields** are OBSERVED in the handoff brief. The exact **syntax** below is PROPOSED, because the brief names the fields and does not show a log line or a citation layout. A live log's own layout wins. The script FAILs a log with no line in this syntax (L01); for a live log in another layout, see section 5.

Hashes in this file are placeholders written `<sha256>`. A real line carries the 64 lowercase hex characters you computed this run.

## 1. Citations [fields OBSERVED, brief 12.5, 5.5 rule 1, 11.1]

| Citing | Carries | Form |
|---|---|---|
| an evidence file | path plus sha256 | `{KB}/recon/evidence/2026-12-05-example-com/<file>` (sha256 `<sha256>`) |
| an artifact | id plus sha256 | `REC-2026-12-05-example-com-delta` (sha256 `<sha256>`) |
| a whole evidence folder | the path of its `SHA256SUMS` plus that file's sha256 | `{KB}/recon/evidence/2026-12-05-example-com/SHA256SUMS` (sha256 `<sha256>`) |

The parenthesised form is how the brief itself writes hashes. The folder row is PROPOSED.

Rules:

- The hash is the one you computed this run, on the file as it is now.
- A handoff cites ids and hashes. It does not paste the artifact (brief section 5, Stage 2).
- A citation is a claim until the reader recomputes the hash.

## 2. SHA256SUMS [rule OBSERVED, brief 12.5; command PROPOSED]

Format: the output of `sha256sum`, one line per file, paths relative to the folder.

```
<sha256>  crt-sh.json
<sha256>  doh/host-a.json
```

Create it from inside the complete evidence folder:

```
cd <evidence-folder>
find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
```

Verify it:

```
sha256sum -c SHA256SUMS
python3 -I -B scripts/verify_evidence.py <evidence-folder>
```

The first command is the observed live check (every line `OK`, check C2). It cannot see a file that was added to the folder and never listed. The second can.

Rules:

- One `SHA256SUMS` per evidence folder, inside it, written once when the folder is complete.
- It never lists itself. It never points outside its folder.
- The folder holds regular files only: no symbolic link (to a file or a folder, working or broken) and no named pipe. Copy a file in instead of linking it. `find -type f` above skips a link without a word; the script FAILs every link, listed or not, and every listed path that resolves outside the folder (E08, E05).
- A folder that is cited is closed. New evidence goes in a new dated folder [PROPOSED].
- Known gap, not yours to fix here: Dale's daily collection scripts live only in `/tmp` and are not hashed with the evidence (risk R-2026-022, open, with Hood).

## 3. The action-log line [fields OBSERVED, brief Part 2 section 4; syntax PROPOSED]

One list item per file created or changed, five fields in this order, separated by ` | `:

```
- path: <path> | prior: <sha256 or (new)> | new: <sha256> | time: <ISO 8601 with offset> | hood: <message id or none>
```

| Field | Value | Source |
|---|---|---|
| `path` | the file, written with its root (`{KB}/...`, `{WS}/...`) | OBSERVED |
| `prior` | the sha256 before your change, or `(new)` for a new file | OBSERVED, including `(new)` |
| `new` | the sha256 after your change. `(deleted)` only for a deletion Hood approved [PROPOSED] | OBSERVED |
| `time` | Central Time from `TZ=America/Chicago date +%Y-%m-%dT%H:%M:%S%:z` | OBSERVED rule; command PROPOSED |
| `hood` | the authorizing Hood message id (`tNNu`), and nothing else in the field. `none` for a free write inside your own lane. A parent reminder id (`ptNNu`) never counts alone | OBSERVED |

An optional sixth field, `note:`, holds a few words, for example `note: supersedes REC-2026-12-05-example-com-delta`.

Examples, with placeholder hashes:

```
- path: {KB}/recon/2026-12-08-example-com-delta.md | prior: (new) | new: <sha256> | time: 2026-12-08T02:34:39-06:00 | hood: tNNu
- path: {KB}/recon/evidence/2026-12-08-example-com/SHA256SUMS | prior: (new) | new: <sha256> | time: 2026-12-08T02:35:02-06:00 | hood: tNNu
- path: {KB}/recon/2026-12-08-example-com-delta-v2.md | prior: (new) | new: <sha256> | time: 2026-12-08T03:10:11-06:00 | hood: none | note: supersedes REC-2026-12-08-example-com-delta, prior sha256 <sha256>
```

`tNNu` stands for the real message id, with its digits. No id is given here on purpose: an example id would read like an approval.

Other things the brief says the log records. Layout PROPOSED:

```
- check: <exact command> | result: <its last line> | time: <ISO 8601 with offset>
- transcript: bot <agent id> | window: <from> to <to> | purpose: <what the check needed> | time: <ISO 8601 with offset>
- deviation: <what differed from the skill, and why> | time: <ISO 8601 with offset>
```

These lines do not replace a `path:` line. A log that holds only `check:`, `transcript:` or `deviation:` lines records no file change, so the script FAILs it (L01), with or without `--allow-foreign-layout`.

Rules:

- **Append only.** Never rewrite a line. Correct a wrong line with a new line that names the wrong one.
- **Every line visible.** Never put a log line inside an HTML comment: a reader cannot see it, so the script FAILs it (L11) and does not count it.
- **An id in a log is a claim.** It becomes an approval only when a person reads Hood's message (R3). What the ids in the brief covered: [approvals-snapshot](../../../reference/approvals-snapshot.md).
- **A chain per path.** When a path appears again, its `prior` equals the `new` of its previous line. A gap means a change nobody logged.
- **Transcript access** is read-only and always logged: bot id, window, what was looked for (gate table in `roe-least-agency`).

## 4. Where the action log lives

| Who | Log | Status |
|---|---|---|
| Hank Hill | `{WS}/governance/YYYY-MM-DD-<phase>-action-log.md`. The brief names `2026-12-06-phase1-action-log.md` as the current one, "or a new dated log if Hood directs". | OBSERVED |
| Every other bot | an action log in its own lane, `{KB}/<lane>/YYYY-MM-DD-action-log.md`, which Hank's audit reads | PROPOSED |

Hank's live log is OBSERVED by name only: the brief does not show its layout. If it does not use the section 3 syntax, the script FAILs it L01. Lint it with `--allow-foreign-layout`, read it by hand, and say so in the stage `check.md` (section 5).

The brief says each stage's changes are logged "in a governance log" (5.5 rule 5) and also that no bot writes in another bot's lane. It does not say how a bot outside Hank's lane gets its lines into a governance log. The second row is this pack's answer and is open for Hood.

## 5. What the script checks

`python3 -I -B scripts/verify_evidence.py <SHA256SUMS or folder> [...] [--log <action-log.md> ... [--allow-foreign-layout]]`

It computes every hash itself with `hashlib`. It calls no other program and writes nothing. An unknown option exits 2. `--allow-foreign-layout` without any `--log` also exits 2.

A run that verifies nothing FAILs, unless `--allow-foreign-layout` softens L01 (below): a folder with no `SHA256SUMS` is E00, a `SHA256SUMS` with no entries is E07, and a log with no `path:` line is L01.

`--allow-foreign-layout` is for a log known to use another layout, such as a live log the brief does not show (section 4). It applies to every `--log` in the run and changes only L01: a log with no line in the section 3 syntax gets WARN L01 instead of FAIL, and is not linted. The last line then ends `0 FAIL (--allow-foreign-layout: N log(s) not linted)`. That is not a clean pass: read the log by hand and record that in `check.md`. A log in this pack's layout that holds only `check:`, `transcript:` or `deviation:` lines (each with a `| time:` field) stays FAIL L01 under the flag: "no `path:` line: N check/transcript/deviation line(s), no file change to verify".

It reads every file with the pack's shared strict reader (`_tools/packtext.py`, copied into the script). So a list item written with `-`, `*`, `+`, `1.` or `1)`, in a blockquote, or with a bold or capitalised `Path:` key, reads as the same `path:` line; HTML comments are blanked before any line is read; and a file that is not UTF-8, or holds a hidden or line-breaking character (a zero-width space, U+2028) or a word that mixes scripts, is a FAIL, not a pass. The folder is walked without following symbolic links.

| Id | Level | Meaning |
|---|---|---|
| E00 | FAIL | no readable `SHA256SUMS` at the path given |
| E01 | FAIL | a line is not `<64 hex>  <relative path>`, or the list is not UTF-8 or holds a hidden character or a word that mixes scripts |
| E02 | FAIL | a listed file is missing or is not a regular file |
| E03 | FAIL | a listed file's hash differs |
| E04 | FAIL | a file in the folder is not listed, or a subfolder cannot be listed |
| E05 | FAIL | a listed path is absolute, uses `..`, or resolves outside the folder through a symbolic link |
| E06 | FAIL or WARN | a path is listed twice (FAIL when the hashes differ) |
| E07 | FAIL | the list is empty |
| E08 | FAIL | a listed path passes through a symbolic link, or the folder holds a symbolic link (to a file or a folder, or broken) or a special file, listed or not, `SHA256SUMS` included |
| L00 | FAIL | the log cannot be read: not UTF-8, a hidden or line-breaking character, a word that mixes scripts, or front matter that does not parse |
| L01 | FAIL (WARN with `--allow-foreign-layout`) | no line in the proposed format was found (an empty log, prose only, or another layout): nothing was verified. Always FAIL for a log with only `check:`, `transcript:` or `deviation:` lines |
| L02 | FAIL | a `path:` line lacks a field or has them out of order, or a line carries two of `path:`, `prior:`, `new:` and does not parse as a log line |
| L03 | FAIL | `prior` or `new` is not a sha256, `(new)` or `(deleted)` |
| L04 | WARN | `prior` equals `new`: a change that changed nothing |
| L05 | FAIL | `time` is not ISO 8601 with an offset |
| L06 | FAIL | `time` is in the future |
| L07 | WARN | `time` offset is not America/Chicago's for that date |
| L08 | FAIL | `hood` is not exactly one Hood message id (`tNNu` or `tNsN`, ASCII digits) or `none`; a value that only contains an id fails; a parent reminder id (`ptNNu`) never counts; a deletion has no id |
| L09 | FAIL | the chain for a path is broken |
| L10 | WARN | a line's time is earlier than the line before it |
| L11 | FAIL | an action-log line sits inside an HTML comment, where a reader cannot see it |

A PASS from this script means the records agree with each other. It does not mean an approval was real.

## 6. Large output - classes, caps, digest, isolation [PROPOSED, 2026-12-10, PACK-55]

A tool can return far more text than a bot should read. The rule is native to this pack: the raw output goes to the evidence folder first, and the bot then reads a small, repeatable view of it. No plugin, database or tool-owned store does this job. The numbers are PROPOSED thresholds. To change them, change this table and the constants in `scripts/output_manifest.py`, then re-run its self-test (reversal path in PACK-55).

| Class | Size of the file | What a bot does |
|---|---|---|
| L0 | up to 2 KB | read it whole |
| L1 | up to 32 KB | hash it, then read it |
| L2 | up to 2 MB | hash it; read the digest and cited slices only |
| L3 | over 2 MB | hash it; read the digest only; the text reaches the bot only as untrusted slices through Boomhauer ([untrusted-content-handling](../../untrusted-content-handling/SKILL.md)) |
| stop | over 64 MiB | stop and ask Hank Hill. Never truncate, split or sample to get under the cap |

KB and MB here are 1024 and 1048576 bytes. The class is by the size of the saved file, not of the summary.

Order of work:

1. Write the raw output verbatim to the engagement evidence folder. Do not trim, filter or reformat it first.
2. Hash it (Stage 1) and log it: path, sha256, bytes, tool, time, engagement id.
3. Only then make the manifest and digest, and summarise.

Rules:

- **Cite a slice by file, line range and hash.** Form: `<path>#L<start>-L<end>` plus `(sha256 <sha256>)`, the hash of the whole file.
- **A summary, an excerpt or a digest is never evidence.** It is a reading aid. A finding cites the saved file. A bot that holds only a summary says the file is not hashed yet and hands it to Hank Hill.
- **One evidence folder per engagement id.** No store shared between engagements. No tool-owned database in a home directory. Output kept only inside a tool is not saved, so it is not evidence.
- **Retention** is the date in the RoE for that engagement. A purge is a hash-logged deletion (`new: (deleted)`, section 3) and needs Hood's own words. A bot never purges on its own.
- **Intake and index tooling fail whole** on a cap breach and name the reason. They do not take part of the file.
- Hash-cited files stay write-once (Stage 1 and Stage 5 of the skill). The digest is a new, separate record; it never replaces the file.

## 7. output_manifest.py - what it checks

`python3 -I -B scripts/output_manifest.py <file> [--root <folder>] [--field <name> ...] [--ts-field <name>]`

Hank Hill, Bill Dauterive and Peggy Hill run it on a saved evidence file. It reads the file and writes nothing. It uses the shared strict reader copied from `_tools/packtext.py`. A missing file or an unknown option exits 2. Output is sorted and has no time or random part, so a second run on the same file gives the same lines. Keys and timestamps taken from the file are cut to 40 printable characters, because they are untrusted text.

| Id | Level | Meaning |
|---|---|---|
| OM01 | PASS | size in bytes, sha256, line count and class L0 to L3 |
| OM02 | FAIL | the file is over 64 MiB. Nothing is read, hashed or cut |
| OM03 | PASS or WARN | the digest: kind (json, jsonl, csv or text), record count, sorted schema keys, unique and missing counts per `--field`, first and last `--ts-field` value in string order. WARN, with no digest, when the file is binary, not UTF-8, holds a hidden character or a word that mixes scripts, or is a CSV that cannot be read |
| OM04 | FAIL | the file resolves outside the folder (`--root`, or the folder that holds it), or the file, or a folder between the folder and the file, is a symbolic link wherever it points (as E08). Nothing is read |
| OM05 | FAIL or WARN | FAIL when the path is not a regular file. WARN for class L3, as a reminder of the Boomhauer route |
| OM06 | FAIL | anything unexpected. The run fails closed and gives no result |

The exit code is the FAIL count, capped at 100. A PASS shows the manifest was made. It does not show the file is true, complete or in scope.
