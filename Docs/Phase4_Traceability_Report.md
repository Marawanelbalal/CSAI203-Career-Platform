# Phase 4 Traceability Report: Internship & Career Portal

**Team:** 00 · **Representative:** Marawan Abdulrahim (202402293)

**Team members:** Marawan Abdulrahim (202402293), Rabie Alsayed (202400113), Nezar Muhammad (202400953)

**Source:** [Submitted SRS](CSAI203_SRS_Team00_202402293.pdf), section 3.1; [Software Design Document](CSAI203_Design_Team00_202402293.pdf), section 4.

## 1. Phase 4 requirements

All 10 planned requirements are implemented and merged. The verification below used the application’s Flask routes with a fresh SQLite database at `e436d6a`.

| SRS ID and requirement | Owner | Implementation | Verified behavior | Merged PRs |
|---|---|---|---|---|
| FR-01 Registration | Marawan | `user_account.register`, `RegistrationController`, `auth/register.html` | Student and recruiter signup succeed; recruiters start pending and retain their company name. | [#5][5] |
| FR-02 Authentication, Sessions and Access | Marawan | `user_account.authenticate`, `AuthController`, `BaseController`, `auth/login.html` | Login and logout work; tests check lockout, session expiry, suspension and access denial. | [#5][5] |
| FR-03 Student Profile | Marawan | `student.update_profile`, `ProfileController`, `profile/profile.html` | A student saves their own profile; invalid graduation year and GPA are rejected. | [#5][5] |
| FR-04 Resume Management | Rabie | `Resume`, `FileStore`, `ResumeController`, `profile/resumes.html` | PDF upload succeeds; tests cover file validation, the five-file limit, default selection and deletion. | [#4][4], [#6][6] |
| FR-05 Search and Filtering | Rabie | `ListingSearch`, `SearchController`, `search/search.html` | A student finds the published listing by keyword; tests cover combined filters, sorting and pagination. | [#4][4], [#6][6] |
| FR-07 Application Submission | Rabie | `Application.submit`, `ApplyController`, `application/apply.html` | A student with a complete profile and resume submits an application. Tests confirm the snapshot, screening answers and initial history. | [#4][4], [#6][6] |
| FR-08 Withdrawal | Rabie | `Application.withdraw`, `WithdrawalController`, `application/applications.html` | A student withdraws an active application; the resulting status is Withdrawn. | [#4][4], [#6][6] |
| FR-12 Company Profile | Nezar | `company.update_company`, `CompanyController`, `listing/company.html` | A pending recruiter saves company and contact details; the administrator can view them. | [#8][8] |
| FR-13 Listing Publishing | Nezar | `listing.publish_listing`, `PublishListingController`, `listing/listing_form.html` | A pending recruiter is denied. After approval, they publish a listing that appears in student search. | [#10][10], [#11][11] |
| FR-18 Recruiter Approval | Nezar | `recruiter.decide`, `RecruiterReviewController`, `approval/pending.html`, `approval/recruiter_review.html` | An administrator reviews and approves a recruiter. Tests cover rejection reasons and duplicate decisions. | [#9][9], [#11][11] |

## 2. Verification summary

- `uv lock --check` passed. `uv run --locked python -m unittest discover` ran **28 tests with no failures or errors** at `e436d6a`.
- Recruiter and administrator flow: register → save company profile → confirm publishing is blocked while pending → approve → publish.
- Student flow: register → log out → log back in → save profile → upload a PDF resume → find the listing → apply → withdraw.
- **Phase 4 result: 10 of 20 SRS functional requirements verified (50%).**

## 3. Team contributions beyond the feature count

| Team member | Shared work and supporting deliverables | Merged PRs |
|---|---|---|
| Marawan Abdulrahim | Set up the Flask app factory, `uv` dependency management, and Docker/Gunicorn runtime. Built the 14-table SQLite schema, transaction service, and `init-db`. Added the account repository, shared UI and session guards, then connected Rabie’s routes to login, navigation, templates, and form protection. | [#1][1], [#2][2], [#3][3], [#5][5], [#6][6] |
| Rabie Alsayed | Built private resume and snapshot storage, demo account seed data, and append-only application history. Added student workflow tests, fixtures, and the student user guide. | [#4][4] |
| Nezar Muhammad | Added recruiter and admin navigation for the company, approval, and listing flows. Wrote tests for listing validation and persistence, recruiter approval, and rejection. | [#8][8], [#9][9], [#10][10], [#11][11] |

## 4. Scheduled for Phase 5

The following requirements are outside the 10 counted for Phase 4. Early implementation is noted where present; it is not a claim of final acceptance.

| SRS ID and requirement | Owner | Phase 5 status |
|---|---|---|
| FR-06 Saved Listings | Marawan | Scheduled |
| FR-09 Application Tracking | Rabie | History page and route merged in [#4][4] and [#6][6]; final timing verification remains. |
| FR-10 Interview Responses | Rabie | Response page and route merged in [#4][4] and [#6][6]; verify with recruiter scheduling. |
| FR-11 In-App Notifications | Marawan | Some events already write notifications; the complete notification workflow remains. |
| FR-14 Listing Management | Nezar | Scheduled |
| FR-15 Applicant Review | Nezar | Scheduled |
| FR-16 Application Status Updates | Rabie | Update endpoint merged in [#4][4] and [#6][6]; recruiter dossier integration remains. |
| FR-17 Interview Scheduling and Changes | Nezar | Scheduled |
| FR-19 Account and Listing Moderation | Nezar | Scheduled |
| FR-20 Platform Statistics | Marawan | Scheduled |

Formal verification of NFR-01 through NFR-05 is scheduled for Phase 5. Existing tests provide early evidence for access control, password hashing, status history and responsive structure.

[1]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/1
[2]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/2
[3]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/3
[4]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/4
[5]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/5
[6]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/6
[8]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/8
[9]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/9
[10]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/10
[11]: https://github.com/Marawanelbalal/CSAI203-Career-Platform/pull/11
