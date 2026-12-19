# Rabie Phase 5 and bonus evidence

## Phase 5

| Requirement | Implementation | Evidence |
| --- | --- | --- |
| FR-09 | `src/models/application.py`, `src/models/status_history_entry.py`, application templates | `tests/test_status_history.py` |
| FR-10 | `src/models/interview.py`, `src/controllers/interview_controller.py`, `src/templates/interview/invitation.html` | `tests/test_interview.py` |
| FR-16 | Application status changes and recorded history in `src/models/application.py` | `tests/test_status_history.py` |
| NFR-04 | Append-only status history | `tests/test_status_history.py` |
| NFR-05 | Responsive styles in `src/static/css/style.css` | `tests/test_responsive.py`; visual device checks remain to be recorded |

The four assigned unit-test topics are covered by `tests/test_search.py`, `tests/test_application.py` and `tests/test_status_history.py`.

## Bonus claims

Claim 1C uses `src/repositories/listings.py` and `src/repositories/student_workflows.py` for student read queries. Existing history and file repositories remain in use. Student workflow writes now use repositories with caller-owned transactions. Shared recruiter status changes remain to be coordinated with the repository claim lead.

Claim 1D uses `src/models/recommendation.py` for the two ranking strategies and `src/services/calendar_adapter.py` for iCalendar conversion. FR-21 is available from the listing search page. FR-22 is available from the interview invitation page.

Claim 2 requires coordination across the following features.

| Requirement | Owner | Evidence to collect |
| --- | --- | --- |
| FR-21 | Rabie | `tests/test_recommendations.py` |
| FR-22 | Rabie | `tests/test_calendar_adapter.py` |
| FR-23 | Marawan | Confirm history CSV tests and integration evidence |
| FR-24 | Nezar | Confirm applicant notes tests and integration evidence |
| FR-25 | Marawan | Confirm listing report tests and integration evidence |
| FR-26 | Nezar | Confirm password change tests and integration evidence |

The two new test files contain four unit tests. The expanded student workflow regression run passed 24 tests, including scenario and download-response checks. Browser layout checks passed for five fixture-rendered pages at 360 px and 1920 px. Recruiter review remains pending. Cross-role integration and coverage evidence remain with the respective owners.

Run the student regression checks from the repository root using PowerShell.

```powershell
uv run python -m unittest tests.test_recommendations tests.test_calendar_adapter tests.test_search tests.test_interview tests.test_application tests.test_status_history tests.test_responsive
```
