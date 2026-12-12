#!/usr/bin/env python3
"""Check that a threat model walks ASI01 to ASI10 and keeps every row a hypothesis. PROPOSED.

    python3 -I -B scripts/asi_coverage_check.py THREAT-MODEL.md [THREAT-MODEL.md ...]
    python3 -I -B scripts/asi_coverage_check.py --self-test

A row is a heading `### ASI0N <name>` (level 2 to 4) followed by `- field: value` bullets, as in
references/threat-model-template.md. The row runs to the next heading of the same or a higher
level; a deeper sub-heading stays inside it. Text inside code fences is ignored.

The file is read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before the rows are read, so a row or a
section a reader cannot see never counts toward a pass. A field line is read with pt_md_kv: any
list marker (-, *, +, 1., 1)), a blockquote, a bold or capitalised key all read as the same field,
so `- Status: confirmed`, `+ status:`, `1. status:` and `- **status**:` are each a `status` field.

Checks (all FAIL):
  T00 the file can be read: strict UTF-8 (one leading byte order mark is dropped, CRLF reads as
      LF); no hidden or line-breaking character (zero-width, bidi, U+2028, a control); no word
      that mixes Latin letters with another script or with non-ASCII digits. Names the line.
  T01 each of ASI01 to ASI10 has exactly one block, and no other ASI id appears as a block
  T02 applies is yes, no or unknown; a `no` carries a reason
  T03 a row that applies (yes or unknown) has plausibility, impact and confidence set to
      low, medium or high, and says what evidence would confirm it and what would refute it
  T04 status is exactly `hypothesis`: a threat model confirms nothing. A line in a row that names
      a status but is not a `status:` field (`- status = confirmed`, `- row status: confirmed`)
      also FAILs
  T05 the front matter parses (pt_front_matter: a duplicate key, `key : value` and a quoted key are
      errors) and carries a filled scope_ref (not empty, `null`, `~` or a <placeholder>)
  T06 the file has a `Test plan` section and a `Detection wish-list` section
  T07 no field is given twice in one block, in any list form or case (a second `status:` must not
      hide behind the first)

Standard library only. Read-only: it writes only inside a temporary directory during
--self-test. No network, no subprocess. One line per finding:
`PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count, capped at 100.
An unknown option exits 2.
A pass means the walk is complete. It says nothing about whether the analysis is right.
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

# >>> packtext v1 >>> canonical copy: _tools/packtext.py. Do not edit a copy; see its docstring.
import re as _pt_re
import unicodedata as _pt_ud
from datetime import date as _pt_date

PT_HOOD_ID = _pt_re.compile(r"(?<![A-Za-z0-9_-])t[0-9]+(?:u|s[0-9]+)(?![A-Za-z0-9_])", _pt_re.A)
PT_PENDING = _pt_re.compile(r"^pending (?:hank )?hood(?: countersign)?\.?$", _pt_re.I | _pt_re.A)
PT_HOOD_SIGNED = _pt_re.compile(
    r"^(?:countersigned|signed|approved) by (?:hank )?hood,? (?:in |message )?"
    r"(t[0-9]+(?:u|s[0-9]+))\.?$", _pt_re.I | _pt_re.A)
_PT_KEY = _pt_re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*?))?[ \t]*$", _pt_re.A)
_PT_SPACED_KEY = _pt_re.compile(r"^[\"']?[A-Za-z_][A-Za-z0-9_-]*[\"']?[ \t]+:", _pt_re.A)
_PT_QUOTED_KEY = _pt_re.compile(r"^[\"'][^\"']*[\"'][ \t]*:", _pt_re.A)
_PT_DATE = _pt_re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})$", _pt_re.A)
_PT_ITEM = _pt_re.compile(r"^([ \t]*)((?:>[ \t]?)*)[ \t]*([-*+]|[0-9]{1,9}[.)])?(?:[ \t]+|$)"
                          r"(?:\[[ xX]\][ \t]+)?(.*)$", _pt_re.A)
_PT_KV_WRAPPED = _pt_re.compile(r"^(\*\*|__|\*|_|`)([A-Za-z][A-Za-z0-9 _-]{0,40}?)(:?)\1(:?)[ \t]*(.*)$",
                                _pt_re.A)
_PT_KV_PLAIN = _pt_re.compile(r"^([A-Za-z][A-Za-z0-9 _-]{0,40}?):(?:[ \t]+(.*)|$)", _pt_re.A)
_PT_WORD = _pt_re.compile(r"\w+")
_PT_DASHES = {cp: "-" for cp in (0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2015, 0x2212, 0xFE58,
                                 0xFE63, 0xFF0D)}
_PT_EXTRA_HIDDEN = frozenset([0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D,
                              0x180E, 0x180F, 0x2800, 0x3164, 0xFFA0]
                             + list(range(0xFE00, 0xFE10)) + list(range(0xE0100, 0xE01F0)))
_PT_HIDDEN_CATS = ("Cc", "Cf", "Co", "Cs", "Cn", "Zl", "Zp")


def pt_is_hidden(ch):
    """True for a character that hides, reorders or breaks text. Tab and \\n are allowed."""
    if ch in "\t\n":
        return False
    return ord(ch) in _PT_EXTRA_HIDDEN or _pt_ud.category(ch) in _PT_HIDDEN_CATS


def _pt_scripts(word):
    found = set()
    for ch in word:
        if ch.isalpha() or (ch.isdigit() and not ch.isascii()):
            name = _pt_ud.name(ch, "?")
            found.add("ASCII-DIGIT" if ch.isascii() and ch.isdigit() else name.split(" ")[0])
        elif ch.isascii() and ch.isdigit():
            found.add("ASCII-DIGIT")
    return found


def pt_read(path):
    """-> (text, error). error is None or one line naming the first problem and its line."""
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        return None, f"cannot read: {e.__class__.__name__}"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return None, f"not UTF-8 at byte {e.start}"
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    text = text.replace("\r\n", "\n")
    for n, line in enumerate(text.split("\n"), 1):
        for ch in line:
            if pt_is_hidden(ch):
                return None, f"line {n}: hidden or line-breaking character U+{ord(ch):04X}"
        for word in _PT_WORD.findall(line):
            s = _pt_scripts(word)
            if "LATIN" in s and len(s - {"LATIN", "ASCII-DIGIT"}) > 0:
                return None, f"line {n}: a word mixes Latin letters with {sorted(s - {'LATIN', 'ASCII-DIGIT'})[0]} characters"
            if "ASCII-DIGIT" in s and len(s - {"LATIN", "ASCII-DIGIT"}) > 0 and any(c.isdigit() for c in word if not c.isascii()):
                return None, f"line {n}: a word mixes ASCII and non-ASCII digits"
    return text, None


def pt_scalar(v):
    v = (v or "").strip()
    if v[:1] in ("\"", "'"):
        q = v[0]
        end = v.find(q, 1)
        while q == "'" and end != -1 and v[end + 1:end + 2] == "'":
            end = v.find(q, end + 2)
        if end != -1:
            rest = v[end + 1:].strip()
            if not rest or rest.startswith("#"):
                inner = v[1:end]
                return (inner.replace("''", "'") if q == "'" else inner).strip()
        return v
    v = _pt_re.split(r"[ \t]+#", v, maxsplit=1)[0].strip()
    return "" if v in (">", "|", ">-", "|-", ">+", "|+") else v


def pt_front_matter(text):
    """-> (dict, body_start, error). body_start is the 0-based index of the first body line."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip(" \t") != "---":
        return None, 0, "line 1: the file does not open with a --- front matter line"
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip(" \t") == "---"), None)
    if end is None:
        return None, 0, "front matter opens with --- but never closes"
    out, seen, cur = {}, {}, None
    for n in range(1, end):
        line = lines[n]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            if cur is None:
                return None, 0, f"line {n + 1}: indented text before any key"
            out[cur] = (out[cur] + " " + line.strip()).strip()
            continue
        if _PT_SPACED_KEY.match(line) or _PT_QUOTED_KEY.match(line):
            return None, 0, f"line {n + 1}: a key written with quotes or a space before its colon"
        m = _PT_KEY.match(line)
        if not m:
            return None, 0, f"line {n + 1}: not a `key: value` line"
        low = m.group(1).lower()
        if low in seen:
            return None, 0, f"line {n + 1}: duplicate key `{m.group(1)}` (first on line {seen[low]})"
        seen[low] = n + 1
        cur = m.group(1)
        out[cur] = pt_scalar(m.group(2))
    return out, end + 1, None


def pt_md_item(line):
    """-> (indent width, list marker or None, rest of the line after quote and list markers)."""
    m = _PT_ITEM.match(line)
    if not m:
        return 0, None, line.strip()
    return len(m.group(1).expandtabs(4)), m.group(3), m.group(4).strip()


def pt_md_kv(line):
    """-> (key, value) for a body line that reads as `key: value`, else None."""
    rest = pt_md_item(line)[2]
    m = _PT_KV_WRAPPED.match(rest)
    if m and (m.group(3) or m.group(4)):
        key, value = m.group(2), m.group(5)
    else:
        m = _PT_KV_PLAIN.match(rest)
        if not m:
            return None
        key, value = m.group(1), m.group(2) or ""
    value = value.strip()
    for w in ("**", "__", "*", "_", "`"):
        if len(value) > 2 * len(w) and value.startswith(w) and value.endswith(w):
            value = value[len(w):-len(w)].strip()
            break
    return _pt_re.sub(r"[ \t-]+", "_", key.strip().lower()), value


def pt_strip_comments(text):
    out, i = [], 0
    while True:
        j = text.find("<!--", i)
        if j == -1:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = text.find("-->", j + 4)
        hidden = text[j:] if k == -1 else text[j:k + 3]
        out.append("\n" * hidden.count("\n"))
        if k == -1:
            break
        i = k + 3
    return "".join(out)


def pt_fold(text):
    t = _pt_ud.normalize("NFKC", text or "").translate(_PT_DASHES).casefold()
    return " ".join(t.split())


def pt_date(text):
    m = _PT_DATE.match((text or "").strip())
    if not m:
        return None
    try:
        return _pt_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
# <<< packtext v1 <<<


IDS = [f"ASI{n:02d}" for n in range(1, 11)]
LEVELS = {"low", "medium", "high"}
APPLIES = {"yes", "no", "unknown"}
BLOCK = re.compile(r"^(#{2,4})[ \t]+(ASI[0-9]{1,3})(?![A-Za-z0-9_])", re.A)
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.A)
FIELDS = ("applies", "reason", "plausibility", "impact", "confidence", "evidence_to_confirm",
          "evidence_to_refute", "status")
NAMES_STATUS = re.compile(r"(?<![a-z])status(?![a-z])", re.A)


def clean(v):
    v = v.strip().strip("`*").strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v.strip()


def filled(v):
    return bool(v) and "<" not in v and v.lower() not in ("null", "~")


def parse(text):
    """-> (blocks, set of lower-cased headings), ignoring code fences.

    blocks: [(ASI id, {field: value}, [repeated field names], [(line number, line) of a stray status line])].
    A block runs from its `## ASI0N` heading (level 2 to 4) to the next heading of the same or a higher
    level; a deeper sub-heading stays inside it. Field lines are read with pt_md_kv, so `- status:`,
    `+ Status:`, `1. status:`, `- **status**:` and `> - status:` are one field."""
    blocks, heads, cur, level, fence = [], set(), None, 0, None
    for n, line in enumerate(text.split("\n"), 1):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = None if fence == s[:3] else (fence or s[:3])
            continue
        if fence:
            continue
        h = HEADING.match(line)
        if h:
            heads.add(h.group(2).strip().lower())
            m = BLOCK.match(line)
            if m:
                cur, level = (m.group(2), {}, [], []), len(m.group(1))
                blocks.append(cur)
            elif cur is not None and len(h.group(1)) <= level:
                cur = None
            continue
        if cur is None or not line.strip():
            continue
        kv = pt_md_kv(line)
        if kv:
            key, value = kv
            if key in cur[1]:
                cur[2].append(key)  # a repeat is reported, never hidden behind the first value
            else:
                cur[1][key] = clean(value)
            if key not in FIELDS and NAMES_STATUS.search(key):
                cur[3].append((n, line.strip()))
        elif NAMES_STATUS.search(pt_fold(line).replace("_", " ")):
            cur[3].append((n, line.strip()))  # a line that names status but is not a `status:` field
    return blocks, heads


def findings(path):
    """-> list of (level, check_id, detail) for one threat-model file."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "T00", err)]
    out = []
    blocks, heads = parse(pt_strip_comments(text))
    seen = [b[0] for b in blocks]
    problems = [f"{i} has no block" for i in IDS if seen.count(i) == 0]
    problems += [f"{i} has {seen.count(i)} blocks" for i in IDS if seen.count(i) > 1]
    problems += [f"{i} is not an id in ASI01 to ASI10" for i in sorted(set(seen) - set(IDS))]
    out.append(("FAIL", "T01", "; ".join(problems)) if problems
               else ("PASS", "T01", "ASI01 to ASI10 each have exactly one block"))

    per = {"T02": [], "T03": [], "T04": [], "T07": []}
    for aid, f, repeated, stray in blocks:
        if repeated:
            per["T07"].append(f"{aid}: field(s) given more than once: {', '.join(sorted(set(repeated)))}")
        for n, line in stray:
            per["T04"].append(f"{aid}: line {n} `{line[:50]}` names a status but is not a `- status: hypothesis` field")
        if aid not in IDS:
            continue
        applies = f.get("applies", "")
        if applies not in APPLIES:
            per["T02"].append(f"{aid}: applies is `{applies}`, not yes, no or unknown")
        elif applies == "no" and not filled(f.get("reason", "")):
            per["T02"].append(f"{aid}: applies is no but no reason is given")
        if applies in ("yes", "unknown"):
            lacking = [k for k in ("plausibility", "impact", "confidence") if f.get(k, "") not in LEVELS]
            lacking += [k for k in ("evidence_to_confirm", "evidence_to_refute") if not filled(f.get(k, ""))]
            if lacking:
                per["T03"].append(f"{aid}: missing or not filled: {', '.join(lacking)}")
        if f.get("status", "") != "hypothesis":
            per["T04"].append(f"{aid}: status is `{f.get('status', '')}`, must be `hypothesis`")
    ok = {"T02": "every applies value is valid and every `no` has a reason",
          "T03": "every applicable row is rated and names its evidence",
          "T04": "every row is a hypothesis",
          "T07": "no field is given twice in one block"}
    for cid in ("T02", "T03", "T04", "T07"):
        if per[cid]:
            out += [("FAIL", cid, msg) for msg in per[cid]]
        elif blocks:
            out.append(("PASS", cid, ok[cid]))

    fm, _, err = pt_front_matter(text)
    if err:
        out.append(("FAIL", "T05", f"front matter does not parse ({err}), so scope_ref cannot be read"))
    else:
        ref = clean({k.lower(): v for k, v in fm.items()}.get("scope_ref", ""))
        out.append(("PASS", "T05", f"scope_ref {ref}") if filled(ref)
                   else ("FAIL", "T05", "front matter scope_ref is missing or not filled"))

    need = {"Test plan": any(h.startswith("test plan") for h in heads),
            "Detection wish-list": any(h.startswith("detection wish-list") for h in heads)}
    absent = [k for k, v in need.items() if not v]
    out.append(("FAIL", "T06", f"missing section(s): {', '.join(absent)}") if absent
               else ("PASS", "T06", "Test plan and Detection wish-list sections found"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        for level, cid, detail in findings(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


def block(aid, applies="yes", status="hypothesis", reason="", confirm="a trace or config that shows it"):
    lines = [f"### {aid} fixture row", f"- applies: {applies}"]
    if reason:
        lines.append(f"- reason: {reason}")
    if applies != "no":
        lines += ["- plausibility: medium", "- impact: high", "- confidence: low"]
        if confirm:
            lines.append(f"- evidence_to_confirm: {confirm}")
        lines.append("- evidence_to_refute: a control that is shown to be enforced")
    lines.append(f"- status: {status}")
    return "\n".join(lines) + "\n"


def doc(blocks, scope="scope_ref: SCOPE-2020-01-01-test-example-com\n", tail=True):
    text = f"---\nid: fixture\n{scope}---\n\n# Threat model: fixture system\n\n## ASI walk\n\n" + "\n".join(blocks)
    if tail:
        text += "\n## Test plan (input to red-team-campaign Stage R2)\n\nnone yet\n\n## Detection wish-list (for Bill)\n\nnone yet\n"
    return text


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="asi-coverage-selftest-"))
    good = [block(i) for i in IDS]
    not_applicable = [block(i) for i in IDS[:-1]] + [block("ASI10", applies="no", reason="one agent, no autonomy between runs")]
    cases = [
        ("good.md", doc(good), set()),
        ("not-applicable-with-reason.md", doc(not_applicable), set()),
        ("missing-asi07.md", doc([b for b in good if "ASI07" not in b]), {"T01"}),
        ("duplicate-asi03.md", doc(good + [block("ASI03")]), {"T01"}),
        ("unknown-asi11.md", doc(good + [block("ASI11")]), {"T01"}),
        ("no-without-reason.md", doc(good[:-1] + [block("ASI10", applies="no")]), {"T02"}),
        ("applies-blank.md", doc(good[:-1] + [block("ASI10", applies="maybe")]), {"T02"}),
        ("no-confirm-evidence.md", doc(good[:-1] + [block("ASI10", confirm="")]), {"T03"}),
        ("confirmed.md", doc(good[:-1] + [block("ASI10", status="confirmed")]), {"T04"}),
        ("no-scope-ref.md", doc(good, scope=""), {"T05"}),
        ("no-plan-sections.md", doc(good, tail=False), {"T06"}),
        # attack string from the 2026-12-08 review (S9): a second status line passed before the fix
        ("duplicate-status.md", doc(good[:-1] + [block("ASI10") + "- status: confirmed\n"]), {"T07"}),
    ]
    last = good[:-1]
    cases += [
        # 2026-12-10 re-verification CRIT-09: a second status line in another list form
        ("second-status-capital.md", doc(last + [block("ASI10") + "- Status: confirmed\n"]), {"T07"}),
        ("second-status-plus.md", doc(last + [block("ASI10") + "+ status: confirmed\n"]), {"T07"}),
        ("second-status-numbered.md", doc(last + [block("ASI10") + "1. status: confirmed\n"]), {"T07"}),
        ("second-status-bold.md", doc(last + [block("ASI10") + "- **status**: confirmed\n"]), {"T07"}),
        ("second-status-bold-colon-inside.md", doc(last + [block("ASI10") + "- **Status:** confirmed\n"]), {"T07"}),
        ("second-status-quote.md", doc(last + [block("ASI10") + "> - status: confirmed\n"]), {"T07"}),
        ("second-status-under-subheading.md", doc(last + [block("ASI10") + "#### notes\n- status: confirmed\n"]), {"T07"}),
        ("status-line-not-a-field.md", doc(last + [block("ASI10") + "- status = confirmed\n"]), {"T04"}),
        ("status-key-variant.md", doc(last + [block("ASI10") + "- row status: confirmed\n"]), {"T04"}),
        ("only-status-capital-confirmed.md",
         doc(last + [block("ASI10").replace("- status: hypothesis", "- Status: confirmed")]), {"T04"}),
        ("capital-fields-are-fine.md", doc(last + [block("ASI10").replace("- applies:", "- Applies:")]), set()),
        ("evidence-mentions-status-is-fine.md",
         doc(last + [block("ASI10", confirm="the status page shows the agent acting alone")]), set()),
        # the shared strict reader, and hidden text never counts toward a pass
        ("zero-width.md", doc(last + [block("ASI10").replace("hypothesis", "hypo" + chr(0x200B) + "thesis")]), {"T00"}),
        ("block-hidden-in-comment.md", doc([b for b in good if "ASI03" not in b] + ["<!--\n" + block("ASI03") + "-->\n"]), {"T01"}),
        ("scope-ref-only-in-fence.md", doc(good, scope="") + "\n```\nscope_ref: SCOPE-2020-01-01-test-example-com\n```\n", {"T05"}),
        ("scope-ref-duplicate.md", doc(good, scope="scope_ref: SCOPE-A\nscope_ref: SCOPE-B\n"), {"T05"}),
        ("scope-ref-null.md", doc(good, scope="scope_ref: null\n"), {"T05"}),
    ]
    wrong = 0
    try:
        try:
            code = main(["--no-such-option"])
        except BaseException as e:  # noqa: BLE001 - the old main() took no arguments
            code = f"crash {e.__class__.__name__}"
        ok = code == 2
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test unknown-option: expected exit 2, got {code}")
        for name, text, expect in cases:
            f = tmp / name
            f.write_text(text, encoding="utf-8")
            try:
                got = {cid for level, cid, _ in findings(f) if level == "FAIL"}
            except Exception as e:  # a crash is a wrong case, never a pass
                got = {f"crash {e.__class__.__name__}"}
            ok = got == expect
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {len(cases) + 1} cases, {wrong} wrong")
    return wrong


def main(args):
    """-> exit code. --self-test alone, -h or --help alone, or threat-model paths. Any other option exits 2."""
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if args == ["--self-test"]:
        return min(self_test(), 100)
    if not args or any(a.startswith("-") and a != "-" for a in args):
        print("usage: asi_coverage_check.py THREAT-MODEL.md [THREAT-MODEL.md ...] | --self-test | --help", file=sys.stderr)
        return 2
    return min(run(args), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
