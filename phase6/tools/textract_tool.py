import os
import sys

from pypdf import PdfReader

# tools/ is a plain folder, not an installed package, so make the phase5 root
# importable when this module is loaded directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from logging_config import get_logger, truncate

logger = get_logger("tools.textract")


class TextractTool:
    name = "textract"
    description = "Extract text from PDF documents"

    def run(self, file_path: str):
        logger.info("Extracting text from %s", file_path)

        if not os.path.isfile(file_path):
            logger.error("File not found: %s", file_path)
            return f"Error: file not found: {file_path}"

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
