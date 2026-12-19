from __future__ import annotations

import logging
import sys
from pathlib import Path


_LOG_DIR = Path("logs")


def setup_logging(log_dir: str | Path = _LOG_DIR) -> None:
    """Configure structured logging to file and stderr.

    Two log files are maintained under *log_dir*:
      - ``execution.log`` — everything at INFO level and above.
      - ``errors.log`` — only ERROR level and above.

    The root logger is configured so that all framework and application
    log messages are captured.

    Args:
        log_dir: Directory where log files are written (default ``logs/``).
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── execution.log (INFO+) ──────────────────────────────────────
    exec_handler = logging.FileHandler(
        str(log_path / "execution.log"), encoding="utf-8"
    )
    exec_handler.setLevel(logging.INFO)
    exec_handler.setFormatter(formatter)

    # ── errors.log (ERROR+) ────────────────────────────────────────
    error_handler = logging.FileHandler(
        str(log_path / "errors.log"), encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)

    # ── stderr handler (WARN+) for interactive visibility ──────────
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)  # capture everything; handlers filter

    # Avoid duplicate handlers if setup_logging is called more than once.
    if not root.handlers:
        root.addHandler(exec_handler)
        root.addHandler(error_handler)
        root.addHandler(stderr_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the given *name*.

    Usage::

        logger = get_logger(__name__)
        logger.info("…")
    """
    return logging.getLogger(name)
