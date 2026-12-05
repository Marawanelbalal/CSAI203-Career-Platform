# Rabie Feature Integration Contract

Rabie's models use the repository's `current_app.extensions["database"]` service and its `connection()` / `transaction()` context managers. Resume and snapshot files use `src.services.file_store.FileStore` under `app.instance_path/private/`.

## Shared integration needed

- `BaseController` supports `requireRole(roles)` and `render(template, context)`. Session loading sets `user_id` from the validated account and rejects expired, revoked, or suspended sessions.
- `create_app()` calls `register_rabie_blueprints(app)` to register the five workflow blueprints. Student navigation links to Listings, Resumes, and Applications.
- `base.html` inherits the portal layout, renders flashed messages, and loads `src/static/css/style.css` for the workflow pages.
- The recruiter dossier form should post to `application_review.change_status` with `status`, `comment`, and `csrf_token`. Rabie owns the endpoint; the dossier template is Nezar-owned.
- `deployment/schema.sql` remains the shared schema source. Its table/column names must continue to match the committed schema used by Rabie's models.
- Rabie's NFR-04 change adds `status_history_immutable_update` and `status_history_immutable_delete` triggers to that shared schema; preserve these two triggers when merging schema changes.

## Current integration state

The student pages are reachable after signing in. To submit an application, a student needs a complete academic profile, a resume, and an open listing. Recruiter status updates still need the dossier form as their browser entry point.
