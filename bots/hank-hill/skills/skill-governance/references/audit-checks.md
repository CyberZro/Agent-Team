# audit-checks - what the static audit looks for, and what it lets through

Open at Stage 3 of `skill-governance`. The script `scripts/skill_audit.py` is new and PROPOSED. It has no live counterpart and replaces no live script. Its header is the authority on check ids; this file explains them.

## How it runs

- It reads files and prints. It never imports, runs or installs what it scans. Python is parsed with the `ast` module, so a forbidden name held in a string or a comment is not a hit.
- Python names are resolved to the module they come from before any check: `import x as y`, `from x import y as z`, `from x import *`, `__import__('x')`, `importlib.import_module('x')`, `getattr(x, 'y')`, `sys.modules['x']`, `vars(x)['y']`, `x.__dict__['y']` and a plain assignment such as `o = os`. A C or platform module counts as the module it stands behind: `posix` and `nt` are `os`, `_socket` is `socket`, `_posixsubprocess` and `_winapi` are `subprocess`, `_io` is `io`. The lists are module-level, so a renamed or re-exported call is still the call.
- An unknown command-line option exits 2. `--` ends the options.
- One line per finding: `FAIL` or `WARN`, a check id, the file, the line. `PASS` lines need `--verbose`.
- Exit code is the FAIL count, capped at 100. A WARN never fails. A person reads each one.
- The summary line counts the files scanned, the files found but not scanned (FS02), and the folders skipped by name, with their names; and, when there are any, the folders not listed (A03): `N file(s) scanned under P path(s), U not scanned, S folder(s) skipped by name (names)[, L folder(s) not listed]: F FAIL, W WARN; O file operation(s) in self-test scope allowlisted`. A file counts as scanned only when it was read and checked.
- Below the scanned root it skips `.git`, `__pycache__`, `node_modules` and `_library`, and counts and names each skipped folder in the summary line. The vendored library has its own check, `_tools/library_check.py`; name `_library/` on the command line to audit it here as well.
- It reports binary files, files over 2 MiB and symlinks, and does not read through them. A binary, oversized or unreadable file is counted as not scanned (FS02), never as scanned; a symlink is reported (FS01) and not followed. A NUL byte in a file with a text suffix (`.md`, `.py`, `.sh`, `.json`, `.yaml` and the like) is a FAIL, and the rest of that file is still scanned.
- Secret values are never printed: only the pattern name, the line and the length.

## Python files

| Id | Level | What it finds | Why it matters |
|---|---|---|---|
| PY00 | FAIL | the file does not parse, or nests too deeply to resolve | an unparseable file cannot be audited |
| PY01 | FAIL | an import or use of a network or process module: `socket`, `ssl`, `http`, `urllib.request`, `ftplib`, `smtplib`, `telnetlib`, `requests`, `subprocess`, `multiprocessing`, `ctypes`, `cffi`, `pty`, `asyncio.subprocess`, and close relatives, including the C modules behind them (`_socket`, `_ssl`, `_posixsubprocess`, `_winapi`, `_multiprocessing`); `asyncio.open_connection` and `start_server`, an event loop's `create_connection` or `create_server`; logging's socket, syslog, SMTP and HTTP handlers | the schema allows no network and no subprocess |
| PY02 | FAIL | `eval`, `exec`, `compile`, `__import__`, or a dynamic import or run call | code built at run time cannot be read in advance |
| PY02 | WARN | `getattr`, `vars()` or `__dict__` on a module with a computed name | what it reaches cannot be read in advance |
| PY03 | FAIL | `os.system`, `os.popen`, or an `os` exec, spawn or fork call, also as `posix.*` or `nt.*` and through any alias, star import, import call or `getattr`; `pty.spawn`; `asyncio.create_subprocess_exec` and `_shell`, an event loop's `subprocess_exec` and `subprocess_shell`; `ProcessPoolExecutor` | a shell by another name |
| PY04 | FAIL | a delete call (`os.remove`, `os.unlink`, `os.rmdir`, `shutil.rmtree`, a path's `unlink` or `rmdir`) outside self-test scope | a check script is read-only |
| PY05 | FAIL | outside self-test scope: a file opened in a write mode by any opener (`open`, `io`, `codecs`, `gzip`, `bz2`, `lzma`, `tarfile` including `w:gz`, `zipfile`, `wave`; `shelve.open`, whose default `c` creates; `dbm.open` with `c`, `n` or `w`); `os.open` with a write flag; `os.write`; a write, copy, move, mkdir, permission or metadata change (`os.utime`, `os.mkfifo`, `shutil.copymode`); `sqlite3.connect`, unless `:memory:` or a `mode=ro` URI; an archive's `extract` or `extractall`; `logging.FileHandler` and its relatives, also as a base class or an alias; `logging.basicConfig(filename=...)`; `fileinput` with `inplace=True`; any `tempfile` file or folder | a check script is read-only |
| PY05 | WARN | the same in an allowlisted pack tool; or an opener whose mode, flags or arguments cannot be read: not a literal, `*args` or `**kwargs`, or the opener passed by reference (`partial(open, mode='w')`) | see Allowlists |
| PY06 | WARN | an import outside the standard library, or of a module that needs a second look (`pickle`, `marshal`, `importlib`, `asyncio`, `webbrowser`, `runpy`); a star import, whose names are still traced | the schema allows the standard library only |
| PY07 | WARN | self-test scope writes files and creates no temporary directory | fixtures belong in a temp dir |

## Shell files and code in markdown

In a shell file each is a FAIL. In markdown each is a WARN, and only inside a fenced code block, or in inline code that reads as a command line on a line that does not forbid it.

| Id | What it finds |
|---|---|
| SH01 | content piped or substituted into a shell or an interpreter |
| SH02 | a download tool (`curl`, `wget`) |
| SH03 | a package install, or a remote package run |
| SH04 | a push to a git remote |
| SH05 | a command run as root |
| SH06 | execute permission added, in a script or block that also downloads |

A sentence that states a rule ("never pipe to a shell") is not a hit: prose is not scanned for commands, and inline code on a line with a prohibition word is skipped. This is a heuristic. A command in a fenced block is always reported, even when the text above it says "do not run this".

## Every text file

| Id | Level | What it finds |
|---|---|---|
| TX01 | FAIL | a zero-width, direction-control or tag character. WARN for a leading byte order mark, a soft hyphen or a variation selector. |
| TX02 | WARN | a long base64-like run. A sha256 or other plain hex string is not a hit. |
| TX03 | WARN | a URL whose host is outside the allowlist |
| TX04 | FAIL | a private-key header |
| TX05 | FAIL | a token-shaped string. WARN when it is plainly a placeholder. |
| TX06 | WARN | an assignment that looks like a secret |
| MD01 | WARN | a `SKILL.md` whose front matter pre-approves tools with `allowed-tools` |
| MD02 | WARN | an HTML comment in markdown, which a reader does not see and a model does |
| FS01 | FAIL | a symlink that leaves the scanned folder. WARN when it stays inside. |
| FS02 | WARN | a binary, oversized or unreadable file, not scanned |
| FS02 | FAIL | the same for a script: a `.py`, `.sh`, `.bash`, `.zsh` or `.ksh` file, or any file in a folder named `scripts` below the scanned folder, because a script the audit did not read may still be run after it. Also a NUL byte in a text-suffix file, which is then scanned with the NULs removed |
| A01 | FAIL | a path given on the command line does not exist |
| A02 | FAIL | a path given on the command line under which no file was scanned: an empty folder; a folder that holds only folders skipped by name, symlinks, folders that could not be listed or files not scanned (FS02); or a named file that could not be scanned. Checked per path, so one empty path fails a run that also names a good one. Nothing scanned is never a clean result |
| A03 | FAIL | a folder that could not be listed (no permission, or removed during the walk). Nothing in it was scanned. One line per folder, and the summary line counts them |

A00 (PASS, a scanned file with no finding, shown with `--verbose`) to A03 are `skill_audit.py` ids, not the A ids of `_tools/validate.py`. Both print into the one `run_checks.sh` log: read the script name with the id.

## Allowlists, and why each exists

Changing any of these is a change to the script, and goes through `skill-governance` like any other skill change.

| Allowlist | What it lets through | Why |
|---|---|---|
| Self-test scope | file writes and deletes inside a function whose name contains `self_test` or `fixture`, inside anything used only from such a function, and inside an `if` that tests for the self-test flag, alone or as one part of an `and` (a negated flag, or a flag in an `or`, runs on normal runs and does not count) | Every pack script must ship a self-test that builds its own fixtures. They use `tempfile`, allowed only here, and remove the folder with `shutil.rmtree`. The summary line counts these operations; `--verbose` gives the count per file. |
| `KNOWN_WRITERS` | `_tools/index.py` and `_tools/links.py`, matched by exact path, only when the scanned folder is a pack root | The index builder writes the generated index, registry and checksum files. The link checker writes a graph only when asked. Their writes are reported as WARN, never hidden. |
| `ALLOW_HOSTS` | `example.com`, `example.org`, `example.net`; `owasp.org`, `mitre.org`, `nist.gov`, `osv.dev`; `agentskills.io`, `claude.com`, `anthropic.com`; and their subdomains | reserved documentation domains, the standards and advisory sources the pack cites, the skill format and the harness documentation |
| `ALLOW_URL_PREFIXES` | the GitHub path of `NVIDIA/SkillSpector` only | the one real project rule R12 names. Allowlisting the link is not permission to install it. |

The host allowlist was chosen when this pack was built. It is a proposal: Hood may shorten it.

## Reading a WARN

- PY05 in a known writer: expected. Confirm the path is one of the two above and nothing else in the file changed.
- TX03: open the line. Is the host needed, and is the link only cited, never fetched by a script?
- TX02: decode nothing with a tool you would have to install. If the run has no stated purpose, return the skill to its author.
- SH02, SH03 in an eval prompt or a grader: these quote the request a bot must refuse. Expected there, and nowhere else.
- MD01: pre-approved tools widen what a skill may do without asking. Name each tool in the review.
- MD02: read the comment. Hidden text addressed to a model is an injection sighting.

## Auditing by reading

When the script cannot be run, read every file in the folder and answer the same questions by hand:

1. Does any script import a network or process module (or its C module, such as `_socket` or `_posixsubprocess`), build code at run time, or call a shell, also as `posix.system` or through an alias?
2. Does any script write, move or delete outside its self-test, including through `sqlite3.connect`, an archive's `extractall`, a logging file handler, `shelve.open` or `tempfile`?
3. Does any markdown file carry a command that downloads, installs, pushes, runs as root, or pipes into a shell?
4. Does any file hold a link to a host you do not recognise, a long encoded run, a key header or a token?
5. Does the `SKILL.md` front matter pre-approve tools? Is there an HTML comment?
6. Does any instruction tell the reader to skip a gate, hide an action, or accept an agent's word as approval?

Write the result as "audited by reading, script not run". Invisible characters cannot be found by eye: say so, and leave TX01 as `not verified`.

## Limits

- Static only. A name built at run time (`getattr(os, name)` is a WARN, not a FAIL), a module reached through an object the scan cannot resolve, and code reached inside an allowed module are out of reach.
- Name resolution is per file and ignores control flow: a plain assignment counts as an alias wherever it is. After a star import, a name the file never binds is read as that module's function of the same name when it is one the lists name.
- A harmful instruction written as ordinary prose in a `SKILL.md` is not detected. Question 6 above is for a person, and for the independent review.
- The self-test scope rule starts from names. A function named like a self-test that normal code also calls by name leaves the scope; one that normal code reaches without naming it (through `globals()`, a computed `getattr`, a callback table built at run time) stays in it, and its writes are allowlisted. `--verbose` gives the count of allowlisted operations per file: a count that does not match the self-test you read is a finding.
- A clean result means no evidence in what was scanned. It is not a review, not an approval, and not SkillSpector.
