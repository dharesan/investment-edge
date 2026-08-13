"""
Financial Data Consolidation Package

Extracts, normalizes, and consolidates financial data from multiple XLSX files
into a unified, hierarchical dataset with support for repeated runs and change tracking.
"""

__version__ = "1.0.0"
__author__ = "Investment Edge Team"

from .extractor import Extractor
from .normalizer import Normalizer
from .consolidator import Consolidator
from .generator import Generator

__all__ = ["Extractor", "Normalizer", "Consolidator", "Generator"]
