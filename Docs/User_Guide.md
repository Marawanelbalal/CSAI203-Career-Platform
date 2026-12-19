# Internship & Career Portal — Run and Role Guide

This guide shows how to start the portal and use it as a Student, Recruiter, or Administrator. The current branch includes student features (profile, resumes, search, saved listings, applications, interview responses, notifications), recruiter company profiles and listing publishing, and administrator recruiter approval and platform statistics.

## 1. Run the portal locally

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Run these commands from the repository root (`Project/CSAI203-Career-Platform`).

```sh
uv run --locked python -m deployment.seed
uv run --locked flask --app wsgi:app run --port 8000
```

Open <http://localhost:8000/login>. The seed initializes the database and prints the demo logins. Use separate browser profiles to try multiple roles at once.

| Email on a fresh demo | What to try |
|---|---|
| `admin@example.test` | Review a pending recruiter and a listing report, then open Statistics. |
| `student1@example.test` | Open Saved, export application history, respond to the interview or apply with the sample resume. |
| `student2@example.test` | Start with an empty application history. Upload a resume and try a fresh application. |
| `student3@example.test`, `student4@example.test` | Compare application statuses and respond to scheduled interviews. |
| `student5@example.test` | Use the uploaded resume to apply for a first role. |
| `recruiter1@example.test` | Open Notifications or publish another listing as an approved recruiter. |
| `recruiter2@example.test` | Edit the company profile while waiting for administrator approval. |
| `recruiter3@example.test` to `recruiter5@example.test` | Review candidates across the other approved companies. |

A fresh demo has 100 listings, four resumes, seven applications and three interview invitations. On smaller screens, open **Menu** to access the role navigation and account actions.

Run the seed again to see the same generated credentials. It does not reset passwords, change existing approvals or recreate deleted examples. Demo keys live in the ignored `instance/` directory. Keep them private. If you set a password override from `deployment/.env.example`, use that value instead. In Dokploy, run `python -m deployment.seed` once in the container terminal to create the same accounts and examples.

## 2. Run the demo with Docker (optional)

```sh
docker build -t career-portal .
docker run --rm -v career-portal-data:/app/instance career-portal /app/.venv/bin/python -m deployment.seed
docker run --rm -p 127.0.0.1:8000:8000 -v career-portal-data:/app/instance career-portal
```

## 3. Student view

Use `student1@example.test` or create a Student account at **Register**.

1. **Complete your profile.** Open **My profile** and enter your full name, university, major, expected graduation year, phone, skills, bio, and optional GPA. Names cannot contain numbers, phone numbers use digits with an optional leading `+`, and the graduation year must be a four-digit year from the previous year through eight years ahead.
2. **Upload resumes.** Open **Resumes** and upload a PDF or DOCX up to 5 MB. You can keep up to five files, choose a default, and delete files.
3. **Find opportunities.** Open **Listings** and search by title, company, or skill. Enter either or both monthly EGP limits to find overlapping pay ranges. Unpaid counts as zero. Listings without a known amount are excluded when a limit is set. Open **More filters & sorting** for type, location, field, work mode, paid/unpaid, deadline and ordering.
4. **Save listings.** On a listing page choose **Save listing**. The listing appears under **Saved** in the top navigation. You can remove it there or from the listing page. Closed, expired, or removed listings cannot be saved, and saved listings that are no longer open show a **No longer open** badge and cannot be opened from **Saved**.
5. **Apply.** Open an eligible listing and choose **Apply**. Your profile needs a full name, university, major, and graduation year. Choose a resume, add an optional cover note (up to 1,000 characters), and answer every screening question (up to 2,000 characters each). Active duplicate applications are rejected.
6. **Track applications.** Open **Applications** to see each status. Choose **History** for status updates and recruiter comments, or **Withdraw** to withdraw an active application.
7. **Interview invitations.** Use the **Interview invitations** link on the **Applications** page to view scheduled interviews. Accept, decline, or request a reschedule; a reschedule request needs a comment (comments are limited to 500 characters).
8. **Notifications.** Use **Notifications** in the top navigation. The badge shows unread items from the last 90 days, newest first. Mark one notification or all notifications as read.

## 4. Recruiter view

Register as a Recruiter with your company or affiliation name, or use a seeded recruiter. New registrations start as **Pending approval**. The first demo recruiter is already approved.

1. **Complete your company profile.** Open **Company profile** and add your company name, industry, size, location, website (`http://` or `https://`), contact email, and description. You can do this while approval is pending.
2. **Wait for administrator approval.** Pending recruiters cannot publish listings. After approval, **Post listing** appears in the top navigation and the dashboard no longer shows the pending notice.
3. **Publish a listing.** Open **Post listing** and fill in the title (5-150 characters), type, career field, location, work mode, pay, openings (1-1000), and a future deadline in Cairo time. Add the description, requirements, and skills, plus up to five optional screening questions (300 characters each). After publishing, the listing appears in student search immediately.
4. **Notifications.** The **Notifications** inbox receives application submissions, withdrawals, interview responses, and your approval or rejection decision. For a rejected recruiter account, the dashboard also shows the administrator's reason.

5. **Review applicants.** In **My listings**, choose the applicant count and open a candidate. Review the submitted resume, save a private note or change the status. Shortlist the candidate to schedule an interview. Open **Interviews** to reschedule or cancel.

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

5. **Moderation.** Use **Accounts** to suspend or reactivate users. Use **Listing reports** to review complaints and **Moderate listings** to hide or restore a listing with a reason.

## 6. Tests

```sh
uv run --locked python -m unittest discover
```
