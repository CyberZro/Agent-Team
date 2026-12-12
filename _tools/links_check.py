#!/usr/bin/env python3
"""Pack-owned runner for the vendored link checker. Read-only. Exit code = FAIL count (capped at 100).

    python3 -I -B _tools/links_check.py [ROOT] [--skip FOLDER ...]
    python3 -I -B _tools/links_check.py --self-test

`_tools/links.py` is a byte-for-byte copy of RinDig/icm-architect (see _meta/provenance.md) and
stays unchanged. Run alone, it treats a missing ROOT or `--self-test` as a folder and reports a
clean pass over 0 files, crashes on `--skip` with no value, and exits 1 rather than a count. This
runner closes those gaps without editing the copy:

  K00  links.py is the copy recorded at build (its sha256 below); a changed copy FAILs
  K01  ROOT is a folder.
A command-line mistake exits 2 with a usage line and checks nothing: an unknown option, a second
ROOT, `--skip` with no value, `--self-test` beside anything else, or `--graph`, which is refused
here because it is links.py's one write (run links.py itself for a graph).
  K02  links.py ran and scanned at least one .md file
  K03  one FAIL per broken link or input links.py reports
  K04  WARN per relative link inside a code fence that does not resolve from its own file.
       links.py skips fenced text by design, so a template kept in a fence (a SOW or report
       skeleton) is otherwise never checked. Web links, anchors and {placeholder} or <slot>
       targets are left alone. A WARN, because fenced text may be an example.

Standard library only; no network. It imports links.py from this folder after the hash check and
calls its main() in this process (no child process, no exec), with --graph refused, so it writes
nothing; the self-test writes only inside a temporary directory it removes.
"""
import contextlib
import hashlib
import io
import re
import shutil
import sys
import tempfile
import urllib.parse
from pathlib import Path

sys.dont_write_bytecode = True  # importing links.py must not leave a __pycache__ beside it
HERE = Path(__file__).resolve().parent
LINKS = HERE / "links.py"
# sha256 of _tools/links.py as recorded in _meta/SHA256SUMS on 2026-12-08. Change only with a new
# vetted copy, and record the new upstream commit in _meta/provenance.md in the same change.
LINKS_SHA256 = "c2bf754759e241300525d47bf01a584b22d4acd7f4e05a6867af6b89e9cf9d6b"
SUMMARY = re.compile(r"^(\d+) files, (\d+) links and inputs checked, (\d+) broken$")


def parse_args(args):
    """-> (root or None, skips, problems)."""
    root, skips, problems, i = None, [], [], 0
    while i < len(args):
        a = args[i]
        if a == "--skip":
            if i + 1 >= len(args) or args[i + 1].startswith("--"):
                problems.append("--skip needs a folder name after it")
                i += 1
                continue
            skips.append(args[i + 1])
            i += 2
            continue
        if a == "--graph":
            problems.append("--graph writes a file; run _tools/links.py itself when you want the graph")
            i += 2 if i + 1 < len(args) and not args[i + 1].startswith("--") else 1  # its value is not a ROOT
            continue
        if a.startswith("-"):
            problems.append(f"unknown option `{a}`")
        elif root is None:
            root = a
        else:
            problems.append(f"a second ROOT `{a}`: give one folder")
        i += 1
    return root, skips, problems


def check(root, skips, links=LINKS, expect_sha=LINKS_SHA256):
    """-> (fails, summary line or '')."""
    fails = []
    try:
        got = hashlib.sha256(links.read_bytes()).hexdigest()
    except OSError as e:
        return [f"FAIL K00 cannot read {links.name}: {type(e).__name__}"], ""
    if got != expect_sha:
        fails.append(f"FAIL K00 {links.name} sha256 is {got}, not the vetted copy {expect_sha}")
        return fails, ""
    root = Path(root)
    if not root.is_dir():
        return fails + [f"FAIL K01 ROOT `{root}` is not a folder"], ""
    # A plain import from this folder, after the hash check: no child process, no exec of strings.
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import links  # noqa: E402  (the vendored copy, checked above)
    argv, out = [str(links.__file__), str(root.resolve())], io.StringIO()
    for s in skips:
        argv += ["--skip", s]
    saved, sys.argv = sys.argv, argv
    code = None
    try:
        with contextlib.redirect_stdout(out):
            links.main()
    except SystemExit as e:
        code = e.code
    except Exception as e:  # a crash in the copy is a failed check, not a pass
        return fails + [f"FAIL K02 links.py crashed: {type(e).__name__}: {e}"], ""
    finally:
        sys.argv = saved
    lines = [ln for ln in out.getvalue().splitlines() if ln.strip()]
    m = SUMMARY.match(lines[-1]) if lines else None
    if not m:
        return fails + [f"FAIL K02 links.py gave no summary line (exit {code})"], ""
    files, broken = int(m.group(1)), int(m.group(3))
    if files == 0:
        fails.append(f"FAIL K02 links.py scanned 0 .md files under `{root}`: nothing was checked")
    for ln in lines[:-1]:
        fails.append(f"FAIL K03 {ln}")
    if broken != len(lines) - 1:
        fails.append(f"FAIL K02 links.py counted {broken} broken but listed {len(lines) - 1}")
    return fails, lines[-1]


# links.py skips these folders and every dot-folder; K04 skips the same, plus any --skip folder.
LINKS_SKIP = {"node_modules", "_archive", "_templates", "raw"}
FENCE_LINK = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^)\s]+)\)")


def fenced_warns(root, skips):
    """K04: a relative link inside a code fence that does not resolve from its own file. links.py
    skips fenced text by design, so a template kept in a fence is otherwise never checked. A WARN,
    not a FAIL: fenced text may be an example. Web links, anchors and {placeholder} or <slot>
    targets are left alone. -> list of WARN lines."""
    root, skip, warns = Path(root), LINKS_SKIP | set(skips), []
    if not root.is_dir():
        return warns
    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root)
        if any(p.startswith(".") or p in skip for p in rel.parts[:-1]) or not f.is_file():
            continue
        try:
            text = f.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        fence = None
        for n, line in enumerate(text.splitlines(), 1):
            s = line.lstrip()
            if s.startswith("```") or s.startswith("~~~"):
                mark = s[:3]
                fence = None if fence == mark else (fence or mark)
                continue
            if fence is None:
                continue
            for m in FENCE_LINK.finditer(line):
                t = m.group(1)[1:-1] if m.group(1).startswith("<") else m.group(1)
                if re.match(r"^[a-z]+:", t) or t.startswith("#") or "{" in t or "<" in t:
                    continue
                target = f.parent / urllib.parse.unquote(t.split("#")[0])
                if not target.exists():
                    warns.append(f"WARN K04 {rel.as_posix()}:{n}: fenced link `{t}` does not resolve from its file")
    return warns


def self_test():
    wrong, ran = 0, 0
    tmp = Path(tempfile.mkdtemp(prefix="links-check-selftest-"))

    def expect(name, got_fails, want_ids):
        nonlocal wrong, ran
        ran += 1
        got = {f.split()[1] for f in got_fails}
        ok = got == want_ids
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {sorted(want_ids) or 'no FAIL'}, got {sorted(got) or 'no FAIL'}")

    try:
        good = tmp / "good"
        (good / "sub").mkdir(parents=True)
        (good / "a.md").write_text("# a\n\nSee [b](sub/b.md).\n", encoding="utf-8")
        (good / "sub" / "b.md").write_text("# b\n\nBack to [a](../a.md).\n", encoding="utf-8")
        expect("links-resolve", check(good, [])[0], set())
        broken = tmp / "broken"
        shutil.copytree(good, broken)
        (broken / "a.md").write_text("# a\n\nSee [gone](sub/missing.md).\n", encoding="utf-8")
        expect("broken-link", check(broken, [])[0], {"K03"})
        skipped = tmp / "skipped"
        shutil.copytree(good, skipped)
        (skipped / "sub" / "b.md").write_text("# b\n\nSee [gone](nope.md).\n", encoding="utf-8")
        expect("broken-in-subfolder", check(skipped, [])[0], {"K03"})
        expect("skip-passes-to-links-py", check(skipped, ["sub"])[0], set())
        (tmp / "empty").mkdir()
        expect("no-md-files", check(tmp / "empty", [])[0], {"K02"})
        expect("root-missing", check(tmp / "no-such-folder", [])[0], {"K01"})
        expect("root-is-a-file", check(good / "a.md", [])[0], {"K01"})
        expect("changed-copy", check(good, [], expect_sha="0" * 64)[0], {"K00"})
        # K04: links.py skips fenced text by design, so a template kept in a fence is never checked.
        fenced = tmp / "fenced"
        shutil.copytree(good, fenced)
        (fenced / "t.md").write_text("# t\n\n```markdown\nSee [x](nope.md) and [y](sub/b.md).\n"
                                     "A [slot]({path}) and a [web](https://example.com/a.md).\n```\n", encoding="utf-8")
        expect("fenced-broken-link-is-not-a-fail", check(fenced, [])[0], set())
        expect("fenced-broken-link-warns-k04", fenced_warns(fenced, []), {"K04"})
        ran += 1
        n = len(fenced_warns(fenced, []))
        wrong += n != 1
        print(f"{'PASS' if n == 1 else 'FAIL'} self-test fenced-only-the-broken-one-warns: expected 1 WARN, got {n}")
        expect("fenced-resolving-links-no-warn", fenced_warns(good, []), set())
        tilde = tmp / "tilde"
        shutil.copytree(good, tilde)
        (tilde / "t.md").write_text("# t\n\n~~~\n[x](gone.md)\n~~~\n\nOutside: fine.\n", encoding="utf-8")
        expect("tilde-fence-broken-link-warns-k04", fenced_warns(tilde, []), {"K04"})
        insub = tmp / "insub"
        shutil.copytree(good, insub)
        (insub / "sub" / "t.md").write_text("```\n[x](gone.md)\n```\n", encoding="utf-8")
        expect("fenced-in-a-subfolder-warns", fenced_warns(insub, []), {"K04"})
        expect("fenced-in-a-skipped-folder-no-warn", fenced_warns(insub, ["sub"]), set())
        dot = tmp / "dot"
        (dot / ".hidden").mkdir(parents=True)
        (dot / "a.md").write_text("# a\n", encoding="utf-8")
        (dot / ".hidden" / "t.md").write_text("```\n[x](gone.md)\n```\n", encoding="utf-8")
        expect("fenced-in-a-dot-folder-no-warn", fenced_warns(dot, []), set())
        for name, argv, want in [
            ("args-skip-without-value", ["--skip"], 1),
            ("args-skip-then-option", ["--skip", "--graph", "x"], 2),
            ("args-graph-refused", [".", "--graph", "g.jsonl"], 1),
            ("args-two-roots", ["a", "b"], 1),
            ("args-ok", [".", "--skip", "results", "--skip", "_library"], 0),
        ]:
            ran += 1
            got = len(parse_args(argv)[2])
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want} problem(s), got {got}")
        # A command-line mistake is a usage error (exit 2), never a FAIL count, and nothing is checked.
        for name, argv in [
            ("cli-unknown-option-exits-2", ["--no-such-option"]),
            ("cli-graph-exits-2", [str(good), "--graph", "g.jsonl"]),
            ("cli-two-roots-exit-2", [str(good), str(good)]),
            ("cli-skip-without-value-exits-2", [str(good), "--skip"]),
            ("cli-self-test-beside-a-root-exits-2", [str(good), "--self-test"]),
        ]:
            ran += 1
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    main(argv)
                code = 0
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
            ok = code == 2 and "links and inputs checked" not in buf.getvalue()
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: exit {code}, nothing checked")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {ran} cases, {wrong} wrong")
    return wrong


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--self-test"]:
        sys.exit(min(self_test(), 100))
    if args in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    root, skips, problems = parse_args(args)
    if problems:  # a usage error, not a finding: exit 2, check nothing
        for p in problems:
            print(f"usage error: {p}", file=sys.stderr)
        print("usage: links_check.py [ROOT] [--skip FOLDER ...] | --self-test", file=sys.stderr)
        sys.exit(2)
    fails, summary = check(root or HERE.parent, skips)
    warns = fenced_warns(root or HERE.parent, skips) if not fails or summary else []
    for f in fails:
        print(f)
    for w in warns:
        print(w)
    if summary:
        print(summary)
    print(f"{len(fails)} FAIL, {len(warns)} WARN")
    sys.exit(min(len(fails), 100))


if __name__ == "__main__":
    main()
