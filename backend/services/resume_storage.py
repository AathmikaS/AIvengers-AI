"""Private temporary storage for uploaded resume files."""

import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from backend.config import settings
from backend.services.resume_errors import ResumeInputError


MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


async def store_upload(upload: UploadFile) -> tuple[Path, str]:
    """Validate and write an upload under a private, randomized name."""
    original_name = upload.filename or ""
    suffix = Path(original_name).suffix.lower()
    expected_mime = MIME_TYPES.get(suffix)
    if expected_mime is None:
        raise ResumeInputError("Unsupported file extension. Upload a PDF or DOCX resume.")
    if (upload.content_type or "").split(";")[0].strip().lower() != expected_mime:
        raise ResumeInputError("The file MIME type does not match its extension.")

    directory = settings.resume_storage_dir
    directory.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(directory, 0o700)
    except OSError:
        pass

    destination = directory / f"{uuid.uuid4().hex}{suffix}"
    size = 0
    try:
        with destination.open("xb") as output:
            try:
                os.chmod(destination, 0o600)
            except OSError:
                pass
            while chunk := await upload.read(64 * 1024):
                size += len(chunk)
                if size > settings.resume_max_upload_bytes:
                    raise ResumeInputError(
                        f"Resume exceeds the {settings.resume_max_upload_bytes}-byte upload limit."
                    )
                output.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    if size == 0:
        destination.unlink(missing_ok=True)
        raise ResumeInputError("The uploaded resume is empty.")
    return destination, suffix
