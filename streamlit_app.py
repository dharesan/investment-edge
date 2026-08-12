from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from adobe_api.pipeline import run_pdf_directory


OUTPUT_DIR = Path("./outputs")


st.set_page_config(page_title="Adobe PDF to Excel", layout="centered")
st.title("Adobe PDF to Excel")
st.write("Drop PDF files below, then generate one combined workbook in the `outputs` folder.")

uploaded_files = st.file_uploader(
    "Drop PDF files here",
    type=["pdf"],
    accept_multiple_files=True,
    help="Drag and drop one or more PDF files into the box.",
)

generate_clicked = st.button("Generate Combined Sheet", type="primary")

if generate_clicked:
    if not uploaded_files:
        st.warning("Drop at least one PDF file first.")
    else:
        with tempfile.TemporaryDirectory(prefix="adobe-ui-inputs-") as temp_dir_name:
            temp_input_dir = Path(temp_dir_name)

            for uploaded_file in uploaded_files:
                (temp_input_dir / uploaded_file.name).write_bytes(uploaded_file.getvalue())

            with st.spinner("Uploading PDFs to Adobe and building the combined workbook..."):
                combined_workbook_path, failures, elapsed = run_pdf_directory(temp_input_dir, OUTPUT_DIR)

            st.success(f"Combined workbook created in {combined_workbook_path} in {elapsed:.2f} seconds.")

            if failures:
                st.warning("Some files could not be converted.")
                for file_name, error_message in failures:
                    st.write(f"{file_name}: {error_message}")

            if combined_workbook_path.exists():
                st.download_button(
                    label="Download combined workbook",
                    data=combined_workbook_path.read_bytes(),
                    file_name=combined_workbook_path.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )