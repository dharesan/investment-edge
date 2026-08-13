"""Phase 3: Consolidate normalized data into unified dataset."""

import logging
from typing import Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class Consolidator:
    """Merge and consolidate normalized financial data."""
    
    def __init__(self):
        self.consolidated = {}
        self.conflicts = []
        self.data_lineage = defaultdict(list)
    
    def consolidate(self, normalized_data: List[Dict]) -> Dict:
        """Consolidate all normalized rows into unified dataset."""
        logger.info("Consolidating data...")
        
        # Group by metric (segment + metric + statement_type)
        grouped = self._group_by_metric(normalized_data)
        logger.info(f"Grouped into {len(grouped)} unique metrics")
        
        # Merge values and detect conflicts
        for metric_key, rows in grouped.items():
            consolidated_row = self._merge_rows(metric_key, rows)
            if consolidated_row:
                self.consolidated[metric_key] = consolidated_row
        
        if self.conflicts:
            logger.warning(f"Found {len(self.conflicts)} data conflicts")
            for conflict in self.conflicts[:10]:  # Show first 10
                logger.warning(f"  - {conflict}")
        
        logger.info(f"Consolidated into {len(self.consolidated)} metrics")
        return self.consolidated
    
    def _group_by_metric(self, normalized_data: List[Dict]) -> Dict:
        """Group rows by metric identity (segment + metric + statement_type)."""
        grouped = defaultdict(list)
        
        for row in normalized_data:
            # Create metric key
            key = (
                row["segment"],
                row["metric"],
                row["statement_type"],
                row["hierarchy_level"]
            )
            grouped[key].append(row)
        
        return grouped
    
    def _merge_rows(self, metric_key: tuple, rows: List[Dict]) -> Optional[Dict]:
        """Merge multiple rows with the same metric into one consolidated row."""
        if not rows:
            return None
        
        # Use first row as base
        base_row = rows[0]
        merged_values = dict(base_row["normalized_values"])
        
        # Track lineage
        lineage = [(base_row["source_file"], base_row["normalized_values"])]
        
        # Merge additional rows
        for row in rows[1:]:
            for period, value in row["normalized_values"].items():
                if period in merged_values:
                    # Conflict: same period appears in multiple files
                    if merged_values[period] != value:
                        conflict_msg = f"Conflict for {metric_key[0]} > {metric_key[1]} ({period}): " \
                                      f"{merged_values[period]} vs {value} (from {row['source_file']})"
                        logger.error(conflict_msg)
                        self.conflicts.append(conflict_msg)
                        # Keep first value, flag error
                else:
                    merged_values[period] = value
            
            lineage.append((row["source_file"], row["normalized_values"]))
        
        # Store lineage
        metric_id = f"{metric_key[0]}_{metric_key[1]}_{metric_key[2]}"
        self.data_lineage[metric_id] = lineage
        
        return {
            "segment": metric_key[0],
            "metric": metric_key[1],
            "statement_type": metric_key[2],
            "hierarchy_level": metric_key[3],
            "values": merged_values,
            "lineage": lineage,
            "source_files": list(set(row["source_file"] for row in rows))
        }
    
    def build_hierarchy(self) -> Dict:
        """Build hierarchical structure for output."""
        logger.info("Building hierarchy structure...")
        
        hierarchy = defaultdict(lambda: defaultdict(list))
        
        # Group by statement type > segment > metric
        for metric_key, row in self.consolidated.items():
            stmt_type = row["statement_type"]
            segment = row["segment"]
            
            hierarchy[stmt_type][segment].append({
                "metric": row["metric"],
                "level": row["hierarchy_level"],
                "values": row["values"]
            })
        
        # Sort metrics within each segment by hierarchy level
        for stmt_type in hierarchy:
            for segment in hierarchy[stmt_type]:
                hierarchy[stmt_type][segment].sort(key=lambda x: x["level"])
        
        return dict(hierarchy)
