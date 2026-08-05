import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from logging_config import get_logger, truncate

logger = get_logger("tools.comprehend")

# Placeholder PII rules; a real deployment would call AWS Comprehend DetectPiiEntities
PII_PATTERNS = {
    "ABC Bank": "[MASKED_COUNTERPARTY]",
}


class ComprehendTool:
    name = "comprehend"
    description = "Mask PII data in text"

    def run(self, text: str):
        logger.info("PII masking requested | input=%s", truncate(text, 120))

        masked = text
        hits = 0
        for pattern, replacement in PII_PATTERNS.items():
            count = masked.count(pattern)
            if count:
                masked = masked.replace(pattern, replacement)
                hits += count
                logger.info("Masked %s occurrence(s) of %r", count, pattern)

        if hits == 0:
            logger.info("No PII patterns matched; text returned unchanged")

        return masked
