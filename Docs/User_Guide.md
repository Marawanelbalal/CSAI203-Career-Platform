# Internship & Career Portal — Student User Guide

This guide covers Rabie's student workflows: resume management, listing search, application submission and withdrawal, application tracking, and interview responses.

## Requirements and local setup

Install Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root:

```sh
uv sync --locked
uv run --locked flask --app wsgi:app init-db
uv run --locked flask --app wsgi:app run --port 8000
```

Open <http://localhost:8000>. The application factory must register Rabie's feature blueprints, and the shared base template must be present before these screens are reachable.

To create development accounts, initialize the database first, set `SEED_ADMIN_PASSWORD`, `SEED_STUDENT_1_PASSWORD`, `SEED_STUDENT_2_PASSWORD`, `SEED_RECRUITER_1_PASSWORD`, and `SEED_RECRUITER_2_PASSWORD` in the environment, then run `uv run --locked python -m deployment.seed`. Each password must be at least eight characters and contain a letter and a digit. The demo accounts use `@example.test` addresses; the seed script does not contain passwords.

## Resumes

Open **Profile → Resumes**. Upload a PDF or DOCX file no larger than 5 MB. The first file becomes the default. You can select a different default or delete a file; each student can keep up to five resumes. Deleting a resume leaves existing application snapshots intact.

## Search and apply

Open **Listings**. Search by listing title, company, or skill. Combine type, location, field, work mode, pay, and deadline filters. Sort by newest or nearest deadline. Search shows ten listings per page and excludes closed, removed, and expired listings.

Open an eligible listing and select **Apply**. Your profile needs your full name, university, major, and expected graduation year. Choose a resume, answer all screening questions, and optionally add a cover note up to 1,000 characters. The portal saves a private copy of the selected resume with the application and prevents duplicate active applications.

## Track or withdraw

Open **Applications** to view current statuses. Select **History** to see chronological updates, their Cairo-local timestamps, and recruiter comments. Select **Withdraw** and confirm to withdraw an active application. Rejected and already withdrawn applications cannot be withdrawn. You can apply again after withdrawal while the listing remains open.

## Interview invitations

Open **Interviews** to review the scheduled date and time, duration, mode, and location or meeting link. Respond by accepting, declining, or requesting a reschedule. Include a comment with a reschedule request; the recruiter receives an in-app notification.

## Private files

Resume uploads and application snapshots are stored under the instance's private directory, outside Flask's static web path. Download routes must authorize the owner or the listing's recruiter before opening any private file.
