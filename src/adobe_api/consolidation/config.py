"""Configuration and normalization rules for financial data consolidation."""

import re
from typing import Dict, List, Set

# Statement type classification rules
STATEMENT_TYPE_KEYWORDS = {
    "income": {
        "keywords": ["revenue", "income", "profit", "loss", "ebitda", "earnings", "expense", "cost"],
        "priority": 1
    },
    "balance": {
        "keywords": ["assets", "liabilities", "equity", "balance sheet", "current", "non-current", 
                     "property", "equipment", "inventory", "receivable", "payable"],
        "priority": 2
    },
    "cash_flow": {
        "keywords": ["cash flow", "operating activities", "investing activities", "financing activities",
                     "free cash", "cash position"],
        "priority": 3
    }
}

# Period pattern matching
PERIOD_PATTERNS = [
    (r"Q([1-4])\s*FY(\d{2,4})", r"Q\1-FY\2"),  # Q1FY25 -> Q1-FY25
    (r"Q([1-4])\s*(\d{4})", r"Q\1-\2"),  # Q1 2025 -> Q1-2025
    (r"([HY]?)(\d{4})\s*Y(?:ear)?", r"\1\2"),  # 2025Y -> 2025
    (r"FY\s*(\d{2,4})", r"FY-\1"),  # FY25 -> FY-25
    (r"(\d{4})\s*Y(?:ear)?", r"\1"),  # 2025Year -> 2025
    (r"(\w+)\s*(\d{4})", r"\1-\2"),  # Full-Year 2025 -> Full-Year-2025
]

# Metric normalization mappings
METRIC_NORMALIZATIONS = {
    "revenue": ["revenue", "revenues", "total revenue", "sales"],
    "operating_income": ["operating income", "operating profit", "operating loss", "ebit"],
    "ebitda": ["ebitda", "adjusted ebitda", "segment adjusted ebitda", "total segment adjusted ebitda"],
    "net_income": ["net income", "profit", "net profit", "net loss", "profit for the period", 
                   "profit for the year", "earnings"],
    "operating_cash_flow": ["operating cash flow", "net cash from operating activities", "cash from operations"],
    "free_cash_flow": ["free cash flow", "adjusted free cash flow"],
    "total_assets": ["total assets", "assets"],
    "total_liabilities": ["total liabilities", "liabilities"],
    "total_equity": ["total equity", "equity", "shareholders equity"],
}

# Segment hierarchy patterns
SEGMENT_HIERARCHY_KEYWORDS = {
    "parent_indicators": ["total", "group", "consolidated", "company"],
    "sub_indicators": ["subsidiary", "division", "segment", "business", "line", "unit"],
}

def normalize_period(period_str: str) -> str:
    """Normalize period string to standard format (Q1-2025, FY-2025, etc.)."""
    if not period_str:
        return None
    
    period_str = str(period_str).strip()
    
    for pattern, replacement in PERIOD_PATTERNS:
        match = re.search(pattern, period_str, re.IGNORECASE)
        if match:
            result = re.sub(pattern, replacement, period_str, flags=re.IGNORECASE)
            return result.upper()
    
    return period_str.upper()


def normalize_metric_name(metric_str: str) -> str:
    """Normalize metric name to canonical form."""
    if not metric_str:
        return None
    
    metric_lower = metric_str.lower().strip()
    
    # Check against normalization mappings
    for canonical, variations in METRIC_NORMALIZATIONS.items():
        for variation in variations:
            if variation in metric_lower:
                return canonical.replace("_", " ").title()
    
    return metric_str.strip()


def classify_statement_type(row_label: str, context: str = "") -> str:
    """Classify which financial statement a row belongs to."""
    if not row_label:
        return "unknown"
    
    text_to_check = (row_label + " " + context).lower()
    
    scores = {}
    for stmt_type, config in STATEMENT_TYPE_KEYWORDS.items():
        score = sum(1 for keyword in config["keywords"] if keyword in text_to_check)
        if score > 0:
            scores[stmt_type] = score
    
    if scores:
        return max(scores, key=scores.get)
    return "unknown"


def extract_hierarchy_level(row_label: str, indentation: int = 0) -> int:
    """Determine hierarchy level based on indentation and keyword analysis."""
    # 1-4 levels: 1 = top, 4 = deepest
    hierarchy_level = 1
    
    if indentation > 0:
        hierarchy_level = min(4, 1 + (indentation // 2))
    
    # Check if label contains sub-indicators
    label_lower = row_label.lower()
    if any(indicator in label_lower for indicator in SEGMENT_HIERARCHY_KEYWORDS["sub_indicators"]):
        hierarchy_level = min(4, hierarchy_level + 1)
    
    return hierarchy_level


def should_skip_row(row_label: str, row_value: any = None) -> bool:
    """Determine if a row should be skipped during extraction."""
    if not row_label:
        return True
    
    label_lower = row_label.lower().strip()
    
    # Skip footnotes, sources, and metadata
    skip_keywords = ["footnote", "source", "note", "page", "unless otherwise", "audited"]
    if any(keyword in label_lower for keyword in skip_keywords):
        return True
    
    # Skip rows that are just section headers (ending with colon)
    if label_lower.endswith(":") and len(label_lower) < 40:
        return True
    
    # Skip rows with opening parenthesis as label (formatting rows)
    if label_lower.strip().startswith("("):
        return True
    
    return False
