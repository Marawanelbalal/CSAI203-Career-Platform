# Workload Distribution: Internship & Career Portal

**Team:** 00 (provisional until the official number is assigned)
**Representative contact:** Marawan Abdulrahim, 202402293
**Basis:** the submitted SRS (`CSAI203_SRS_Team00_202402293.pdf`), which defines FR-01 to FR-20 and NFR-01 to NFR-05.

| Member | Student ID | Git branch prefix | Main ownership |
|---|---|---|---|
| Marawan Abdulrahim | 202402293 | `marawan/` | Team lead, repository core, authentication and profile, Docker and CI/CD |
| Rabie Alsayed | 202400113 | `rabie/` | Student application pipeline, resumes and search |
| Nezar Muhammad | 202400953 | `nezar/` | Recruiter and administrator flows, company and listings, moderation, testing and NFR verification |

Each member owns vertical slices. A slice covers the Model, the Controller, the Jinja2 View, and the unit tests for that requirement. Every member works across all layers.

---

## 1. Shared Foundation (Phase 4)

| Item | Owner |
|---|---|
| Repository layout: `/docs`, `/src` (with `models/`, `controllers/`, `templates/`, `static/`), `/tests`, `/deployment`, root `README.md` | Marawan Abdulrahim |
| Application factory, configuration loader, `Database` service (SQLite) with the schema from the design document | Marawan Abdulrahim |
| `BaseController` with `requireLogin`, `requireRole`, `requireOwner`, `render` | Marawan Abdulrahim |
| Base layout template, navigation, and flash messages | Nezar Muhammad |
| Seed data for one admin, two students, and two recruiters | Rabie Alsayed |

Marawan merges the foundation first, so the other members branch from it.

---

## 2. Phase 4: Core Functionality (deadline 5 December)

**Minimum requirement:** about 50% of the functional requirements. With the 20 in the submitted SRS, that is 10 requirements. Each one needs a working backend and a working frontend page. Every member pushes commits to their own branch and opens a pull request to `master`. All branches must be merged before submission.

| Member | Functional requirements to deliver | Count |
|---|---|---|
| Marawan Abdulrahim | FR-01 Registration; FR-02 Authentication, Sessions and Access; FR-03 Student Profile | 3 |
| Rabie Alsayed | FR-04 Resume Management; FR-05 Search and Filtering; FR-07 Application Submission; FR-08 Withdrawal | 4 |
| Nezar Muhammad | FR-12 Company Profile; FR-13 Listing Publishing; FR-18 Recruiter Approval | 3 |

**Phase 4 deliverables per member:**

- Model and Controller code for each assigned requirement under `/src`.
- Templates for each screen the requirement needs, so the implemented backend is reachable from the browser.
- A PR with a description listing the requirements it implements and the files changed.

---

## 3. Phase 5: Final Delivery (deadline 12 December)

**Minimum requirement:** the remaining 10 functional requirements, all 5 NFRs verified, at least 12 unit tests, Docker and the GitHub Actions workflow.

### 3.1 Functional requirements

| Member | Functional requirements to deliver | Count |
|---|---|---|
| Marawan Abdulrahim | FR-06 Saved Listings; FR-11 In-App Notifications; FR-20 Platform Statistics | 3 |
| Rabie Alsayed | FR-09 Application Tracking; FR-10 Interview Responses; FR-16 Application Status Updates | 3 |
| Nezar Muhammad | FR-14 Listing Management; FR-15 Applicant Review; FR-17 Interview Scheduling and Changes; FR-19 Account and Listing Moderation | 4 |

### 3.2 Non-functional requirements

| Member | Non-functional requirements to verify with evidence |
|---|---|
| Marawan Abdulrahim | NFR-02 Role-Based Access Security; NFR-03 Password Storage |
| Rabie Alsayed | NFR-04 Application Status History; NFR-05 Responsive Layout |
| Nezar Muhammad | NFR-01 Response Time Under Load (load and timing script) |

### 3.3 Unit tests (at least 12 required)

Each member writes four unit tests on requirements they own:

| Member | Unit tests |
|---|---|
| Marawan Abdulrahim | Registration and password rules (FR-01); login lockout (FR-02); profile validation (FR-03); saved-listing persistence (FR-06) |
| Rabie Alsayed | Keyword and filter search (FR-05); application eligibility (FR-07); withdrawal rules (FR-08); status history immutability (FR-09) |
| Nezar Muhammad | Listing publishing validation (FR-13); recruiter approval gate (FR-18); listing deletion rule (FR-14); moderation self-suspension refusal (FR-19) |

### 3.4 Infrastructure

| Item | Owner |
|---|---|
| Dockerfile and `.dockerignore` | Marawan Abdulrahim |
| GitHub Actions workflow in `.github/workflows/`: unit tests and Docker build on every push and PR | Marawan Abdulrahim |
| Schema files and `.env.example` (no secrets) in `/deployment` | Marawan Abdulrahim |

### 3.5 Workload balance

| | Marawan | Rabie | Nezar |
|---|---|---|---|
| Functional requirements (Phase 4 + Phase 5) | 6 | 7 | 7 |
| Non-functional requirements verified | 2 | 2 | 1, including load testing |
| Unit tests | 4 | 4 | 4 |
| Infrastructure and delivery | Foundation, Docker, CI/CD, schema | Seed data | Base layout, load testing |

---

## 4. Instructions

These rules are taken from the course project requirements. The team follows them for both phases.

### 4.1 Git and GitHub

1. **One branch per member.** Each member works on their own branch named `<firstname>/<short-feature>` (for example, `rabie/fr-07-application`). Nobody commits directly to `master`.
2. **Regular, meaningful commits.** Commit often across the whole development period, not in one batch before the deadline. Messages describe the change (for example, "Add resume size validation to upload controller"), not "fix" or "update".
3. **Pull requests.** When a feature is complete, open a PR from your branch to `master` with a thorough description: the requirement IDs implemented, the files changed, and how to test it. Merge before the phase deadline.
4. **Do not delete branches.** This applies after merging too. The TA uses branch histories, commit logs, and PR records to verify individual contributions. Deleting a branch causes a significant grade penalty.
5. **Share the repository with the assigned TA** at the start of Phase 4.
6. **Repository structure.** Keep application code in `src/`, checks in `tests/` and deployment files in `deployment/`.
7. **Each phase's deliverable must match `master`.** The archive uploaded to Moodle must be the exact state of `master` at submission.

### 4.2 Architecture and technology

8. **MVC is mandatory.** The directory structure and code must show Model, View, and Controller clearly.
9. **Only the requested frameworks and technologies** may be used for the backend and frontend.
10. **No auto-code generation tools** (UI-to-code, design-to-code, or diagram-to-code). Using them is treated as cheating.
11. **Pre-trained models only** if AI is part of a feature. Do not train models from scratch.

### 4.3 Submission and naming

12. **Archive naming:** `TeamID_PhaseN.zip`, for example `Team00_Phase4.zip`.
13. **Deadlines.** Check Moodle for the current deadlines. Upload to Moodle and push to GitHub before the deadline.

### 4.4 Individual responsibility

14. **Everyone must understand all submitted work.** TAs may question any member about any part of the system. Unanswered questions lose marks individually, and failing a fourth question costs the member the whole deliverable's mark. Review each other's PRs before merging so that every member understands the whole system.
15. **Unequal contribution** can lead to individual grade deductions. Keep commits and PRs spread across the team.
16. **No copied AI output.** Do not paste AI-generated text or code into the deliverables. All work is checked for plagiarism and AI-generated content.
17. **Attend the evaluation session.** A member who misses it receives zero.
18. **A final presentation and live demo are mandatory** unless the instructor cancels them.

### 4.5 Scope of each phase

19. **Phase 4 minimum:** the 10 requirements in Section 2, each with frontend and backend, and merged branches.
20. **Phase 5 minimum:** the remaining 10 requirements in Section 3, the 5 NFRs with test evidence, 12 or more unit tests, the Dockerfile and the GitHub Actions workflow.
21. **Early work on Phase 5 is welcome.** Finishing your Phase 5 part before the Phase 4 deadline is not a problem.

---

## 5. Bonus workload (planned, 5 marks)

Each member owns two bonus requirements, leads two claims and tests their own features. Rabie implements both patterns, Nezar owns cross-role integration and coverage checks, and Marawan coordinates the shared infrastructure.

| Member | Phase 4 + 5 FRs | Bonus FRs | Total FRs | Claim leads |
|---|---:|---|---:|---|
| Marawan | 6 | FR-23, FR-25 | 8 | 1B, 1C |
| Rabie | 7 | FR-21, FR-22 | 9 | 1D, 2 |
| Nezar | 7 | FR-24, FR-26 | 9 | 1A, 3 |

### 5.1 Claims and branches

Each lead coordinates the work and collects evidence for the claim. Use the feature branches in Section 5.2 for claims 1D and 2. Open PRs into `main` and keep all branches after merging.

| Claim | Marks | Lead | Branch and deliverable |
|---|---:|---|---|
| 1A — Flask Blueprints | 0.5 | Nezar | `bonus/blueprints`: register domain routes and verify role guards on existing and new endpoints. |
| 1B — Application factory | 1.0 | Marawan | `bonus/app-factory`: add Development, Testing and Production configurations and verify that test apps isolate databases and private files. |
| 1C — Repository pattern | 1.0 | Marawan | `bonus/repositories`: coordinate moving SQL and private file access into repositories. Rabie handles student workflows, Nezar recruiter and moderation workflows, and Marawan accounts and shared services. Preserve transactions across repositories. |
| 1D — Two additional patterns | 0.5 | Rabie | Use Strategy for the two FR-21 rankings and Adapter for the FR-22 calendar export. |
| 2 — Requirements evolution | 1.0 | Rabie | Coordinate FR-21–26 and at least four new unit tests across those features. |
| 3 — Flask integration and coverage | 1.0 | Nezar | `bonus/http-coverage`: integrate HTTP tests with `app.test_client()` and configure GitHub Actions to enforce 80% statement coverage separately for `src/controllers` and `src/repositories` using `pytest-cov`. |

### 5.2 New functional requirements

| Requirement | Owner | Branch | Acceptance check |
|---|---|---|---|
| FR-21 Listing recommendations | Rabie | `bonus/fr-21-recommendations` | Students can rank the same open listings by skill match or deadline. Both rankings exclude closed, expired and removed listings. |
| FR-22 Interview calendar download | Rabie | `bonus/fr-22-calendar` | Only the invited student can download the event. Its start, duration and location or meeting link match the interview. |
| FR-23 Application history CSV export | Marawan | `bonus/fr-23-history-export` | The CSV contains only the signed-in student's history, with statuses and timestamps in chronological order. |
| FR-24 Private applicant notes | Nezar | `bonus/fr-24-applicant-notes` | A note on an applicant persists after reload. Only the recruiter who owns the listing can access it. |
| FR-25 Student listing reports | Marawan | `bonus/fr-25-listing-reports` | A student submits a reason and an administrator reviews it in a queue. Reporting alone does not remove the listing. |
| FR-26 Change password | Nezar | `bonus/fr-26-change-password` | A signed-in user of any role enters only the old and new passwords. An incorrect old password leaves credentials unchanged. After success, only the new password works. No email is involved. |

### 5.3 Integration checks

Each owner covers their routes with HTTP checks. Nezar verifies the two coverage gates on the merged build. All three members review the other workflows before the demonstration.
