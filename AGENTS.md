# Repository Guidelines

## Project Structure & Modules

The application is a Python desktop project. `app/core/` contains domain models and ranking math and must remain independent of Qt. `app/services/` handles application state, JSON persistence, and reports. `app/ui/` contains PySide6 widgets and role-specific screens under `app/ui/views/`. Tests live in `tests/`; project concepts, architecture, and the math-engine contract are documented in `docs/`. The Windows icon source is under `assets/`. Runtime data is stored in `data/projects.json` and should not be committed.

## Build, Test, and Development

- `python -m venv .venv` creates the local environment.
- `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` installs PySide6 Essentials.
- `.\.venv\Scripts\python.exe -m app.main` starts the desktop application; `\.\run.ps1` is the convenience launcher and creates the environment if missing.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` runs the mathematical core tests.

Run commands from the repository root. No separate build or lint configuration is currently defined.

## Coding Style & Naming

Use Python 3 conventions, four spaces for indentation, `snake_case` for modules, functions, and variables, and `CapWords` for classes. Keep domain and calculation code in `app/core/` free of UI imports; put Qt-specific behavior in `app/ui/`. Use type annotations where established and keep UI labels consistent with the app’s Russian-language interface.

## Testing Guidelines

Tests use the standard library `unittest` framework. Name files `test_*.py` and test methods `test_*`. Add or update focused tests for ranking calculations, pairwise matrix validation, and state or persistence behavior when changing those areas. Run the full discovery command above before submitting changes; there is no stated coverage threshold.

## Commits and Pull Requests

Git history is not available in this checkout, so no repository-specific commit convention can be confirmed. Use short, imperative commit subjects that describe one change (for example, `Add matrix validation`). Pull requests should explain the user-visible change, list relevant verification commands and outcomes, and include screenshots for UI changes. Link related issues when applicable.

## Configuration and Data

Install dependencies from `requirements.txt`; do not commit `.venv/`, bytecode caches, or local `data/projects.json`. Keep persisted project data and credentials out of source control.
