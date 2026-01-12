# Repository Guidelines

## Project Structure & Module Organization
- `app.py` contains the Flask server, API routes, and OpenAI-powered extraction logic.
- `templates/` holds HTML templates (e.g., `templates/index.html`) rendered by Flask.
- `static/` stores frontend assets such as CSS and client-side JS.
- `requirements.txt` lists Python dependencies.

## Build, Test, and Development Commands
- `python -m venv .venv` and `source .venv/bin/activate` to create/activate a local virtualenv.
- `pip install -r requirements.txt` to install dependencies.
- `export OPENAI_API_KEY=...` or create a `.env` file with `OPENAI_API_KEY=...` for local runs.
- `python app.py` to start the dev server (Flask debug mode).
- `gunicorn app:app` for a production-style run (optional).

## Coding Style & Naming Conventions
- Python: follow PEP 8 with 4-space indentation and `snake_case` for variables/functions.
- API payload keys use `snake_case` (see `REQUIRED_FIELDS` in `app.py`).
- Keep request/response JSON shapes stable; add new fields only when required.

## Testing Guidelines
- No automated test suite is present yet.
- If you add tests, prefer `pytest` and place them in a `tests/` directory (e.g., `tests/test_api.py`).
- Name tests `test_*.py` and keep API contract coverage around `app.py` endpoints.

## Commit & Pull Request Guidelines
- Current history only shows `Initial commit: quote triage app`; no formal convention is established.
- Use clear, imperative summaries (e.g., "Add ticket status filtering") and include context in the body if needed.
- PRs should describe changes, mention impacted endpoints, and include screenshots for UI changes.

## Security & Configuration Tips
- Do not commit `.env` files or API keys.
- Keep `OPENAI_API_KEY` set in the environment or `.env` for local development.
