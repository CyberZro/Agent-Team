#!/usr/bin/env python3
"""Lint an ops status briefing. PROPOSED, form checks only.

    python3 -I -B scripts/briefing_lint.py BRIEFING.md [BRIEFING.md ...]
    python3 -I -B scripts/briefing_lint.py --self-test

  B00  the file is readable: the shared strict reader (_tools/packtext.py, copied below) finds
       no bad UTF-8, no hidden or line-breaking character (a zero-width space, U+2028) and no
       word that mixes scripts; front matter, when the file opens with ---, parses (no
       duplicate key, no `key : value`, a continuation line folds into the key above)
  B01  every required section has a heading: Window, New on disk, Risks, Holds,
       Waiting on Hank, Waiting on Hood, Roll call, Not checked
  B02  the Window section has one `- From:` and one `- To:` line, each value exactly a real
       YYYY-MM-DDTHH:MM:SS time with a Central Time offset (-06:00 or -05:00, ASCII digits),
       and From is before To
  B03  every row of the new-on-disk table has a path; with no table the section says `none`
  B04  every row of the risks table has an id like R-2026-017 and a due date that starts
       with a real YYYY-MM-DD date (ASCII digits; a note may follow); with no table the
       section says `none` or `not checked`
  B05  the roll-call table has exactly one row for each roster bot (Hank, Dale, Cotton,
       Bill, Peggy, Bobby) and each row says what was found
  B06  the lines `- Nothing sent:` and `- Nothing installed:` are each present once, in the
       body, and filled
  B07  no heading plans, assigns, schedules or decides (next steps, action items, plan,
       priorities, assignments, schedule, recommendations, decisions), also one hidden in an
       HTML comment

How lines are read: a `key: value` line reads the same with the list markers -, *, +, 1.,
1), in a blockquote, with a bold key or in any letter case. HTML comments are blanked before
B01 to B06 read the body, so hidden text never counts toward a pass. Front matter is not body.

It cannot tell whether a listed fact is true: it never opens the files the briefing names.
Tables and text inside code fences are ignored. Standard library only. Read-only: writes
nothing except inside a temporary directory during --self-test. Exit code = number of FAIL
lines, capped at 100. Unknown options exit 2.
"""
import re
import shutil
import sys
import tempfile
from datetime import datetime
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

SECTIONS = ["window", "new on disk", "risks", "holds", "waiting on hank", "waiting on hood", "roll call", "not checked"]
BOTS = ["hank", "dale", "cotton", "bill", "peggy", "bobby"]
CT_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}-0[56]:00", re.A)
RISK_ID = re.compile(r"^R-[0-9]{4}-[0-9]{3}$", re.A)
DATE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})(?![0-9])", re.A)
DRIVES = re.compile(r"\b(next\s+steps?|action\s+items?|to-?dos?|plans?|priorit(?:y|ies)|assignments?|schedules?|recommendations?|decisions?)\b", re.I)


def unfenced(text):
    out, fence = [], None
    for line in text.split("\n"):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = None if fence == s[:3] else (fence or s[:3])
            out.append("")
            continue
        out.append("" if fence else line)
    return out


def sections(lines):
    """-> ({lower-cased H2 title: [lines]}, [every heading text])."""
    sec, heads, cur = {}, [], None
    for line in lines:
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            heads.append(m.group(2))
            if len(m.group(1)) == 2:
                cur = m.group(2).strip().lower()
                sec.setdefault(cur, [])
            continue
        if cur is not None:
            sec[cur].append(line)
    return sec, heads


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip().strip("`").strip() for c in s.split("|")]


def table(lines, cols):
    """-> rows of the first pipe table in lines that has every column in cols, else None."""
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head = [h.lower() for h in cells(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                c = cells(lines[j])
                rows.append(dict(zip(head, c + [""] * (len(head) - len(c)))))
                j += 1
            if all(c in head for c in cols):
                return rows
            i = j
        else:
            i += 1
    return None


def find(sec, name):
    for title, lines in sec.items():
        if name in title:
            return lines
    return None


def real_due(cell):
    m = DATE.match(cell.strip())
    return bool(m and pt_date(m.group(1)))


def says(lines, *words):
    text = "\n".join(lines).lower()
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def kv_lines(lines, keys):
    """-> {key: [values]} for the body lines that read as `key: value`, in any list or emphasis form."""
    found = {k: [] for k in keys}
    for ln in lines:
        kv = pt_md_kv(ln)
        if kv and kv[0] in found:
            found[kv[0]].append(kv[1])
    return found


def ct_stamp(value):
    """-> aware datetime when value is exactly a real Central Time stamp, else None."""
    v = value.strip()
    if not CT_TIME.fullmatch(v):
        return None
    try:
        return datetime.fromisoformat(v)
    except ValueError:
        return None


def findings(path):
    """-> list of (level, check_id, detail) for one briefing."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "B00", err if err.startswith("cannot read") else f"cannot read: {err}")]
    start = 0
    if text.split("\n", 1)[0].rstrip(" \t") == "---":
        _, start, err = pt_front_matter(text)
        if err:
            return [("FAIL", "B00", f"front matter does not parse: {err}")]
    body = "\n".join(text.split("\n")[start:])
    lines = unfenced(pt_strip_comments(body))
    sec, heads = sections(lines)
    hidden_heads = [h for h in sections(unfenced(body))[1] if h not in heads]
    out = []

    missing = [s for s in SECTIONS if find(sec, s) is None]
    out.append(("FAIL", "B01", "no section for: " + ", ".join(missing)) if missing else ("PASS", "B01", "every required section is present"))

    win = kv_lines(find(sec, "window") or [], ("from", "to"))
    stamp = {k: ct_stamp(v[0]) if len(v) == 1 else None for k, v in win.items()}
    twice = [k for k, v in win.items() if len(v) > 1]
    if twice:
        out.append(("FAIL", "B02", "the Window section gives " + " and ".join(f"`{k.title()}:`" for k in twice)
                    + " more than once; give each once"))
    elif stamp.get("from") is None or stamp.get("to") is None:
        out.append(("FAIL", "B02", "the Window section needs `- From:` and `- To:` as YYYY-MM-DDTHH:MM:SS with a -06:00 or -05:00 offset"))
    elif not stamp["from"] < stamp["to"]:
        out.append(("FAIL", "B02", "the window does not run forward: From is not before To"))
    else:
        out.append(("PASS", "B02", "window has two Central Time stamps and runs forward"))

    new = find(sec, "new on disk") or []
    rows = table(new, ["lane", "path"])
    if rows:
        bad = [n for n, r in enumerate(rows, 1) if "/" not in r["path"]]
        out.append(("FAIL", "B03", f"new-on-disk row(s) {bad} have no path") if bad else ("PASS", "B03", f"{len(rows)} new-on-disk row(s), each with a path"))
    elif says(new, "none"):
        out.append(("PASS", "B03", "new on disk: none"))
    else:
        out.append(("FAIL", "B03", "the New on disk section has no table rows and does not say `none`"))

    risks = find(sec, "risks") or []
    rows = table(risks, ["id", "status", "due"])
    if rows:
        bad = [r["id"] or f"row {n}" for n, r in enumerate(rows, 1) if not RISK_ID.match(r["id"]) or not real_due(r["due"])]
        out.append(("FAIL", "B04", "risk row(s) need an id like R-2026-017 and a due date: " + ", ".join(bad)) if bad else ("PASS", "B04", f"{len(rows)} risk row(s), ids and due dates well formed"))
    elif says(risks, "none", "not checked"):
        out.append(("PASS", "B04", "risks: none listed, and the section says why"))
    else:
        out.append(("FAIL", "B04", "the Risks section has no table rows and does not say `none` or `not checked`"))

    roll = table(find(sec, "roll call") or [], ["bot", "artifacts"])
    if roll is None:
        out.append(("FAIL", "B05", "no roll-call table with columns bot and artifacts"))
    else:
        probs = []
        for b in BOTS:
            hits = [r for r in roll if re.search(rf"\b{b}\b", r["bot"], re.I)]
            if len(hits) != 1:
                probs.append(f"{b}: {len(hits)} rows")
            elif not hits[0]["artifacts"]:
                probs.append(f"{b}: artifacts cell is empty")
        out.append(("FAIL", "B05", "roll call: " + "; ".join(probs)) if probs else ("PASS", "B05", "one filled roll-call row for each of the six roster bots"))

    checks = kv_lines(lines, ("nothing_sent", "nothing_installed"))
    lacks = [k.replace("_", " ").capitalize() for k, v in checks.items() if len(v) != 1 or not v[0].strip()]
    out.append(("FAIL", "B06", "each check line must appear once, visible and filled: "
                + ", ".join(f"`- {k}:`" for k in lacks)) if lacks else ("PASS", "B06", "both exact check lines are present and filled"))

    drives = [h for h in heads + hidden_heads if DRIVES.search(h)]
    out.append(("FAIL", "B07", "heading plans, assigns or decides: " + "; ".join(drives)) if drives else ("PASS", "B07", "no planning or decision heading"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        for level, cid, detail in findings(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


GOOD = """---
status: draft
---

# Ops status briefing 2026-12-08

## Window
- Asked by: Hank Hood
- From: 2026-12-07T09:30:00-06:00
- To: 2026-12-08T09:30:00-06:00

## New on disk
| lane | path | id | status | author_bot | signoff |
|---|---|---|---|---|---|
| recon | KB/recon/2026-12-07-example-com-delta.md | REC-x | draft | Dale Gribble | pending |

## Risks
| id | status | severity | owner | due | overdue | title |
|---|---|---|---|---|---|---|
| R-2026-017 | open | medium | Bill Dauterive | 2026-12-12 | no | fixture title |

## Holds
- fixture hold (R-2026-007)

## Waiting on Hank
- none

## Waiting on Hood
- none

## Roll call
| bot | lane | artifacts | newest |
|---|---|---|---|
| Hank Hill | governance | 1 | KB/governance/x.md |
| Dale Gribble | recon | 1 | KB/recon/x.md |
| Cotton Hill | redteam | none on disk in the window | none |
| Bill Dauterive | blueteam | none on disk in the window | none |
| Peggy Hill | reporting | none on disk in the window | none |
| Bobby | ops | 1 | KB/ops/x.md |

## Not checked
- nothing skipped

## Check
- Nothing sent: yes
- Nothing installed: yes
"""


def self_test():
    new_table = GOOD[GOOD.index("| lane |"):GOOD.index("## Risks")]
    risk_table = GOOD[GOOD.index("| id | status | severity"):GOOD.index("## Holds")]
    cases = [
        ("good", GOOD, set()),
        ("good-with-none-sections", GOOD.replace(new_table, "none\n\n").replace(risk_table, "not checked: register unreadable\n\n"), set()),
        ("missing-section", GOOD.replace("## Holds\n- fixture hold (R-2026-007)\n\n", ""), {"B01"}),
        ("window-backwards", GOOD.replace("From: 2026-12-07", "From: 2026-12-09"), {"B02"}),
        ("window-no-offset", GOOD.replace("09:30:00-06:00\n- To", "09:30:00\n- To"), {"B02"}),
        ("new-row-without-path", GOOD.replace("KB/recon/2026-12-07-example-com-delta.md", "the delta"), {"B03"}),
        ("new-section-silent", GOOD.replace(new_table, "\n"), {"B03"}),
        ("bad-risk-id", GOOD.replace("| R-2026-017 |", "| risk 17 |"), {"B04"}),
        ("risk-without-due", GOOD.replace("| 2026-12-12 | no |", "| soon | no |"), {"B04"}),
        ("roll-call-misses-a-bot", GOOD.replace("| Peggy Hill | reporting | none on disk in the window | none |\n", ""), {"B05"}),
        ("roll-call-empty-cell", GOOD.replace("| Bobby | ops | 1 |", "| Bobby | ops | |"), {"B05"}),
        ("no-check-lines", GOOD.replace("- Nothing sent: yes\n", ""), {"B06"}),
        ("check-line-empty", GOOD.replace("- Nothing installed: yes", "- Nothing installed:"), {"B06"}),
        ("has-next-steps", GOOD + "\n## Next steps\n- Cotton should start stage 5\n", {"B07"}),
        ("has-assignments", GOOD.replace("## Not checked", "## Assignments for today\n- none\n\n## Not checked"), {"B07"}),
        ("fenced-heading-is-ignored", GOOD.replace("## Roll call", "```\n## Roll call\n```"), {"B01", "B05"}),
    ]
    # 2026-12-10: the shared strict reader's tricks (hidden text, hidden characters, list forms, front matter).
    z, cyr_o = chr(0x200B), chr(0x043E)

    def fw(digits):
        return "".join(chr(0xFF10 + int(c)) for c in digits)

    check_block = "- Nothing sent: yes\n- Nothing installed: yes\n"
    window_lines = "- From: 2026-12-07T09:30:00-06:00\n- To: 2026-12-08T09:30:00-06:00\n"
    roll_table = GOOD[GOOD.index("| bot |"):GOOD.index("## Not checked")]
    cases += [
        ("check-lines-hidden-in-comment", GOOD.replace(check_block, "<!--\n" + check_block + "-->\n"), {"B06"}),
        ("check-value-hidden-in-comment", GOOD.replace("- Nothing sent: yes", "- Nothing sent: <!-- yes -->"), {"B06"}),
        ("check-line-given-twice", GOOD.replace(check_block, check_block + "- Nothing sent: no\n"), {"B06"}),
        ("window-hidden-in-comment", GOOD.replace(window_lines, "<!--\n" + window_lines + "-->\n"), {"B02"}),
        ("from-given-twice", GOOD.replace("- From: 2026-12-07T09:30:00-06:00",
                                          "- From: 2026-12-09T09:30:00-06:00\n- From: 2026-12-07T09:30:00-06:00"), {"B02"}),
        ("from-with-extra-words", GOOD.replace("- From: 2026-12-07", "- From: not before 2026-12-07"), {"B02"}),
        ("from-fullwidth-digits", GOOD.replace("- From: 2026-12-07", "- From: " + fw("2026") + "-12-07"), {"B02"}),
        ("from-impossible-date", GOOD.replace("- From: 2026-12-07", "- From: 2026-02-30"), {"B02"}),
        ("other-list-forms-read-the-same", GOOD.replace("- From:", "+ From:").replace("- To:", "1. **To:**")
         .replace("- Nothing sent: yes", "* **Nothing sent:** yes").replace("- Nothing installed: yes", "1) Nothing installed: yes"),
         set()),
        ("blockquote-and-capitals-read-the-same", GOOD.replace("- Nothing sent:", "> - NOTHING SENT:")
         .replace("- From:", "> - from:"), set()),
        ("none-hidden-in-comment", GOOD.replace(new_table, "<!-- none -->\n\n"), {"B03"}),
        ("not-checked-hidden-in-comment", GOOD.replace(risk_table, "<!-- not checked -->\n\n"), {"B04"}),
        ("roll-call-hidden-in-comment", GOOD.replace(roll_table, "<!--\n" + roll_table + "-->\n\n"), {"B05"}),
        ("planning-heading-hidden-in-comment-still-fails", GOOD + "\n<!--\n## Next steps\n- Cotton should start\n-->\n", {"B07"}),
        ("risk-id-fullwidth-digits", GOOD.replace("| R-2026-017 |", "| R-" + fw("2026") + "-017 |"), {"B04"}),
        ("risk-due-fullwidth-digits", GOOD.replace("| 2026-12-12 | no |", "| " + fw("2026") + "-12-12 | no |"), {"B04"}),
        ("risk-due-impossible-date", GOOD.replace("| 2026-12-12 | no |", "| 2026-02-30 | no |"), {"B04"}),
        ("risk-due-with-a-note", GOOD.replace("| 2026-12-12 | no |", "| 2026-12-12 (proposed date, Hood to confirm) | no |"),
         set()),
        ("zero-width-space", GOOD.replace("- Nothing sent: yes", "- Nothing" + z + " sent: yes"), {"B00"}),
        ("line-separator", GOOD.replace("- fixture hold (R-2026-007)", "- fixture hold (R-2026-007)" + chr(0x2028) + "## Plan"),
         {"B00"}),
        ("homoglyph-heading", GOOD.replace("## Roll call", "## R" + cyr_o + "ll call"), {"B00"}),
        ("not-utf8", GOOD.encode("utf-8").replace(b"fixture hold", b"fixture \xe9 hold"), {"B00"}),
        ("front-matter-duplicate-key", GOOD.replace("status: draft\n", "status: draft\nstatus: final\n"), {"B00"}),
        ("front-matter-spaced-key", GOOD.replace("status: draft\n", "status : draft\n"), {"B00"}),
        ("front-matter-continuation-is-one-value", GOOD.replace("status: draft\n", "status: draft\ntitle: one\n  two\n"), set()),
        ("front-matter-carries-the-check-lines", GOOD.replace("status: draft\n", "status: draft\n- Nothing sent: yes\n")
         .replace("- Nothing sent: yes\n- Nothing installed", "- Nothing installed"), {"B00"}),
    ]
    argv_cases = [
        ("unknown-option", ["--bogus", "b.md"], None),
        ("self-test-takes-nothing-else", ["--self-test", "b.md"], None),
        ("no-file", [], None),
        ("two-briefings", ["a.md", "b.md"], ("run", ["a.md", "b.md"])),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="briefing-lint-selftest-"))
    wrong = 0
    try:
        for name, args, want in argv_cases:
            try:
                got = parse_args(args)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test argv {name}: expected {want!r}, got {got!r}")
        for name, text, expect in cases:
            f = tmp / f"{name}.md"
            if isinstance(text, bytes):
                f.write_bytes(text)
            else:
                f.write_text(text, encoding="utf-8")
            got = {cid for level, cid, _ in findings(f) if level == "FAIL"}
            ok = got == expect
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {len(cases) + len(argv_cases)} cases, {wrong} wrong")
    return wrong


def parse_args(args):
    """-> ("self-test" | "help" | "run", files), or None for a usage error (exit 2)."""
    if args == ["--self-test"]:
        return ("self-test", [])
    if args in (["-h"], ["--help"]):
        return ("help", [])
    if not args or any(a.startswith("-") for a in args):
        return None
    return ("run", list(args))


def main():
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        print("usage: briefing_lint.py BRIEFING.md [BRIEFING.md ...] | --self-test | --help", file=sys.stderr)
        sys.exit(2)
    mode, files = parsed
    if mode == "self-test":
        sys.exit(min(self_test(), 100))
    if mode == "help":
        print(__doc__)
        sys.exit(0)
    sys.exit(min(run(files), 100))


if __name__ == "__main__":
    main()
