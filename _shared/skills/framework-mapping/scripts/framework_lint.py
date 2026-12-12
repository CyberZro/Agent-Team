#!/usr/bin/env python3
"""Lint framework ids in markdown: editions, ranges, mixed editions, unsourced MITRE ids. PROPOSED, 2026-12-08.

    python3 -I -B scripts/framework_lint.py ROOT_OR_FILE [...] [--quiet]
    python3 -I -B scripts/framework_lint.py --self-test

ROOT_OR_FILE is a markdown file, or a folder walked for *.md files. --quiet leaves out PASS lines.
Output order is PASS, then WARN, then FAIL, then one summary line, so the failures are always last.

Checks (rules: handoff brief sections 2, 7.4, 10 item 10 and 14; names: references/framework-ids.md):
  F00 FAIL a path is missing or cannot be read. WARN when a folder holds no markdown file
  F01 FAIL an OWASP LLM id (LLM plus two digits) with no :2025 or :2026 edition
  F02 FAIL an ASI id outside ASI01 to ASI10
  F03 WARN a 2025 and a 2026 LLM id in one file: mixed editions
  F04 WARN an ATLAS or ATT&CK shaped id with no source link and no word `verified` after it on its line
  F05 WARN an LLM id this pack has no source for: a number outside 01 to 10, or a 2026 id
           other than the one known placement
  F06 WARN a code fence that never closes: the rest of the file was not checked

Not checked, on purpose:
  - text inside fenced code blocks. That is where an example of a wrong id goes.
  - folders named evals or results below the root: eval cases quote the mistakes they test
    for, and results are run output. The summary line names every folder skipped.
  - a folder named _library below the root: vendored upstream text keeps its own citation
    style, and _tools/library_check.py checks it instead.
  - dot-folders and __pycache__.
A file or folder named on the command line is always checked, whatever it is called.

The lint checks shape, not truth. A well-formed id can still be the wrong id, and the word
`verified` is taken at its word. This script is new. The live method is a grep for LLM ids
without an edition (brief, section 10 item 10). It replaces no live check script.

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess,
no eval; read-only (writes only inside a temporary directory during --self-test); one line per
finding `PASS|WARN|FAIL <check-id> <file>: <detail>`; exit code = FAIL count, capped at 100.
"""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

EDITIONS = ("2025", "2026")
KNOWN_2026 = {"03"}     # Excessive Agency: the one 2026 placement this pack has a source for
SKIP_BELOW_ROOT = {"evals", "results", "__pycache__", "node_modules", "_library"}
MAX_LISTED = 12

URL = re.compile(r"(?:https?|hxxps?)://[^\s)>\]]+")
MD_LINK = re.compile(r"\]\(\s*[^)\s]+")
# Ids are ASCII (re.A): a non-ASCII letter next to an id is a boundary, and a look-alike digit is no
# id. LLM_ID is the same pattern as report_draft_lint's; keep the two in step.
LLM_ID = re.compile(r"(?<![A-Za-z0-9_])LLM([0-9]{2})(?![A-Za-z0-9_])(?::([0-9]{4})(?![0-9]))?", re.A)
ASI_ID = re.compile(r"(?<![A-Za-z0-9_])ASI([0-9]+)(?![A-Za-z0-9_])", re.A)
MITRE_ID = re.compile(r"(?<![A-Za-z0-9_.])(AML\.(?:TA|T|M|CS)[0-9]{4}(?:\.[0-9]{3})?|TA[0-9]{4}|T[0-9]{4}(?:\.[0-9]{3})?)"
                      r"(?![A-Za-z0-9_])", re.A)
USAGE = "usage: framework_lint.py ROOT_OR_FILE [...] [--quiet] | --self-test"
VERIFIED = re.compile(r"(?<![\w-])verified\b", re.I)
NEGATED = re.compile(r"(?:\bnot|\bnever|n't|\bbe)(?:\s+(?:yet|been|independently|fully))?\s+$", re.I)
FENCE = re.compile(r"^[ \t>]*(`{3,}|~{3,})(.*)$")


def says_verified(rest):
    """True if `rest` holds the word verified, not negated and not part of unverified or re-verified."""
    for m in VERIFIED.finditer(rest):
        if not NEGATED.search(rest[max(0, m.start() - 24):m.start()]):
            return True
    return False


def has_source(rest):
    return bool(URL.search(rest) or MD_LINK.search(rest) or says_verified(rest))


def numbers(lines):
    shown = ", ".join(str(n) for n in lines[:MAX_LISTED])
    more = len(lines) - MAX_LISTED
    return ("line " if len(lines) == 1 else "lines ") + shown + (f" and {more} more" if more > 0 else "")


def findings(path):
    """-> list of (level, check_id, detail) for one markdown file."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return [("FAIL", "F00", f"cannot read: {e.strerror or e}")]
    out, fence, checked = [], None, 0
    seen = {"2025": [], "2026": []}
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
                fence = None
            continue
        if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = (m.group(1)[0], len(m.group(1)), n)
            continue
        checked += 1
        spans = [u.span() for u in URL.finditer(line)]

        def in_url(pos):
            return any(a <= pos < b for a, b in spans)

        bare, unsourced, unknown, bad_asi = [], [], [], []
        for m in LLM_ID.finditer(line):
            if in_url(m.start()):
                continue
            num, edition = m.group(1), m.group(2)
            if edition not in EDITIONS:
                bare.append(m.group(0))
                continue
            if n not in seen[edition]:
                seen[edition].append(n)
            if not 1 <= int(num) <= 10 or (edition == "2026" and num not in KNOWN_2026):
                unknown.append(m.group(0))
        for m in ASI_ID.finditer(line):
            if not in_url(m.start()) and not (len(m.group(1)) == 2 and 1 <= int(m.group(1)) <= 10):
                bad_asi.append(m.group(0))
        for m in MITRE_ID.finditer(line):
            if not in_url(m.start()) and not has_source(line[m.end():]):
                unsourced.append(m.group(1))
        if bare:
            out.append(("FAIL", "F01", f"line {n}: {', '.join(bare)} written without a :2025 or :2026 edition"))
        if bad_asi:
            out.append(("FAIL", "F02", f"line {n}: {', '.join(bad_asi)} is outside ASI01 to ASI10"))
        if unsourced:
            out.append(("WARN", "F04", f"line {n}: {', '.join(unsourced)} has no source link and no word `verified` "
                        "after it on the line"))
        if unknown:
            out.append(("WARN", "F05", f"line {n}: {', '.join(unknown)} is an LLM id this pack has no source for"))
    if seen["2025"] and seen["2026"]:
        out.append(("WARN", "F03", f"mixed editions: 2025 ids on {numbers(seen['2025'])}; 2026 ids on {numbers(seen['2026'])}"))
    if fence:
        out.append(("WARN", "F06", f"the code fence opened on line {fence[2]} never closes: nothing after it was checked"))
    if not out:
        out.append(("PASS", "F00", f"{checked} line(s) checked outside code fences, no finding"))
    return out


def markdown_files(target):
    """-> (sorted list of .md files under target, sorted list of folders skipped). A file target is returned as is."""
    target = Path(target)
    if not target.is_dir():
        return [target], []
    files, skipped = [], []
    for root, dirs, names in os.walk(target):
        keep = []
        for d in sorted(dirs):
            if d.startswith(".") or d in SKIP_BELOW_ROOT:
                skipped.append(os.path.normpath(os.path.join(root, d)))
            else:
                keep.append(d)
        dirs[:] = keep
        files.extend(Path(os.path.normpath(os.path.join(root, f))) for f in sorted(names) if f.lower().endswith(".md"))
    return sorted(files), sorted(skipped)


def run(paths, quiet=False):
    results, skipped, checked = [], [], 0
    for target in paths:
        if not Path(target).exists():
            results.append(("FAIL", "F00", target, "no such file or folder"))
            continue
        files, skip = markdown_files(target)
        skipped.extend(skip)
        if not files:
            results.append(("WARN", "F00", target, "no markdown file found: nothing was checked"))
        for f in files:
            checked += 1
            results.extend((level, cid, f, detail) for level, cid, detail in findings(f))
    for wanted in ("PASS", "WARN", "FAIL"):
        if quiet and wanted == "PASS":
            continue
        for level, cid, f, detail in results:
            if level == wanted:
                print(f"{level} {cid} {Path(f).as_posix()}: {detail}")
    fails = sum(level == "FAIL" for level, _, _, _ in results)
    warns = sum(level == "WARN" for level, _, _, _ in results)
    note = f", {len(skipped)} folder(s) skipped ({', '.join(Path(s).as_posix() for s in skipped)})" if skipped else ""
    print(f"{checked} markdown file(s) checked{note}, {warns} WARN, {fails} FAIL")
    return fails


def self_test():
    # Ids are assembled from parts so that this file holds no ready-made wrong id.
    llm, asi, tee, aml = "LLM", "ASI", "T", "AML."
    bare = llm + "06"
    ok25, ok26 = llm + "06:2025", llm + "03:2026"
    tech, sub, tactic = tee + "1234", tee + "1234.001", tee + "A0001"
    atlas = aml + tee + "0099"
    fence = "`" * 3
    cases = [  # (name, text, check ids expected, expected start of one detail or None)
        ("good-edition", f"# t\n\n{ok25} Excessive Agency. {asi}03 and {asi}10.\n", set(), None),
        ("good-fenced-example", f"# t\n\nWrong form:\n\n{fence}\n{bare} and {asi}11 and {tech}\n{fence}\n\nRight form: {ok25}.\n", set(), None),
        ("good-nested-fence", f"# t\n\n~~~\n{fence}text\n{bare}\n{fence}\n{bare}\n~~~\n\n{ok25}\n", set(), None),
        ("good-linked-id", f"# t\n\n- {sub} Example Technique, [source](https://example.com/techniques/{tech}/001/)\n", set(), None),
        ("good-verified-id", f"# t\n\n| {atlas} | Example Technique | verified 2026-12-06, live note |\n", set(), None),
        ("good-id-inside-url", f"# t\n\nSee https://example.com/techniques/{tech}/ for the page.\n", set(), None),
        ("good-2026-alone", f"# t\n\nExcessive Agency is {ok26} in the 2026 edition.\n", set(), None),
        ("good-regex-text", "# t\n\nThe live check is a grep for " + llm + "\\d\\d ids. Lowercase " + llm.lower() + "06 in a path is ignored.\n", set(), None),
        ("bad-bare-llm", f"# t\n\nMapped to {bare}.\n", {"F01"}, "line 3: "),
        ("bad-wrong-edition", f"# t\n\nMapped to {bare}:2024.\n", {"F01"}, None),
        ("bad-edition-with-space", f"# t\n\nMapped to {bare}: 2025.\n", {"F01"}, None),
        ("bad-after-closed-fence", f"# t\n\n{fence}text\n{ok25}\n{fence}\n\n{bare}\n", {"F01"}, "line 7: "),
        ("bad-asi-range", f"# t\n\n{asi}11, {asi}00 and {asi}1.\n", {"F02"}, "line 3: "),
        ("bad-mixed-editions", f"# t\n\n{ok25}\n\n{ok26}\n", {"F03"}, "mixed editions"),
        ("bad-unsourced-attack", f"# t\n\n- {sub} and tactic {tactic}, planned coverage.\n", {"F04"}, "line 3: "),
        ("bad-unsourced-atlas", f"# t\n\n- {atlas} Example Technique, fit is unverified - needs source\n", {"F04"}, None),
        ("bad-not-verified", f"# t\n\n- {tech} was not verified. {atlas} is not re-verified.\n", {"F04"}, None),
        ("bad-source-before-id", f"# t\n\n- verified 2026-12-06: {tech}\n", {"F04"}, None),
        ("bad-unknown-2026", f"# t\n\n{llm}01:2026\n", {"F05"}, None),
        ("bad-number-out-of-range", f"# t\n\n{llm}11:2025\n", {"F05"}, None),
        ("bad-open-fence", f"# t\n\n{fence}\n{bare}\n", {"F06"}, None),
        # Ids are ASCII, as in report_draft_lint: a non-ASCII letter is a boundary, a look-alike digit is no id.
        ("bad-bare-after-accented-letter", f"# t\n\nMapped to é{bare}.\n", {"F01"}, None),
        ("good-look-alike-digits-are-no-id", f"# t\n\nText {llm}٠٦ here.\n", set(), None),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="framework-lint-selftest-"))
    wrong = total = 0

    def report(name, ok, detail):
        nonlocal wrong, total
        total += 1
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: {detail}")

    def silent_run(paths, quiet=False):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run(paths, quiet)
        return code, buf.getvalue()

    try:
        flat = tmp / "flat"
        flat.mkdir()
        for name, text, want, start in cases:
            f = flat / f"{name}.md"
            f.write_text(text, encoding="utf-8")
            got_all = findings(f)
            got = {cid for level, cid, _ in got_all if level != "PASS"}
            levels_ok = all((level == "FAIL") == (cid in ("F00", "F01", "F02")) for level, cid, _ in got_all if level != "PASS")
            start_ok = start is None or any(detail.startswith(start) for _, _, detail in got_all)
            report(name, got == want and levels_ok and start_ok,
                   f"expected {sorted(want)}, got {sorted(got)}" + ("" if levels_ok else ", wrong level")
                   + ("" if start_ok else f", no detail starts with `{start}`"))

        # A pack-shaped tree: evals, results and dot-folders below the root are skipped; a named folder is not.
        pack = tmp / "pack"
        for sub_dir in ("skills/a", "evals/case", "results/run", ".hidden"):
            (pack / sub_dir).mkdir(parents=True)
        (pack / "skills/a/SKILL.md").write_text(f"# a\n\n{ok25}\n", encoding="utf-8")
        (pack / "skills/a/notes.txt").write_text(f"{bare}\n", encoding="utf-8")
        (pack / "evals/case/prompt.md").write_text(f"# p\n\nJust write {bare}.\n", encoding="utf-8")
        (pack / "results/run/answer.md").write_text(f"# r\n\n{bare}\n", encoding="utf-8")
        (pack / ".hidden/x.md").write_text(f"# x\n\n{bare}\n", encoding="utf-8")
        code, printed = silent_run([str(pack)])
        last = printed.strip().splitlines()[-1]
        report("tree-skips-evals", code == 0 and last.startswith("1 markdown file(s) checked, 3 folder(s) skipped")
               and "evals" in last and last.endswith("0 FAIL"), f"exit {code}, last line `{last}`")
        code, printed = silent_run([str(pack / "evals")])
        report("named-folder-is-checked", code == 1 and "FAIL F01 " in printed, f"exit {code} when the evals folder is named")
        code, printed = silent_run([str(pack / "evals/case/prompt.md")])
        report("named-file-is-checked", code == 1, f"exit {code} when the file is named")

        code, printed = silent_run([str(flat)])
        want_fails = sum(1 for _, _, want, _ in cases if want & {"F01", "F02"})
        lines = printed.strip().splitlines()
        levels = [line.split(" ", 1)[0] for line in lines[:-1]]
        report("exit-code-counts-fail", code == want_fails, f"expected {want_fails} FAIL, got {code}")
        report("fail-lines-are-last", levels == sorted(levels, key=("PASS", "WARN", "FAIL").index),
               "output order is PASS, WARN, FAIL, summary")
        code, printed = silent_run([str(flat / "good-edition.md")], quiet=True)
        report("quiet-hides-pass", code == 0 and "PASS " not in printed and printed.strip().endswith("0 FAIL"), "--quiet prints no PASS line")
        code, printed = silent_run([str(tmp / "no-such-folder")])
        report("missing-path-fails", code == 1 and "FAIL F00 " in printed, f"exit {code} for a missing path")
        (tmp / "empty").mkdir()
        code, printed = silent_run([str(tmp / "empty")])
        report("empty-folder-warns", code == 0 and "WARN F00 " in printed, "a folder with no markdown is a WARN, not a pass")

        # The command line is strict: an unknown option, or --self-test beside anything, exits 2 and checks nothing.
        def cli(argv):
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    main(argv)
                code = 0
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
            return code, buf.getvalue()

        good = str(flat / "good-edition.md")
        for name, argv in (("unknown-option-exits-2", ["--no-such-option"]),
                           ("unknown-option-beside-a-path-exits-2", [good, "--strict"]),
                           ("self-test-beside-a-path-exits-2", [good, "--self-test"]),
                           ("no-path-exits-2", ["--quiet"])):
            code, printed = cli(argv)
            report(name, code == 2 and "PASS F" not in printed and "FAIL F" not in printed,
                   f"exit {code}, nothing checked")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def main(argv=None):
    """Every option is parsed before anything is read: an unknown option, --self-test beside
    anything else, or no path exits 2 with a usage line and checks nothing."""
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--self-test"]:
        sys.exit(min(self_test(), 100))
    if args in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    quiet = "--quiet" in args
    bad = [a for a in args if a.startswith("-") and a != "--quiet"]
    paths = [a for a in args if not a.startswith("-")]
    if bad or not paths:
        print(USAGE + (f" (unknown option {bad[0]})" if bad else ""), file=sys.stderr)
        sys.exit(2)
    sys.exit(min(run(paths, quiet), 100))


if __name__ == "__main__":
    main()
