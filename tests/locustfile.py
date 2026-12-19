"""NFR-01 load test: 500 simulated students browse, search and apply.

Run against a running portal that has open listings (for example after the seed):

    uvx locust -f tests/locustfile.py --host http://localhost:8000 --headless \
        --users 500 --spawn-rate 5 --run-time 4m --stop-timeout 10 --only-summary

Each simulated student registers, completes their profile and uploads a resume before it is
measured. Those setup requests are reported under "[setup]" and are not part of the
NFR-01 result. The run exits with code 1 when fewer than 95% of the measured requests
finish in under 2 seconds.
"""

import random
import re
from datetime import date
from math import ceil
from uuid import uuid4

from gevent.event import Event
from locust import FastHttpUser, between, events, task
from locust.exception import StopUser

TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')
LISTING_LINK = re.compile(r'href="/listings/(\d+)"')
RESUME_OPTION = re.compile(r'<option value="(\d+)"')
ANSWER_FIELD = re.compile(r'name="answers"')
PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
SEARCHES = ("python", "intern", "data", "design", "cairo", "")
TARGET_MS = 2000
PASS_SHARE = 0.95

measured_times: list[float] = []
submission_times: list[float] = []
SUBMIT = "/listings/[id]/apply submit"
ready = Event()
prepared = 0


@events.test_start.add_listener
def reset(environment, **_):
    global prepared
    prepared = 0
    ready.clear()
    measured_times.clear()
    submission_times.clear()


@events.request.add_listener
def record(name, response_time, exception, **_):
    if not name.startswith("[setup]") and exception is None:
        measured_times.append(response_time)
        if name == SUBMIT:
            submission_times.append(response_time)


@events.quitting.add_listener
def report(environment, **_):
    if not ready.is_set() or not submission_times:
        print(f"NFR-01: incomplete workload ({prepared} students ready, {len(submission_times)} applications).")
        environment.process_exit_code = 1
        return
    ordered = sorted(measured_times)
    under = sum(time < TARGET_MS for time in ordered) / len(ordered)
    p95 = ordered[ceil(len(ordered) * PASS_SHARE) - 1]
    submit_p95 = sorted(submission_times)[ceil(len(submission_times) * PASS_SHARE) - 1]
    print(f"Confirmed applications: {len(submission_times)}, p95 {submit_p95:.0f} ms")
    passed = max(p95, submit_p95) < TARGET_MS and environment.stats.total.num_failures == 0
    print(
        f"NFR-01: {len(ordered)} measured requests, {under:.1%} under {TARGET_MS} ms, "
        f"95th percentile {p95:.0f} ms, {environment.stats.total.num_failures} failures -> "
        f"{'PASS' if passed else 'FAIL'}"
    )
    environment.process_exit_code = 0 if passed else 1


class Student(FastHttpUser):
    wait_time = between(1, 3)

    def token(self, url, name):
        page = self.client.get(url, name=name)
        match = TOKEN.search(page.text)
        return match.group(1) if match else ""

    def on_start(self):
        global prepared
        self.listings: list[int] = []
        self.applied: set[int] = set()
        email = f"load-{uuid4().hex[:12]}@example.test"
        self.client.post("/register", name="[setup] register", data={
            "csrf_token": self.token("/register", "[setup] register form"),
            "role": "Student", "email": email, "full_name": "Load Test Student",
            "password": "LoadTest123", "company_name": "",
        })
        with self.client.post("/profile", name="[setup] complete profile", catch_response=True, data={
            "csrf_token": self.token("/profile", "[setup] profile form"), "full_name": "Load Test Student",
            "university": "Zewail City", "major": "Computer Science", "graduation_year": date.today().year + 1,
        }) as response:
            saved = response.status_code == 200 and "Profile saved" in response.text
            if not saved:
                response.failure("Student profile was not saved")
        if not saved:
            raise StopUser()
        with self.client.post("/profile/resumes", name="[setup] upload resume", catch_response=True, data={
            "csrf_token": self.token("/profile/resumes", "[setup] resumes page"), "action": "upload",
        }, files={"resume": ("resume.pdf", PDF, "application/pdf")}) as response:
            uploaded = response.status_code == 200 and "resume.pdf" in response.text
            if not uploaded:
                response.failure("Resume upload failed")
        if not uploaded:
            raise StopUser()
        prepared += 1
        if prepared == self.environment.runner.target_user_count:
            print(f"Starting measured workload with {prepared} prepared students", flush=True)
            ready.set()
        ready.wait()
        self.wait()
        self.find_listings()

    def find_listings(self, query=""):
        page = self.client.get("/listings", params={"q": query} if query else None, name="/listings?q=[keyword]")
        found = [int(value) for value in LISTING_LINK.findall(page.text)]
        if found:
            self.listings = sorted(set(found))

    @task(3)
    def dashboard(self):
        self.client.get("/dashboard", name="/dashboard")

    @task(4)
    def search(self):
        self.find_listings(random.choice(SEARCHES))

    @task(3)
    def listing_detail(self):
        if self.listings:
            self.client.get(f"/listings/{random.choice(self.listings)}", name="/listings/[id]")

    @task(1)
    def apply(self):
        open_listings = [listing for listing in self.listings if listing not in self.applied]
        if not open_listings:
            return
        listing_id = random.choice(open_listings)
        with self.client.get(f"/listings/{listing_id}/apply", name="/listings/[id]/apply form", catch_response=True) as form:
            token = TOKEN.search(form.text)
            resume = RESUME_OPTION.search(form.text)
            if not (token and resume):
                form.failure("Missing resume or application token")
                return
        answers = ["I am interested in this role."] * len(ANSWER_FIELD.findall(form.text))
        with self.client.post(f"/listings/{listing_id}/apply", name=SUBMIT, catch_response=True, data={
            "csrf_token": token.group(1), "resume_id": resume.group(1),
            "cover_note": "Submitted by the NFR-01 load test.", "answers": answers,
        }) as response:
            if (response.status_code != 200 or "Application history" not in response.text
                    or "Your application was submitted." not in response.text):
                response.failure("Submission did not reach a confirmed application history")
                return
            self.applied.add(listing_id)
