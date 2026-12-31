import csv
import io
import zipfile
from pathlib import PurePath

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader


MAX_EXTRACTED_CHARS = 120_000
MAX_ARCHIVE_UNCOMPRESSED = 40 * 1024 * 1024
MAX_ARCHIVE_FILES = 500


class DocumentParseError(ValueError):
    pass


def _limit(text: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        raise DocumentParseError("No readable text was found in this file.")
    return cleaned[:MAX_EXTRACTED_CHARS]


def _validate_office_archive(data: bytes):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_FILES:
                raise DocumentParseError("Office file contains too many internal entries.")
            if sum(item.file_size for item in entries) > MAX_ARCHIVE_UNCOMPRESSED:
                raise DocumentParseError("Office file expands beyond the allowed size.")
    except zipfile.BadZipFile as exc:
        raise DocumentParseError("Invalid Office document archive.") from exc


def extract_text(filename: str, data: bytes) -> tuple[str, str]:
    suffix = PurePath(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        try:
            return _limit(data.decode("utf-8-sig")), "text/plain"
        except UnicodeDecodeError as exc:
            raise DocumentParseError("Text files must use UTF-8 encoding.") from exc

    if suffix == ".csv":
        try:
            source = io.StringIO(data.decode("utf-8-sig"))
            rows = []
            for index, row in enumerate(csv.reader(source)):
                if index >= 2000:
                    break
                rows.append(" | ".join(cell[:1000] for cell in row[:40]))
            return _limit("\n".join(rows)), "text/csv"
        except UnicodeDecodeError as exc:
            raise DocumentParseError("CSV files must use UTF-8 encoding.") from exc

    if suffix == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise DocumentParseError("The uploaded file is not a valid PDF.")
        try:
            reader = PdfReader(io.BytesIO(data), strict=True)
            if len(reader.pages) > 100:
                raise DocumentParseError("PDF files are limited to 100 pages.")
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            return _limit(text), "application/pdf"
        except DocumentParseError:
            raise
        except Exception as exc:
            raise DocumentParseError("The PDF could not be safely read.") from exc

    if suffix == ".docx":
        if not data.startswith(b"PK"):
            raise DocumentParseError("The uploaded file is not a valid DOCX document.")
        _validate_office_archive(data)
        try:
            doc = DocxDocument(io.BytesIO(data))
            chunks = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    chunks.append(" | ".join(cell.text for cell in row.cells))
            return _limit("\n".join(chunks)), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        except DocumentParseError:
            raise
        except Exception as exc:
            raise DocumentParseError("The DOCX document could not be read.") from exc

    if suffix == ".xlsx":
        if not data.startswith(b"PK"):
            raise DocumentParseError("The uploaded file is not a valid XLSX workbook.")
        _validate_office_archive(data)
        try:
            workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            chunks = []
            for sheet in workbook.worksheets:
                chunks.append(f"[Sheet: {sheet.title}]")
                for row_index, row in enumerate(sheet.iter_rows(values_only=True)):
                    if row_index >= 1000:
                        chunks.append("[Sheet truncated at 1000 rows]")
                        break
                    values = [str(value)[:1000] if value is not None else "" for value in row[:40]]
                    if any(values):
                        chunks.append(" | ".join(values))
            workbook.close()
            return _limit("\n".join(chunks)), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        except DocumentParseError:
            raise
        except Exception as exc:
            raise DocumentParseError("The XLSX workbook could not be read.") from exc

    raise DocumentParseError("Supported formats: PDF, DOCX, XLSX, TXT, MD, and CSV.")
