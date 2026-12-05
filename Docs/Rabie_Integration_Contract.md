# Rabie Feature Integration Contract

Rabie's models use the repository's `current_app.extensions["database"]` service and its `connection()` / `transaction()` context managers. Resume and snapshot files use `src.services.file_store.FileStore` under `app.instance_path/private/`.

## Shared integration needed

- Marawan's `src.controllers.base_controller.BaseController` must implement the documented `requireRole(roles)` and `render(template, context)` methods. Rabie's controller routes use the session key `user_id`; the auth/session implementation must set it after login and deny suspended accounts.
- Marawan's `src/__init__.py:create_app()` must import and call `register_rabie_blueprints(app)` from `src.controllers.rabie_routes`. That helper already registers the five Rabie blueprints.
- Nezar's `src/templates/base.html` must provide the shared blocks `title` and `content`, include the viewport meta tag, render flashed messages, and load `src/static/css/style.css`.
- Nezar's `src/templates/review/dossier.html` should post recruiter status changes to `application_review.change_status`, with `status` and `comment` form fields. Rabie owns the model/controller endpoint; the dossier template is Nezar-owned.
- `deployment/schema.sql` remains the shared schema source. Its table/column names must continue to match the committed schema used by Rabie's models.
- Rabie's NFR-04 change adds `status_history_immutable_update` and `status_history_immutable_delete` triggers to that shared schema; preserve these two triggers when merging schema changes.

## Current integration state

The linked repository's `BaseController`, auth controller, base template, and app-factory blueprint registration are incomplete. The feature code is written against the documented design contract; full route-level testing and screenshot evidence must wait until those shared files are completed. No teammate-owned implementation has been replaced here.
