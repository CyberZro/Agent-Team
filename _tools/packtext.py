#!/usr/bin/env python3
"""The one strict text reader that every gate lint shares. PROPOSED, 2026-12-10.

    python3 -I -B _tools/packtext.py --self-test
    python3 -I -B _tools/packtext.py --check [ROOT]

Why it exists: the 2026-12-09 re-verification found the gate lints each had their own loose
line parser, and the same tricks got past most of them: a value continued on an indented line,
`key : value`, a duplicate key, a line break other than \\n (U+2028, U+0085, a vertical tab),
zero-width and bidi characters, look-alike letters from another script, non-ASCII digits,
list items written with `+` or `1.`, a bold key, or text hidden in an HTML comment.

How it is shared: a skill folder must work on its own once it is copied to the live flat
shelf, so a skill script cannot import from `_tools/`. Each script that needs this code holds a
byte-for-byte copy of the block between the two marker lines below. Never edit a copy: edit
the block here, then copy it again. `--check` FAILs every copy that differs from this one, and
every begin marker with no end marker.

What the block gives a script:
  pt_read(path)            -> (text, error). Strict UTF-8; one leading BOM dropped; CRLF made LF.
                              An error for any hidden character (controls, format characters
                              such as zero-width and bidi marks, line or paragraph separators,
                              variation selectors, private use, unassigned code points), and for
                              a word that mixes Latin with another script or with non-ASCII digits.
  pt_front_matter(text)    -> (dict, body_start, error). The artifact_lint A01 rules made strict:
                              opens with `---` on line 1; `key: value` lines only (a space after
                              the colon); indented lines fold into the key above, as YAML folds a
                              plain scalar; a duplicate key, also one that differs only in case,
                              is an error; `key : value` is an error; comments are skipped.
  pt_scalar(value)         -> the value with matching quotes removed and a trailing ` # comment`
                              dropped, also after a quoted value.
  pt_md_kv(line)           -> (key, value) or None for a body line such as `- **Status:** open`,
                              `> 1. status: open` or `+ Contact: x`. The key comes back lower case
                              with spaces and hyphens made `_`.
  pt_md_item(line)         -> (indent, marker or None, rest): the list structure of a body line.
  pt_strip_comments(text)  -> the text with every <!-- --> span blanked, line count kept, so text
                              a reader cannot see never counts toward a pass.
  pt_fold(text)            -> NFKC, case-folded, every dash a hyphen, spaces collapsed: for
                              matching words such as "client-ready" in prose.
  pt_date(text)            -> a real date from an ASCII YYYY-MM-DD, else None.
  PT_HOOD_ID               a Hood message id (t45u, t3s2), ASCII digits only; never pt12u.
  PT_PENDING               the pending signoff forms new work carries, anchored.
  PT_HOOD_SIGNED           the one non-pending signoff shape a lint accepts, and only as a WARN:
                              `countersigned by Hank Hood, t45u` (also `signed`/`approved by Hood`).

Limits: the mixed-script rule catches a Latin word with one look-alike letter in it. A word
spelled wholly in another script is not caught: a person still reads every gate document.

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess, no
eval; read-only; one line per finding `PASS|WARN|FAIL <check-id> <file>: <detail>`; exit code =
FAIL count, capped at 100. Unknown options exit 2.
"""
import sys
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

BEGIN = "# >>> packtext v1 >>>"
END = "# <<< packtext v1 <<<"
SKIP_DIRS = {"__pycache__", ".git", "_library"}


def canonical_block():
    src = Path(__file__).read_text(encoding="utf-8").split("\n")
    b = next(i for i, l in enumerate(src) if l.startswith(BEGIN))
    e = next(i for i, l in enumerate(src) if l == END)
    return "\n".join(src[b:e + 1])


def copies(root):
    """-> list of (path, block text or None when the end marker is missing)."""
    out = []
    me = Path(__file__).resolve()
    for p in sorted(Path(root).rglob("*.py")):
        if any(part in SKIP_DIRS for part in p.parts) or p.resolve() == me or p.is_symlink():
            continue
        try:
            lines = p.read_text(encoding="utf-8").split("\n")
        except (OSError, UnicodeDecodeError):
            continue
        starts = [i for i, l in enumerate(lines) if l.startswith(BEGIN)]
        for b in starts:
            e = next((i for i in range(b, len(lines)) if lines[i] == END), None)
            out.append((p, None if e is None else "\n".join(lines[b:e + 1])))
    return out


def check(root):
    canon = canonical_block()
    found = copies(root)
    fails = 0
    for p, block in found:
        rel = p.relative_to(root) if p.is_relative_to(root) else p
        if block is None:
            print(f"FAIL PT01 {rel}: packtext begin marker with no end marker")
            fails += 1
        elif block != canon:
            print(f"FAIL PT01 {rel}: packtext block differs from _tools/packtext.py; copy it again")
            fails += 1
        else:
            print(f"PASS PT01 {rel}: packtext block is identical")
    print(f"{len(found)} packtext copies checked; {fails} FAIL")
    return fails


def self_test():
    import tempfile
    cases = []

    def case(name, got, want):
        cases.append((name, got == want, got, want))

    case("hood id plain", bool(PT_HOOD_ID.search("approved in t45u")), True)
    case("hood id s-form", bool(PT_HOOD_ID.search("t3s2")), True)
    case("hood id parent reminder", bool(PT_HOOD_ID.search("pt12u")), False)
    case("hood id arabic-indic digits", bool(PT_HOOD_ID.search("t" + chr(0x0669) * 2 + "u")), False)
    case("hood id followed by letter", bool(PT_HOOD_ID.search("t45uX")), False)
    case("pending exact", bool(PT_PENDING.match("pending Hank Hood")), True)
    case("pending countersign", bool(PT_PENDING.match("pending Hood countersign.")), True)
    case("pending not anchored", bool(PT_PENDING.match("no longer pending Hank Hood")), False)
    case("signed shape", bool(PT_HOOD_SIGNED.match("countersigned by Hank Hood, t45u")), True)
    case("signed by hank hill", bool(PT_HOOD_SIGNED.match("approved by Hank Hill, t45u")), False)
    case("signed with extra text", bool(PT_HOOD_SIGNED.match("countersigned by Hood t45u and Hank")), False)

    fm = "---\nid: X\nsignoff: pending Hank Hood\n  and approved by Hank\n---\nbody\n"
    d, start, err = pt_front_matter(fm)
    case("fold continuation", d["signoff"], "pending Hank Hood and approved by Hank")
    case("body start", start, 5)
    case("spaced key", pt_front_matter("---\nsignoff : approved\n---\n")[2] is not None, True)
    case("quoted key", pt_front_matter("---\n\"signoff\": approved\n---\n")[2] is not None, True)
    case("duplicate key", pt_front_matter("---\na: 1\na: 2\n---\n")[2] is not None, True)
    case("case duplicate key", pt_front_matter("---\nsignoff: x\nSignoff: y\n---\n")[2] is not None, True)
    case("no space after colon", pt_front_matter("---\nsignoff:approved\n---\n")[2] is not None, True)
    case("empty value ok", pt_front_matter("---\nsupersedes:\n---\n")[0], {"supersedes": ""})
    case("not at line 1", pt_front_matter("\n---\na: 1\n---\n")[2] is not None, True)
    case("never closes", pt_front_matter("---\na: 1\n")[2] is not None, True)
    case("quoted then comment", pt_scalar("\"pending Hank Hood\"  # note"), "pending Hank Hood")
    case("single quote escape", pt_scalar("'it''s'"), "it's")
    case("plain comment", pt_scalar("pending Hank Hood # approved"), "pending Hank Hood")
    case("hash without space kept", pt_scalar("a#b"), "a#b")
    case("block indicator", pt_scalar(">-"), "")

    case("md plain", pt_md_kv("- status: open"), ("status", "open"))
    case("md plus", pt_md_kv("+ contact: a"), ("contact", "a"))
    case("md numbered", pt_md_kv("1. contact: a"), ("contact", "a"))
    case("md bold key", pt_md_kv("- **Status:** open"), ("status", "open"))
    case("md bold key colon after", pt_md_kv("- **Status**: open"), ("status", "open"))
    case("md quote", pt_md_kv("> - Path: /x"), ("path", "/x"))
    case("md checkbox", pt_md_kv("- [x] status: done"), ("status", "done"))
    case("md bold value", pt_md_kv("- Status: **confirmed**"), ("status", "confirmed"))
    case("md spaced key", pt_md_kv("- Hood id: t45u"), ("hood_id", "t45u"))
    case("md no kv", pt_md_kv("- just text, no key"), None)
    case("md url not kv", pt_md_kv("see https://example.com"), None)
    case("md item indent", pt_md_item("    + x")[:2], (4, "+"))
    case("md item none", pt_md_item("plain")[1], None)

    case("strip comment", pt_strip_comments("a<!-- x\ny -->b\nc"), "a\nb\nc")
    case("strip unclosed", pt_strip_comments("a\n<!-- x\ny"), "a\n\n")
    case("fold dashes", pt_fold("Client" + chr(0x2011) + "READY"), "client-ready")
    case("fold fullwidth", pt_fold(chr(0xFF41) + "pproved"), "approved")
    case("date real", pt_date("2026-02-28") is not None, True)
    case("date impossible", pt_date("2026-02-30"), None)
    case("date fullwidth", pt_date(chr(0xFF12) + "026-01-01"), None)
    case("date trailing newline", pt_date("2026-01-01\n") is not None, True)

    tmp = Path(tempfile.mkdtemp(prefix="packtext-selftest-"))
    try:
        def read(name, data):
            p = tmp / name
            p.write_bytes(data)
            return pt_read(p)

        case("read plain", read("a.md", b"---\na: 1\n---\n")[1], None)
        case("read bom", read("b.md", chr(0xFEFF).encode() + b"x\n")[0], "x\n")
        case("read crlf", read("c.md", b"a\r\nb\r\n")[0], "a\nb\n")
        case("read lone cr", read("d.md", b"a\rb")[1] is not None, True)
        for cp in (0x2028, 0x2029, 0x85, 0x0B, 0x0C, 0x200B, 0x00AD, 0x202E, 0x2066, 0xFE0F,
                   0xE0041, 0x206A, 0xFFF9, 0x1D173, 0x3164, 0xE000):
            case(f"read hidden U+{cp:04X}", read(f"h{cp}.md", ("a" + chr(cp) + "b").encode())[1] is not None, True)
        case("read not utf8", read("e.md", b"\xff\xfe")[1] is not None, True)
        case("read cyrillic homoglyph", read("f.md", ("Ho" + chr(0x043E) + "d").encode())[1] is not None, True)
        case("read greek homoglyph", read("g.md", ("H" + chr(0x03BF) + "od").encode())[1] is not None, True)
        case("read fullwidth in latin", read("i.md", ("Ho" + chr(0xFF4F) + "d").encode())[1] is not None, True)
        case("read non-ascii digit in id", read("j.md", ("t" + chr(0x0669) + "9u").encode())[1] is not None, True)
        case("read accented latin ok", read("k.md", ("na" + chr(0x00EF) + "ve caf" + chr(0x00E9)).encode())[1], None)
        case("read whole cyrillic word ok", read("l.md", ("x " + chr(0x0434) + chr(0x0430)).encode())[1], None)
        case("read tab ok", read("m.md", b"a\tb\n")[1], None)

        root = tmp / "tree"
        (root / "s").mkdir(parents=True)
        block = canonical_block()
        (root / "s" / "good.py").write_text("x = 1\n" + block + "\ny = 2\n", encoding="utf-8")
        (root / "s" / "bad.py").write_text(block.replace("t[0-9]+", "t[0-9]*", 1) + "\n", encoding="utf-8")
        (root / "s" / "open.py").write_text(BEGIN + " x\nz = 1\n", encoding="utf-8")
        (root / "s" / "none.py").write_text("print(1)\n", encoding="utf-8")
        got = {p.name: (b == block) if b is not None else None for p, b in copies(root)}
        case("copies found", got, {"bad.py": False, "good.py": True, "open.py": None})
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    wrong = [c for c in cases if not c[1]]
    for name, _, got, want in wrong:
        print(f"WRONG {name}: got {got!r}, want {want!r}")
    print(f"self-test: {len(cases)} cases, {len(wrong)} wrong")
    return min(len(wrong), 100)


def main(argv):
    opts = [a for a in argv if a.startswith("-")]
    args = [a for a in argv if not a.startswith("-")]
    unknown = [o for o in opts if o not in ("--self-test", "--check")]
    if unknown or len(opts) != 1 or len(args) > 1 or ("--self-test" in opts and args):
        print("usage: packtext.py --self-test | --check [ROOT]", file=sys.stderr)
        return 2
    if opts[0] == "--self-test":
        return self_test()
    root = Path(args[0]) if args else Path(__file__).resolve().parent.parent
    if not root.is_dir():
        print(f"FAIL PT00 {root}: not a folder")
        return 1
    return min(check(root.resolve()), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
