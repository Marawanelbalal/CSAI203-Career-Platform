"""Run with uv run --locked python -m deployment.seed."""

import hmac
import os
import secrets
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import bcrypt
from werkzeug.datastructures import FileStorage

from src import create_app
from src.models.resume import ALLOWED_EXTENSIONS
from src.services.file_store import FileStore
from src.services.notification_service import NotificationService


def local_key(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return path.read_text(encoding="ascii").strip()
    key = secrets.token_hex(32)
    with os.fdopen(fd, "w", encoding="ascii") as file:
        file.write(key)
    return key


def demo_resume():
    stream = BytesIO()
    with ZipFile(stream, "w") as doc:
        doc.writestr("[Content_Types].xml", '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
          <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
          <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        </Types>''')
        doc.writestr("_rels/.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
          <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
        </Relationships>''')
        doc.writestr("word/document.xml", '''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
          <w:p><w:r><w:t>Nour Hassan | Computer Science | Zewail City</w:t></w:r></w:p>
          <w:p><w:r><w:t>Skills: Python, Flask, SQL. Built a course planner with SQLite.</w:t></w:r></w:p>
        </w:body></w:document>''')
    stream.seek(0)
    return FileStorage(stream, filename="Nour-Hassan.docx")


def add_examples(db, admin, student, recruiter, files):
    db.execute("UPDATE recruiters SET approval='Approved', decided_by=?, "
               "decided_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE user_id=?", (admin, recruiter))
    company = db.execute("SELECT id FROM companies WHERE recruiter_id=?", (recruiter,)).fetchone()[0]
    listings = []
    for title, field, skills, mode, description in (
        ("Backend Intern", "Software", "Python, Flask, SQL", "Hybrid", "Build APIs for a campus booking system."),
        ("Data Analyst", "Analytics", "SQL, Excel", "Remote", "Turn survey results into weekly dashboards."),
        ("Product Design Intern", "Design", "Figma, Research", "On-site", "Test mobile prototypes with students."),
    ):
        listings.append(db.execute(
            "INSERT INTO listings(company_id,title,kind,field,skills,mode,description,requirements,location,pay,openings,deadline) "
            "VALUES (?,?,?,?,?,?,?,'Share a relevant project','Cairo','Paid',2,strftime('%Y-%m-%dT%H:%M:%fZ','now','+30 days'))",
            (company, title, 'Internship' if title.endswith('Intern') else 'Job', field, skills, mode, description),
        ).lastrowid)
    backend, analyst, design = listings
    db.execute("INSERT INTO bookmarks(student_id,listing_id) VALUES (?,?)", (student, analyst))
    db.execute("INSERT INTO listing_reports(student_id,listing_id,listing_title,reason) "
               "SELECT ?,id,title,'Please check whether the advertised role includes a stipend.' FROM listings WHERE id=?",
               (student, design))

    upload = demo_resume()
    files.append(FileStore.save(upload))
    mime = ALLOWED_EXTENSIONS["docx"]
    resume = db.execute("INSERT INTO resumes(student_id,storage_key,name,mime,size_bytes,is_default) VALUES (?,?,?,?,?,1)",
                        (student, files[0], upload.filename, mime, upload.stream.getbuffer().nbytes)).lastrowid
    files.append(FileStore.copy_snapshot(files[0]))
    application = db.execute(
        "INSERT INTO applications(student_id,listing_id,status,snapshot_key,snapshot_name,snapshot_mime) "
        "VALUES (?,?,'Interview Scheduled',?,?,?)", (student, backend, files[1], upload.filename, mime),
    ).lastrowid
    db.executemany("INSERT INTO status_history(application_id,actor_id,status,comment) VALUES (?,?,?,?)", [
        (application, student, "Submitted", None),
        (application, recruiter, "Shortlisted", "Your database project stood out."),
        (application, recruiter, "Interview Scheduled", "Please confirm your interview slot."),
    ])
    db.execute("INSERT INTO interview_slots(application_id,start_at,duration_minutes,mode,location_or_url) "
               "VALUES (?,strftime('%Y-%m-%dT%H:%M:%fZ','now','+3 days'),30,'On-site','Cairo office, room 204')", (application,))
    NotificationService.notify(db, student, "demo:interview", "You have a Backend Intern interview invitation.")
    NotificationService.notify(db, recruiter, "demo:application", "Nour Hassan applied for Backend Intern.")


def seed(app=None):
    app = app or create_app()
    if app.config["ENVIRONMENT"] == "production":
        raise RuntimeError("Demo seeding is disabled in production.")
    database = app.extensions["database"]
    database.initialize()
    root = Path(app.instance_path)
    if not app.secret_key:
        app.secret_key = local_key(root / "development.key")
    key = local_key(root / "demo.key").encode()
    if not key or not app.secret_key:
        raise RuntimeError("Empty local key in the instance directory.")
    accounts = (
        (os.getenv("SEED_ADMIN_EMAIL") or "admin@example.test", "Demo Administrator", "Administrator", "SEED_ADMIN_PASSWORD"),
        ("student1@example.test", "Nour Hassan", "Student", "SEED_STUDENT_1_PASSWORD"),
        ("student2@example.test", "Omar Ali", "Student", "SEED_STUDENT_2_PASSWORD"),
        ("recruiter1@example.test", "Mona Adel", "Recruiter", "SEED_RECRUITER_1_PASSWORD"),
        ("recruiter2@example.test", "Karim Samir", "Recruiter", "SEED_RECRUITER_2_PASSWORD"),
    )
    credentials = []
    created = {}
    files = []
    with app.app_context():
        try:
            with database.transaction() as db:
                for email, name, role, variable in accounts:
                    supplied = os.getenv(variable)
                    password = supplied or 'D7' + hmac.digest(key, email.encode(), 'sha256').hex()[:18]
                    if (len(password) < 8 or len(password.encode()) > 72 or not any(c.isalpha() for c in password)
                            or not any(c.isdigit() for c in password)):
                        raise ValueError(f"{variable} must have 8+ characters, a letter and digit, and at most 72 bytes.")
                    user = db.execute("SELECT id,role,password_hash FROM users WHERE email=?", (email,)).fetchone()
                    label = f"use {variable}" if supplied else password
                    if user:
                        if user['role'] != role:
                            raise ValueError(f"{email} is already registered with a different role.")
                        if not bcrypt.checkpw(password.encode(), user['password_hash'].encode()):
                            label = "existing account - password unchanged"
                        user_id = user['id']
                    else:
                        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
                        user_id = db.execute("INSERT INTO users(email,full_name,role,password_hash) VALUES (?,?,?,?)",
                                             (email, name, role, hashed)).lastrowid
                        created[email] = user_id
                        if role == "Student":
                            db.execute("INSERT INTO students(user_id,university,major,graduation_year,skills) "
                                       "VALUES (?,'Zewail City','Computer Science',strftime('%Y','now','+2 years'),'Python, Flask, SQL')", (user_id,))
                        elif role == "Recruiter":
                            db.execute("INSERT INTO recruiters(user_id) VALUES (?)", (user_id,))
                            company = "Nile Software" if email.startswith("recruiter1") else "Delta Design"
                            db.execute("INSERT INTO companies(recruiter_id,name,location,contact_email) VALUES (?,?,'Cairo',?)",
                                       (user_id, company, email))
                    if role == "Administrator":
                        admin = user_id
                    credentials.append((user_id, role, email, label))
                if 'student1@example.test' in created and 'recruiter1@example.test' in created:
                    add_examples(db, admin, created['student1@example.test'], created['recruiter1@example.test'], files)
                approvals = dict(db.execute("SELECT user_id, approval FROM recruiters"))
        except Exception:
            for file in files:
                FileStore.discard(file)
            raise
    print("\nLocal demo | http://localhost:8000/login")
    for user_id, role, email, label in credentials:
        if role == "Recruiter":
            role = f"{approvals[user_id]} recruiter"
        print(f"{role:22} {email:32} {label}")
    print("\nStart: uv run --locked flask --app wsgi:app run --port 8000")


if __name__ == "__main__":
    seed()
