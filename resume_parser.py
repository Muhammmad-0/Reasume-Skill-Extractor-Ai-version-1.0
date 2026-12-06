"""
resume_parser.py
Validates uploaded resumes and extracts plain text from them.
Files are processed IN MEMORY only, so nothing is saved to disk.
"""

import io
import zipfile

from docx import Document  # python-docx

# ---- Security limits ----
MAX_FILE_SIZE = 5 * 1024 * 1024          # 5 MB
ALLOWED_EXTENSIONS = (".pdf", ".docx")
MAX_PDF_PAGES = 20                       # stop reading very long PDFs
MAX_TEXT_LENGTH = 200_000                # cap extracted text length
MAX_DOCX_XML_SIZE = 20 * 1024 * 1024     # protects against "zip bombs"


class ResumeError(Exception):
    """An error whose message is safe to show to the user."""


def validate_file(filename, file_bytes):
    """Check extension, size, and that the content really matches the type."""
    name = filename.lower()

    if not name.endswith(ALLOWED_EXTENSIONS):
        raise ResumeError("Only PDF and DOCX files are allowed.")

    if len(file_bytes) == 0:
        raise ResumeError("The uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ResumeError("The file is too large. Maximum size is 5 MB.")

    # Check file CONTENT, not just the name (a renamed .txt must be rejected)
    if name.endswith(".pdf"):
        if b"%PDF" not in file_bytes[:1024]:
            raise ResumeError("This file is not a valid PDF.")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise ResumeError("This file is not a valid DOCX document.")
                if archive.getinfo("word/document.xml").file_size > MAX_DOCX_XML_SIZE:
                    raise ResumeError("This DOCX file is too complex to process.")
        except zipfile.BadZipFile:
            raise ResumeError("This file is not a valid DOCX document.")


def extract_text_from_pdf(file_bytes):
    """Read text from a PDF held in memory."""
    import fitz  # PyMuPDF (imported here so DOCX still works if it is missing)

    try:
        pdf = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception:
        raise ResumeError("The PDF file is corrupted or cannot be opened.")

    try:
        if pdf.needs_pass:
            raise ResumeError("Password-protected PDFs are not supported.")
        pages = []
        for page_number, page in enumerate(pdf):
            if page_number >= MAX_PDF_PAGES:
                break
            pages.append(page.get_text())
        return "\n".join(pages)
    finally:
        pdf.close()


def extract_text_from_docx(file_bytes):
    """Read text from a DOCX held in memory (paragraphs and tables)."""
    try:
        document = Document(io.BytesIO(file_bytes))
    except Exception:
        raise ResumeError("The DOCX file is corrupted or cannot be opened.")

    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def read_resume(filename, file_bytes):
    """Main function: validate the file, then return its text."""
    validate_file(filename, file_bytes)

    try:
        if filename.lower().endswith(".pdf"):
            text = extract_text_from_pdf(file_bytes)
        else:
            text = extract_text_from_docx(file_bytes)
    except ResumeError:
        raise  # already has a safe message
    except Exception:
        # Never show raw error details to the user
        raise ResumeError("Something went wrong while reading the file.")

    text = text.strip()
    if not text:
        raise ResumeError(
            "No readable text found. The file may be empty or a scanned image."
        )

    return text[:MAX_TEXT_LENGTH]
