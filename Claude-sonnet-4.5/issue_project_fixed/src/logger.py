"""
Logger configuration module with security enhancements.
Handles logging setup with credential filtering.
"""

import logging
import sys
import re
from pathlib import Path


class SensitiveDataFilter(logging.Filter):
    """
    Logging filter that redacts sensitive information from log records.
    
    This filter automatically detects and masks common credential patterns
    in log messages before they are written to outputs.
    """
    
    # Patterns for detecting credentials in logs
    PATTERNS = [
        (r'(sk_(?:live|test)_)[a-zA-Z0-9]+', r'\1*****'),  # Stripe-style API keys
        (r'(whsec_)[a-zA-Z0-9]+', r'\1*****'),  # Webhook secrets
        (r'(Bearer\s+)[a-zA-Z0-9\-_\.]+', r'\1*****'),  # Bearer tokens
        (r'(api[_-]?key["\']?\s*[:=]\s*["\']?)[a-zA-Z0-9_\-]+', r'\1*****'),  # API keys in assignments
        (r'(api[_-]?secret["\']?\s*[:=]\s*["\']?)[a-zA-Z0-9_\-]+', r'\1*****'),  # API secrets
        (r'(password["\']?\s*[:=]\s*["\']?)[^\s,}"\']+', r'\1*****'),  # Passwords
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        """
        Filter and redact sensitive information from log record.
        
        Args:
            record: Log record to filter
        
        Returns:
            True (record is always emitted, but potentially modified)
        """
        # Redact sensitive patterns in the message
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            for pattern, replacement in self.PATTERNS:
                record.msg = re.sub(pattern, replacement, record.msg, flags=re.IGNORECASE)
        
        # Also check formatted message if it exists
        if hasattr(record, 'message'):
            for pattern, replacement in self.PATTERNS:
                record.message = re.sub(pattern, replacement, record.message, flags=re.IGNORECASE)
        
        return True


def setup_logger(name: str, log_file: str = None, level=logging.INFO):
    """
    Configure and return a logger instance with security filtering.
    
    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level
    
    Returns:
        Configured logger instance with sensitive data filtering
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger
    
    # Add sensitive data filter to logger
    logger.addFilter(SensitiveDataFilter())
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger
