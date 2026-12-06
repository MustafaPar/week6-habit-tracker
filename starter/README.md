# Starter — Habit Tracker

A tiny FastAPI + SQLite service for habits and daily check-ins. You'll add two features
on branches, open PRs, and run an AI reviewer.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 3 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Guardrails
Lint, format and tests run locally and in CI (`.github/workflows/ci.yml`, on every push to
`main` and every pull request). Any non-zero exit fails the build.
```bash
pip install -r requirements-dev.txt   # black + ruff, pinned
ruff check .                          # lint: pyflakes, pycodestyle, import order, bugbear
black --check .                       # formatting (use `black .` to fix)
pytest                                # behavior; a failing test exits 1 and fails CI
```

## Endpoints
- `POST /habits` `{ "name": ... }`
- `GET /habits`
- `POST /habits/{id}/checkin` `{ "day": "2026-09-22" }`
- `GET /habits/{id}/checkins`

## Files
- `main.py` — the app
- `test_main.py` — pytest suite
- `docs/TASKS.md` — the two features to implement
