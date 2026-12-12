#!/usr/bin/env python3
"""Shared helpers for the pack tools: front matter, sections, discovery, hashing.

Standard library only. Imported by validate.py, index.py and pin_check.py, which add this
folder to sys.path themselves because they run under `python3 -I`. An imported module, not a
command: it has no --self-test of its own (a recorded exception in _meta/schema.md, section 4).
validate.py --self-test exercises it: links with titles, every list marker, quoted values with a
trailing comment, the skill shelves.

The front matter parser accepts a strict YAML subset on purpose: scalars, quoted strings,
inline lists, block lists, block scalars (> and |) and one level of nested map. Anything else
is an error, which keeps every file readable by any Agent Skills client.
"""
import hashlib
import json
import re
from pathlib import Path

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
KEY = re.compile(r"^([A-Za-z_][\w-]*):(.*)$")
H2 = re.compile(r"^##\s+(.+?)\s*#*\s*$")
# An inline link: [text](target) or [text](target "title"), the title in "", '' or (). Group 1 is the target.
LINK = re.compile(r"\[[^\]]*\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
TICK = re.compile(r"`([^`]+)`")
# A list item: -, *, + or 1. / 1) after any indent or blockquote marks.
BULLET = re.compile(r"^\s*(?:>\s*)*(?:[-*+]|[0-9]{1,9}[.)])\s", re.A)
QUOTED = re.compile(r"^(\"(?:[^\"\\]|\\.)*\"|'(?:[^']|'')*')\s*(?:#.*)?$")


class FrontMatterError(ValueError):
    pass


def split_front_matter(text):
    """-> (front matter text or None, body text)."""
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        return None, text
    lines = text.splitlines()
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:]) + "\n"
    raise FrontMatterError("front matter opens with --- but never closes")


def _scalar(v):
    """A quoted value loses its quotes, also when a ` # comment` follows them; a plain value loses the comment."""
    v = v.strip()
    m = QUOTED.match(v)
    if m:
        q = m.group(1)
        if q[0] == '"':
            try:
                return json.loads(q)
            except ValueError:
                return q[1:-1]
        return q[1:-1].replace("''", "'")
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def _inline_list(v):
    v = v.strip()
    if not v.endswith("]"):
        raise FrontMatterError("inline list is not closed on its own line")
    inner = v[1:-1].strip()
    return [_scalar(x) for x in re.split(r",\s*", inner)] if inner else []


def _value(v):
    v = v.strip()
    return _inline_list(v) if v.startswith("[") else _scalar(v)


def parse_front_matter(fm):
    """Parse the supported YAML subset into a dict. Raises FrontMatterError on anything else."""
    out, lines, i = {}, fm.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if "\t" in line:
            raise FrontMatterError(f"tab character on line {i + 1}")
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0] == " ":
            raise FrontMatterError(f"unexpected indentation on line {i + 1}: {line.strip()[:40]}")
        m = KEY.match(line)
        if not m:
            raise FrontMatterError(f"not a key on line {i + 1}: {line[:40]}")
        key, rest = m.group(1), m.group(2).strip()
        if key in out:
            raise FrontMatterError(f"duplicate key: {key}")
        block = []
        j = i + 1
        # A block is the indented lines that follow, or, for a key with no value, list items
        # written at column 0 (the style the scope gate's role files use).
        while j < len(lines) and (not lines[j].strip() or lines[j][0] == " "
                                  or (not rest and lines[j].startswith("- "))):
            block.append(lines[j])
            j += 1
        while block and not block[-1].strip():
            block.pop()
        if rest in (">", "|", ">-", "|-", ">+", "|+"):
            texts = [b.strip() for b in block]
            if rest[0] == ">":
                out[key] = re.sub(r" *\n *", "\n", " ".join(t if t else "\n" for t in texts)).strip()
            else:
                out[key] = "\n".join(texts).strip()
        elif rest:
            if any(b.strip() for b in block):
                raise FrontMatterError(f"key {key} has a value and an indented block")
            out[key] = _value(rest)
        else:
            body = [b for b in block if b.strip() and not b.lstrip().startswith("#")]
            if not body:
                out[key] = ""
            elif all(b.lstrip().startswith("- ") or b.strip() == "-" for b in body):
                out[key] = [_scalar(b.lstrip()[1:]) for b in body]
            else:
                sub = {}
                for b in body:
                    sm = KEY.match(b.strip())
                    if not sm:
                        raise FrontMatterError(f"under {key}: not a key: {b.strip()[:40]}")
                    if sm.group(1) in sub:
                        raise FrontMatterError(f"under {key}: duplicate key {sm.group(1)}")
                    if not sm.group(2).strip():
                        raise FrontMatterError(f"under {key}: {sm.group(1)} nests deeper than one level")
                    sub[sm.group(1)] = _value(sm.group(2))
                out[key] = sub
        i = j
    return out


def read_doc(path):
    """-> (front matter dict or None, body text, error string or None)."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    try:
        fm, body = split_front_matter(text)
        return (parse_front_matter(fm) if fm is not None else None), body, None
    except FrontMatterError as e:
        return None, text, str(e)


def outside_fences(body):
    fence = None
    for line in body.splitlines():
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            mark = s[:3]
            fence = None if fence == mark else (fence or mark)
            continue
        if fence is None:
            yield line


def first_heading(body):
    for line in body.splitlines():
        if line.strip():
            return line.strip()
    return ""


def sections(body):
    """-> {lower-cased H2 title: section text}, in file order."""
    out, cur = {}, None
    for line in outside_fences(body):
        m = H2.match(line)
        if m:
            cur = m.group(1).strip().lower()
            out.setdefault(cur, [])
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def links(text):
    out = []
    for line in outside_fences(text):
        for m in LINK.finditer(line):
            t = m.group(1)
            out.append(t[1:-1] if t.startswith("<") else t)
    return out


def is_bullet(line):
    """True for a list item written with -, *, +, 1. or 1), also inside a blockquote."""
    return BULLET.match(line) is not None


def bullet_ticks(text):
    """Backticked strings found in list items (every marker is_bullet reads)."""
    out = []
    for line in text.splitlines():
        if is_bullet(line):
            out += TICK.findall(line)
    return out


def est_tokens(text):
    return (len(text) + 3) // 4


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def as_list(v):
    """A front matter value that may be a list or a comma-separated string."""
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    if isinstance(v, str):
        return [x.strip() for x in v.split(",") if x.strip()]
    return []


def bot_dirs(root):
    d = Path(root) / "bots"
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.is_dir() and p.name[0] not in "._")


def skill_shelves(root):
    """-> [(shelf folder, owner)] for every skill shelf the plugin manifest registers: _shared/skills
    and each bots/<slug>/skills. Claude Code loads every folder on these, whatever its name."""
    out = []
    shared = Path(root) / "_shared" / "skills"
    if shared.is_dir():
        out.append((shared, "shared"))
    for b in bot_dirs(root):
        if (b / "skills").is_dir():
            out.append((b / "skills", b.name))
    return out


def skill_dirs(root):
    """-> [(skill folder, owner)] where owner is 'shared' or a bot slug. Folders whose names start with
    `.` or `_` are left out here; validate.py FAILs them (S02) through skill_shelves."""
    out = []
    shared = Path(root) / "_shared" / "skills"
    if shared.is_dir():
        out += [(p, "shared") for p in sorted(shared.iterdir()) if p.is_dir() and p.name[0] not in "._"]
    for b in bot_dirs(root):
        s = b / "skills"
        if s.is_dir():
            out += [(p, b.name) for p in sorted(s.iterdir()) if p.is_dir() and p.name[0] not in "._"]
    return out


def eval_dirs(root):
    d = Path(root) / "evals"
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.is_dir() and p.name not in ("results", "mocks") and p.name[0] not in "._")
