# Internship & Career Portal

A CSAI 203 web app for students to find internships and jobs and for recruiters to publish listings and review applications.

**Team:** Marawan Abdulrahim, Rabie Alsayed, and Nezar Muhammad.

## Local demo with all three roles

From the repository root with [uv](https://docs.astral.sh/uv/getting-started/installation/) installed:

```sh
uv run --locked python -m deployment.seed
uv run --locked flask --app wsgi:app run --port 8000
```

Open <http://localhost:8000/login> with a login printed by the first command. No environment variables or separate database setup are required. Run the seed again to display generated logins without resetting accounts. See the [role guide](Docs/User_Guide.md) for the demo scenarios.

## Run with Docker

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows or macOS. On Linux, use [Docker Engine](https://docs.docker.com/engine/install/) or Docker Desktop. On Windows, use Linux containers.

Create the local `.env` shown below, then run these commands from the repository root:

```sh
docker build -t career-portal .
docker run --rm -v career-portal-data:/app/instance career-portal /app/.venv/bin/flask --app wsgi:app init-db
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 -v career-portal-data:/app/instance career-portal
```

Open <http://localhost:8000/register> to create an account. Press Ctrl+C to stop the container.

The named volume holds the database and private files. Stop the app before backing up the volume. Restore the backup to a volume mounted at `/app/instance`.

## Run without Docker

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```sh
uv sync --locked
uv run --locked flask --app wsgi:app init-db
```

Create an ignored `.env` file at the repository root if you do not already have one:

```sh
uv run --locked python -c "from pathlib import Path; from secrets import token_hex; Path('.env').open('x', encoding='utf-8').write('CAREER_PORTAL_SECRET_KEY=' + token_hex(32) + '\n')"
```

Start the app. Debug mode reloads code and templates during local development:

```sh
uv run --locked flask --app wsgi:app run --debug --port 8000
```

`init-db` creates `instance/career_portal.db` without clearing existing data. Set `CAREER_PORTAL_DATABASE` to use another file.
The app loads `.env` at startup. Existing environment variables take precedence. In Dokploy, set a separate `CAREER_PORTAL_SECRET_KEY` and `CAREER_PORTAL_SECURE_COOKIES=1` in Environment Settings. The local `.env` stays out of Git and the Docker image.

## Storage conventions

Keep application SQL and private file storage in `src/repositories/`. For example, `src/models/interview_slot.py` uses the interview, applicant, history and notification repositories in the same transaction.

- Controllers call models. Models enforce business rules and control transaction boundaries. `Database` handles SQLite connections and schema initialization.
- Share one connection across repositories participating in a write transaction. Store timestamps as UTC text in the form `YYYY-MM-DDTHH:MM:SS.sssZ`.
- `user_account.register()` shows how a model uses `AccountRepository` to write the account and its role profile in one transaction.
- Run `init-db` once after updating. It enables SQLite write-ahead logging and creates missing tables and indexes without clearing records. Keep the database on local storage and back up the entire instance directory with the app stopped.

For resumes and application snapshots, validate uploads and authorize downloads in the feature. Discard newly staged files if the database write rolls back.

## Project documents

- [Run and role guide](Docs/User_Guide.md) — setup plus Student, Recruiter, and Administrator walkthroughs
- [Submitted SRS](Docs/CSAI203_SRS_Team00_202402293.pdf)
- [Design](Docs/CSAI203_Design_Team00_202402293.pdf)
- [Phase 4 traceability report](Docs/Phase4_Traceability_Report.md)
