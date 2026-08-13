"""Phase 1: Extract financial data from XLSX files."""

import logging
from pathlib import Path
from typing import Dict, List, Optional
import openpyxl

from .config import should_skip_row, normalize_period
from .utils import try_convert_to_number

logger = logging.getLogger(__name__)


class Extractor:
    """Extract structured financial data from XLSX files."""
    
    def __init__(self):
        self.extracted_data = []
        self.errors = []
    
    def extract_file(self, filepath: Path) -> Optional[Dict]:
        """Extract all financial data from a single XLSX file."""
        logger.info(f"Extracting: {filepath.name}")
        
        try:
            workbook = openpyxl.load_workbook(filepath, data_only=True)
            ws = workbook.active
            
            # Find header row (contains period names)
            header_row_idx = self._find_header_row(ws)
            if header_row_idx is None:
                logger.warning(f"Could not find header row in {filepath.name}")
                return None
            
            # Extract period columns (map column index to period name)
            period_columns = self._extract_period_columns(ws, header_row_idx)
            logger.debug(f"Found {len(period_columns)} period columns: {period_columns}")
            
            if not period_columns:
                logger.warning(f"No periods found in {filepath.name}")
                return None
            
            # Extract data rows
            data_rows = []
            for row_idx in range(header_row_idx + 1, ws.max_row + 1):
                row_data = self._extract_row_v2(ws, row_idx, period_columns)
                if row_data:
                    data_rows.append(row_data)
            
            logger.info(f"Extracted {len(data_rows)} rows from {filepath.name}")
            
            return {
                "source_file": filepath.name,
                "filepath": str(filepath),
                "periods": list(period_columns.values()),
                "rows": data_rows
            }
        
        except Exception as e:
            error_msg = f"Error extracting {filepath.name}: {str(e)}"
            logger.error(error_msg)
            self.errors.append(error_msg)
            return None
    
    def _find_header_row(self, ws) -> Optional[int]:
        """Find the row containing period headers."""
        for row_idx in range(1, min(50, ws.max_row + 1)):
            # Look at columns B onwards (skip first column which usually contains labels)
            row_cells = [ws.cell(row_idx, col).value for col in range(2, ws.max_column + 1)]
            row_text = " ".join(str(cell or "").lower() for cell in row_cells)
            
            # Look for patterns that indicate a header row
            if any(pattern in row_text for pattern in ["20", "q", "fy", "year", "annual", "quarterly"]):
                # Count cells that look like periods
                has_period_like = sum(1 for cell in row_cells if cell and self._looks_like_period(str(cell)))
                if has_period_like >= 1:  # At least 1 period-like cell
                    return row_idx
        
        return None
    
    def _looks_like_period(self, text: str) -> bool:
        """Check if text looks like a time period."""
        text_lower = text.lower().strip()
        period_indicators = ["q", "fy", "year", "20", "19", "h1", "h2"]
        return any(indicator in text_lower for indicator in period_indicators)
    
    def _extract_period_columns(self, ws, header_row_idx: int) -> Dict[int, str]:
        """Extract period columns: maps column index to normalized period name."""
        period_columns = {}
        
        # Scan all columns for period-like headers
        for col_idx in range(2, ws.max_column + 1):
            cell_value = ws.cell(header_row_idx, col_idx).value
            if cell_value:
                cell_str = str(cell_value).strip()
                
                # Skip cells that are clearly not periods
                if cell_str.startswith("(") or "audit" in cell_str.lower():
                    continue
                
                # Try to normalize as period
                normalized = normalize_period(cell_str)
                
                # Only add if it looks like a period (contains numbers or standard patterns)
                if normalized and any(c.isdigit() for c in normalized):
                    # Skip if we already have this period (take first occurrence)
                    if normalized not in period_columns.values():
                        period_columns[col_idx] = normalized
        
        return period_columns
    
    def _extract_row_v2(self, ws, row_idx: int, period_columns: Dict[int, str]) -> Optional[Dict]:
        """Extract a single data row using period columns mapping."""
        # Get row label from first few columns
        row_label = None
        for col_idx in range(1, min(4, ws.max_column + 1)):
            cell_value = ws.cell(row_idx, col_idx).value
            if cell_value and isinstance(cell_value, str):
                cell_str = cell_value.strip()
                # Skip if it's clearly a number or period value
                if cell_str and not self._try_is_number(cell_str):
                    row_label = cell_str
                    break
        
        if should_skip_row(row_label, None):
            return None
        
        # Extract values for each period column
        values = {}
        has_numeric_value = False
        
        for col_idx, period in period_columns.items():
            cell_value = ws.cell(row_idx, col_idx).value
            numeric_value = try_convert_to_number(cell_value)
            if numeric_value is not None:
                values[period] = numeric_value
                has_numeric_value = True
        
        if not has_numeric_value or not row_label:
            return None
        
        return {
            "label": row_label,
            "row_index": row_idx,
            "values": values
        }
    
    def _extract_row(self, ws, row_idx: int, periods: List[str]) -> Optional[Dict]:
        """Extract a single data row (deprecated - use _extract_row_v2 instead)."""
        # This method is kept for compatibility but not used
        return None
    
    def _try_is_number(self, value):
        """Quick check if a value looks like a number."""
        if isinstance(value, (int, float)):
            return True
        if isinstance(value, str):
            try:
                float(value.replace(",", "").replace("%", "").replace("$", ""))
                return True
            except ValueError:
                return False
        return False
    
    def extract_from_directory(self, directory: Path) -> List[Dict]:
        """Extract data from all XLSX files in a directory."""
        xlsx_files = sorted(directory.glob("*.xlsx"))
        logger.info(f"Found {len(xlsx_files)} XLSX files in {directory}")
        
        all_extracted = []
        for xlsx_file in xlsx_files:
            extracted = self.extract_file(xlsx_file)
            if extracted:
                all_extracted.append(extracted)
        
        logger.info(f"Successfully extracted from {len(all_extracted)} files")
        return all_extracted
