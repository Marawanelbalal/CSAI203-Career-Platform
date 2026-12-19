"""Optional browser layout check. Requires Playwright and a local Chromium browser."""

import json
import os
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from tests.rabie_fixtures import RabieDatabaseCase


def main():
    executable = os.environ.get("PORTAL_BROWSER_PATH")
    if not executable:
        candidates = (
            Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
            Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        )
        executable = next((str(path) for path in candidates if path.exists()), None)

    case = RabieDatabaseCase()
    case.setUp()
    try:
        case.app.config["SECRET_KEY"] = "local-layout-fixture"
        client = case.app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = 1

        def respond(route):
            url = urlsplit(route.request.url)
            response = client.get(url.path + ("?" + url.query if url.query else ""))
            route.fulfill(status=response.status_code, body=response.data, content_type=response.content_type)

        pages = ["/register", "/listings", f"/listings/{case.listing_id}/apply", "/applications", "/recommendations"]
        results = []
        with patch("src.controllers.base_controller.BaseController.requireRole", return_value={"id": 1}):
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=executable)
                for width in (360, 1920):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    page.route("http://portal.test/**", respond)
                    for path in pages:
                        response = page.goto("http://portal.test" + path, wait_until="networkidle")
                        dimensions = page.evaluate("""() => ({
                            viewport: window.innerWidth,
                            document: document.documentElement.scrollWidth
                        })""")
                        results.append({"path": path, "width": width, "status": response.status, **dimensions})
                    page.close()
                browser.close()
        print(json.dumps(results, indent=2))
        if any(item["status"] != 200 or item["document"] > item["viewport"] for item in results):
            raise SystemExit(1)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    main()
