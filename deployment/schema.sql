BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('Student', 'Recruiter', 'Administrator')),
    state TEXT NOT NULL DEFAULT 'Active' CHECK (state IN ('Active', 'Suspended')),
    failed_count INTEGER NOT NULL DEFAULT 0 CHECK (failed_count >= 0),
    locked_until TEXT,
    session_version INTEGER NOT NULL DEFAULT 0 CHECK (session_version >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS students (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    university TEXT,
    major TEXT,
    graduation_year INTEGER,
    phone TEXT,
    skills TEXT,
    bio TEXT,
    gpa REAL CHECK (gpa BETWEEN 0.0 AND 4.0)
);

CREATE TABLE IF NOT EXISTS recruiters (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    approval TEXT NOT NULL DEFAULT 'Pending' CHECK (approval IN ('Pending', 'Approved', 'Rejected')),
    reason TEXT,
    decided_by INTEGER REFERENCES users(id),
    decided_at TEXT,
    CHECK (approval <> 'Rejected' OR length(trim(coalesce(reason, ''))) > 0)
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY,
    recruiter_id INTEGER NOT NULL UNIQUE REFERENCES recruiters(user_id),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    industry TEXT,
    size TEXT,
    location TEXT,
    website TEXT,
    description TEXT,
    contact_email TEXT
);

CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    title TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('Internship', 'Job')),
    description TEXT NOT NULL,
    requirements TEXT NOT NULL,
    skills TEXT NOT NULL,
    field TEXT NOT NULL,
    location TEXT NOT NULL,
    mode TEXT NOT NULL,
    pay TEXT NOT NULL,
    openings INTEGER NOT NULL CHECK (openings > 0),
    deadline TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'Open' CHECK (state IN ('Open', 'Closed')),
    removed INTEGER NOT NULL DEFAULT 0 CHECK (removed IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS listing_reports (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(user_id),
    listing_id INTEGER REFERENCES listings(id) ON DELETE SET NULL,
    listing_title TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (length(trim(reason)) BETWEEN 1 AND 500),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    state TEXT NOT NULL DEFAULT 'Pending',
    reviewer_id INTEGER REFERENCES users(id),
    reviewed_at TEXT,
    CHECK ((state = 'Pending' AND reviewer_id IS NULL AND reviewed_at IS NULL)
        OR (state = 'Reviewed' AND reviewer_id IS NOT NULL AND reviewed_at IS NOT NULL))
);

CREATE UNIQUE INDEX IF NOT EXISTS one_pending_listing_report
    ON listing_reports(student_id, listing_id) WHERE state = 'Pending';

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK (position >= 0),
    prompt TEXT NOT NULL,
    UNIQUE (listing_id, position)
);

CREATE TABLE IF NOT EXISTS bookmarks (
    student_id INTEGER NOT NULL REFERENCES students(user_id),
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (student_id, listing_id)
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(user_id),
    storage_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    mime TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK (size_bytes BETWEEN 1 AND 5242880),
    is_default INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(user_id),
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'Submitted' CHECK (status IN (
        'Submitted', 'Under Review', 'Shortlisted', 'Interview Scheduled', 'Offer Made', 'Rejected', 'Withdrawn'
    )),
    snapshot_key TEXT NOT NULL UNIQUE,
    snapshot_name TEXT NOT NULL,
    snapshot_mime TEXT NOT NULL,
    cover_note TEXT CHECK (length(cover_note) <= 1000),
    submitted_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id),
    position INTEGER NOT NULL CHECK (position >= 0),
    prompt TEXT NOT NULL,
    answer TEXT NOT NULL,
    UNIQUE (application_id, position)
);

CREATE TABLE IF NOT EXISTS status_history (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id),
    actor_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL CHECK (status IN (
        'Submitted', 'Under Review', 'Shortlisted', 'Interview Scheduled', 'Offer Made', 'Rejected', 'Withdrawn'
    )),
    comment TEXT,
    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    CHECK (status <> 'Rejected' OR length(trim(coalesce(comment, ''))) > 0)
);

CREATE TRIGGER IF NOT EXISTS status_history_immutable_update
BEFORE UPDATE ON status_history
BEGIN
    SELECT RAISE(ABORT, 'status history is append-only');
END;

CREATE TRIGGER IF NOT EXISTS status_history_immutable_delete
BEFORE DELETE ON status_history
BEGIN
    SELECT RAISE(ABORT, 'status history is append-only');
END;

CREATE TABLE IF NOT EXISTS interview_slots (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES applications(id),
    start_at TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 15 AND 180),
    mode TEXT NOT NULL,
    location_or_url TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'Proposed' CHECK (state IN (
        'Proposed', 'Accepted', 'Declined', 'Reschedule requested', 'Canceled'
    )),
    response_comment TEXT,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY,
    recipient_id INTEGER NOT NULL REFERENCES users(id),
    event_key TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    read_at TEXT,
    UNIQUE (recipient_id, event_key)
);

CREATE TABLE IF NOT EXISTS audit_entries (
    id INTEGER PRIMARY KEY,
    actor_id INTEGER NOT NULL REFERENCES users(id),
    target_user_id INTEGER REFERENCES users(id),
    target_listing_id INTEGER REFERENCES listings(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    reason TEXT,
    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS applicant_notes (
    application_id INTEGER PRIMARY KEY REFERENCES applications(id),
    author_id INTEGER NOT NULL REFERENCES recruiters(user_id),
    body TEXT NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 2000),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE UNIQUE INDEX IF NOT EXISTS one_default_resume
    ON resumes(student_id) WHERE is_default = 1;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_application
    ON applications(student_id, listing_id) WHERE status NOT IN ('Rejected', 'Withdrawn');
CREATE INDEX IF NOT EXISTS open_listing_deadline
    ON listings(deadline) WHERE state = 'Open' AND removed = 0;
CREATE INDEX IF NOT EXISTS application_listing_status ON applications(listing_id, status);
CREATE INDEX IF NOT EXISTS application_history ON status_history(application_id, occurred_at);
CREATE INDEX IF NOT EXISTS interview_start ON interview_slots(application_id, start_at);
CREATE INDEX IF NOT EXISTS recipient_notifications ON notifications(recipient_id, created_at);

COMMIT;
