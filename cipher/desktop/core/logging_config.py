"""Logging configuration for CIPHER using loguru."""

import os
import sys
from pathlib import Path
from loguru import logger
import yaml


def setup_logging(config_path: str = "config.yaml") -> None:
    """Initialize loguru logger with file and console handlers."""
    
    # Load config
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    
    log_config = config.get("logging", {})
    log_level = log_config.get("level", "INFO")
    log_dir = Path(log_config.get("log_dir", "./logs"))
    max_file_size = log_config.get("max_file_size", 10485760)
    retention_days = log_config.get("retention_days", 30)
    
    # Create log directory
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Remove default handler
    logger.remove()
    
    # Console handler (stderr)
    logger.add(
        sys.stderr,
        format="<level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True,
    )
    
    # File handler (daily rotation)
    logger.add(
        log_dir / "cipher_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=log_level,
        rotation="00:00",  # Rotate daily at midnight
        retention=f"{retention_days} days",
        compression="zip",
    )
    
    # Error file handler
    logger.add(
        log_dir / "cipher_errors_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="00:00",
        retention=f"{retention_days} days",
    )
    
    logger.info(f"CIPHER logging initialized | Level: {log_level} | Dir: {log_dir}")


def get_logger(name: str):
    """Get a logger instance for a module."""
    return logger.bind(name=name)
