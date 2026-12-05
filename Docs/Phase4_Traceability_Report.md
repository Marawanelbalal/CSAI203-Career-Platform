# Phase 4 Traceability Report: Internship & Career Portal

**Team:** 00 (provisional) · **Representative:** Marawan Abdulrahim, 202402293
**Team members:** Marawan Abdulrahim (202402293), Rabie Alsayed (202400113), Nezar Muhammad (202400953)
**Source requirements:** Submitted SRS, FR-01 to FR-20 and NFR-01 to NFR-05
**Source design:** Design Document, Section 4 (class names and view templates)

**How to use this report.** Every functional requirement appears once. Phase 4 items are the minimum (about 50%, 10 of 20). Each row has an owner and a status. Status values:

- **Completed**: backend and frontend are merged to `master`, the PR is linked, and the unit test passes.
- **In progress**: a branch exists with commits, but the PR is not merged.
- **Not started**: no branch work yet.
- **Scheduled for Phase 5**: not part of the Phase 4 minimum, planned for the final delivery.
- **Draft (uncommitted)**: implementation files exist in a local worktree, but there is no commit or PR yet.

Before submission, replace each "Not started" with the real status and fill in the PR and commit evidence. Do not mark a row Completed unless its PR is merged.

---

## 1. Phase 4 Functional Requirements (minimum: 10)

| FR | Requirement (SRS title) | Owner | Model / Controller | Frontend templates | Status | PR / commits |
|---|---|---|---|---|---|---|
| FR-01 | Registration | Marawan | `UserAccount`, `Student`, `Recruiter`; `AuthController.register` | `register.html` | Not started | |
| FR-02 | Authentication, Sessions and Access | Marawan | `UserAccount` (lockout, `session_version`); `AuthController.login`, `logout`; `BaseController` guards | `login.html`, `dashboard.html` | Not started | |
| FR-03 | Student Profile | Marawan | `Student`; `ProfileController.updateProfile` | `profile.html` | Not started | |
| FR-04 | Resume Management | Rabie | `Resume`, `FileStore`; `ResumeController` | `src/templates/profile/resumes.html` | Draft (uncommitted) | — |
| FR-05 | Search and Filtering | Rabie | `ListingSearch`; `SearchController` | `src/templates/search/search.html`, `src/templates/search/listing.html` | Draft (uncommitted) | — |
| FR-07 | Application Submission | Rabie | `Application`, `ApplicationAnswer`, `Resume`, `StatusHistoryEntry`; `ApplyController` | `src/templates/application/apply.html` | Draft (uncommitted) | — |
| FR-08 | Withdrawal | Rabie | `Application`, `StatusHistoryEntry`; `WithdrawalController` | `src/templates/application/applications.html` | Draft (uncommitted) | — |
| FR-12 | Company Profile | Nezar | `Company`; `ListingController.saveCompany` | `company.html` | Not started | |
| FR-13 | Listing Publishing | Nezar | `Listing`, `ScreeningQuestion`; `ListingController.publish` | `listing_form.html` | Not started | |
| FR-18 | Recruiter Approval | Nezar | `Recruiter`, `AuditEntry`; `ApprovalController.decide` | `pending.html`, `recruiter_review.html` | Not started | |

Phase 4 total: 10 requirements. Completed so far: 0 of 10.

---

## 2. Scheduled for Phase 5 Functional Requirements

| FR | Requirement (SRS title) | Owner | Model / Controller | Frontend templates | Status | PR / commits |
|---|---|---|---|---|---|---|
| FR-06 | Saved Listings | Marawan | `Bookmark`; `SearchController.saveListing`, `showSaved` | `saved.html` | Scheduled for Phase 5 | |
| FR-09 | Application Tracking | Rabie | `Application`, `StatusHistoryEntry`; `ApplicationHistoryController` | `src/templates/application/history.html` | Draft (uncommitted; early Phase 5 work) | — |
| FR-10 | Interview Responses | Rabie | `Interview`; `InterviewListController`, `InterviewResponseController` | `src/templates/interview/invitation.html` | Draft (uncommitted; early Phase 5 work) | — |
| FR-11 | In-App Notifications | Marawan | `Notification`, `NotificationService`; `NotificationController` | `notifications.html` | Scheduled for Phase 5 | |
| FR-14 | Listing Management | Nezar | `Listing`; `ListingController.edit`, `close`, `reopen`, `delete`, `myListings` | `my_listings.html` | Scheduled for Phase 5 | |
| FR-15 | Applicant Review | Nezar | `Application`, `ApplicationAnswer`, `FileStore`; `ReviewController.listApplicants`, `showDossier`, `downloadSnapshot` | `applicants.html`, `dossier.html` | Scheduled for Phase 5 | |
| FR-16 | Application Status Updates | Rabie | `Application`, `StatusHistoryEntry`; `StatusController` | Nezar-owned `src/templates/review/dossier.html` | Draft (uncommitted; early Phase 5 work) | — |
| FR-17 | Interview Scheduling and Changes | Nezar | `InterviewSlot`; `InterviewController.schedule`, `reschedule`, `cancel`, `listUpcoming` | `interviews.html` | Scheduled for Phase 5 | |
| FR-19 | Account and Listing Moderation | Nezar | `UserAccount`, `Listing`, `AuditEntry`; `ModerationController` | `accounts.html`, `listings_admin.html` | Scheduled for Phase 5 | |
| FR-20 | Platform Statistics | Marawan | `Administrator`, `Application`, `InterviewSlot`; `ReportController.show`, `exportCsv` | `statistics.html` | Scheduled for Phase 5 | |

Phase 5 total: 10 requirements. Completed so far: 0 of 10.

---

## 3. Non-Functional Requirements

| NFR | Requirement | Owner | Where it is implemented | Verification | Status |
|---|---|---|---|---|---|
| NFR-01 | Response Time Under Load | Nezar | Indexed queries, pagination, short write transactions | Load and timing script; report the measured figures | Scheduled for Phase 5 |
| NFR-02 | Role-Based Access Security | Marawan | `BaseController.requireLogin`, `requireRole`, `requireOwner` | Test that a student request to a recruiter route returns 403 and is logged | Scheduled for Phase 5 |
| NFR-03 | Password Storage | Marawan | Salted adaptive hash in `UserAccount` | Test that the database never stores the plain password | Scheduled for Phase 5 |
| NFR-04 | Application Status History | Rabie | `StatusHistoryEntry` and append-only SQLite triggers; status and history share a transaction | `tests/test_status_history.py`; browser integration pending | Draft (uncommitted) |
| NFR-05 | Responsive Layout | Rabie | Responsive templates and `src/static/css/style.css` | `tests/test_responsive.py` static checks; viewport evidence pending | Draft (uncommitted) |

---

## 4. Summary

| | Phase 4 (minimum) | Phase 5 (remaining) |
|---|---|---|
| Functional requirements | 10 | 10 |
| Completed | 0 | 0 |
| Non-functional requirements | none required | 5 |

Each requirement is owned by exactly one member. Marawan compiles this report. Each owner updates their rows in their own PR, so the report history matches the commit history.
