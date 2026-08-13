"""Utility functions for consolidation pipeline."""

import logging
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
import json
from pathlib import Path

def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """Setup logging configuration."""
    logger = logging.getLogger("consolidation")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file, mode='a')
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def try_convert_to_number(value: Any) -> Optional[float]:
    """Try to convert a value to a number, return None if unsuccessful."""
    if value is None:
        return None
    
    if isinstance(value, (int, float)):
        return float(value)
    
    if isinstance(value, str):
        # Remove common characters that might interfere
        clean_value = value.strip().replace("%", "").replace("$", "").replace(",", "")
        try:
            return float(clean_value)
        except ValueError:
            return None
    
    return None


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero."""
    if denominator == 0:
        return default
    return numerator / denominator


def format_number(value: float, decimals: int = 2) -> str:
    """Format a number for display."""
    if value is None:
        return "-"
    
    try:
        return f"{float(value):,.{decimals}f}"
    except (ValueError, TypeError):
        return str(value)


def merge_dicts_recursive(dict1: Dict, dict2: Dict, conflict_handler=None) -> Dict:
    """Recursively merge two dictionaries."""
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result:
            if isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = merge_dicts_recursive(result[key], value, conflict_handler)
            else:
                if conflict_handler:
                    result[key] = conflict_handler(key, result[key], value)
                else:
                    result[key] = value
        else:
            result[key] = value
    
    return result


def save_json(data: Any, filepath: Path) -> None:
    """Save data to JSON file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2, default=str)


def load_json(filepath: Path) -> Any:
    """Load data from JSON file."""
    if not filepath.exists():
        return None
    
    with open(filepath, 'r') as f:
        return json.load(f)


def generate_metric_id(segment: str, category: str, metric: str) -> str:
    """Generate unique metric ID."""
    parts = [segment, category, metric]
    clean_parts = [part.replace(" ", "_").replace("-", "_").upper() for part in parts if part]
    return "_".join(clean_parts)


class ConsolidationError(Exception):
    """Custom exception for consolidation errors."""
    pass


class DataConflictError(ConsolidationError):
    """Exception raised when conflicting data is found."""
    def __init__(self, message: str, context: Dict = None):
        super().__init__(message)
        self.context = context or {}
