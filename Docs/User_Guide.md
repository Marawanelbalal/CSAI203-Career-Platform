# Internship & Career Portal — Run and Role Guide

This guide shows how to start the portal and use it as a Student, Recruiter, or Administrator. The current branch includes student features (profile, resumes, search, saved listings, applications, interview responses, notifications), recruiter company profiles and listing publishing, and administrator recruiter approval and platform statistics.

## 1. Run the portal locally

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Run these commands from the repository root (`Project/CSAI203-Career-Platform`).

```sh
uv sync --locked
uv run --locked flask --app wsgi:app init-db
```

Create a local `.env` file if you do not already have one. It is ignored by Git.

```sh
uv run --locked python -c "from pathlib import Path; from secrets import token_hex; Path('.env').open('x', encoding='utf-8').write('CAREER_PORTAL_SECRET_KEY=' + token_hex(32) + '\n')"
```

Seed one administrator, two students, and two recruiters. Choose your own passwords that are at least eight characters and contain a letter and a digit.

PowerShell:

```powershell
$env:SEED_ADMIN_PASSWORD = "ChooseAdmin123"
$env:SEED_STUDENT_1_PASSWORD = "ChooseStudent123"
$env:SEED_STUDENT_2_PASSWORD = "ChooseStudent123"
$env:SEED_RECRUITER_1_PASSWORD = "ChooseRecruiter123"
$env:SEED_RECRUITER_2_PASSWORD = "ChooseRecruiter123"
uv run --locked python -m deployment.seed
```

macOS or Linux:

```sh
SEED_ADMIN_PASSWORD=ChooseAdmin123 SEED_STUDENT_1_PASSWORD=ChooseStudent123 SEED_STUDENT_2_PASSWORD=ChooseStudent123 SEED_RECRUITER_1_PASSWORD=ChooseRecruiter123 SEED_RECRUITER_2_PASSWORD=ChooseRecruiter123 uv run --locked python -m deployment.seed
```

Start the app:

```sh
uv run --locked flask --app wsgi:app run --debug --port 8000
```

Open <http://localhost:8000>. The seeded logins are:

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@example.test` | value of `SEED_ADMIN_PASSWORD` |
| Student | `student1@example.test` | value of `SEED_STUDENT_1_PASSWORD` |
| Student | `student2@example.test` | value of `SEED_STUDENT_2_PASSWORD` |
| Recruiter | `recruiter1@example.test` | value of `SEED_RECRUITER_1_PASSWORD` |
| Recruiter | `recruiter2@example.test` | value of `SEED_RECRUITER_2_PASSWORD` |

Set `CAREER_PORTAL_DATABASE` to use another SQLite file. Existing data is kept when `init-db` or the seed command runs again.

## 2. Run with Docker (optional)

```sh
docker build -t career-portal .
docker run --rm -v career-portal-data:/app/instance career-portal /app/.venv/bin/flask --app wsgi:app init-db
```

Create `.env` (runtime secret) and `.env.seed` (the five `SEED_*_PASSWORD` values) as described above, then seed and start:

```sh
docker run --rm --env-file .env.seed -v career-portal-data:/app/instance career-portal /app/.venv/bin/python -m deployment.seed
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 -v career-portal-data:/app/instance career-portal
```

## 3. Student view

Use `student1@example.test` or create a Student account at **Register**.

1. **Complete your profile.** Open **My profile** and enter your full name, university, major, expected graduation year, phone, skills, bio, and optional GPA. Names cannot contain numbers, phone numbers use digits with an optional leading `+`, and the graduation year must be a four-digit year from the previous year through eight years ahead.
2. **Upload resumes.** Open **Resumes** and upload a PDF or DOCX up to 5 MB. You can keep up to five files, choose a default, and delete files.
3. **Find opportunities.** Open **Listings** and search by title, company, or skill. Filter by type, location, field, work mode, pay, and deadline, or sort by newest or nearest deadline.
4. **Save listings.** On a listing page choose **Save listing**. The listing appears under **Saved** in the top navigation. You can remove it there or from the listing page. Closed, expired, or removed listings cannot be saved, and saved listings that are no longer open show a **No longer open** badge and cannot be opened from **Saved**.
5. **Apply.** Open an eligible listing and choose **Apply**. Your profile needs a full name, university, major, and graduation year. Choose a resume, add an optional cover note (up to 1,000 characters), and answer every screening question (up to 2,000 characters each). Active duplicate applications are rejected.
6. **Track applications.** Open **Applications** to see each status. Choose **History** for status updates and recruiter comments, or **Withdraw** to withdraw an active application.
7. **Interview invitations.** Use the **Interview invitations** link on the **Applications** page to view scheduled interviews. Accept, decline, or request a reschedule; a reschedule request needs a comment (comments are limited to 500 characters).
8. **Notifications.** Use **Notifications** in the top navigation. The badge shows unread items from the last 90 days, newest first. Mark one notification or all notifications as read.

## 4. Recruiter view

Register as a Recruiter with your company or affiliation name, or use a seeded recruiter. New recruiter accounts start as **Pending approval**.

1. **Complete your company profile.** Open **Company profile** and add your company name, industry, size, location, website (`http://` or `https://`), contact email, and description. You can do this while approval is pending.
2. **Wait for administrator approval.** Pending recruiters cannot publish listings. After approval, **Post listing** appears in the top navigation and the dashboard no longer shows the pending notice.
3. **Publish a listing.** Open **Post listing** and fill in the title (5-150 characters), type, career field, location, work mode, pay, openings (1-1000), and a future deadline in Cairo time. Add the description, requirements, and skills, plus up to five optional screening questions (300 characters each). After publishing, the listing appears in student search immediately.
4. **Notifications.** The **Notifications** inbox receives application submissions, withdrawals, interview responses, and your approval or rejection decision. For a rejected recruiter account, the dashboard also shows the administrator's reason.

The recruiter applicant list, applicant dossier, and status-update screens are still placeholders in this branch; their backend routes exist, but those pages are not yet linked in the recruiter navigation.

## 5. Administrator view

Administrators are created by the seed command or the command line; public registration only creates Students and Recruiters. Log in as `admin@example.test`.

1. **Review recruiters.** Open **Pending recruiters** and choose **Review** on a recruiter. Check the company and contact details, then choose **Approve** or **Reject**. Rejecting requires a reason (up to 500 characters). The decision is saved once and the recruiter receives an in-app notification.
2. **View platform statistics.** Open **Statistics**. The default range is the last 30 Cairo calendar days. Pick a start and end date and choose **Show statistics** to see:
   - users created in the range, by role;
   - active listings (current snapshot);
   - applications submitted in the range, by status;
   - scheduled interviews (current snapshot);
   - applications per listing for the range, up to the top 10 listings.
3. **Export CSV.** Choose **Export CSV** to download the same figures as a CSV file that opens in Excel or another spreadsheet app. The export uses the selected date range, or the last 30 Cairo days when no range is selected. Invalid ranges show a message instead of figures.
4. **Notifications.** The **Notifications** inbox works for administrators as well.

The administrator account-moderation and listing-moderation screens are still placeholders in this branch.

## 6. Tests

```sh
uv run --locked python -m unittest discover
```
