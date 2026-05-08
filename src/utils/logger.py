"""
Graphite Alpha Terminal — Structured Logging Utility
Centralized logging configuration for all pipeline scripts.
"""
import logging
import sys
from pathlib import Path


def setup_logger(
    name: str,
    level: str = "INFO",
    log_file: str | None = None,
) -> logging.Logger:
    """Create a configured logger with console + optional file output.

    Args:
        name: Logger name (usually __name__ of calling module).
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Optional path to log file. If None, console only.

    Returns:
        Configured logging.Logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Prevent duplicate handlers on repeated calls
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(getattr(logging, level.upper(), logging.INFO))
    console.setFormatter(formatter)
    logger.addHandler(console)

    # File handler (optional)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


# Pre-configured loggers for each pipeline stage
def get_ingestion_logger() -> logging.Logger:
    return setup_logger("ingestion", log_file="logs/ingestion.log")


def get_transformation_logger() -> logging.Logger:
    return setup_logger("transformation", log_file="logs/transformation.log")


def get_gold_logger() -> logging.Logger:
    return setup_logger("gold", log_file="logs/gold.log")


def get_validation_logger() -> logging.Logger:
    return setup_logger("validation", log_file="logs/validation.log")
