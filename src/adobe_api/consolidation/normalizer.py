"""Phase 2: Normalize extracted financial data."""

import logging
import re
from typing import Dict, List, Optional
from collections import defaultdict

from .config import normalize_metric_name, classify_statement_type, normalize_period
from .utils import generate_metric_id

logger = logging.getLogger(__name__)


class Normalizer:
    """Normalize financial metrics, periods, and segments."""
    
    def __init__(self):
        self.segment_mappings = {}
        self.metric_mappings = {}
        self.discovered_segments = set()
    
    def normalize_row(self, row_data: Dict, source_file: str) -> Optional[Dict]:
        """Normalize a single row of data."""
        label = row_data["label"]
        values = row_data["values"]
        
        # Extract segment from label or context
        segment = self._extract_segment(label)
        self.discovered_segments.add(segment)
        
        # Extract and normalize metric name
        metric_name = self._extract_metric(label)
        metric_canonical = normalize_metric_name(metric_name)
        
        # Classify statement type
        statement_type = classify_statement_type(label)
        
        # Generate hierarchy level (simplified: based on label length/indent)
        hierarchy_level = self._determine_hierarchy_level(label)
        
        normalized_row = {
            "source_file": source_file,
            "original_label": label,
            "segment": segment,
            "metric": metric_canonical,
            "statement_type": statement_type,
            "hierarchy_level": hierarchy_level,
            "metric_id": generate_metric_id(segment, metric_canonical, ""),
            "normalized_values": values  # Already have normalized periods from extractor
        }
        
        return normalized_row
    
    def _extract_segment(self, label: str) -> str:
        """Extract segment/business unit from row label."""
        # Look for patterns like "Segment: X", "X Revenue", "X Operating", etc.
        label_lower = label.lower()
        
        # Check for explicit segment indicator
        segment_patterns = [
            r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:revenue|operations|segment|division)",
            r"(?:segment|division|business).*?:\s*([^,\n]+)",
        ]
        
        for pattern in segment_patterns:
            match = re.search(pattern, label)
            if match:
                segment = match.group(1).strip()
                if segment and len(segment) < 50:
                    return segment
        
        # Default: use first meaningful word (usually segment name)
        words = label.split()
        for word in words:
            if len(word) > 3 and word[0].isupper():
                return word
        
        return "Unclassified"
    
    def _extract_metric(self, label: str) -> str:
        """Extract the metric name from row label."""
        # Remove segment names, numbers, and extra whitespace
        metric = label
        
        # Remove common prefixes
        prefixes = ["Total", "Sub-Total", "Consolidated", "Group", "Company"]
        for prefix in prefixes:
            metric = re.sub(f"^{prefix}\\s*", "", metric, flags=re.IGNORECASE)
        
        # Remove numbers and special characters
        metric = re.sub(r"[\d()%$]", "", metric).strip()
        
        return metric if metric else label
    
    def _determine_hierarchy_level(self, label: str) -> int:
        """Determine hierarchy level (1-4) based on label characteristics."""
        # Level 1: Top level (usually has keywords like "Total", "Consolidated")
        level_1_keywords = ["total", "consolidated", "group", "company"]
        if any(keyword in label.lower() for keyword in level_1_keywords):
            return 1
        
        # Level 2: Main categories
        level_2_keywords = ["revenue", "expenses", "assets", "liabilities", "operations"]
        if any(keyword in label.lower() for keyword in level_2_keywords):
            return 2
        
        # Level 3: Sub-categories
        if any(char in label for char in ["(", "of", "and"]):
            return 3
        
        # Level 4: Details
        return 4
    
    def normalize(self, extracted_data: List[Dict]) -> List[Dict]:
        """Normalize all extracted data."""
        logger.info("Normalizing extracted data...")
        
        normalized = []
        for file_data in extracted_data:
            source_file = file_data["source_file"]
            for row_data in file_data["rows"]:
                normalized_row = self.normalize_row(row_data, source_file)
                if normalized_row:
                    normalized.append(normalized_row)
        
        logger.info(f"Normalized {len(normalized)} rows")
        logger.info(f"Discovered {len(self.discovered_segments)} segments: {sorted(self.discovered_segments)}")
        
        return normalized
