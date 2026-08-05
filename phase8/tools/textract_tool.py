import os
import sys

from pypdf import PdfReader
from email import policy
from email.parser import BytesParser

try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None

try:
    from docx import Document
except Exception:
    Document = None

try:
    import openpyxl
except Exception:
    openpyxl = None

try:
    from PIL import Image
except Exception:
    Image = None

try:
    import pytesseract
except Exception:
    pytesseract = None

# tools/ is a plain folder, not an installed package, so make the phase5 root
# importable when this module is loaded directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from logging_config import get_logger, truncate

logger = get_logger("tools.textract")


class TextractTool:
    name = "textract"
    description = "Extract text from common document types (pdf, html, docx, txt, xlsx, mhtml)"

    def run(self, file_path: str):
        logger.info("Extracting text from %s", file_path)

        if not os.path.isfile(file_path):
            logger.error("File not found: %s", file_path)
            return f"Error: file not found: {file_path}"

        ext = os.path.splitext(file_path)[1].lower().lstrip('.')

        # Plain text
        if ext == "txt":
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
                logger.info("Extracted %s chars from txt file", len(text))
                return text
            except Exception as e:
                logger.exception("Failed to read txt %s", file_path)
                return f"Error reading text file: {type(e).__name__}: {e}"

        # HTML / HTM
        if ext in ("html", "htm"):
            if BeautifulSoup is None:
                return "Error: BeautifulSoup (bs4) not installed; cannot parse HTML."
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    html = f.read()
                soup = BeautifulSoup(html, "html.parser")
                text = soup.get_text(separator="\n")
                logger.info("Extracted %s chars from HTML", len(text))
                return text
            except Exception as e:
                logger.exception("Failed to parse HTML %s", file_path)
                return f"Error parsing HTML: {type(e).__name__}: {e}"

        # MHTML / MHT
        if ext in ("mhtml", "mht"):
            if BeautifulSoup is None:
                return "Error: BeautifulSoup (bs4) not installed; cannot parse MHTML."
            try:
                with open(file_path, "rb") as f:
                    msg = BytesParser(policy=policy.default).parse(f)
                # find first text/html part
                html = None
                if msg.is_multipart():
                    for part in msg.walk():
                        ctype = part.get_content_type()
                        if ctype == "text/html":
                            html = part.get_content()
                            break
                else:
                    if msg.get_content_type() == "text/html":
                        html = msg.get_content()

                if not html:
                    return "Error: no HTML part found inside MHTML file."

                soup = BeautifulSoup(html, "html.parser")
                text = soup.get_text(separator="\n")
                logger.info("Extracted %s chars from MHTML", len(text))
                return text
            except Exception as e:
                logger.exception("Failed to parse MHTML %s", file_path)
                return f"Error parsing MHTML: {type(e).__name__}: {e}"

        # DOCX
        if ext == "docx":
            if Document is None:
                return "Error: python-docx not installed; cannot read .docx files."
            try:
                    """
                    Extracts text from a Word document including paragraphs, tables,
                    headers, and footers. Returns a single string.
                    """
                    doc = Document(file_path)

                    # Collect paragraphs
                    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

                    # Collect table text
                    tables = []
                    for table in doc.tables:
                        for row in table.rows:
                            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                            if cells:
                                tables.append(" | ".join(cells))

                    # Collect headers and footers
                    headers = []
                    footers = []
                    for section in doc.sections:
                        if section.header and section.header.paragraphs:
                            headers.extend([p.text.strip() for p in section.header.paragraphs if p.text.strip()])
                        if section.footer and section.footer.paragraphs:
                            footers.extend([p.text.strip() for p in section.footer.paragraphs if p.text.strip()])

                    # Combine everything
                    text_parts = paragraphs + tables + headers + footers
                    text = "\n".join(text_parts)

                    print("=== Document Content ===")
                    print(text)

                    return text
            except Exception as e:
                logger.exception("Failed to read docx %s", file_path)
                return f"Error reading docx: {type(e).__name__}: {e}"

        # Legacy .doc - not supported reliably without external tools
        if ext == "doc":
            return "Error: legacy .doc files are not supported. Please convert to .docx or PDF."

        # XLSX
        if ext == "xlsx":
            if openpyxl is None:
                return "Error: openpyxl not installed; cannot read .xlsx files."
            try:
                wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
                pieces = []
                for sheet in wb.worksheets:
                    for row in sheet.iter_rows(values_only=True):
                        row_text = "\t".join([str(c) if c is not None else "" for c in row])
                        pieces.append(row_text)
                text = "\n".join(pieces)
                logger.info("Extracted %s chars from xlsx", len(text))
                return text
            except Exception as e:
                logger.exception("Failed to read xlsx %s", file_path)
                return f"Error reading xlsx: {type(e).__name__}: {e}"

        # Images (OCR)
        if ext in ("jpg", "jpeg", "png"):
            if Image is None or pytesseract is None:
                return "Error: Pillow and pytesseract are required to read image files. Install pillow and pytesseract."
            try:
                with Image.open(file_path) as img:
                    text = pytesseract.image_to_string(img)
                if not text.strip():
                    logger.warning("No text extracted from image %s", file_path)
                    return "Error: no text found in image. The image may require higher quality OCR or a different file format."
                logger.info("Extracted %s chars from image", len(text))
                return text
            except Exception as e:
                logger.exception("Failed to OCR image %s", file_path)
                return f"Error reading image: {type(e).__name__}: {e}"

        # PDF fallback
        if ext == "pdf":
            try:
                reader = PdfReader(file_path)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
            except Exception as e:
                logger.exception("Failed to read %s", file_path)
                return f"Error reading PDF: {type(e).__name__}: {e}"

            if not text.strip():
                logger.warning("No selectable text in %s (likely a scanned PDF)", file_path)
                return "Error: no selectable text found. The PDF may be scanned and need OCR."

            logger.info("Extracted %s chars from %s pages | preview=%s",
                        len(text), len(reader.pages), truncate(text, 120))
            return text

        return f"Error: unsupported file extension: .{ext}. Supported: pdf, html, htm, mhtml, mht, docx, txt, xlsx"
