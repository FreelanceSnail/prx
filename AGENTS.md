# Repository Guidelines

This repository implements PRX (Paired Ratio eXplorer), a Python tool that analyzes the ratio of two time series and produces interactive Plotly HTML reports.

## Project Structure & Module Organization
- Root scripts: `prx.py` (original CLI), `prx_refactored.py` (modular CLI).
- Core modules: `data_loader.py` (CSV parsing), `algorithms.py` (indicators, signals), `visualization.py` (charts, HTML report).
- Assets: `sample.csv` for quick trials; generated `output*.html` are ignored by Git.
- Tests: not present yet; add under `tests/`.

## Build, Test, and Development Commands
- Create env and install deps:
  - `python3 -m venv .venv && source .venv/bin/activate`
  - `pip install -r requirements.txt`
- Run (original): `python prx.py sample.csv output.html --window 30 --bb-k 2.5`
- Run (refactored): `python prx_refactored.py sample.csv output.html --verbose`
- Tests (recommended): `pytest -q` once `pytest` and `tests/` are added.

## Coding Style & Naming Conventions
- Follow PEP 8, 4-space indentation, type hints required for public functions.
- Names: `snake_case` for functions/variables, `PascalCase` for classes, module-level constants `UPPER_CASE`.
- Docstrings: brief, action-oriented; English preferred (bilingual UI labels are acceptable).
- Keep functions small and pure; place CLI-only logic in the two CLI scripts.

## Testing Guidelines
- Use `pytest`; place files as `tests/test_*.py` mirroring module names (e.g., `tests/test_algorithms.py`).
- Focus on deterministic units: indicator math, signal generation, and date parsing.
- Aim to cover edge cases (short windows, NaNs, zero division, unsorted dates). No strict coverage threshold yet; target ≥80% for core logic.

## Commit & Pull Request Guidelines
- Commits: short imperative subject, optional scope prefix (e.g., `refactor:`, `feat:`, `fix:`). Keep related changes together.
- PRs: clear description, steps to reproduce, example run command, and (when UI changes) before/after screenshots of the HTML report.
- Link related issues, note backward-compatibility for CLI flags, and update `README.md` if behavior changes.

## Agent-Specific Notes
- Prefer extending the refactored path (`data_loader.py`, `algorithms.py`, `visualization.py`, `prx_refactored.py`). Avoid large edits to `prx.py` unless fixing bugs.
- Do not commit generated reports or large datasets. Keep requirements minimal; if adding tools (e.g., `pytest`, `black`, `ruff`), update docs accordingly.
