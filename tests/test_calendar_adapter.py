from datetime import datetime, timezone
import unittest

from src.services.calendar_adapter import CalendarAdapter


class CalendarAdapterTests(unittest.TestCase):
    def test_exports_interview_times_and_location(self):
        event = {"id": 7, "start_at": "2030-04-02T12:30:00+02:00", "duration_minutes": 45,
                 "title": "Developer", "company_name": "Example", "location_or_url": "Cairo, Room 2"}
        result = CalendarAdapter.export(event, datetime(2030, 1, 1, tzinfo=timezone.utc)).decode()
        self.assertIn("DTSTART:20300402T103000Z\r\n", result)
        self.assertIn("DTEND:20300402T111500Z\r\n", result)
        self.assertIn("LOCATION:Cairo\\, Room 2\r\n", result)
        self.assertIn("UID:interview-7@career-portal", result)

    def test_folds_unicode_lines_and_escapes_text(self):
        event = {"id": 8, "start_at": "2030-04-02T12:30:00Z", "duration_minutes": 30,
                 "title": "مقابلة" * 30, "company_name": "A;B", "location_or_url": "Room\nFloor"}
        result = CalendarAdapter.export(event)
        self.assertTrue(all(len(line) <= 75 for line in result.split(b"\r\n")))
        unfolded = result.decode().replace("\r\n ", "")
        self.assertIn("A\\;B", unfolded)
        self.assertIn("LOCATION:Room\\nFloor", unfolded)
