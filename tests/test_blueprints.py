from tests.portal_case import PortalRouteCase

PUBLIC = {"static", "health", "auth.index", "auth.login", "auth.register", "auth.logout"}
SIGNED_IN = {"auth.dashboard", "notifications.inbox", "notifications.read", "notifications.read_all", "password.change"}
STUDENT = {
    "profile.edit", "resumes.library", "listing_search.search", "listing_search.detail", "listing_search.recommendations",
    "applications.apply", "applications.list", "applications.history", "applications.withdraw", "applications.export",
    "student_interviews.list", "student_interviews.calendar", "student_interviews.respond",
    "saved.save", "saved.list", "saved.remove", "listing_reports.submit",
}
RECRUITER = {"listing.company", "application_review.change_status"}
APPROVED_RECRUITER = {
    "listing.publish", "listing.mine", "listing.edit", "listing.state", "listing.delete",
    "applicants.list", "applicants.dossier", "applicants.note", "applicants.resume",
    "interview_schedule.list", "interview_schedule.schedule", "interview_schedule.reschedule", "interview_schedule.cancel",
}
ADMINISTRATOR = {
    "approval.pending", "approval.review", "moderation.accounts", "moderation.account_state", "moderation.listings",
    "moderation.listing_visibility", "listing_reports.queue", "listing_reports.review", "reports.index", "reports.export",
}
ACCESS = (
    {endpoint: set() for endpoint in PUBLIC}
    | {endpoint: {"Student", "Recruiter", "Pending recruiter", "Administrator"} for endpoint in SIGNED_IN}
    | {endpoint: {"Student"} for endpoint in STUDENT}
    | {endpoint: {"Recruiter", "Pending recruiter"} for endpoint in RECRUITER}
    | {endpoint: {"Recruiter"} for endpoint in APPROVED_RECRUITER}
    | {endpoint: {"Administrator"} for endpoint in ADMINISTRATOR}
)
ROLES = {
    "Student": "student@example.test",
    "Recruiter": "recruiter@example.test",
    "Pending recruiter": "pending@example.test",
    "Administrator": "admin@example.test",
}


class BlueprintGuardTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        self.add_account(ROLES["Student"], "Student")
        recruiter_id = self.add_account(ROLES["Recruiter"], "Recruiter")
        pending_id = self.add_account(ROLES["Pending recruiter"], "Recruiter")
        self.add_account(ROLES["Administrator"], "Administrator")
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved' WHERE user_id = ?", (recruiter_id,))
        self.create_company(recruiter_id)
        self.create_company(pending_id, "Pending Company")

    def routes(self):
        for rule in self.app.url_map.iter_rules():
            if rule.endpoint in PUBLIC:
                continue
            url = rule.rule
            for argument in rule.arguments:
                url = url.replace(f"<int:{argument}>", "1")
            for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
                yield rule.endpoint, method, url

    def request(self, method, url, token):
        return self.client.get(url) if method == "GET" else self.client.post(url, data={"csrf_token": token})

    def test_every_route_is_registered_through_a_domain_blueprint(self):
        outside = {rule.endpoint for rule in self.app.url_map.iter_rules() if "." not in rule.endpoint}
        self.assertEqual(outside, {"static", "health"})
        self.assertGreaterEqual(len(self.app.blueprints), 10)

    def test_every_route_has_a_declared_access_rule(self):
        endpoints = {rule.endpoint for rule in self.app.url_map.iter_rules()}
        self.assertEqual(endpoints - ACCESS.keys(), set(), "New routes must be added to the access table")
        self.assertEqual(ACCESS.keys() - endpoints, set(), "The access table lists routes that no longer exist")

    def test_signed_out_visitors_are_denied_every_protected_route(self):
        token = self.csrf_token("/login")
        for endpoint, method, url in self.routes():
            with self.subTest(endpoint=endpoint, method=method):
                self.assertEqual(self.request(method, url, token).status_code, 403)

    def test_each_role_is_denied_routes_of_other_roles(self):
        for role, email in ROLES.items():
            self.client = self.app.test_client()
            self.login(email)
            token = self.csrf_token("/dashboard")
            for endpoint, method, url in self.routes():
                if role in ACCESS[endpoint]:
                    continue
                with self.subTest(role=role, endpoint=endpoint, method=method):
                    self.assertEqual(self.request(method, url, token).status_code, 403)

    def test_each_role_reaches_its_own_pages(self):
        pages = {
            "Student": ("/profile", "/listings", "/applications", "/interviews", "/saved-listings"),
            "Recruiter": ("/company", "/recruiter/listings", "/recruiter/listings/new", "/recruiter/interviews"),
            "Pending recruiter": ("/company",),
            "Administrator": ("/admin/recruiters", "/admin/accounts", "/admin/listings", "/admin/reports"),
        }
        for role, urls in pages.items():
            self.client = self.app.test_client()
            self.login(ROLES[role])
            for url in ("/dashboard", "/notifications", "/account/password", *urls):
                with self.subTest(role=role, url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)