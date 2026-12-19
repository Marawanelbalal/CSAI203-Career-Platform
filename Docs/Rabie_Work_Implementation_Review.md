# Rabie work review by phase

## Phase 4 — Shared foundation

| Required task | Implementation | Evaluation |
| --- | --- | --- |
| Seed one administrator, two students and two recruiters | `deployment/seed.py`, `tests/test_seed.py` | **Present.** The seed defines all five accounts and example listings, a resume, application history and an interview. The seed test exists but was not rerun in this review. Verify repeatability in an isolated development instance. |

## Phase 4 — Core functionality

| Required task | Implementation | Evaluation |
| --- | --- | --- |
| FR-04 Resume management | `src/models/resume.py`, `src/services/file_store.py`, `src/repositories/files.py`, `src/controllers/resume_controller.py`, `src/templates/profile/resumes.html` | **Implemented.** Upload, list, default and delete are present, with five-file and 5 MB limits and PDF/DOCX validation. Three selected tests passed for limits, default selection and snapshot preservation. Browser upload was not exercised. |
| FR-05 Search and filtering | `src/models/listing_search.py`, `src/repositories/listings.py`, `src/controllers/search_controller.py`, `src/templates/search/search.html`, `src/templates/search/listing.html` | **Implemented.** Keyword search, combined filters, newest/deadline sorting and ten-item pagination are present. Search tests passed, including exclusion of closed, expired and removed listings. The template includes empty results and filter clearing. |
| FR-07 Application submission | `src/models/application.py`, `src/models/application_answer.py`, `src/controllers/application_controller.py`, `src/templates/application/apply.html` | **Implemented.** Profile completeness, listing availability, active duplicates, answers and cover-note length are checked. Submission records a snapshot, initial history and a notification. Application tests passed. Browser submission was not exercised. |
| FR-08 Withdrawal | `src/models/application.py`, `src/controllers/application_controller.py`, `src/templates/application/applications.html` | **Implemented.** Withdrawal records history and a notification. Rejected or withdrawn applications cannot be withdrawn again. Reapplication after withdrawal passed a test. Explicit tests for both terminal withdrawal cases would strengthen evidence. |

Phase 4 requires frontend and backend delivery and merged branches. The listed files cover both layers. Merge and individual contribution evidence require GitHub records.

## Phase 5 — Final delivery

### Functional requirements

| Required task | Implementation | Evaluation |
| --- | --- | --- |
| FR-09 Application tracking | `src/models/application.py`, `src/models/status_history_entry.py`, `src/repositories/history.py`, `src/templates/application/applications.html`, `src/templates/application/history.html` | **Implemented.** Current status and chronological history, timestamps and comments are displayed. History tests passed. A fresh request reads updated data. The pages refresh every 45 seconds. Live timing remains unmeasured. |
| FR-10 Interview responses | `src/models/interview.py`, `src/controllers/interview_controller.py`, `src/templates/interview/invitation.html` | **Implemented.** Invitation details and accept, decline and reschedule responses are present. Rescheduling requires a comment and responses produce notifications. Interview model tests passed. Browser interaction was not exercised. |
| FR-16 Application status updates | `src/models/application.py`, `src/models/status_history_entry.py`, `src/controllers/review_controller.py`, `src/templates/review/dossier.html` | **Implemented in shared workflow.** Status changes record actor and timestamp, require rejection comments and notify the student. Duplicate active applications are checked when changing status. History and rollback tests passed. The reopen-with-another-active-application test passed. The teammate-owned dossier template is a placeholder. |

### Non-functional requirements

| Required task | Implementation | Evaluation |
| --- | --- | --- |
| NFR-04 Status history | `src/models/application.py`, `src/models/status_history_entry.py`, `src/repositories/history.py`, `deployment/schema.sql`, `tests/test_status_history.py` | **Strong functional evidence.** Tests passed for one chronological entry per change, append-only database behavior and transaction rollback. |
| NFR-05 Responsive layout | `src/static/css/style.css`, student templates under `src/templates/`, `tests/test_responsive.py` | **Partially verified.** CSS includes 760 px and 480 px breakpoints, flexible grids and scrollable table wrappers. The static test passed. Chromium checks found no document overflow at 360 px or 1920 px for registration, search, application, applications and recommendations. Recruiter review remains unverified because its template is a placeholder. Control usability requires manual inspection. |

### Unit-test deliverables

| Required topic | Test location | Evaluation |
| --- | --- | --- |
| FR-05 keyword and filters | `tests/test_search.py` | **Passed.** Covers combined filtering, pagination and excluded listings. |
| FR-07 application eligibility | `tests/test_application.py` | **Passed.** Covers incomplete profile, closed listing and duplicate application. |
| FR-08 withdrawal rules | `tests/test_application.py` | **Passed.** Explicit rejected/already-withdrawn cases passed in tests/test_student_delivery.py. |
| FR-09 history immutability | `tests/test_status_history.py` | **Passed.** Covers immutable records and append-only database entries. |

The shared fixture is `tests/rabie_fixtures.py`. Phase 5 submission and merge evidence require GitHub records.

## Bonus — Requirements and claims

| Required task | Implementation | Evaluation |
| --- | --- | --- |
| FR-21 Listing recommendations | `src/models/recommendation.py`, `src/models/listing_search.py`, `src/repositories/listings.py`, `src/controllers/search_controller.py`, `src/templates/search/recommendations.html`, `src/templates/search/search.html` | **Implemented.** Strategy classes rank eligible listings by matching skills or deadline before pagination. Both ranking tests passed. Skill matching uses case-insensitive comma, semicolon or newline-separated labels. HTTP rendering was not tested. |
| FR-22 Interview calendar download | `src/services/calendar_adapter.py`, `src/controllers/interview_controller.py`, `src/models/interview.py`, `src/templates/interview/invitation.html` | **Implemented.** The adapter produces an `.ics` event with UTC start/end and location or meeting link. Two adapter tests passed, including Unicode folding. A Flask download-response test passed. Calendar application import remains untested. The route uses the upcoming-interview list. |
| Claim 1C Repository pattern | `src/repositories/listings.py`, `src/repositories/student_workflows.py`, `src/repositories/history.py`, `src/repositories/files.py` | **Student workflow migration implemented.** Student application, resume and interview reads and writes use repositories. Transactions remain caller-owned. Shared recruiter status-change queries remain in the model and need coordination with the repository lead. |
| Claim 1D Strategy and Adapter | `src/models/recommendation.py`, `src/services/calendar_adapter.py` | **Implemented.** Separate ranking strategies and calendar conversion are exercised by four new unit tests. |
| Claim 2 Requirements evolution | `tests/test_recommendations.py`, `tests/test_calendar_adapter.py`, `Docs/Phase5_Bonus_Rabie_Evidence.md` | **Partial coordination evidence.** Four new tests pass for FR-21 and FR-22. FR-23–26 belong to teammates. Collect their test results and integration evidence before marking the cross-feature claim complete. |

## Verification record

On the current local checkout, 24 functional tests passed, including four delivery tests and three selected resume tests. Chromium layout checks passed at 360 px and 1920 px for five fixture-rendered pages. The full suite and recruiter review page were not verified. Security assurance is outside this functional review.

Run the main checks from the repository root in PowerShell.

```powershell
uv run python -m unittest tests.test_recommendations tests.test_calendar_adapter tests.test_search tests.test_interview tests.test_application tests.test_status_history tests.test_responsive
```

The additional resume checks use `tests.test_file_store.FileStoreTests` and methods `test_resume_validation_and_five_file_limit`, `test_default_resume_can_change_and_delete_selects_replacement` and `test_snapshot_is_a_separate_copy_and_survives_resume_deletion`.

### Browser layout reproduction

The optional script `tests/visual_student_layout.py` requires Playwright and a local Chromium browser. Set `PORTAL_BROWSER_PATH` for a browser outside the default Windows paths. It checks document width using isolated fixture data.

## Remaining evidence

1. Verify recruiter review layout and control usability when the teammate-owned page is available.
2. Verify live FR-09 timing and import an FR-22 event into a calendar application.
3. Coordinate remaining shared recruiter status-change query migration with the repository lead.
4. Collect FR-23–26 evidence from their owners for claim 2.
5. Confirm commits, pull requests and merges separately. Local files do not establish contribution or merge history.
