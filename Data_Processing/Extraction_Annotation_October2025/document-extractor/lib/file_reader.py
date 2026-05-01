"""
File Reader Module
Handles reading PDFs and Excel files
"""
import os
import pandas as pd
import PyPDF2
from pathlib import Path
from typing import Optional, Tuple


class FileReader:
    """Reads content from various document formats"""

    def __init__(self, input_dir: str = "files/original"):
        """
        Initialize FileReader

        Args:
            input_dir: Directory containing source files
        """
        self.input_dir = Path(input_dir)

    def read_pdf(self, file_path: str, max_pages: int = 5) -> str:
        """
        Extract text from PDF file

        Args:
            file_path: Path to PDF file
            max_pages: Maximum number of pages to extract

        Returns:
            Extracted text content
        """
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = min(len(pdf_reader.pages), max_pages)
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
            return text
        except Exception as e:
            return f"Error reading PDF: {str(e)}"

    def read_excel(self, file_path: str, max_rows: int = 100) -> str:
        """
        Extract data from Excel file

        Args:
            file_path: Path to Excel file
            max_rows: Maximum rows to include per sheet

        Returns:
            Formatted summary of Excel content
        """
        try:
            df_dict = pd.read_excel(file_path, sheet_name=None)
            summary = f"Excel file with {len(df_dict)} sheets\n\n"

            for sheet_name, df in df_dict.items():
                summary += f"Sheet: {sheet_name}\n"
                summary += f"Shape: {df.shape}\n"
                summary += f"Columns: {df.columns.tolist()}\n"
                summary += f"Data:\n{df.head(max_rows).to_string()}\n\n"

            return summary
        except Exception as e:
            return f"Error reading Excel: {str(e)}"

    def get_file_content(self, file_id: str, max_pages: int = 5) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Get content from file by ID

        Args:
            file_id: UUID of the file (without extension)
            max_pages: Maximum pages for PDFs

        Returns:
            Tuple of (content, file_extension, file_path)
        """
        for ext in ['.pdf', '.xlsx', '.xls']:
            file_path = self.input_dir / f"{file_id}{ext}"
            if file_path.exists():
                if ext == '.pdf':
                    content = self.read_pdf(str(file_path), max_pages)
                else:
                    content = self.read_excel(str(file_path))
                return content, ext, str(file_path)

        return None, None, None

    def file_exists(self, file_id: str) -> bool:
        """
        Check if file exists

        Args:
            file_id: UUID of the file

        Returns:
            True if file exists
        """
        for ext in ['.pdf', '.xlsx', '.xls']:
            if (self.input_dir / f"{file_id}{ext}").exists():
                return True
        return False
