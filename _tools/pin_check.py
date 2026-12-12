#!/usr/bin/env python3
"""Compare live files with the sha256 pins in _meta/live-pins.json. Read-only.

    python3 -I -B _tools/pin_check.py [--live-root DIR] [--pins FILE] [--require-present]
    python3 -I -B _tools/pin_check.py --self-test

For each pinned file prints one line: MATCH, DRIFT or ABSENT.
  MATCH   the live file is the one the brief described.
  DRIFT   the live file changed after the brief was written. The re-derived skill in this
          pack was built from the older file's summary and may be behind: read the live file.
  ABSENT  the file is not at that path (normal off the box).
A pins file this tool cannot trust is a FAIL line, `FAIL <id> <where>: <detail>`, never a
traceback and never a silently shorter list:
  PIN01  the pins file reads as one JSON object (UTF-8, valid JSON, no duplicate key), with only
         the keys _about, source, live_root, workspace and skills; workspace and skills are
         objects; live_root, when present, is text.
  PIN02  every entry yields its pins: an object with a relative path (no leading /, no `..`)
         and a sha256 of 64 lowercase hex. A skill's `script` and `script_sha256` are both set or
         both null. An empty or null pin is a FAIL, not skipped, so the count printed is the
         count the file holds.
  PIN03  the file yields at least one pin (a misspelled `skills` key yields none).
Exit code = DRIFT count + FAIL count, plus the ABSENT count when --require-present is given,
capped at 100. A command line other than the forms above (an unknown or misspelled option, an
option with no value or given twice, a stray argument) exits 2 and checks nothing. A DRIFT is
not an incident by itself: an approved edit also changes a hash. Look for the action-log entry.

--live-root defaults to the `live_root` recorded in the pin file. Standard library only; no
network; writes nothing (the self-test writes only inside a temporary directory).
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True  # no __pycache__ from the sibling imports, even when run without -B
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402

HEX64 = re.compile(r"^[0-9a-f]{64}$", re.A)
TOP_KEYS = ("_about", "source", "live_root", "workspace", "skills")
DEFAULT_PINS = Path(__file__).resolve().parent.parent / "_meta" / "live-pins.json"
DEFAULT_LIVE_ROOT = "/workspace/cyberzro"
USAGE = "usage: pin_check.py [--live-root DIR] [--pins FILE] [--require-present] | --self-test"


def _no_duplicates(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError(f"duplicate key `{k}`: the first entry would be dropped")
        seen[k] = v
    return seen


def load_pins(pins_file):
    """-> (pins dict or None, [FAIL lines]). None when the file is not one readable JSON object."""
    try:
        pins = json.loads(Path(pins_file).read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)
    except (OSError, ValueError) as e:  # a decode error is a ValueError
        return None, [f"FAIL PIN01 {pins_file}: pins file unreadable: {e}"]
    if not isinstance(pins, dict):
        return None, [f"FAIL PIN01 {pins_file}: pins file holds a JSON {type(pins).__name__}, not an object"]
    fails = [f"FAIL PIN01 {pins_file}: unknown key `{k}` (the keys are {', '.join(TOP_KEYS)})"
             for k in sorted(set(pins) - set(TOP_KEYS))]
    for k in ("workspace", "skills"):
        if not isinstance(pins.get(k), dict):
            fails.append(f"FAIL PIN01 {pins_file}: `{k}` is {'missing' if k not in pins else 'not an object'}")
    if "live_root" in pins and not (isinstance(pins["live_root"], str) and pins["live_root"].strip()):
        fails.append(f"FAIL PIN01 {pins_file}: `live_root` is not a folder path")
    return pins, fails


def _bad_path(p):
    if not isinstance(p, str) or not p.strip():
        return f"path is missing or empty ({p!r})"
    pp = PurePosixPath(p)
    if pp.is_absolute() or ".." in pp.parts:
        return f"path `{p}` must be relative to the live root, with no `..`"
    return None


def _bad_digest(d):
    return None if isinstance(d, str) and HEX64.match(d) else f"sha256 is missing, empty or not 64 lowercase hex ({d!r})"


def pinned(pins):
    """-> ([(label, relative path, sha256)], [FAIL lines]). Every entry yields its pins or a FAIL:
    nothing is dropped silently."""
    out, fails = [], []

    def add(label, path, digest):
        why = _bad_path(path) or _bad_digest(digest)
        if why:
            fails.append(f"FAIL PIN02 {label}: {why}")
        else:
            out.append((label, path, digest))

    ws = pins.get("workspace")
    for path, v in sorted(ws.items()) if isinstance(ws, dict) else []:
        if isinstance(v, dict):
            add(path, path, v.get("sha256"))
        else:
            fails.append(f"FAIL PIN02 {path}: workspace entry is not an object")
    sk = pins.get("skills")
    for name, v in sorted(sk.items()) if isinstance(sk, dict) else []:
        if not isinstance(v, dict):
            fails.append(f"FAIL PIN02 {name}: skill entry is not an object")
            continue
        add(f"{name} SKILL.md", v.get("skill_md"), v.get("skill_md_sha256"))
        if v.get("script") is not None or v.get("script_sha256") is not None:  # both null: no live script
            add(f"{name} script", v.get("script"), v.get("script_sha256"))
    return out, fails


def check(pins, live_root, fails=()):
    """Print one line per pin and per FAIL, then the summary. -> counts."""
    counts = {"MATCH": 0, "DRIFT": 0, "ABSENT": 0, "FAIL": 0}
    items, bad = pinned(pins)
    bad = list(fails) + bad
    if not items:
        bad.append("FAIL PIN03 pins: the file yields 0 pins, so nothing was compared")
    for line in bad:
        print(line)
    counts["FAIL"] = len(bad)
    for label, r, want in items:
        f = Path(live_root) / r
        if not f.is_file():
            state, note = "ABSENT", ""
        else:
            got = pl.sha256_file(f)
            state = "MATCH" if got == want else "DRIFT"
            note = "" if state == "MATCH" else f" live {got} pinned {want}"
        counts[state] += 1
        print(f"{state} {r} ({label}){note}")
    print(f"{len(items)} pins: {counts['MATCH']} match, {counts['DRIFT']} drift, {counts['ABSENT']} absent, {counts['FAIL']} FAIL")
    if counts["ABSENT"] == len(items) and counts["ABSENT"]:
        print(f"note: nothing found under {live_root}. This is expected anywhere but the box.")
    return counts


def _run(argv):
    """Run main() as the command line would; -> (exit code, printed text)."""
    buf = io.StringIO()
    saved = sys.argv
    sys.argv = ["pin_check.py"] + [str(a) for a in argv]
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = main()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    finally:
        sys.argv = saved
    return (code or 0), buf.getvalue()


def self_test():
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="pin-selftest-"))

    def expect(name, cond):
        try:
            ok, why = bool(cond() if callable(cond) else cond), ""
        except Exception as e:  # a crash is a wrong case, not a crashed self-test
            ok, why = False, f" (raised {type(e).__name__}: {e})"
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}{why}")

    def pins_file(name, doc):
        f = tmp / name
        f.write_bytes(doc if isinstance(doc, bytes) else (doc if isinstance(doc, str) else json.dumps(doc)).encode("utf-8"))
        return f

    def fails_cleanly(argv, *needles):
        """main() exits non-zero with a FAIL line naming every needle, and no traceback."""
        code, text = _run(argv)
        fails = [ln for ln in text.splitlines() if ln.startswith("FAIL ")]
        return code != 0 and "Traceback" not in text and fails and all(any(n in ln for ln in fails) for n in needles)

    try:
        live = tmp / "live"
        (live / "skills/a").mkdir(parents=True)
        (live / "skills/b").mkdir(parents=True)
        (live / "skills/a/SKILL.md").write_text("same\n", encoding="utf-8")
        (live / "skills/b/SKILL.md").write_text("changed since the pin\n", encoding="utf-8")
        pins = {"live_root": str(live), "workspace": {"AGENTS.md": {"sha256": "0" * 64}},
                "skills": {"a": {"skill_md": "skills/a/SKILL.md", "skill_md_sha256": pl.sha256_file(live / "skills/a/SKILL.md"),
                                 "script": None, "script_sha256": None},
                           "b": {"skill_md": "skills/b/SKILL.md", "skill_md_sha256": "1" * 64,
                                 "script": "skills/b/scripts/x.sh", "script_sha256": "2" * 64}}}
        want = {"MATCH": 1, "DRIFT": 1, "ABSENT": 2, "FAIL": 0}
        with contextlib.redirect_stdout(io.StringIO()):  # fixture lines are not the box's ABSENT/DRIFT
            got = check(pins, live)
        expect(f"counts: expected {want}, got {got}", {k: got.get(k, 0) for k in want} == want)
        good = pins_file("good.json", pins)
        expect("a good pins file exits with the DRIFT count", lambda: _run(["--pins", good, "--live-root", live])[0] == 1)
        expect("--require-present adds the ABSENT count",
               lambda: _run(["--pins", good, "--live-root", live, "--require-present"])[0] == 3)
        expect("--live-root defaults to the pin file's live_root", lambda: _run(["--pins", good])[0] == 1)

        # F07: a pins file that cannot be read as a JSON object is one FAIL line, not a traceback.
        expect("a missing pins file FAILs cleanly", lambda: fails_cleanly(["--pins", tmp / "nosuch.json"], "PIN01"))
        expect("a pins file that is not JSON FAILs cleanly", lambda: fails_cleanly(["--pins", pins_file("bad.json", "{bad")], "PIN01"))
        expect("a pins file that is a JSON list FAILs cleanly", lambda: fails_cleanly(["--pins", pins_file("list.json", "[1, 2]")], "PIN01"))
        expect("a pins file that is not UTF-8 FAILs cleanly", lambda: fails_cleanly(["--pins", pins_file("bin.json", b"{\"a\xff\": 1}")], "PIN01"))
        expect("a pins file with a duplicate key FAILs (the first pin would vanish)", lambda: fails_cleanly(
            ["--pins", pins_file("dup.json", '{"workspace": {"AGENTS.md": {"sha256": "%s"}, "AGENTS.md": {"sha256": "%s"}}, "skills": {}}'
                                 % ("0" * 64, "1" * 64))], "PIN01", "AGENTS.md"))
        expect("`skills` that is not an object FAILs cleanly",
               lambda: fails_cleanly(["--pins", pins_file("sk.json", {"workspace": pins["workspace"], "skills": []})], "PIN01", "skills"))
        expect("a skill entry that is not an object FAILs cleanly", lambda: fails_cleanly(
            ["--pins", pins_file("ent.json", {"workspace": pins["workspace"], "skills": {"a": "skills/a/SKILL.md"}}), "--live-root", live],
            "PIN02", "a"))
        expect("a live_root that is not text FAILs", lambda: fails_cleanly(
            ["--pins", pins_file("lr.json", dict(pins, live_root=5)), "--live-root", live], "PIN01", "live_root"))

        # F08 / PROV-08: strict options; no pin is dropped silently; zero pins is a FAIL.
        for argv, name in ((["--require-presnt"], "a mistyped --require-present"), (["--live-root"], "--live-root with no value"),
                           (["--pins"], "--pins with no value"), (["--pins", "--require-present"], "--pins followed by an option"),
                           (["--livee-root", live], "a mistyped --live-root"), (["stray"], "a stray argument"),
                           (["--live-root", live, "--live-root", live], "--live-root given twice")):
            expect(f"{name} exits 2", lambda argv=argv: _run(["--pins", good] + argv)[0] == 2)
        expect("a misspelled top-level key (skils) FAILs and is named",
               lambda: fails_cleanly(["--pins", pins_file("skils.json", {"live_root": "/x", "workspace": {}, "skils": {}})], "skils"))
        expect("a pins file that yields 0 pins FAILs",
               lambda: fails_cleanly(["--pins", pins_file("empty.json", {"live_root": "/x", "workspace": {}, "skills": {}})], "PIN03"))
        (live / "AGENTS.md").write_text("tampered\n", encoding="utf-8")
        mut = json.loads(json.dumps(pins))
        mut["workspace"]["AGENTS.md"]["sha256"] = ""
        mut["skills"]["a"]["skill_md_sha256"] = None
        expect("an empty sha256 and a null skill_md_sha256 are each a FAIL, not dropped",
               lambda: fails_cleanly(["--pins", pins_file("mut.json", mut), "--live-root", live], "AGENTS.md", "a SKILL.md"))
        mut = json.loads(json.dumps(pins))
        mut["workspace"]["AGENTS.md"]["sha256"] = "x"
        expect("a sha256 that is not 64 lowercase hex is a FAIL, not a DRIFT",
               lambda: fails_cleanly(["--pins", pins_file("short.json", mut), "--live-root", live], "PIN02", "AGENTS.md"))
        mut = json.loads(json.dumps(pins))
        mut["skills"]["b"]["script_sha256"] = None
        mut["skills"]["a"]["script_sha256"] = "3" * 64
        expect("a script with no hash, and a hash with no script, are each a FAIL",
               lambda: fails_cleanly(["--pins", pins_file("script.json", mut), "--live-root", live], "b script", "a script"))
        mut = json.loads(json.dumps(pins))
        mut["skills"]["a"]["skill_md"] = "../outside/SKILL.md"
        mut["workspace"]["/etc/hostname"] = {"sha256": "4" * 64}
        expect("a pinned path that is absolute or climbs out with .. is a FAIL",
               lambda: fails_cleanly(["--pins", pins_file("path.json", mut), "--live-root", live], "a SKILL.md", "/etc/hostname"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    wrong = results.count(False)
    print(f"self-test: {len(results)} cases, {wrong} wrong")
    return wrong


def parse_args(argv):
    """-> (options, error or None). Strict: every argument is one of the documented forms."""
    opts = {"--pins": None, "--live-root": None, "--require-present": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--pins", "--live-root"):
            if opts[a] is not None:
                return None, f"{a} is given twice"
            if i + 1 >= len(argv) or not argv[i + 1] or argv[i + 1].startswith("-"):
                return None, f"{a} needs a value"
            opts[a] = argv[i + 1]
            i += 2
        elif a == "--require-present" and not opts[a]:
            opts[a] = True
            i += 1
        else:
            return None, f"unknown or repeated argument `{a}`"
    return opts, None


def main(argv=None):
    """-> exit code."""
    argv = sys.argv[1:] if argv is None else [str(a) for a in argv]
    if argv == ["--self-test"]:
        return min(self_test(), 100)
    opts, err = parse_args(argv)
    if err:
        print(f"pin_check.py: {err}\n{USAGE}", file=sys.stderr)
        return 2
    pins_file = opts["--pins"] or DEFAULT_PINS
    pins, fails = load_pins(pins_file)
    if pins is None:
        for line in fails:
            print(line)
        print(f"0 pins: 0 match, 0 drift, 0 absent, {len(fails)} FAIL")
        return min(len(fails), 100)
    file_root = pins.get("live_root")
    live_root = opts["--live-root"] or (file_root if isinstance(file_root, str) and file_root.strip() else DEFAULT_LIVE_ROOT)
    counts = check(pins, live_root, fails)
    code = counts["DRIFT"] + counts["FAIL"] + (counts["ABSENT"] if opts["--require-present"] else 0)
    return min(code, 100)


if __name__ == "__main__":
    sys.exit(main())
