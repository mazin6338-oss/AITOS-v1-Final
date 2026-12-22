# AITOS-v1

Layered, event-driven algorithmic trading system. Mostly specifications; the only trading module with code is `AITOS-MSTRUCT-11` (Market Structure Engine, Python + numpy).

## Where things are

- `00_Architecture/`: frozen v2.0 architecture. Start with `AITOS_Master_Architecture.md` and `MODULE_INDEX.md`.
- `01_Modules/<MODULE-ID>/`: spec files per module; code in `implementation/`, tests in `tests/`.
- `03_Research/`: research notes (SMC, Wyckoff, ...).
- `06_Interfaces/*.schema`: JSON Schema contracts between modules.
- `07_Standards/`: coding, naming, documentation and testing standards.
- `docs/TASKS_LOG.md`: the step-by-step record of work done. Read it first for current status.

The README also lists `02_Datasets`, `04_Tests` and `08_Docs`; they do not exist yet.
"Production / 100%" in `PROJECT_STATUS.md` does not mean code exists. Check for `implementation/` files.

## Commands

Run from `01_Modules/AITOS-MSTRUCT-11/` (imports and schema paths are relative to it):

```powershell
uv run --no-project --python 3.12 --with numpy python -B -m unittest tests.test_engine
uv run --no-project --python 3.12 --with jsonschema python -B validate_contracts.py
```

- Keep `-B`: `.pyc` files are tracked in git and would show up as changes.
- `validate_contracts.py` exits 0 even on failure; look for `ALL CONTRACTS VALIDATED: PASS`.
- If `uv` fails with "Missing expected target directory" inside the Claude desktop app, run it in the Terminal panel.

## Rules

- Never delete or change `00_Architecture/` files without the user's explicit approval.
- Change module specs only to add implementation detail or fix clear errors.
- Never push to `main`. One branch per task, then a PR. Conventional Commits, e.g. `fix(mstruct): ...`.
- If documents conflict or a spec is ambiguous, stop and ask. Do not guess.
- Formal documentation and all names are in English.
- Python: PEP 8, type hints, docstrings, `logging` instead of `print()`.
- Behaviour changes need a test, plus updates to the module `CHANGELOG.md` and `docs/TASKS_LOG.md`.

## MSTRUCT-11 invariants

`ALGORITHM_SPECIFICATION.md` and `ALGORITHM_DECISIONS.md` are authoritative. The module README is outdated.

- Deterministic, closed bars only, no look-ahead or repainting. Swings confirm after N=3 bars.
- BOS/CHoCH confirm on candle close. CHoCH overrides BOS. Each swing breaks at most once.
- `tick_size` is required; never infer or default it.
- HMM parameters come from offline calibration. Never invent them; without valid ones the engine stays `INDETERMINATE`.
- ML models are suspended.
