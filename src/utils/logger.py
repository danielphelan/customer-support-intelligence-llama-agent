"""
Logging configuration for the Customer Support Intelligence Agent.
Provides structured logging with JSON formatting support.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from loguru import logger

from .config import get_config, get_project_root


def setup_logger(
    name: Optional[str] = None,
    log_level: Optional[str] = None,
    log_format: Optional[str] = None,
    log_file: Optional[str] = None
) -> logger:
    """
    Setup and configure the logger.

    Args:
        name: Logger name (optional)
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Format type ('json' or 'text')
        log_file: Path to log file

    Returns:
        Configured logger instance
    """
    config = get_config()

    # Use config defaults if not provided
    log_level = log_level or config.logging.level
    log_format = log_format or config.logging.format
    log_file = log_file or config.logging.file_path

    # Remove default logger
    logger.remove()

    # Determine format based on configuration
    if log_format == "json":
        format_string = (
            '{"time": "{time:YYYY-MM-DD HH:mm:ss.SSS}", '
            '"level": "{level}", '
            '"module": "{module}", '
            '"function": "{function}", '
            '"line": {line}, '
            '"message": "{message}"}'
        )
    else:
        format_string = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )

    # Add console handler
    logger.add(
        sys.stdout,
        format=format_string,
        level=log_level,
        colorize=(log_format != "json"),
        serialize=(log_format == "json")
    )

    # Add file handler if log file is specified
    if log_file:
        log_path = get_project_root() / log_file
        log_path.parent.mkdir(parents=True, exist_ok=True)

        logger.add(
            str(log_path),
            format=format_string,
            level=log_level,
            rotation="500 MB",
            retention="30 days",
            compression="zip",
            serialize=(log_format == "json")
        )

    logger.info(f"Logger initialized with level: {log_level}, format: {log_format}")

    return logger


def get_logger(name: str = __name__) -> logger:
    """
    Get a logger instance.

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    return logger.bind(name=name)


class LoggerAdapter:
    """
    Adapter to bridge standard logging to loguru.
    Useful for third-party libraries that use standard logging.
    """

    def __init__(self, name: str):
        """
        Initialize the adapter.

        Args:
            name: Logger name
        """
        self.name = name

    def debug(self, message: str, *args, **kwargs):
        """Log debug message."""
        logger.debug(f"[{self.name}] {message}", *args, **kwargs)

    def info(self, message: str, *args, **kwargs):
        """Log info message."""
        logger.info(f"[{self.name}] {message}", *args, **kwargs)

    def warning(self, message: str, *args, **kwargs):
        """Log warning message."""
        logger.warning(f"[{self.name}] {message}", *args, **kwargs)

    def error(self, message: str, *args, **kwargs):
        """Log error message."""
        logger.error(f"[{self.name}] {message}", *args, **kwargs)

    def critical(self, message: str, *args, **kwargs):
        """Log critical message."""
        logger.critical(f"[{self.name}] {message}", *args, **kwargs)

    def exception(self, message: str, *args, **kwargs):
        """Log exception with traceback."""
        logger.exception(f"[{self.name}] {message}", *args, **kwargs)


def setup_stdlib_logging_redirect():
    """
    Redirect standard library logging to loguru.
    Useful for integrating third-party libraries.
    """

    class InterceptHandler(logging.Handler):
        """Handler to intercept standard logging and redirect to loguru."""

        def emit(self, record):
            """Emit a log record to loguru."""
            # Get corresponding loguru level
            try:
                level = logger.level(record.levelname).name
            except ValueError:
                level = record.levelno

            # Find caller from where originated the logged message
            frame, depth = logging.currentframe(), 2
            while frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back
                depth += 1

            logger.opt(depth=depth, exception=record.exc_info).log(
                level, record.getMessage()
            )

    # Intercept standard logging
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)


# Initialize logger on module import
_logger = setup_logger()
