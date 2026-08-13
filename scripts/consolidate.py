#!/usr/bin/env python3
"""
Main orchestration script for the 4-phase financial consolidation pipeline.

Phase 1: Extract - Parse XLSX files and extract structured data
Phase 2: Normalize - Standardize metrics, periods, and segments
Phase 3: Consolidate - Merge data with conflict detection
Phase 4: Generate - Create unified output workbook
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for imports
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

from adobe_api.consolidation.extractor import Extractor
from adobe_api.consolidation.normalizer import Normalizer
from adobe_api.consolidation.consolidator import Consolidator
from adobe_api.consolidation.generator import Generator
from adobe_api.consolidation.utils import setup_logging

logger = logging.getLogger(__name__)


def main():
    """Main entry point for consolidation pipeline."""
    
    # Parse arguments
    parser = argparse.ArgumentParser(
        description="Consolidate financial data from XLSX files"
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path(__file__).parent.parent / "outputs" / "xlsx",
        help="Directory containing XLSX files (default: outputs/xlsx)"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).parent.parent / "outputs" / "consolidated",
        help="Directory for output workbook (default: outputs/consolidated/)"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)"
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        help="Log file path (optional)"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(args.log_level, args.log_file)
    logger.info("=" * 80)
    logger.info("FINANCIAL DATA CONSOLIDATION PIPELINE")
    logger.info("=" * 80)
    logger.info(f"Input directory: {args.input_dir}")
    logger.info(f"Output directory: {args.output_dir}")
    
    try:
        # Verify input directory
        if not args.input_dir.exists():
            logger.error(f"Input directory not found: {args.input_dir}")
            return 1
        
        # PHASE 1: EXTRACT
        logger.info("\n--- PHASE 1: EXTRACT ---")
        extractor = Extractor()
        extracted_data = extractor.extract_from_directory(args.input_dir)
        
        if not extracted_data:
            logger.error("No data extracted from XLSX files")
            return 1
        
        logger.info(f"Extracted data from {len(extracted_data)} sources")
        
        # PHASE 2: NORMALIZE
        logger.info("\n--- PHASE 2: NORMALIZE ---")
        normalizer = Normalizer()
        normalized_data = normalizer.normalize(extracted_data)
        
        if not normalized_data:
            logger.error("No data normalized")
            return 1
        
        logger.info(f"Normalized {len(normalized_data)} data points")
        
        # PHASE 3: CONSOLIDATE
        logger.info("\n--- PHASE 3: CONSOLIDATE ---")
        consolidator = Consolidator()
        consolidated_data = consolidator.consolidate(normalized_data)
        
        if not consolidated_data:
            logger.error("No data consolidated")
            return 1
        
        logger.info(f"Consolidated into {len(consolidated_data)} metrics")
        
        # PHASE 4: GENERATE
        logger.info("\n--- PHASE 4: GENERATE ---")
        generator = Generator()
        output_file = generator.generate(
            consolidated_data,
            output_dir=args.output_dir
        )
        
        logger.info("\n" + "=" * 80)
        logger.info("CONSOLIDATION COMPLETE")
        logger.info("=" * 80)
        logger.info(f"Output: {output_file}")
        
        return 0
    
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
