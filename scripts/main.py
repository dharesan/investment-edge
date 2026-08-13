import logging
import sys
from pathlib import Path
from adobe_api.pipeline import run_pdf_directory

INPUT_DIR = Path("./inputs")
OUTPUT_DIR = Path("./outputs")

def main():
    try:
        combined_workbook_path, failures, elapsed = run_pdf_directory(INPUT_DIR, OUTPUT_DIR)
        logging.info("Saved combined workbook: %s", combined_workbook_path)
        logging.info("Done in %.2f seconds", elapsed)

        if failures:
            logging.warning("Some files failed:")
            for fname, err in failures:
                logging.warning(" - %s | %s", fname, err)

    except Exception as e:
        logging.exception("Fatal error: %s", e)
        sys.exit(1)

if __name__ == "__main__":
    main()