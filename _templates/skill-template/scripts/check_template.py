#!/usr/bin/env python3
"""Template for a skill check script. Copy, rename, replace the two CHECK functions.

    python3 -I -B scripts/check_template.py FILE [FILE ...]
    python3 -I -B scripts/check_template.py --self-test

Conventions every skill script follows (see _meta/schema.md, section 4):
  - Python 3 standard library only. No network, no subprocess, no eval, no install.
  - Read-only: reads the paths it is given and prints. Writes only inside a temporary
    directory during --self-test.
  - One line per finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`.
  - Exit code = number of FAIL lines, capped at 100. A WARN never fails.
  - A usage error exits 2 before anything is read: an unknown option, --self-test beside
    anything else, or no file. A typo in an option is never taken as a file name.
  - --self-test builds its own fixtures and proves the script catches a bad input
    and passes a good one. It exits non-zero if the script itself is wrong.

This example checks that a markdown file has a `## Check` heading (X01) and that the text
under it is not empty (X02).
"""
import contextlib
import io
import re
import shutil
import sys
import tempfile
from pathlib import Path

USAGE = "usage: check_template.py FILE [FILE ...] | --self-test"

def findings(path):
    """-> list of (level, check_id, detail) for one file."""
    out = []
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return [("FAIL", "X00", f"cannot read: {e}")]
    m = re.search(r"^## +Check\s*$", text, re.M)
    if not m:
        return [("FAIL", "X01", "no `## Check` heading")]
    out.append(("PASS", "X01", "has a `## Check` heading"))
    rest = text[m.end():]
    body = re.split(r"^## ", rest, maxsplit=1, flags=re.M)[0].strip()
    out.append(("PASS", "X02", "check is stated") if body else ("FAIL", "X02", "the Check section is empty"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        for level, cid, detail in findings(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="check-selftest-"))
    cases = [
        ("good.md", "# x\n\n## Check\nA person reads it.\n", set()),
        ("no-heading.md", "# x\n\nNothing here.\n", {"X01"}),
        ("empty-check.md", "# x\n\n## Check\n\n## Next\ntext\n", {"X02"}),
    ]
    wrong = total = 0
    try:
        for name, text, expect in cases:
            f = tmp / name
            f.write_text(text, encoding="utf-8")
            got = {cid for level, cid, _ in findings(f) if level == "FAIL"}
            ok = got == expect
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        # Keep these when you copy the template: the command line is strict, so a typo in an option
        # never turns into a file name, and a usage error (exit 2) never looks like a FAIL count.
        good = str(tmp / "good.md")
        for name, argv in (("unknown option exits 2", ["--no-such-option"]),
                           ("unknown option beside a file exits 2", [good, "--strict"]),
                           ("--self-test beside a file exits 2", [good, "--self-test"]),
                           ("no file exits 2", [])):
            code, printed = _cli(argv)
            ok = code == 2 and "PASS X" not in printed and "FAIL X" not in printed
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: exit {code}, nothing checked")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def _cli(argv):
    """Run main() as the command line would: -> (exit code, printed text)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            main(argv)
        return 0, buf.getvalue()
    except SystemExit as e:
        return (e.code if isinstance(e.code, int) else 1), buf.getvalue()


def main(argv=None):
    """Every option is parsed before a file is read. An unknown option, --self-test beside anything
    else, or no file exits 2 with a usage line and checks nothing."""
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--self-test"]:
        sys.exit(min(self_test(), 100))
    if args in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    bad = [a for a in args if a.startswith("-")]
    if bad or not args:
        print(USAGE + (f" (unknown option {bad[0]})" if bad else ""), file=sys.stderr)
        sys.exit(2)
    sys.exit(min(run(args), 100))


if __name__ == "__main__":
    main()
