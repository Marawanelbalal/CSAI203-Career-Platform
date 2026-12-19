"""Private storage for uploaded resumes and immutable application snapshots."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from flask import current_app

MAX_FILE_BYTES = 5 * 1024 * 1024
_KEY = re.compile(r"^(resume|snapshot)_([0-9a-f]{32})\.(pdf|docx)$")


class FileStoreError(ValueError):
    """A private file is missing or its storage key is invalid."""


class FileRepository:
    """Store files outside Flask's static directory under opaque keys."""

    @staticmethod
    def _directory(kind: str) -> Path:
        if kind not in {"resumes", "snapshots"}:
            raise FileStoreError("Unknown private storage area.")
        private_root = Path(current_app.instance_path) / "private"
        private_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory = private_root / kind
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(private_root, 0o700)
            os.chmod(directory, 0o700)
        except OSError:
            # Windows directory access is controlled by ACLs, not POSIX mode bits.
            pass
        return directory

    @staticmethod
    def _key_parts(key: str) -> tuple[str, str]:
        match = _KEY.fullmatch(key or "")
        if match is None:
            raise FileStoreError("Invalid private file key.")
        prefix, token, extension = match.groups()
        kind = "resumes" if prefix == "resume" else "snapshots"
        return kind, f"{prefix}_{token}.{extension}"

    @classmethod
    def _path(cls, key: str) -> Path:
        kind, filename = cls._key_parts(key)
        return cls._directory(kind) / filename

    @classmethod
    def _write(cls, stream: BinaryIO, kind: str, prefix: str, extension: str) -> str:
        directory = cls._directory(kind)
        key = f"{prefix}_{uuid4().hex}.{extension}"
        target = directory / key
        temporary_path: str | None = None
        total = 0
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=directory, prefix=".upload-", delete=False) as temporary:
                temporary_path = temporary.name
                while chunk := stream.read(64 * 1024):
                    total += len(chunk)
                    if total > MAX_FILE_BYTES:
                        raise FileStoreError("Private files must be no larger than 5 MB.")
                    temporary.write(chunk)
                if total == 0:
                    raise FileStoreError("Cannot store an empty file.")
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, target)
            temporary_path = None
            try:
                os.chmod(target, 0o600)
            except OSError:
                # Windows does not expose POSIX mode bits; ACLs still protect the instance directory.
                pass
            return key
        finally:
            if temporary_path is not None:
                Path(temporary_path).unlink(missing_ok=True)
            try:
                stream.seek(0)
            except (AttributeError, OSError):
                pass

    @classmethod
    def save(cls, file: BinaryIO) -> str:
        """Persist a validated upload and return its opaque resume key."""
        filename = Path(getattr(file, "filename", "") or "").name
        extension = Path(filename).suffix.lower().lstrip(".")
        if extension not in {"pdf", "docx"}:
            raise FileStoreError("Only PDF and DOCX files can be stored.")
        stream = getattr(file, "stream", file)
        return cls._write(stream, "resumes", "resume", extension)

    @classmethod
    def stageSnapshot(cls, resume_id: int) -> str:
        """Copy a student's stored resume to a separate immutable snapshot."""
        database = current_app.extensions["database"]
        with database.connection() as connection:
            row = connection.execute(
                "SELECT storage_key FROM resumes WHERE id = ?", (int(resume_id),)
            ).fetchone()
        if row is None:
            raise FileStoreError("Resume not found.")
        return cls.copy_snapshot(row["storage_key"])

    @classmethod
    def copy_snapshot(cls, storage_key: str) -> str:
        source = cls._path(storage_key)
        if not source.is_file():
            raise FileStoreError("The stored resume file is missing.")
        extension = source.suffix.lower().lstrip(".")
        if extension not in {"pdf", "docx"}:
            raise FileStoreError("The stored resume has an unsupported file type.")
        with source.open("rb") as stream:
            return cls._write(stream, "snapshots", "snapshot", extension)

    @classmethod
    def open(cls, key: str) -> BinaryIO:
        """Open a private file for a caller that has already passed ownership checks."""
        path = cls._path(key)
        if not path.is_file():
            raise FileStoreError("Private file not found.")
        return path.open("rb")

    @classmethod
    def discard(cls, key: str) -> None:
        """Delete a staged or removed private file; safe to call more than once."""
        path = cls._path(key)
        path.unlink(missing_ok=True)
