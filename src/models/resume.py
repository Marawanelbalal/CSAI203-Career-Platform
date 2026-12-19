"""Resume metadata and private-file lifecycle for student accounts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePath
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile

from flask import current_app
from werkzeug.utils import secure_filename

from src.services.file_store import FileStore
from src.repositories.student_workflows import StudentWorkflowRepository
from src.models.time_utils import format_cairo

MAX_RESUMES = 5
MAX_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


class ResumeError(ValueError):
    """A resume operation was rejected by a business rule."""


@dataclass(frozen=True)
class ResumeRecord:
    id: int
    student_id: int
    storage_key: str
    name: str
    mime: str
    size_bytes: int
    is_default: bool
    created_at: str


class Resume:
    @staticmethod
    def _measure_and_validate(upload: BinaryIO, filename: str) -> tuple[str, str, int]:
        safe_name = secure_filename(PurePath(filename or "").name)
        extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if not safe_name or extension not in ALLOWED_EXTENSIONS:
            raise ResumeError("Choose a PDF or DOCX resume.")
        upload.stream.seek(0, 2)
        size = upload.stream.tell()
        upload.stream.seek(0)
        if size <= 0 or size > MAX_BYTES:
            raise ResumeError("Resume must be between 1 byte and 5 MB.")
        mime = ALLOWED_EXTENSIONS[extension]
        supplied_mime = (getattr(upload, "mimetype", "") or "").lower()
        if supplied_mime and supplied_mime not in {mime, "application/octet-stream"}:
            raise ResumeError("The file content type does not match its extension.")
        header = upload.stream.read(8)
        upload.stream.seek(0)
        if extension == "pdf" and not header.startswith(b"%PDF-"):
            raise ResumeError("The selected file is not a valid PDF.")
        if extension == "docx":
            try:
                with ZipFile(upload.stream) as archive:
                    names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise ResumeError("The selected file is not a valid DOCX document.")
            except BadZipFile as exc:
                raise ResumeError("The selected file is not a valid DOCX document.") from exc
            finally:
                upload.stream.seek(0)
        return safe_name, mime, size

    @classmethod
    def upload(cls, student_id: int, upload: BinaryIO, filename: str) -> int:
        name, mime, size = cls._measure_and_validate(upload, filename)
        db = current_app.extensions["database"]
        with db.connection() as connection:
            count = StudentWorkflowRepository(connection).resume_count(student_id)
            if count >= MAX_RESUMES:
                raise ResumeError("You can store no more than five resumes.")

        upload.stream.seek(0)
        key = FileStore.save(upload)
        try:
            with db.transaction() as connection:
                repository = StudentWorkflowRepository(connection)
                count = repository.resume_count(student_id)
                if count >= MAX_RESUMES:
                    raise ResumeError("You can store no more than five resumes.")
                is_default = int(count == 0)
                return repository.insert_resume(student_id, key, name, mime, size, is_default)
        except Exception:
            FileStore.discard(key)
            raise

    @staticmethod
    def list_for_student(student_id: int) -> list[ResumeRecord]:
        db = current_app.extensions["database"]
        with db.connection() as connection:
            rows = StudentWorkflowRepository(connection).resumes(student_id)
        records = []
        for row in rows:
            values = dict(row)
            values["is_default"] = bool(values["is_default"])
            values["created_at"] = format_cairo(values["created_at"])
            records.append(ResumeRecord(**values))
        return records

    @staticmethod
    def set_default(student_id: int, resume_id: int) -> None:
        db = current_app.extensions["database"]
        with db.transaction() as connection:
            repository = StudentWorkflowRepository(connection)
            owned = repository.resume(student_id, resume_id)
            if owned is None:
                raise ResumeError("Resume not found.")
            repository.set_default_resume(student_id, resume_id)

    @staticmethod
    def delete(student_id: int, resume_id: int) -> None:
        db = current_app.extensions["database"]
        with db.transaction() as connection:
            repository = StudentWorkflowRepository(connection)
            row = repository.resume(student_id, resume_id)
            if row is None:
                raise ResumeError("Resume not found.")
            repository.delete_resume(student_id, resume_id, row["is_default"])
        FileStore.discard(row["storage_key"])

