"""Central logging setup for phase 5.

Every module calls get_logger(__name__) and writes to the same handlers, so a
single run produces one coherent, timestamped trace across the app, the
orchestrator, the MCP layer and the individual tools.

Two log files are produced:
  logs/phase6.log     - everything (app, orchestrator, MCP, tools)
  logs/reasoning.log  - only the agent's thinking and tool decisions
"""

import logging
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "phase6.log")
REASONING_LOG_FILE = os.path.join(LOG_DIR, "reasoning.log")

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-24s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def setup_logging(level=logging.INFO):
    """Attach handlers once per process. Safe to call repeatedly."""
    global _configured
    if _configured:
        return

    os.makedirs(LOG_DIR, exist_ok=True)
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    logger = logging.getLogger("phase6")
    logger.setLevel(level)
    logger.handlers.clear()

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Streamlit's own root logger would otherwise duplicate every line
    logger.propagate = False

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced child logger, e.g. get_logger('tools.textract')."""
    setup_logging()
    return logging.getLogger(f"phase6.{name}")


def get_reasoning_logger() -> logging.Logger:
    """Separate logger for the agent's chain of thought.

    Writes to its own file so the reasoning trace stays readable, but also
    flows into phase6.log through the parent handlers.
    """
    setup_logging()
    logger = logging.getLogger("phase6.reasoning")

    # only attach the dedicated file handler once
    if not any(getattr(h, "_reasoning", False) for h in logger.handlers):
        os.makedirs(LOG_DIR, exist_ok=True)
        handler = logging.FileHandler(REASONING_LOG_FILE, encoding="utf-8")
        handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
        handler._reasoning = True  # type: ignore[attr-defined]
        logger.addHandler(handler)

    return logger


def truncate(text, limit: int = 400) -> str:
    """Shorten long payloads so a document dump cannot flood the log."""
    text = str(text).replace("\n", " ").strip()
    if len(text) <= limit:
        return text
    return f"{text[:limit]}... [{len(text)} chars total]"
