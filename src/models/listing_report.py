from flask import current_app

from src.models.time_utils import format_cairo
from src.repositories.listing_reports import ListingReportRepository


class ListingReport:
    @staticmethod
    def submit(student_id, listing_id, reason):
        reason = reason.strip()
        if not 1 <= len(reason) <= 500 or '\x00' in reason:
            raise ValueError('Enter a reason between 1 and 500 characters.')
        with current_app.extensions['database'].transaction() as connection:
            return ListingReportRepository(connection).submit(student_id, listing_id, reason)

    @staticmethod
    def pending():
        with current_app.extensions['database'].connection() as connection:
            rows = ListingReportRepository(connection).pending()
        return [dict(row, submitted=format_cairo(row['created_at'])) for row in rows]

    @staticmethod
    def review(report_id, admin_id):
        with current_app.extensions['database'].transaction() as connection:
            return ListingReportRepository(connection).review(report_id, admin_id)
