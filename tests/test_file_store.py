from __future__ import annotations

from io import BytesIO
import unittest

from werkzeug.datastructures import FileStorage

from src.models.resume import Resume, ResumeError
from src.services.file_store import FileStore, FileStoreError
from tests.rabie_fixtures import RabieDatabaseCase


class FileStoreTests(RabieDatabaseCase):
    def test_snapshot_is_a_separate_copy_and_survives_resume_deletion(self):
        snapshot_key = FileStore.stageSnapshot(self.resume_id)
        self.assertNotEqual(snapshot_key, self.resume_key)
        with FileStore.open(snapshot_key) as snapshot:
            self.assertEqual(snapshot.read(), self.resume_bytes)
        Resume.delete(1, self.resume_id)
        with FileStore.open(snapshot_key) as snapshot:
            self.assertEqual(snapshot.read(), self.resume_bytes)

    def test_private_key_rejects_paths_and_discard_is_idempotent(self):
        with self.assertRaises(FileStoreError):
            FileStore.open("../../resume.pdf")
        FileStore.discard(self.resume_key)
        FileStore.discard(self.resume_key)
        with self.assertRaises(FileStoreError):
            FileStore.open(self.resume_key)

    def test_resume_validation_and_five_file_limit(self):
        with self.assertRaisesRegex(ResumeError, "valid PDF"):
            Resume.upload(1, FileStorage(stream=BytesIO(b"not a pdf"), filename="bad.pdf", content_type="application/pdf"), "bad.pdf")
        for number in range(4):
            Resume.upload(1, FileStorage(stream=BytesIO(self.resume_bytes), filename=f"resume-{number}.pdf", content_type="application/pdf"), f"resume-{number}.pdf")
        with self.assertRaisesRegex(ResumeError, "no more than five"):
            Resume.upload(1, FileStorage(stream=BytesIO(self.resume_bytes), filename="sixth.pdf", content_type="application/pdf"), "sixth.pdf")
        records = Resume.list_for_student(1)
        self.assertEqual(len(records), 5)
        self.assertEqual(sum(record.is_default for record in records), 1)

    def test_default_resume_can_change_and_delete_selects_replacement(self):
        second_id = Resume.upload(1, FileStorage(stream=BytesIO(self.resume_bytes), filename="second.pdf", content_type="application/pdf"), "second.pdf")
        Resume.set_default(1, second_id)
        Resume.delete(1, second_id)
        records = Resume.list_for_student(1)
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0].is_default)


if __name__ == "__main__":
    unittest.main()
