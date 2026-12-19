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
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 -v career-portal-data:/app/instance career-portal
```

Open <http://localhost:8000/register> to create an account. Press Ctrl+C to stop the container.

The named volume holds the database and private files. Stop the app before backing up the volume. Restore the backup to a volume mounted at `/app/instance`.

## Deploy on Dokploy

1. Create an **Application** from the repository. Select the Dockerfile build type, `Dockerfile` at the repository root, and build context `.`. Leave the start command empty. The image initializes SQLite before starting Gunicorn.
2. Set `CAREER_PORTAL_ENV=production` and `CAREER_PORTAL_SECRET_KEY` in **Environment Settings**. Generate the key once with `python -c "import secrets; print(secrets.token_hex(32))"`. Keep it across redeploys. Leave `CAREER_PORTAL_DATABASE` unset.
3. Mount a named Docker **volume** such as `career-portal-data` at `/app/instance`. Use one replica on the same host, with stop-first updates. The app runs as `10001:10001`; an existing mount must be writable by that user. Do not mount over `/app`.
4. Configure the domain with HTTPS and container port **8000** (HTTP internally). Use `/healthz` for the health check. Production cookies require HTTPS. Deploy and check the logs for database initialization and Gunicorn startup.
5. Before opening registration, run `python -m deployment.seed` once in the running container's terminal. This creates the administrator, five students, five recruiters, 100 listings, resumes, applications and interviews. Save the printed credentials privately. To choose the administrator login, set `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` in Dokploy before the first seed. Rerunning preserves existing passwords and does not duplicate the examples. Keep the seed out of the start command so credentials stay out of deployment logs.
6. Check `https://YOUR-DOMAIN/healthz` returns `ok`, sign in, and verify the account survives a redeploy. Keep the same volume and secret.

**Backup and rollback:** Stop the app before copying the entire instance volume, including SQLite files, resumes and application snapshots. On the Docker host, use the actual Dokploy volume name and a private backup directory, for example:

```sh
mkdir -p -m 700 /var/backups/career-portal
docker run --rm -v career-portal-data:/data:ro -v /var/backups/career-portal:/backup alpine tar -czf /backup/instance-$(date +%Y%m%d-%H%M%S).tgz -C /data .
```

For rollback, redeploy the previous image with the same compatible volume. If restoring data, extract the chosen archive as root into a **new** volume (`tar -xzf /backup/ARCHIVE.tgz -C /data` with the backup directory mounted read-only and the new volume at `/data`). Switch the app to that volume and verify login and downloads before retiring the old one. A restore excludes changes made after the backup.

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
The app loads `.env` at startup. Existing environment variables take precedence. Production enables secure cookies automatically. The local `.env` stays out of Git and the Docker image.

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
