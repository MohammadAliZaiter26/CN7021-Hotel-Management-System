# CHANGES LOG

Project: Enhanced Online Hotel Management System (Python 3 / Flask / SQLAlchemy)
Reviewed on: 6 December 2026

## Important: what could and could not be checked

I could **read, compile and statically check** every file. I could **not run the web app or the test suite** in my review environment, because it had no internet and the packages `SQLAlchemy` and `pytest` could not be installed. So nothing below is a "ran it and it works" claim. Please run the steps in `README_RUN_STEPS.md` on your computer to confirm.

## A. Fixes made (1)

| # | File | Line | Original problem | What was changed |
|---|---|---|---|---|
| 1 | `requirements.txt` | 7 (new line, added at end) | The `cryptography` package was missing. MySQL 8 / 8.4 accounts use the `caching_sha2_password` login method by default, and PyMySQL needs `cryptography` for it. Without it, connecting to MySQL fails with `'cryptography' package is required for sha256_password or caching_sha2_password auth methods`. This affects Option B (MySQL) and the Docker Compose setup. SQLite is not affected. | Added the line `cryptography>=42`. No code was changed. |

Status of fix 1: based on PyMySQL's documented requirement. I could not install packages or connect to MySQL here, so I have **not run it**.

## B. New files added (3). Nothing existing was moved, renamed or deleted.

| File | Why |
|---|---|
| `README_RUN_STEPS.md` | Beginner run guide (requested). |
| `.env.sqlite.example` | A ready-to-copy settings file for the easy SQLite route. The original `.env.example` points at MySQL with placeholder passwords, so a beginner needs an extra file to run without a database server. The values in it are my examples, not from the original code. |
| `CHANGES_LOG.md` | This file. |

No new `.sql` file was needed: `sql/create_database.sql` already exists. It creates only the database and user. The tables are created by `python manage.py init-db`.

## C. What I checked and found fine (no change needed)

- **Syntax:** `python -m py_compile` passed for every `.py` file (`hotel/*.py`, `manage.py`, `run.py`, `tests/*.py`, `docs/uml/implementation/render_graphviz.py`).
- **Templates:** all 16 Jinja2 templates in `templates/` parse without syntax errors.
- **Routes vs. templates:** every `url_for('...')` name used in the templates and in `web.py` (22 names) matches an existing route. None missing.
- **Paths:** templates and static folders are resolved from `hotel/web.py` using `Path(__file__)`, so they work from any location. `.env` is loaded by `run.py` and `manage.py` before the app starts.
- **Content-Security-Policy:** the app blocks inline scripts and styles. The templates use none, so pages are not broken by it.
- **Integrity:** every file matched the SHA-256 value in `FILE_SHA256_MANIFEST.txt` before my edit, so the ZIP was not corrupted and had not been modified since it was built.
- **Function signatures:** only `requirements.txt` changed. No Python file was edited, so no function, class, method or module signature was touched. (Compare with the original ZIP using any folder-diff tool.)

## D. Observed but intentionally NOT changed

These are not errors that stop the project, so I left them alone (your rule: fix only what is broken).

1. `hotel/models.py`, lines 51 and 52: `Mapped[datetime.date]`. Here `datetime` is the *class* imported on line 2 (`from datetime import datetime, timezone`), so `datetime.date` is a method, not the date type. It is the wrong annotation, and a type checker would flag it. I believe it still runs, because the column type is given explicitly as `Date`, and the author's `docs/TEST_RESULTS.md` records 20 passing service tests. I could not run it myself. If you ever see an SQLAlchemy mapping error on `check_in`, the fix is: add `date` to the import on line 2 and change both lines to `Mapped[date]`.
2. `hotel/web.py`, lines 10 and 13: `Decimal` and `urlsplit` are imported but never used. Harmless.
3. `sql/create_database.sql` uses the placeholder password `REPLACE_WITH_UNIQUE_PASSWORD`, while `.env.example` uses `REPLACE_ME`. They must be replaced by the same real password. This is explained in `README_RUN_STEPS.md`.
4. `FILE_SHA256_MANIFEST.txt` still lists the original hash of `requirements.txt`. If you run `sha256sum -c` on it, `requirements.txt` will now report FAILED. That is expected because of fix 1, and I left the manifest untouched on purpose.
5. Tests that the original author never executed: `tests/test_web.py` and `tests/test_mysql_concurrency.py` (stated in `docs/TEST_RESULTS.md`). I also did not execute them. I reviewed them by reading and found nothing inconsistent with the code.
6. There is no `.dockerignore`, so `docker compose build` would copy your `.env` into the image. Fine for a local demo, but not for sharing the image.

## E. Not found in this project

No broken imports, wrong file paths, missing files, deprecated Python/Flask calls, or database-connection code errors were found by reading and static checks.
