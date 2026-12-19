# Bonus Claim 3: Flask Integration Tests and Coverage

**Lead:** Nezar Muhammad

## What was added

- `pytest` and `pytest-cov` as development dependencies (`[dependency-groups] dev` in `pyproject.toml`, locked in `uv.lock`). The Docker image still uses `uv sync --no-dev`, so they are not shipped.
- GitHub Actions (`.github/workflows/ci.yml`) now runs every test under coverage and has two separate gates. A build fails if statement coverage in `src/controllers` or in `src/repositories` is below 80%.
- HTTP integration tests that drive the portal through `app.test_client()`: `tests/test_recruiter_admin_routes.py` (listing management, interviews, moderation and recruiter approval routes), `tests/test_blueprints.py` (role guards on every route), `tests/test_applicant_review.py`, `tests/test_applicant_note.py` and `tests/test_password_change.py`, alongside the team's existing route tests.

## Run it locally

```sh
uv sync --locked
uv run --locked python -m pytest --cov --cov-report=term
uv run --locked coverage report --include="src/controllers/*" --fail-under=80
uv run --locked coverage report --include="src/repositories/*" --fail-under=80
```

Each `coverage report` command exits with a non-zero code when its package is below 80%, which is what fails the CI job.

## Local verification after repository migration

On 19 December 2026, 96 tests passed, including a student-to-recruiter workflow that checks an incomplete profile is rejected, a complete application reaches its history, and a recruiter decision reaches the student’s history and notifications.

| Package | Statements | Missed | Coverage | Minimum |
|---|---:|---:|---:|---:|
| Controllers | 777 | 55 | 92.92% | 80% |
| Repositories | 460 | 20 | 95.65% | 80% |

Use the GitHub Actions output for the final submission commit as the CI evidence.

## Earlier merged build (PR #31)

```
src/controllers
Name                                               Stmts   Miss  Cover
----------------------------------------------------------------------
src/controllers/__init__.py                            0      0   100%
src/controllers/applicant_controller.py               58      3    95%
src/controllers/application_controller.py             58     19    67%
src/controllers/approval_controller.py                37      1    97%
src/controllers/auth_controller.py                    44      1    98%
src/controllers/base_controller.py                    70      5    93%
src/controllers/interview_controller.py               30      7    77%
src/controllers/interview_schedule_controller.py      70      4    94%
src/controllers/listing_controller.py                105      7    93%
src/controllers/listing_report_controller.py          32      1    97%
src/controllers/moderation_controller.py              44      0   100%
src/controllers/notification_controller.py            26      0   100%
src/controllers/password_controller.py                21      1    95%
src/controllers/profile_controller.py                 24      2    92%
src/controllers/rabie_routes.py                       16      0   100%
src/controllers/report_controller.py                  27      0   100%
src/controllers/resume_controller.py                  31      9    71%
src/controllers/review_controller.py                  21     11    48%
src/controllers/saved_controller.py                   30      0   100%
src/controllers/search_controller.py                  35      3    91%
----------------------------------------------------------------------
TOTAL                                                779     74    91%

src/repositories
Name                                    Stmts   Miss  Cover
-----------------------------------------------------------
src/repositories/__init__.py                0      0   100%
src/repositories/accounts.py               29      1    97%
src/repositories/applicant_notes.py        10      0   100%
src/repositories/bookmarks.py              10      0   100%
src/repositories/files.py                 106     14    87%
src/repositories/history.py                13      0   100%
src/repositories/listing_reports.py        16      0   100%
src/repositories/listings.py               37      3    92%
src/repositories/notifications.py          16      0   100%
src/repositories/passwords.py              10      0   100%
src/repositories/statistics.py              7      0   100%
src/repositories/student_workflows.py      46      0   100%
-----------------------------------------------------------
TOTAL                                     300     18    94%
```

Both gates pass: controllers 91% and repositories 94%.
