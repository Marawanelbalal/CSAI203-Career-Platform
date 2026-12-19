"""NFR-01 load test: 500 simulated students browse, search and apply.

Run against a running portal that has open listings (for example after the seed):

    uvx locust -f tests/locustfile.py --host http://localhost:8000 --headless \
        --users 500 --spawn-rate 10 --run-time 5m --csv Docs/nfr01

Each simulated student registers its own account and uploads a resume before it is
measured. Those setup requests are reported under "[setup]" and are not part of the
NFR-01 result. The run exits with code 1 when fewer than 95% of the measured requests
finish in under 2 seconds.
"""

import random
import re
from uuid import uuid4

from locust import HttpUser, between, events, task

TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')
LISTING_LINK = re.compile(r'href="/listings/(\d+)"')
RESUME_OPTION = re.compile(r'<option value="(\d+)"')
ANSWER_FIELD = re.compile(r'name="answers"')
PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"
SEARCHES = ("python", "intern", "data", "design", "cairo", "")
TARGET_MS = 2000
PASS_SHARE = 0.95

measured_times: list[float] = []


@events.request.add_listener
def record(name, response_time, exception, **_):
    if not name.startswith("[setup]") and exception is None:
        measured_times.append(response_time)


@events.quitting.add_listener
def report(environment, **_):
    if not measured_times:
        print("NFR-01: no measured requests.")
        environment.process_exit_code = 1
        return
    ordered = sorted(measured_times)
    under = sum(time < TARGET_MS for time in ordered) / len(ordered)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    passed = under >= PASS_SHARE and environment.stats.total.num_failures == 0
    print(
        f"NFR-01: {len(ordered)} measured requests, {under:.1%} under {TARGET_MS} ms, "
        f"95th percentile {p95:.0f} ms, {environment.stats.total.num_failures} failures -> "
        f"{'PASS' if passed else 'FAIL'}"
    )
    environment.process_exit_code = 0 if passed else 1


class Student(HttpUser):
    wait_time = between(1, 3)

    def token(self, url, name):
        page = self.client.get(url, name=name)
        match = TOKEN.search(page.text)
        return match.group(1) if match else ""

    def on_start(self):
        self.listings: list[int] = []
        self.applied: set[int] = set()
        email = f"load-{uuid4().hex[:12]}@example.test"
        self.client.post("/register", name="[setup] register", data={
            "csrf_token": self.token("/register", "[setup] register form"),
            "role": "Student", "email": email, "full_name": "Load Test Student",
            "password": "LoadTest123", "company_name": "",
        })
        self.client.post("/profile/resumes", name="[setup] upload resume", data={
            "csrf_token": self.token("/profile/resumes", "[setup] resumes page"), "action": "upload",
        }, files={"resume": ("resume.pdf", PDF, "application/pdf")})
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
        form = self.client.get(f"/listings/{listing_id}/apply", name="/listings/[id]/apply form")
        token = TOKEN.search(form.text)
        resume = RESUME_OPTION.search(form.text)
        if not (token and resume):
            return
        answers = ["I am interested in this role."] * len(ANSWER_FIELD.findall(form.text))
        self.client.post(f"/listings/{listing_id}/apply", name="/listings/[id]/apply submit", data={
            "csrf_token": token.group(1), "resume_id": resume.group(1),
            "cover_note": "Submitted by the NFR-01 load test.", "answers": answers,
        })
        self.applied.add(listing_id)