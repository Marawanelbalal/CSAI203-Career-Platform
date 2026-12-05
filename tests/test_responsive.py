from __future__ import annotations

import unittest
from pathlib import Path


class ResponsiveLayoutTests(unittest.TestCase):
    def test_student_workflows_have_responsive_css_and_labeled_forms(self):
        root = Path(__file__).resolve().parents[1]
        css = (root / "src" / "static" / "css" / "style.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 760px)", css)
        self.assertIn("@media (max-width: 480px)", css)
        self.assertIn("grid-template-columns: 1fr", css)
        self.assertIn(".container { width: min(100% - 1rem", css)
        self.assertIn(".table-wrap { max-width: 100%; overflow-x: auto", css)

        templates = (
            "src/templates/profile/resumes.html",
            "src/templates/search/search.html",
            "src/templates/application/apply.html",
            "src/templates/interview/invitation.html",
        )
        for relative_path in templates:
            with self.subTest(template=relative_path):
                content = (root / relative_path).read_text(encoding="utf-8")
                self.assertIn('extends "base.html"', content)
                self.assertIn("<main class=\"container", content)
                self.assertIn("<label", content)


if __name__ == "__main__":
    unittest.main()
