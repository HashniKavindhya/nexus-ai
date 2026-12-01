
import hashlib
import uuid
import pymupdf

from pathlib import Path

from app.config import (
    UPLOAD_DIR,
    MAX_FILE_SIZE,
    MAX_PDF_PAGES,
    ALLOWED_EXTENSIONS
)


def validate_file(filename, content):

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Only PDF files are supported"
        )

    if not content:
        raise ValueError("File is empty")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds 20 MB limit")

    if not content.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file")


def generate_file_hash(content):

    return hashlib.sha256(content).hexdigest()


def save_file(content):

    stored_filename = f"{uuid.uuid4().hex}.pdf"

    path = UPLOAD_DIR / stored_filename

    path.write_bytes(content)

    return stored_filename


def extract_pdf_pages(content):

    pages = []

    try:

        with pymupdf.open(
            stream=content,
            filetype="pdf"
        ) as document:

            if not document.is_pdf:
                raise ValueError("Invalid PDF")

            if document.needs_pass:
                raise ValueError(
                    "Password-protected PDF is not supported"
                )

            if len(document) > MAX_PDF_PAGES:
                raise ValueError("PDF contains too many pages")

            for page_number, page in enumerate(document, 1):

                text = page.get_text("text").strip()

                pages.append({
                    "page_number": page_number,
                    "text": text.replace("\x00", "")
                })

    except (pymupdf.FileDataError, RuntimeError) as error:

        raise ValueError(
            "Unable to read PDF document"
        ) from error

    if not any(page["text"] for page in pages):

        raise ValueError(
            "No searchable text found in PDF"
        )

    return pages


def remove_file(stored_filename):

    if stored_filename:

        path = UPLOAD_DIR / Path(stored_filename).name

        path.unlink(missing_ok=True)
