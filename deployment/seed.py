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


def demo_resume(name):
    stream = BytesIO()
    with ZipFile(stream, "w") as doc:
        doc.writestr("[Content_Types].xml", '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
          <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
          <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        </Types>''')
        doc.writestr("_rels/.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
          <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
        </Relationships>''')
        doc.writestr("word/document.xml", f'''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
          <w:p><w:r><w:t>{name} | Computer Science | Zewail City</w:t></w:r></w:p>
          <w:p><w:r><w:t>Skills: Python, Flask, SQL. Built a course planner with SQLite.</w:t></w:r></w:p>
        </w:body></w:document>''')
    stream.seek(0)
    return FileStorage(stream, filename=name.replace(' ', '-') + '.docx')

def add_resume(db, student, name, files):
    upload = demo_resume(name)
    key = FileStore.save(upload)
    files.append(key)
    db.execute("INSERT INTO resumes(student_id,storage_key,name,mime,size_bytes,is_default) VALUES (?,?,?,?,?,1)",
               (student, key, upload.filename, ALLOWED_EXTENSIONS['docx'], upload.stream.getbuffer().nbytes))
    return key, upload.filename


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

    key, filename = add_resume(db, student, 'Nour Hassan', files)
    files.append(FileStore.copy_snapshot(key))
    application = db.execute(
        "INSERT INTO applications(student_id,listing_id,status,snapshot_key,snapshot_name,snapshot_mime) "
        "VALUES (?,?,'Interview Scheduled',?,?,?)", (student, backend, files[-1], filename, ALLOWED_EXTENSIONS['docx']),
    ).lastrowid
    db.executemany("INSERT INTO status_history(application_id,actor_id,status,comment) VALUES (?,?,?,?)", [
        (application, student, "Submitted", None),
        (application, recruiter, "Shortlisted", "Your database project stood out."),
        (application, recruiter, "Interview Scheduled", "Please confirm your interview slot."),
    ])
    db.execute("INSERT INTO interview_slots(application_id,start_at,duration_minutes,mode,location_or_url) "
               "VALUES (?,strftime('%Y-%m-%dT%H:%M:%fZ','now','+3 days'),30,'In person','Cairo office, room 204')", (application,))
    NotificationService.notify(db, student, "demo:interview", "You have a Backend Intern interview invitation.")
    NotificationService.notify(db, recruiter, "demo:application", "Nour Hassan applied for Backend Intern.")


COMPANIES = ('Nile Software', 'Delta Design', 'Atlas Payments', 'Cairo Transit', 'Red Sea Health')
ROLES = (
    ('Backend Developer', 'Software', 'Python, Flask, SQL', 'Build APIs for customer accounts'),
    ('Frontend Developer', 'Software', 'JavaScript, CSS', 'Create accessible registration forms'),
    ('Data Engineer', 'Analytics', 'SQL, Python', 'Validate data imports and monitor pipelines'),
    ('UX Researcher', 'Design', 'Research, Figma', 'Run usability sessions with new customers'),
    ('QA Engineer', 'Software', 'Playwright, Python', 'Automate browser regression tests'),
    ('Product Analyst', 'Analytics', 'Excel, SQL', 'Measure product adoption and retention'),
    ('Mobile Developer', 'Software', 'Flutter, Dart', 'Improve offline access in the mobile app'),
    ('Cloud Engineer', 'Infrastructure', 'Linux, Docker', 'Automate staging deployments'),
    ('Business Analyst', 'Operations', 'Excel, Power BI', 'Model service demand by region'),
    ('Visual Designer', 'Design', 'Illustrator, Figma', 'Design campaign artwork for mobile and web'),
    ('Technical Writer', 'Content', 'Markdown, Git', 'Write tutorials for the developer portal'),
    ('ML Engineer', 'Analytics', 'Python, PyTorch', 'Evaluate forecasting models against historical data'),
    ('Support Specialist', 'Operations', 'CRM, English', 'Investigate support cases and document fixes'),
    ('Database Engineer', 'Infrastructure', 'SQL, PostgreSQL', 'Review slow queries and optimize indexes'),
    ('Content Editor', 'Content', 'Arabic, English', 'Edit bilingual help articles'),
    ('Marketing Analyst', 'Marketing', 'Excel, Analytics', 'Compare campaign performance across channels'),
    ('DevOps Engineer', 'Infrastructure', 'Git, Docker', 'Maintain CI workflows and build reports'),
    ('UI Designer', 'Design', 'Figma, CSS', 'Prototype responsive dashboards'),
    ('Finance Assistant', 'Finance', 'Excel, Accounting', 'Reconcile monthly expense records'),
    ('Product Coordinator', 'Operations', 'Jira, Research', 'Organize product launches and collect feedback'),
    ('Android Developer', 'Software', 'Kotlin, Git', 'Improve app startup and navigation'),
    ('Recruiting Coordinator', 'Operations', 'Excel, Communication', 'Coordinate campus hiring events'),
    ('BI Developer', 'Analytics', 'SQL, Power BI', 'Build dashboards for regional managers'),
    ('Network Engineer', 'Infrastructure', 'Linux, Networking', 'Set up monitoring for branch offices'),
    ('Full Stack Developer', 'Software', 'Python, React', 'Build an internal scheduling tool'),
)

def expand_demo(db, admin, created, files):
    new_recruiters = [i for i in (3, 4, 5) if f'recruiter{i}@example.test' in created]
    if not new_recruiters:
        return
    owners = []
    if len(new_recruiters) == 3:
        new_recruiters.insert(0, 1)
    for number in new_recruiters:
        email = f'recruiter{number}@example.test'
        if number != 1:
            db.execute("UPDATE recruiters SET approval='Approved', decided_by=?, "
                       "decided_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE user_id=?", (admin, created[email]))
        owner = db.execute("SELECT c.id, c.recruiter_id, c.name FROM companies c JOIN users u ON u.id=c.recruiter_id "
                           "JOIN recruiters r ON r.user_id=u.id WHERE u.email=? AND r.approval='Approved' AND c.name=?",
                           (email, COMPANIES[number-1])).fetchone()
        if owner:
            owners.append(tuple(owner))
    jobs = []
    for i in range(len(ROLES)):
        for j, (company, recruiter, name) in enumerate(owners):
            if name == COMPANIES[0] and i < 3:
                continue
            n = i * 4 + j
            role, field, skills, task = ROLES[(i + 6*j) % len(ROLES)]
            intern = (i + j) % 2 == 0
            title = role + (' Intern' if intern else '')
            salary = (3000 if intern else 12000) + (n % 11) * (500 if intern else 1500)
            pay = f'{salary:,} EGP/month' if n % 3 else f'{salary:,}–{salary+2000:,} EGP/month'
            if intern and n % 7 == 0:
                pay = 'Unpaid'
            listing = db.execute(
                "INSERT INTO listings(company_id,title,kind,field,skills,mode,description,requirements,location,pay,openings,deadline) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now',?))",
                (company, title, 'Internship' if intern else 'Job', field, skills, ('Remote','Hybrid','On-site')[n%3],
                 f'{task} with the {field.lower()} team at {name}.', f'Share a project using {skills}.',
                 ('Cairo','Giza','Alexandria','Mansoura','New Cairo')[n%5], pay, n%5+1, f'+{n%40+4} days'),
            ).lastrowid
            jobs.append((listing, recruiter, title))
    for number, name, statuses in [(3, 'Salma Ahmed', ['Interview Scheduled','Submitted','Shortlisted']),
                                   (4, 'Youssef Amin', ['Under Review','Interview Scheduled','Submitted']),
                                   (5, 'Layla Sherif', [])]:
        student = created.get(f'student{number}@example.test')
        if not student:
            continue
        key, filename = add_resume(db, student, name, files)
        for index, status in enumerate(statuses):
            listing, recruiter, title = jobs[-1-index-(number-3)]
            files.append(FileStore.copy_snapshot(key))
            application = db.execute(
                'INSERT INTO applications(student_id,listing_id,status,snapshot_key,snapshot_name,snapshot_mime) VALUES (?,?,?,?,?,?)',
                (student, listing, status, files[-1], filename, ALLOWED_EXTENSIONS['docx'])).lastrowid
            history = [(application, student, 'Submitted')]
            if status == 'Interview Scheduled':
                history.append((application, recruiter, 'Shortlisted'))
                db.execute("INSERT INTO interview_slots(application_id,start_at,duration_minutes,mode,location_or_url) "
                           "VALUES (?,strftime('%Y-%m-%dT10:00:00.000Z','now',?),45,'In person','Main office, reception')",
                           (application, f'+{number+1} days'))
            if status != 'Submitted':
                history.append((application, recruiter, status))
                NotificationService.notify(db, student, f'demo:status:{application}', f'{title}: {status}.')
            db.executemany('INSERT INTO status_history(application_id,actor_id,status) VALUES (?,?,?)', history)
            NotificationService.notify(db, recruiter, f'demo:application:{application}', f'{name} applied for {title}.')

def seed(app=None):
    app = app or create_app()
    production = app.config["ENVIRONMENT"] == "production"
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
        ("student3@example.test", "Salma Ahmed", "Student", "SEED_STUDENT_3_PASSWORD"),
        ("student4@example.test", "Youssef Amin", "Student", "SEED_STUDENT_4_PASSWORD"),
        ("student5@example.test", "Layla Sherif", "Student", "SEED_STUDENT_5_PASSWORD"),
        ("recruiter3@example.test", "Dina Tarek", "Recruiter", "SEED_RECRUITER_3_PASSWORD"),
        ("recruiter4@example.test", "Adam Mostafa", "Recruiter", "SEED_RECRUITER_4_PASSWORD"),
        ("recruiter5@example.test", "Hana Khaled", "Recruiter", "SEED_RECRUITER_5_PASSWORD"),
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
                            company = COMPANIES[int(email[9])-1]
                            db.execute("INSERT INTO companies(recruiter_id,name,location,contact_email) VALUES (?,?,'Cairo',?)",
                                       (user_id, company, email))
                    if role == "Administrator":
                        admin = user_id
                    credentials.append((user_id, role, email, label))
                if 'student1@example.test' in created and 'recruiter1@example.test' in created:
                    add_examples(db, admin, created['student1@example.test'], created['recruiter1@example.test'], files)
                expand_demo(db, admin, created, files)
                approvals = dict(db.execute("SELECT user_id, approval FROM recruiters"))
        except Exception:
            for file in files:
                FileStore.discard(file)
            raise
    print("\nPortal accounts | /login" if production else "\nLocal demo | http://localhost:8000/login")
    for user_id, role, email, label in credentials:
        if role == "Recruiter":
            role = f"{approvals[user_id]} recruiter"
        print(f"{role:22} {email:32} {label}")
    if not production:
        print("\nStart: uv run --locked flask --app wsgi:app run --port 8000")


if __name__ == "__main__":
    seed()
