"""Phase 4: Generate consolidated output workbook."""

import logging
from pathlib import Path
from typing import Dict, List, Optional
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)


class Generator:
    """Generate Excel workbook from consolidated data."""
    
    def __init__(self):
        self.wb = None
        self.ws = None
    
    def generate(self, consolidated: Dict, output_dir: Path = None) -> Path:
        """Generate master consolidated workbook."""
        if output_dir is None:
            output_dir = Path("outputs/consolidated")
        
        output_dir = Path(output_dir)
        output_path = output_dir / "consolidated_financials.xlsx"
        
        logger.info(f"Generating workbook: {output_path.name}")
        
        self.wb = Workbook()
        self.ws = self.wb.active
        self.ws.title = "Consolidated Financials"
        
        # Build hierarchy from consolidated data
        hierarchy = self._build_hierarchy_from_consolidated(consolidated)
        
        # Get all periods
        all_periods = self._extract_all_periods(consolidated)
        logger.debug(f"Found periods: {all_periods}")
        
        # Create header row with periods
        self._create_header(all_periods)
        
        # Write each statement section
        current_row = 3
        
        for stmt_type in ["income", "balance", "cash_flow"]:
            if stmt_type in hierarchy:
                current_row = self._write_section(
                    hierarchy[stmt_type],
                    all_periods,
                    current_row,
                    self._format_statement_name(stmt_type)
                )
                current_row += 2  # Add spacing between sections
        
        # Format and auto-adjust columns
        self._format_workbook(all_periods)
        
        # Save workbook
        output_dir.mkdir(parents=True, exist_ok=True)
        self.wb.save(output_path)
        
        logger.info(f"Workbook saved: {output_path}")
        return output_path
    
    def _build_hierarchy_from_consolidated(self, consolidated: Dict) -> Dict:
        """Build hierarchical structure for output."""
        hierarchy = {}
        
        for row in consolidated.values():
            stmt_type = row["statement_type"]
            segment = row["segment"]
            
            if stmt_type not in hierarchy:
                hierarchy[stmt_type] = {}
            
            if segment not in hierarchy[stmt_type]:
                hierarchy[stmt_type][segment] = []
            
            hierarchy[stmt_type][segment].append({
                "metric": row["metric"],
                "level": row["hierarchy_level"],
                "values": row["values"]
            })
        
        # Sort metrics within each segment by hierarchy level
        for stmt_type in hierarchy:
            for segment in hierarchy[stmt_type]:
                hierarchy[stmt_type][segment].sort(key=lambda x: x["level"])
        
        return hierarchy
    
    def _extract_all_periods(self, consolidated: Dict) -> List[str]:
        """Extract all unique periods from consolidated data."""
        periods = set()
        
        for row in consolidated.values():
            periods.update(row["values"].keys())
        
        return sorted(periods)
    
    def _create_header(self, periods: List[str]):
        """Create header row with metric name and period columns."""
        self.ws["A1"] = "Consolidated Financial Statements"
        self.ws["A1"].font = Font(bold=True, size=14)
        
        self.ws["A2"] = "Metric"
        self.ws["A2"].font = Font(bold=True, color="FFFFFF")
        self.ws["A2"].fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        for col_idx, period in enumerate(periods, start=2):
            col_letter = get_column_letter(col_idx)
            self.ws[f"{col_letter}2"] = period
            self.ws[f"{col_letter}2"].font = Font(bold=True, color="FFFFFF")
            self.ws[f"{col_letter}2"].fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    
    def _write_section(self, section_data: Dict, periods: List[str], start_row: int, section_name: str) -> int:
        """Write a financial statement section."""
        current_row = start_row
        
        # Write section header
        self.ws[f"A{current_row}"] = section_name
        self.ws[f"A{current_row}"].font = Font(bold=True, size=12, color="FFFFFF")
        self.ws[f"A{current_row}"].fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        current_row += 1
        
        # Write each segment
        for segment, metrics in section_data.items():
            current_row = self._write_segment(
                segment,
                metrics,
                periods,
                current_row
            )
        
        return current_row
    
    def _write_segment(self, segment: str, metrics: List[Dict], periods: List[str], start_row: int) -> int:
        """Write a segment and its metrics."""
        current_row = start_row
        
        # Write segment header
        self.ws[f"A{current_row}"] = f"  {segment}"
        self.ws[f"A{current_row}"].font = Font(bold=True, color="FFFFFF")
        self.ws[f"A{current_row}"].fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
        current_row += 1
        
        # Write metrics with hierarchy indentation
        for metric in metrics:
            indent = "    " * (metric["level"] - 1)
            metric_name = f"{indent}{metric['metric']}"
            
            self.ws[f"A{current_row}"] = metric_name
            
            # Write values for each period
            for col_idx, period in enumerate(periods, start=2):
                col_letter = get_column_letter(col_idx)
                value = metric["values"].get(period)
                
                if value is not None:
                    self.ws[f"{col_letter}{current_row}"] = value
                    self.ws[f"{col_letter}{current_row}"].number_format = '#,##0.0'
                    self.ws[f"{col_letter}{current_row}"].alignment = Alignment(horizontal="right")
            
            current_row += 1
        
        return current_row
    
    def _format_workbook(self, periods: List[str]):
        """Apply formatting to the workbook."""
        # Set column widths
        self.ws.column_dimensions['A'].width = 50
        for col_idx in range(2, len(periods) + 2):
            col_letter = get_column_letter(col_idx)
            self.ws.column_dimensions[col_letter].width = 15
        
        # Freeze panes
        self.ws.freeze_panes = "B3"
        
        # Add borders
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in self.ws.iter_rows(min_row=1, max_row=self.ws.max_row, min_col=1, max_col=len(periods) + 1):
            for cell in row:
                cell.border = thin_border
    
    def _format_statement_name(self, stmt_type: str) -> str:
        """Format statement type name for display."""
        mapping = {
            "income": "INCOME STATEMENT",
            "balance": "BALANCE SHEET",
            "cash_flow": "CASH FLOW STATEMENT"
        }
        return mapping.get(stmt_type, stmt_type.upper())
