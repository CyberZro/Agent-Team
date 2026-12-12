# setup/gate-proposals - proposals to the operator of the live scope gate

One job: hold what the pack would ask the operator to teach the live scope gate. The gate (`core/cmdgate.py` in the cyberzro plugin) is authoritative and operator-only. **The pack never edits it.**

| File | Holds | Who reads it |
|---|---|---|
| [gate-table-additions.md](gate-table-additions.md) | proposals GP-01 to GP-13, each with tools, reason and status | Hood, the operator, Hank |
| [GATE-GAP.md](GATE-GAP.md) | generated map of what the gate cannot see, by visibility class | **Hank and the operator only** (PACK-54) |

This folder is not `../scope-gate-specs/`. That folder holds the eight role ceiling specs for the gate's roster (checked by `validate.py` G01 to G03) and is unchanged by these proposals.

## Process

PACK-51 in [../decisions.md](../decisions.md) asks Hood to let the pack send these proposals (GP-01 to GP-13) to the operator of the live gate. It is PROPOSED, so nothing here is applied, and the pack never edits the gate either way.

1. A row starts as `proposed`.
2. Hood decides in his own message. The operator applies the chosen rows to the live gate; the pack never does.
3. The row's status becomes `applied` with Hood's message id, or `declined`.
4. Update the affected cards' gate fields, then run `python3 -I -B _tools/index.py` and `python3 -I -B _tools/catalog_check.py`.

## Do NOT load

`GATE-GAP.md`, unless you are Hank or the operator. It is a summary of facts already on the cards, but together they make a map a hostile reader would value.

## Check

`python3 -I -B _tools/catalog_check.py` prints `0 FAIL`: every `gate_proposal` on a card names a row here, and `GATE-GAP.md` is fresh.
