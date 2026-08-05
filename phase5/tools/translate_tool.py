import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from logging_config import get_logger, truncate

logger = get_logger("tools.translate")


class TranslateTool:
    name = "translate"
    description = "Translate text to English if not already"

    def run(self, text: str, lang: str = "en"):
        logger.info("Translate requested | lang=%s | input=%s", lang, truncate(text, 120))

        if lang != "en":
            logger.info("Source language is %s, translating to English", lang)
            return f"Translated to English: {text}"

        logger.info("Source already English, returning text unchanged")
        return text
