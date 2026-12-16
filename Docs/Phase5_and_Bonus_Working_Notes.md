# Phase 5 and bonus working notes

Internal team planning notes from the 16 December 2026 audit. Keep this file out of both Moodle submissions. Use the submitted SRS and the updated course brief (`Project 2 - Course Project 2026`, pp. 6–10) for grading requirements. Confirm the deadlines and team number on Moodle.

## Phase 5 baseline

`Team00_Phase4.zip` matches GitHub `main` at `7bd823c` apart from line endings. The archive passed 28 tests. The [Phase 4 traceability report](Phase4_Traceability_Report.md) records the ten completed requirements: FR-01–05, FR-07–08, FR-12–13, and FR-18.

| Owner | Phase 5 requirement | Status and remaining work |
|---|---|---|
| Marawan | FR-06 Saved listings | Implement save, list, and remove. Confirm bookmarks persist across sessions. |
| Marawan | FR-11 In-app notifications | Some application and interview events already write records. Complete event coverage, recipient deduplication, the 10-second delivery check, the 90-day inbox, unread count, and mark-one/all-as-read actions. |
| Marawan | FR-20 Platform statistics | Add date-range filters, administrator counts, and matching CSV export. |
| Rabie | FR-09 Application tracking | The list and history routes exist. Verify status, timestamps, comments, and visibility within 60 seconds. |
| Rabie | FR-10 Interview responses | The student routes and response tests exist. Verify them against recruiter-created interviews and confirm recruiter notifications. |
| Rabie | FR-16 Application status updates | The endpoint and model tests exist. Connect the endpoint to the recruiter dossier and verify permissions, history, and notifications over HTTP. |
| Nezar | FR-14 Listing management | Publishing exists. Add the owned listing list, applicant counts, editing, close/reopen, and deletion only when there are no applications. |
| Nezar | FR-15 Applicant review | Add the owned applicant list, filtering and sorting, dossier, and authorized snapshot download. |
| Nezar | FR-17 Interview scheduling and changes | Student responses exist. Add recruiter scheduling, overlap checks for both participants, rescheduling, and cancellation. |
| Nezar | FR-19 Account and listing moderation | Add account suspension/reactivation and listing removal/restoration, with audit records and notifications as required by the SRS. |

- **Delivery:** The Dockerfile, schema, seed script, environment template, and user guide exist. `.github/workflows/ci.yml` is still a placeholder; the latest run for `7bd823c` failed. Run tests and build and verify the Docker image on every push and PR. No `FinalReport.pdf` or Phase 5 archive was present at the audit.
- **Verification:** Keep at least 12 baseline unit tests covering distinct SRS requirements. The existing suite has 28 tests of several kinds. Record empirical evidence for all five NFRs: p95 under two seconds with 500 simulated users, role and ownership enforcement, salted adaptive password hashes, one immutable history entry per status change, and usable browser layouts at 360 px and 1920 px. The load script is a placeholder, and the current responsive test reads source files.
- **Report:** Prepare a 5–8 page `FinalReport.pdf` covering testing and NFR verification, user setup and operation, and technical documentation. Record the Phase 5 commit used for packaging.

## Full bonus scope

| Claim | Marks | Plan |
|---|---:|---|
| 1A — Flask Blueprints | 0.5 | Nine domain Blueprints already exist. Keep routes grouped by domain as the project grows. Show registration and the resulting structure in the diagrams. |
| 1B — App factory | 1.0 | Extend `create_app()` with named Development, Testing, and Production configurations. Keep extensions per app and prove that tests isolate the database and private file storage. |
| 1C — Repository pattern | 1.0 | Extend the existing account repository approach to all application SQL and private file I/O. Keep business rules in the model layer and preserve shared transactions for status, history, and notification writes. The old local `bonus/repository-pattern` branch is behind `main`; its sole patch is already represented on `main`. Start new work from the Phase 5 baseline. |
| 1D — Two additional patterns | 0.5 | Use an Adapter to map interview details to a calendar exporter, and a Strategy to switch between two recommendation rankings. The updated brief requires two patterns from Singleton, Adapter, or Strategy. |
| 2 — Requirements evolution | 1.0 | Implement five new functional requirements and add at least four new unit tests covering the added functionality. Keep all 20 original requirements in SRS v2. Add two use-case diagrams, corresponding IEEE descriptions, updated design class diagrams, and at least one new sequence diagram. |
| 3 — Flask integration and coverage | 1.0 | Add end-to-end HTTP tests with `app.test_client()`. Run `pytest-cov` in GitHub Actions and set an 80% minimum for each of `src/controllers` and `src/repositories`. Capture the passing Actions output and summarize it in the bonus report. |

The audit measured 67% combined statement coverage on Phase 4: 65% controllers and 100% repositories. The repository result covers only the account repository. Measure again after the repository refactor. The earlier course brief gave 60% in the evidence section; the updated brief requires at least 80%.

### Proposed requirements for SRS v2

These are candidates for team review. Check each against the original SRS before assigning the final IDs.

| Candidate | User outcome | Acceptance check |
|---|---|---|
| FR-21 Listing recommendations | A student chooses a skill-match or deadline ranking for open listings. | Each ranking orders the same eligible listings by its stated rule. Closed, expired, and removed listings are excluded. |
| FR-22 Interview calendar download | A student adds their own scheduled interview to a calendar app. | The calendar event has the correct start, duration, and location or link. Another student cannot download it. |
| FR-23 Application history export | A student downloads their own application history as CSV. | The export contains the expected chronological statuses and timestamps, with no records from other students. |
| FR-24 Private applicant notes | A recruiter saves a private note on an applicant for an owned listing. | The note persists after reload and is unavailable to the student and to other recruiters. |
| FR-25 Student listing reports | A student submits a reason for reporting a listing. An administrator reviews the report. | The report appears in the administrator queue. Submitting a report does not remove the listing. |

Group FR-21–23 in a student use-case diagram and FR-24–25 in a recruiter and moderation diagram. Trace each feature from its IEEE use-case description to a route and an automated check. Use the new sequence diagram to show actual Blueprint, factory, repository, and pattern interactions; add another diagram if one flow cannot show both additional patterns clearly.

## Branches, packages, and lab evaluation

1. Finish baseline Phase 5 work on regular team branches. Preserve the Phase 5 commit on `main` and use descriptive PRs for the baseline changes.
2. Develop bonus changes on separately named branches such as `bonus/app-factory`, `bonus/repositories`, `bonus/requirements-evolution`, and `bonus/http-coverage`. Merge via descriptive PRs before the bonus deadline. Keep regular and bonus branches on GitHub after merging. Missing dedicated branches or deleting branches can forfeit the bonus.
3. Keep the two Moodle packages separate. The updated brief allows both packages to contain merged application code. Exclude bonus reports, v2 documents, and bonus-only files from the Phase 5 package. Check the package contents against the corresponding GitHub commit.
4. The representative uploads the bonus ZIP to the dedicated Moodle assignment. Use these names if Moodle confirms `Team00`:
   - `CSAI203_Bonus_Team00_202402293.zip`
   - `CSAI203_BonusReport_Team00_202402293.pdf`
   - `CSAI203_SRS_v2_Team00_202402293.pdf`
   - `CSAI203_Design_v2_Team00_202402293.pdf`
5. Include complete Flask source and tests in the bonus ZIP. Use the official cover page on each PDF. The Bonus Report needs the six-claim checklist, architectural trade-offs, updated **existing** Phase 3 class and sequence diagrams, and a screenshot and summary from the green coverage run. The brief also names the Final Report in its trade-offs rule; confirm with the TA whether a short reference belongs in `FinalReport.pdf`.
6. Rehearse all bonus claims as a team. Every member can be questioned on any part, including work owned by another member.
