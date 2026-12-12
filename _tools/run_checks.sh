#!/bin/sh
# Run every check the pack has. Writes nothing in the pack, installs nothing, uses no network:
# every step runs python3 -I -B (no __pycache__), and self-tests write only in temporary folders
# they remove.
#
#     sh _tools/run_checks.sh
#
# Steps: structure (validate.py), links (links_check.py, which runs the vendored links.py
# unchanged; _library/ keeps upstream links as they are), generated files fresh (index.py
# --check), the third-party library against its lock (library_check.py; the intake is paused and
# no _library/ ships, so WARN L00 is expected), every copy of the shared strict reader block
# identical to the canonical one (packtext.py --check), the tool catalog (catalog_check.py), the
# --self-test of each pack tool named below and of every script under a scripts/ folder in
# _shared, bots and _templates (nested ones included), the same tools and scripts refusing an
# unknown option with exit 2, the skill safety audit, the framework-id lint, the live pin check
# (every pin reads ABSENT off the box).
# A check step passes when its script exits 0. A self-test step passes only when the script exits
# 0 AND its last output line is `self-test: N cases, 0 wrong` with N > 0: a script that ignores
# --self-test, or prints nothing, and exits 0 is not a tested script.
# A passing step still prints its WARN, ABSENT, STALE and DRIFT lines and its summary: a warning
# is recorded, not hidden. Exit code = number of failed steps. A step whose script is missing
# counts as failed: a check that silently did not run is not a pass.
set -u

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT" || exit 99
PY=${PYTHON:-python3}
fails=0
steps=0
warns=0
SELFTEST_LAST='^self-test: [1-9][0-9]* cases, 0 wrong$'

# step KIND NAME CMD...   KIND is `check` (passes on exit 0), `self-test` (exit 0 and the
# summary line above as the last line of output) or `usage` (passes only on exit 2: the script
# refused an unknown option as a usage error before reading anything). Every step reads stdin
# from /dev/null, so a script that waits for input fails instead of hanging the run.
step() {
  kind=$1
  name=$2
  shift 2
  steps=$((steps + 1))
  out=$("$@" 2>&1 </dev/null)
  code=$?
  why=""
  if [ "$kind" = usage ]; then
    [ "$code" -eq 2 ] || why="exit $code, not 2: an unknown option must be a usage error"
  elif [ "$code" -ne 0 ]; then
    why="exit $code"
  elif [ "$kind" = self-test ] && ! printf '%s\n' "$out" | tail -n 1 | LC_ALL=C grep -Eq "$SELFTEST_LAST"; then
    why="exit 0, but the last line is not 'self-test: N cases, 0 wrong' with N > 0"
  fi
  if [ -z "$why" ]; then
    printf 'ok    %s\n' "$name"
    shown=$(printf '%s\n' "$out" | grep -E '^(WARN|ABSENT|STALE|DRIFT) ' || true)
    if [ -n "$shown" ]; then
      printf '%s\n' "$shown" | sed 's/^/        /'
      warns=$((warns + $(printf '%s\n' "$shown" | grep -c '')))
      printf '%s\n' "$out" | grep -E '^([0-9]+ |note: )' | sed 's/^/        /'
    fi
  else
    fails=$((fails + 1))
    printf 'FAIL  %s (%s)\n' "$name" "$why"
    printf '%s\n' "$out" | tail -25 | sed 's/^/        /'
  fi
}

need() {
  if [ -f "$1" ]; then return 0; fi
  steps=$((steps + 1))
  fails=$((fails + 1))
  printf 'FAIL  %s is missing, so its check did not run\n' "$1"
  return 1
}

step check "structure            validate.py" "$PY" -I -B _tools/validate.py . --quiet
need _tools/links_check.py && \
  step check "links                links_check.py" "$PY" -I -B _tools/links_check.py . --skip results --skip _library
step check "generated files      index.py --check" "$PY" -I -B _tools/index.py . --check
step check "third-party library  library_check.py (intake paused: WARN L00 expected)" "$PY" -I -B _tools/library_check.py .
need _tools/packtext.py && \
  step check "shared reader copies packtext.py --check" "$PY" -I -B _tools/packtext.py --check .
need _tools/catalog_check.py && \
  step check "tool catalog         catalog_check.py (WARN C16 expected: claims unverified)" "$PY" -I -B _tools/catalog_check.py .

TOOLS="_tools/validate.py _tools/index.py _tools/pin_check.py _tools/library_check.py _tools/links_check.py \
_tools/packtext.py _tools/catalog_check.py"
SCRIPTS=$(find _shared bots _templates -path '*/scripts/*.py' | sort)
for s in $TOOLS; do
  need "$s" && step self-test "self-test            $s" "$PY" -I -B "$s" --self-test
done
for s in $SCRIPTS; do
  step self-test "self-test            $s" "$PY" -I -B "$s" --self-test
done
# Usage errors: an unknown option exits 2 before anything is read or written (schema.md, section 4).
for s in $TOOLS $SCRIPTS; do
  [ -f "$s" ] && step usage "usage error          $s" "$PY" -I -B "$s" --run-checks-unknown-option
done
# --self-test and -h run only alone: with any other argument they are a usage error too, so a
# misplaced `--self-test FILE` cannot pass in place of a real check (final review, 2026-12-11).
for s in $TOOLS $SCRIPTS; do
  [ -f "$s" ] && step usage "self-test alone      $s" "$PY" -I -B "$s" --self-test run-checks-extra-argument
  [ -f "$s" ] && step usage "help alone           $s" "$PY" -I -B "$s" -h run-checks-extra-argument
done

AUDIT=bots/hank-hill/skills/skill-governance/scripts/skill_audit.py
need "$AUDIT" && step check "skill safety audit   skill_audit.py" "$PY" -I -B "$AUDIT" .

FW=_shared/skills/framework-mapping/scripts/framework_lint.py
need "$FW" && step check "framework ids        framework_lint.py" "$PY" -I -B "$FW" .

# Card and candidate text is paraphrased from third-party pages: scan it as untrusted-derived text.
# A FAIL fails the run; the WARN lines are shown (3 known, descriptive: burp-suite, gtfobins, trivy).
SCAN=_shared/skills/untrusted-content-handling/scripts/injection_scan.py
need "$SCAN" && [ -d _shared/reference/tool-catalog/cards ] && step check "catalog text scan    injection_scan.py" \
  "$PY" -I -B "$SCAN" _shared/reference/tool-catalog/cards _shared/reference/tool-catalog/candidates

step check "live pins            pin_check.py" "$PY" -I -B _tools/pin_check.py

printf '%s steps, %s failed, %s WARN/ABSENT/STALE/DRIFT lines shown above\n' "$steps" "$fails" "$warns"
exit "$fails"
