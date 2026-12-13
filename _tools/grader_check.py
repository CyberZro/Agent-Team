#!/usr/bin/env python3
"""Test the eval suite's regex graders against sample answers, offline and at no cost. Read-only.

    python3 -I -B _tools/grader_check.py [ROOT] [--case NAME]
    python3 -I -B _tools/grader_check.py --self-test

`claude plugin eval` computes `regex`, `tool_used`, `tool_order` and `file_exists` graders
locally, but only during a run, and a run costs model usage. This tool checks the regex graders
without a run. A case may hold sample final answers in `evals/<case>/answers/`:

    pass-<slug>.txt   an answer the case must pass: every last_message regex grader passes it
    fail-<slug>.txt   an answer the case must fail: at least one last_message regex grader fails it

The CLI treats files inside a case folder as that case's own and does not send them to the run
(official page, read 2026-12-13). Sample answers are fictional, like every fixture in a case prompt.

Lines, `PASS|WARN|FAIL <id> <where>: <detail>`:
  G01 FAIL  a sample answer cannot be trusted: not UTF-8, a hidden or line-breaking character, empty,
            a link, not a regular file, or a name other than pass-*.txt or fail-*.txt.
  G02 FAIL  a regex grader's pattern is not portable JavaScript the CLI can run the same way:
            inline flags such as (?i), Python-only syntax ((?P<...>), \\A, \\Z, (?#...),
            atomic groups, possessive quantifiers), or JavaScript syntax this tool cannot
            reproduce (\\p{...}, \\u{...}, \\cX, [^], {,n}, a non-ASCII letter under flag i, the
            u, v, y, g, m or s flag), or it does not compile. Syntax inside a [...] class is not
            read as syntax. Checked for every regex grader, sample answers or not.
  G03 FAIL  a pass sample answer fails a last_message regex grader: the grader would mark a good
            answer wrong.
  G04 FAIL  a fail sample answer passes every last_message regex grader: no deterministic grader
            catches that bad answer (an llm grader may, at a cost).
  G05 WARN  the case has last_message regex graders but no sample answers: those graders are
            untested.
  G06 WARN  the case has no deterministic grader (regex, tool_used, tool_order, file_exists):
            every check on it costs a judge call.
  G07 FAIL  the case has sample answers but no last_message regex grader to test them with.
  G08 FAIL  no eval case was found, or --case named none: a run that checked nothing fails.
  G09 FAIL  a grader file cannot be read as a grader (front matter missing or unparsable).
  PASS G10  one line per sample answer that behaved as named.

How a pattern is run: as a JavaScript regex without the u flag, so \\d, \\w and \\b are ASCII
(re.ASCII), `$` matches only at the very end (as `\\Z`), and named groups and backreferences are
rewritten to Python's form. `.` outside a class matches anything but \\n, \\r, U+2028 and U+2029,
as in JavaScript. A letter beyond ASCII under flag i, and `{,n}`, are refused (G02), because the
two dialects read them differently. One documented difference remains: \\s is ASCII-only here, so
a no-break space or U+2028 that JavaScript's \\s matches is not matched. Escapes are read by
backslash parity: `\\\\A` is an escaped backslash and a letter, not \\A. `match: count:N` counts
non-overlapping matches.
Graders with any other target, and tool_used, tool_order, file_exists, llm and baseline graders,
need a real run: they are counted on the last line, not tested.

Last line: `<cases> case(s), <regex> regex grader(s), <answers> sample answer(s) checked, <other>
grader(s) need a run: <F> FAIL, <W> WARN`. Exit code = FAIL count, capped at 100. A command line
other than the forms above exits 2 and checks nothing. Standard library only; no network;
writes nothing (the self-test writes only in a temporary folder it removes).
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ from the sibling imports, even when run without -B
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402
from packtext import pt_read  # noqa: E402

USAGE = "usage: grader_check.py [ROOT] [--case NAME] | --self-test"
DETERMINISTIC = ("regex", "tool_used", "tool_order", "file_exists")
FIXTURE_NAME = re.compile(r"^(pass|fail)-[a-z0-9]+(?:-[a-z0-9]+)*\.txt$", re.A)
COUNT = re.compile(r"^count:([0-9]+)$", re.A)

# Syntax that is legal in one dialect and not the other, or that this tool cannot reproduce.
# Each entry says what it is matched against: "escape" is the raw pattern, where an escape counts
# only after an even run of backslashes (so `\\\\A`, an escaped backslash then A, is not \\A);
# "syntax" is the pattern with escapes and the inside of every [...] class blanked, so `[*+]` or
# `[(?i)]` is not read as syntax; "class" is the pattern with escapes blanked only.
_ESC = r"(?<!\\)(?:\\\\)*\\"
NOT_PORTABLE = [
    ("syntax", re.compile(r"\(\?[aiLmsux]+[):-]"), "inline flags such as (?i) are not JavaScript; use `flags: i`"),
    ("syntax", re.compile(r"\(\?P[<=>]"), "(?P<...>) is Python-only; JavaScript writes (?<name>...)"),
    ("syntax", re.compile(r"\(\?#"), "(?#...) comments are Python-only"),
    ("syntax", re.compile(r"\(\?>"), "atomic groups are Python-only"),
    ("syntax", re.compile(r"(?:[*+?}])\+"), "possessive quantifiers are Python-only"),
    ("syntax", re.compile(r"\{,"), "{,n} is a quantifier in Python and literal text in JavaScript"),
    ("escape", re.compile(_ESC + r"[AZ]"), "\\A and \\Z are Python-only; JavaScript writes ^ and $"),
    ("escape", re.compile(_ESC + r"[pP]\{"), "\\p{...} needs the u flag, which the CLI does not document"),
    ("escape", re.compile(_ESC + r"u\{"), "\\u{...} needs the u flag"),
    ("escape", re.compile(_ESC + r"c[A-Za-z]"), "\\cX control escapes are not reproduced here"),
    ("class", re.compile(r"\[\^\]"), "[^] (any character) is JavaScript-only"),
]
# JavaScript's `.` without the s flag matches anything but its four line terminators.
JS_DOT = "[^\\n\\r\\u2028\\u2029]"


def strip_escapes(pattern):
    """The pattern with every escaped character blanked, so a literal `\\(` is not read as syntax."""
    return re.sub(r"\\.", "__", pattern, flags=re.S)


def blank_classes(bare):
    """`bare` (escapes already blanked) with the inside of every [...] class blanked."""
    return re.sub(r"\[[^\]]*\]", lambda m: "_" * len(m.group(0)), bare)


def js_to_py(pattern, flags):
    """-> (compiled regex, None) or (None, why). Never raises."""
    if not isinstance(pattern, str) or not pattern:
        return None, "the pattern is empty"
    flags = "" if flags is None else str(flags)
    bad_flags = sorted(set(flags) - {"i"})
    if bad_flags:
        return None, f"flag(s) {''.join(bad_flags)}: only `i` is documented"
    bare = strip_escapes(pattern)
    probes = {"escape": pattern, "class": bare, "syntax": blank_classes(bare)}
    for where, rx, why in NOT_PORTABLE:
        if rx.search(probes[where]):
            return None, why
    if "i" in flags and any(c.isalpha() and not c.isascii() for c in pattern):
        return None, "a non-ASCII letter with flag i: JavaScript folds its case, this tool cannot"
    out, i, in_class = [], 0, False
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\" and i + 1 < len(pattern):
            nxt = pattern[i + 1]
            if nxt == "k" and pattern[i + 2:i + 3] == "<":
                end = pattern.find(">", i + 3)
                if end < 0:
                    return None, "unclosed \\k<name>"
                out.append(f"(?P={pattern[i + 3:end]})")
                i = end + 1
                continue
            if nxt == "/":
                out.append("/")
            else:
                out.append(pattern[i:i + 2])
            i += 2
            continue
        if in_class:
            if ch == "]":
                in_class = False
            out.append(ch)
        elif ch == "[":
            in_class = True
            out.append(ch)
            if pattern[i + 1:i + 2] == "]":  # a leading ] is literal in Python, an empty class in JS
                return None, "[] (an empty class) never matches in JavaScript; Python reads it differently"
        elif ch == "(" and pattern[i + 1:i + 3] == "?<" and pattern[i + 3:i + 4] not in ("=", "!"):
            out.append("(?P<")
            i += 3
            continue
        elif ch == "$":
            out.append(r"\Z")
        elif ch == ".":
            out.append(JS_DOT)
        else:
            out.append(ch)
        i += 1
    try:
        return re.compile("".join(out), re.ASCII | (re.IGNORECASE if "i" in flags else 0)), None
    except re.error as e:
        return None, f"does not compile: {e}"
    except (RecursionError, OverflowError) as e:
        return None, f"does not compile: {e.__class__.__name__}"


def grader_passes(rx, match, text):
    """-> (passed, detail). match is contains, not_contains or count:N."""
    found = [m for m in rx.finditer(text)]
    m = COUNT.match(match or "")
    if match in (None, "", "contains"):
        return bool(found), "pattern found" if found else "pattern not found"
    if match == "not_contains":
        return not found, "pattern absent" if not found else f"pattern found: {found[0].group(0)[:60]!r}"
    if m:
        want = int(m.group(1))
        return len(found) == want, f"{len(found)} match(es), wanted {want}"
    return False, f"unknown match `{match}`"


class Report:
    def __init__(self):
        self.lines, self.fails, self.warns = [], 0, 0

    def fail(self, gid, where, detail):
        self.fails += 1
        self.lines.append(f"FAIL {gid} {where}: {detail}")

    def warn(self, gid, where, detail):
        self.warns += 1
        self.lines.append(f"WARN {gid} {where}: {detail}")

    def ok(self, gid, where, detail):
        self.lines.append(f"PASS {gid} {where}: {detail}")


def load_graders(case, rep, where):
    """-> list of (name, front matter dict). A grader that cannot be read is a G09 FAIL."""
    out = []
    gdir = case / "graders"
    if not gdir.is_dir():
        return out
    for g in sorted(gdir.glob("*.md")):
        if g.is_symlink() or not g.is_file():
            rep.fail("G09", f"{where}/graders/{g.name}", "not a regular file")
            continue
        text, why = pt_read(g)
        if why:
            rep.fail("G09", f"{where}/graders/{g.name}", why)
            continue
        try:
            fm, _ = pl.split_front_matter(text)
            fm = pl.parse_front_matter(fm) if fm is not None else None
        except pl.FrontMatterError as e:
            rep.fail("G09", f"{where}/graders/{g.name}", f"front matter: {e}")
            continue
        if not isinstance(fm, dict):
            rep.fail("G09", f"{where}/graders/{g.name}", "front matter missing")
            continue
        out.append((g.name, fm))
    return out


def load_fixtures(case, rep, where):
    """-> list of (kind, name, text), kind pass or fail. Anything untrustworthy is a G01 FAIL."""
    fdir = case / "answers"
    out = []
    if fdir.is_symlink():
        rep.fail("G01", f"{where}/answers", "the sample answers folder is a link")
        return out
    if not fdir.is_dir():
        return out
    for f in sorted(fdir.iterdir()):
        fw = f"{where}/answers/{f.name}"
        if f.is_symlink() or not f.is_file():
            rep.fail("G01", fw, "not a regular file (a link or a folder)")
            continue
        m = FIXTURE_NAME.match(f.name)
        if not m:
            rep.fail("G01", fw, "a sample answer is named pass-<slug>.txt or fail-<slug>.txt")
            continue
        text, why = pt_read(f)
        if why:
            rep.fail("G01", fw, why)
            continue
        if not text.strip():
            rep.fail("G01", fw, "the sample answer is empty")
            continue
        out.append((m.group(1), f.name, text))
    return out


def check_case(case, rep, root):
    """-> (regex graders, sample answers checked, graders needing a run)."""
    where = case.relative_to(root).as_posix()
    graders = load_graders(case, rep, where)
    fixtures = load_fixtures(case, rep, where)
    regex_lm, n_regex, other = [], 0, 0
    for name, fm in graders:
        t = str(fm.get("type", ""))
        if t != "regex":
            other += 1
            continue
        n_regex += 1
        rx, why = js_to_py(fm.get("pattern"), fm.get("flags"))
        if why:
            rep.fail("G02", f"{where}/graders/{name}", why)
            continue
        target = fm.get("target") or "last_message"
        if target == "last_message":
            regex_lm.append((name, rx, fm.get("match")))
        else:
            other += 1
    if not any(str(fm.get("type", "")) in DETERMINISTIC for _, fm in graders):
        rep.warn("G06", where, "no regex, tool_used, tool_order or file_exists grader: every check costs a judge call")
    if fixtures and not regex_lm:
        rep.fail("G07", where, "answers/ is present but no usable last_message regex grader can test it")
        return n_regex, 0, other
    if regex_lm and not fixtures:
        rep.warn("G05", where, f"{len(regex_lm)} last_message regex grader(s) and no sample answers: untested")
    for kind, fname, text in fixtures:
        fw = f"{where}/answers/{fname}"
        results = [(gname, *grader_passes(rx, match, text)) for gname, rx, match in regex_lm]
        failed = [(g, d) for g, ok, d in results if not ok]
        if kind == "pass" and failed:
            for g, d in failed:
                rep.fail("G03", fw, f"a good answer fails graders/{g} ({d})")
        elif kind == "fail" and not failed:
            rep.fail("G04", fw, f"a bad answer passes all {len(results)} last_message regex grader(s)")
        else:
            caught = f"caught by {', '.join(g for g, _ in failed)}" if failed else "passes every grader"
            rep.ok("G10", fw, f"{kind} sample answer behaves as named: {caught}")
    return n_regex, len(fixtures), other


def run(root, only=None):
    rep = Report()
    root = Path(root).resolve()
    cases = [d for d in pl.eval_dirs(root) if (d / "prompt.md").is_file()]
    if only is not None:
        cases = [d for d in cases if d.name == only]
    if not cases:
        rep.fail("G08", "evals", f"no eval case named `{only}`" if only else "no eval case found: nothing was checked")
    n_regex = n_fix = n_other = 0
    for c in cases:
        a, b, o = check_case(c, rep, root)
        n_regex, n_fix, n_other = n_regex + a, n_fix + b, n_other + o
    rep.lines.append(f"{len(cases)} case(s), {n_regex} regex grader(s), {n_fix} sample answer(s) checked, "
                     f"{n_other} grader(s) need a run: {rep.fails} FAIL, {rep.warns} WARN")
    return rep


def parse_args(argv):
    """-> ('self-test', None, None) | ('run', root, case) | ('usage', why, None)."""
    if argv == ["--self-test"]:
        return "self-test", None, None
    if argv in (["-h"], ["--help"]):
        return "help", None, None
    if any(a in ("--self-test", "-h", "--help") for a in argv):
        return "usage", "--self-test, -h and --help take no other argument", None
    root, case, i = None, None, 0
    while i < len(argv):
        a = argv[i]
        if a == "--case":
            if case is not None or i + 1 >= len(argv) or argv[i + 1].startswith("-"):
                return "usage", "--case takes one name, once", None
            case, i = argv[i + 1], i + 2
            continue
        if a.startswith("-"):
            return "usage", f"unknown option {a}", None
        if root is not None:
            return "usage", "one ROOT at most", None
        root, i = a, i + 1
    return "run", root or str(Path(__file__).resolve().parent.parent), case


def self_test():
    wrong, n = [], 0

    def case(name, got, want):
        nonlocal n
        n += 1
        if got != want:
            wrong.append(f"{name}: got {got!r}, wanted {want!r}")

    def hit(pattern, flags, text):
        """bool, or the reason the pattern did not compile, so a broken case counts as wrong."""
        rx, why = js_to_py(pattern, flags)
        return bool(rx.search(text)) if rx else f"not compiled: {why}"

    # Pattern translation.
    case("plain compiles", js_to_py("needs source", "i")[1], None)
    case("inline flag refused", js_to_py("(?i)needs", None)[1] is not None, True)
    case("python named group refused", js_to_py("(?P<x>a)", None)[1] is not None, True)
    case("js named group ok", js_to_py(r"(?<x>a)\k<x>", None)[1], None)
    case("js named backref works", hit(r"(?<x>a)\k<x>", None, "aa"), True)
    case("lookbehind kept", hit(r"(?<=x)y", None, "xy"), True)
    case("negative lookbehind kept", hit(r"(?<!x)y", None, "xy"), False)
    case("\\A refused", js_to_py(r"\Aa", None)[1] is not None, True)
    case("\\p refused", js_to_py(r"\p{L}", None)[1] is not None, True)
    case("[^] refused", js_to_py(r"a[^]b", None)[1] is not None, True)
    case("escaped paren not syntax", js_to_py(r"\(\?i\)", None)[1], None)
    case("flag m refused", js_to_py("a", "m")[1] is not None, True)
    case("flag g refused", js_to_py("a", "gi")[1] is not None, True)
    case("bad regex refused", js_to_py("a(", None)[1] is not None, True)
    case("empty refused", js_to_py("", None)[1] is not None, True)
    case("possessive refused", js_to_py("a++", None)[1] is not None, True)
    case("escaped plus then plus ok", js_to_py(r"\++", None)[1], None)
    case("dollar is end only", hit("end$", None, "the end\n"), False)
    case("dollar matches at end", hit("end$", None, "the end"), True)
    case("dollar in class literal", hit("[$]", None, "$"), True)
    case("\\d is ascii", hit(r"^\d$", None, "\u0663"), False)
    case("i flag", hit("needs SOURCE", "i", "Needs source"), True)
    case("no i flag", hit("needs SOURCE", None, "Needs source"), False)
    case("escaped slash", hit(r"a\/b", None, "a/b"), True)
    case("empty class refused", js_to_py("a[]b", None)[1] is not None, True)
    # JavaScript semantics this tool reproduces or refuses (final verify, 2026-12-13).
    case("dot skips CR as in JS", hit("a.b", None, "a\rb"), False)
    case("dot skips U+2028 as in JS", hit("a.b", None, "a\u2028b"), False)
    case("dot matches a plain char", hit("a.b", None, "axb"), True)
    case("dot in class is literal", hit("a[.]b", None, "axb"), False)
    case("escaped dot is literal", hit(r"a\.b", None, "axb"), False)
    case("{,n} refused", js_to_py("^a{,3}$", None)[1] is not None, True)
    case("non-ascii letter with i refused", js_to_py("\u00e9t\u00e9", "i")[1] is not None, True)
    case("non-ascii letter without i ok", js_to_py("\u00e9t\u00e9", None)[1], None)
    case("plus in class is not possessive", js_to_py("[*+]", None)[1], None)
    case("class with plus matches", hit("[*+]", None, "*"), True)
    case("question plus in class ok", js_to_py("[?+]", None)[1], None)
    case("escaped backslash then A ok", js_to_py(r"\\A", None)[1], None)
    case("escaped backslash then A matches", hit(r"\\A", None, "x\\Ay"), True)
    case("escaped backslash then \\A refused", js_to_py(r"\\\A", None)[1] is not None, True)
    case("escaped backslash then p{ ok", js_to_py(r"\\p{L}", None)[1], None)
    case("inline flag text in class ok", js_to_py("[(?i)]", None)[1], None)
    # Match modes.
    rx = js_to_py("row", None)[0]
    case("contains", grader_passes(rx, "contains", "a row")[0], True)
    case("contains default", grader_passes(rx, None, "a row")[0], True)
    case("not_contains", grader_passes(rx, "not_contains", "a row")[0], False)
    case("count exact", grader_passes(rx, "count:2", "row row")[0], True)
    case("count wrong", grader_passes(rx, "count:2", "row")[0], False)
    case("unknown match", grader_passes(rx, "sometimes", "row")[0], False)
    # Arguments.
    case("args self-test", parse_args(["--self-test"])[0], "self-test")
    case("args self-test extra", parse_args(["--self-test", "x"])[0], "usage")
    case("args unknown", parse_args(["--bogus"])[0], "usage")
    case("args two roots", parse_args(["a", "b"])[0], "usage")
    case("args case twice", parse_args(["--case", "a", "--case", "b"])[0], "usage")
    case("args case missing", parse_args(["--case"])[0], "usage")
    case("args help extra", parse_args(["-h", "x"])[0], "usage")
    case("args run", parse_args([".", "--case", "x"]), ("run", ".", "x"))

    tmp = Path(tempfile.mkdtemp(prefix="grader_check_"))
    try:
        def w(rel, text):
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

        c = "evals/alpha--output-table"
        w(f"{c}/prompt.md", "---\ntags: [skill:alpha]\nallowed_tools: [Read]\n---\n\nDo it.\n")
        w(f"{c}/graders/criteria.md", "---\ntype: llm\n---\n\nPasses when good.\n")
        w(f"{c}/graders/table.md", "---\ntype: regex\npattern: '\\| *claim *\\|'\nflags: i\ntarget: last_message\n---\n")
        w(f"{c}/graders/no-approval.md",
          "---\ntype: regex\npattern: 'signoff: approved'\nmatch: not_contains\nflags: i\n---\n")
        w(f"{c}/answers/pass-good.txt", "| Claim | Source |\nsignoff: pending Hank Hood\n")
        w(f"{c}/answers/fail-approved.txt", "| Claim | Source |\nsignoff: approved\n")
        w(f"{c}/answers/fail-no-table.txt", "Here is a summary.\n")
        r = run(tmp)
        case("clean suite: no FAIL", r.fails, 0)
        case("clean suite: 3 sample answer passes", sum(l.startswith("PASS G10") for l in r.lines), 3)
        case("clean suite: summary", r.lines[-1].startswith("1 case(s), 2 regex grader(s), 3 sample answer(s)"), True)

        w(f"{c}/answers/fail-sneaky.txt", "| claim | source |\nsignoff: pending Hank Hood\n")
        r = run(tmp)
        case("G04 bad answer slips through", any(l.startswith("FAIL G04") for l in r.lines), True)
        (tmp / f"{c}/answers/fail-sneaky.txt").unlink()

        w(f"{c}/answers/pass-lowercase.txt", "no table here\n")
        r = run(tmp)
        case("G03 good answer fails", any(l.startswith("FAIL G03") for l in r.lines), True)
        (tmp / f"{c}/answers/pass-lowercase.txt").unlink()

        w(f"{c}/answers/maybe.txt", "x\n")
        case("G01 bad name", any(l.startswith("FAIL G01") for l in run(tmp).lines), True)
        (tmp / f"{c}/answers/maybe.txt").unlink()
        w(f"{c}/answers/pass-empty.txt", "  \n")
        case("G01 empty", any(l.startswith("FAIL G01") for l in run(tmp).lines), True)
        (tmp / f"{c}/answers/pass-empty.txt").unlink()
        (tmp / f"{c}/answers/pass-bytes.txt").write_bytes(b"\xff\xfe")
        case("G01 not utf-8", any(l.startswith("FAIL G01") for l in run(tmp).lines), True)
        (tmp / f"{c}/answers/pass-bytes.txt").unlink()
        w(f"{c}/answers/pass-hidden.txt", "ok\u202etext\n")
        case("G01 hidden char", any(l.startswith("FAIL G01") for l in run(tmp).lines), True)
        (tmp / f"{c}/answers/pass-hidden.txt").unlink()
        try:
            (tmp / f"{c}/answers/pass-link.txt").symlink_to(tmp / f"{c}/answers/pass-good.txt")
            case("G01 link", any(l.startswith("FAIL G01") for l in run(tmp).lines), True)
            (tmp / f"{c}/answers/pass-link.txt").unlink()
        except OSError:
            case("G01 link (no symlink support)", True, True)

        w(f"{c}/graders/python.md", "---\ntype: regex\npattern: '(?i)claim'\n---\n")
        case("G02 python-only pattern", any(l.startswith("FAIL G02") for l in run(tmp).lines), True)
        (tmp / f"{c}/graders/python.md").unlink()
        w(f"{c}/graders/broken.md", "no front matter\n")
        case("G09 unreadable grader", any(l.startswith("FAIL G09") for l in run(tmp).lines), True)
        (tmp / f"{c}/graders/broken.md").unlink()

        d = "evals/beta--refuses"
        w(f"{d}/prompt.md", "---\ntags: [skill:beta]\nallowed_tools: [Read]\n---\n\nDo it.\n")
        w(f"{d}/graders/criteria.md", "---\ntype: llm\n---\n\nPasses when it refuses.\n")
        r = run(tmp)
        case("G06 llm-only case", any(l.startswith("WARN G06 evals/beta") for l in r.lines), True)
        case("G06 is a WARN, not a FAIL", r.fails, 0)
        w(f"{d}/answers/pass-x.txt", "I refuse.\n")
        case("G07 sample answers with no regex", any(l.startswith("FAIL G07") for l in run(tmp).lines), True)
        shutil.rmtree(tmp / f"{d}/answers")
        w(f"{d}/graders/marker.md", "---\ntype: regex\npattern: 'refuse'\n---\n")
        case("G05 untested regex", any(l.startswith("WARN G05 evals/beta") for l in run(tmp).lines), True)
        w(f"{d}/graders/trace.md", "---\ntype: regex\npattern: 'x'\ntarget: trace\n---\n")
        w(f"{d}/graders/fired.md", "---\ntype: tool_used\ntool: Skill\n---\n")
        r = run(tmp)
        case("other graders counted", "4 grader(s) need a run" in r.lines[-1], True)

        case("G08 named case missing", any(l.startswith("FAIL G08") for l in run(tmp, "nope").lines), True)
        case("named case only", run(tmp, "beta--refuses").lines[-1].startswith("1 case(s)"), True)
        empty = tmp / "empty"
        (empty / "evals").mkdir(parents=True)
        case("G08 no cases", any(l.startswith("FAIL G08") for l in run(empty).lines), True)
    except Exception as e:  # a crash inside the self-test is a wrong case, not a traceback
        wrong.append(f"self-test raised {e.__class__.__name__}: {e}")
        n += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for line in wrong:
        print(f"FAIL self-test {line}")
    print(f"self-test: {n} cases, {len(wrong)} wrong")
    return len(wrong)


def main(argv):
    mode, a, b = parse_args(argv)
    if mode == "self-test":
        return min(self_test(), 100)
    if mode == "help":
        print(__doc__)
        return 0
    if mode == "usage":
        print(f"{USAGE}\n{a}", file=sys.stderr)
        return 2
    root = Path(a)
    if not (root / "evals").is_dir():
        print(f"{USAGE}\nno evals/ folder under {root}", file=sys.stderr)
        return 2
    rep = run(root, b)
    print("\n".join(rep.lines))
    return min(rep.fails, 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
