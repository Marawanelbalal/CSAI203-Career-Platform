# Bonus Claim 1A: Flask Blueprints

**Lead:** Nezar Muhammad  
**Evidence test:** `tests/test_blueprints.py`

The portal registers 53 routes. Apart from Flask's `static` route and the `/healthz` check, every route belongs to one of 17 domain blueprints registered in `create_app()` (`src/__init__.py`).

## What the test verifies

1. Every route except `static` and `health` is registered through a blueprint.
2. Every route has an entry in the test's access table. A new route that is not added to the table fails the test, so new endpoints cannot skip the review.
3. A signed-out visitor gets 403 on every protected route and method.
4. A student, an approved recruiter, a pending recruiter and an administrator each get 403 on every route that belongs to another role. POST requests carry a valid CSRF token, so the role guard is what refuses them.
5. Each role still reaches its own main pages with 200.

## Routes by blueprint

In the tables, "Recruiter" means an approved recruiter and "Pending recruiter" one still waiting for approval.

### `(application)` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/healthz` | GET | Public |
| `/static/<path:filename>` | GET | Public |

### `applicants` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/recruiter/applications/<int:application_id>` | GET | Recruiter |
| `/recruiter/applications/<int:application_id>/note` | GET, POST | Recruiter |
| `/recruiter/applications/<int:application_id>/resume` | GET | Recruiter |
| `/recruiter/listings/<int:listing_id>/applicants` | GET | Recruiter |

### `application_review` (Rabie)

| Route | Methods | Allowed roles |
|---|---|---|
| `/applications/<int:application_id>/status` | POST | Pending recruiter, Recruiter |

### `applications` (Rabie)

| Route | Methods | Allowed roles |
|---|---|---|
| `/applications` | GET | Student |
| `/applications/<int:application_id>/history` | GET | Student |
| `/applications/<int:application_id>/withdraw` | POST | Student |
| `/applications/history.csv` | GET | Student |
| `/listings/<int:listing_id>/apply` | GET, POST | Student |

### `approval` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/admin/recruiters` | GET | Administrator |
| `/admin/recruiters/<int:recruiter_id>` | GET, POST | Administrator |

### `auth` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/` | GET | Public |
| `/dashboard` | GET | Administrator, Pending recruiter, Recruiter, Student |
| `/login` | GET, POST | Public |
| `/logout` | POST | Public |
| `/register` | GET, POST | Public |

### `interview_schedule` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/recruiter/applications/<int:application_id>/interview` | GET, POST | Recruiter |
| `/recruiter/interviews` | GET | Recruiter |
| `/recruiter/interviews/<int:slot_id>/cancel` | POST | Recruiter |
| `/recruiter/interviews/<int:slot_id>/edit` | GET, POST | Recruiter |

### `listing` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/company` | GET, POST | Pending recruiter, Recruiter |
| `/recruiter/listings` | GET | Recruiter |
| `/recruiter/listings/<int:listing_id>/delete` | POST | Recruiter |
| `/recruiter/listings/<int:listing_id>/edit` | GET, POST | Recruiter |
| `/recruiter/listings/<int:listing_id>/state` | POST | Recruiter |
| `/recruiter/listings/new` | GET, POST | Recruiter |

### `listing_reports` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/admin/reports` | GET | Administrator |
| `/admin/reports/<int:report_id>/review` | POST | Administrator |
| `/listings/<int:listing_id>/report` | POST | Student |

### `listing_search` (Rabie)

| Route | Methods | Allowed roles |
|---|---|---|
| `/listings` | GET | Student |
| `/listings/<int:listing_id>` | GET | Student |
| `/recommendations` | GET | Student |

### `moderation` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/admin/accounts` | GET | Administrator |
| `/admin/accounts/<int:user_id>/state` | POST | Administrator |
| `/admin/listings` | GET | Administrator |
| `/admin/listings/<int:listing_id>/visibility` | POST | Administrator |

### `notifications` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/notifications` | GET | Administrator, Pending recruiter, Recruiter, Student |
| `/notifications/<int:notification_id>/read` | POST | Administrator, Pending recruiter, Recruiter, Student |
| `/notifications/read-all` | POST | Administrator, Pending recruiter, Recruiter, Student |

### `password` (Nezar)

| Route | Methods | Allowed roles |
|---|---|---|
| `/account/password` | GET, POST | Administrator, Pending recruiter, Recruiter, Student |

### `profile` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/profile` | GET, POST | Student |

### `reports` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/admin/statistics` | GET | Administrator |
| `/admin/statistics/export.csv` | GET | Administrator |

### `resumes` (Rabie)

| Route | Methods | Allowed roles |
|---|---|---|
| `/profile/resumes` | GET, POST | Student |

### `saved` (Marawan)

| Route | Methods | Allowed roles |
|---|---|---|
| `/listings/<int:listing_id>/save` | POST | Student |
| `/saved-listings` | GET | Student |
| `/saved-listings/<int:listing_id>/remove` | POST | Student |

### `student_interviews` (Rabie)

| Route | Methods | Allowed roles |
|---|---|---|
| `/interviews` | GET | Student |
| `/interviews/<int:interview_id>/calendar` | GET | Student |
| `/interviews/<int:interview_id>/respond` | POST | Student |

## Finding

`POST /applications/<id>/status` (`application_review`, FR-16) checks only the Recruiter role in the controller. A pending recruiter is not refused with 403 there; the model then refuses the change because it requires an approved owner, so no data changes. Using `requireApprovedRecruiter()` and `requireCsrf()` in that controller would make it consistent with the other recruiter routes.
