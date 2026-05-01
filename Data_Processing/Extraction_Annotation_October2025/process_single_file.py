"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
Single File Processor - Process one file at a time
Extracts data from document and moves completed files
"""
import pandas as pd
import json
import os
import sys
from pathlib import Path
import PyPDF2
import anthropic
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Anthropic client
api_key = os.getenv('ANTHROPIC_API_KEY')
if not api_key:
    print("Error: ANTHROPIC_API_KEY not found in environment")
    print("Please set it in a .env file or as an environment variable")
    sys.exit(1)

client = anthropic.Anthropic(api_key=api_key)

def read_pdf_text(file_path, max_pages=5):
    """Extract text from PDF file"""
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

def read_excel_data(file_path):
    """Extract data from Excel file"""
    try:
        df_dict = pd.read_excel(file_path, sheet_name=None)
        summary = f"Excel file with {len(df_dict)} sheets\n\n"

        for sheet_name, df in df_dict.items():
            summary += f"Sheet: {sheet_name}\n"
            summary += f"Shape: {df.shape}\n"
            summary += f"Columns: {df.columns.tolist()}\n"
            summary += f"First 10 rows:\n{df.head(10).to_string()}\n\n"

        return summary
    except Exception as e:
        return f"Error reading Excel: {str(e)}"

def get_file_content(file_id):
    """Get content from file"""
    for ext in ['.pdf', '.xlsx', '.xls']:
        file_path = f'files/original/{file_id}{ext}'
        if os.path.exists(file_path):
            if ext == '.pdf':
                return read_pdf_text(file_path), ext, file_path
            else:
                return read_excel_data(file_path), ext, file_path
    return None, None, None

def extract_with_claude(template, file_content, doc_type, subtype):
    """Use Claude to extract data from document"""

    prompt = f"""You are extracting data from a {doc_type} document.

DOCUMENT TYPE: {doc_type}
SUBTYPE: {subtype if subtype else 'N/A'}

TEMPLATE STRUCTURE:
{template}

DOCUMENT CONTENT:
{file_content[:15000]}  # Limit to prevent token overflow

INSTRUCTIONS:
1. Extract data from the document content above
2. Fill in the template with extracted values
3. Keep field names exactly as in template
4. For fields with no data, keep the type placeholder (str, int, bool, list[str], dict[str, str | list])
5. Format dates as YYYY-MM-DD HH:MM:SS (use 00:00:00 for time if not specified)
6. Use ISO 3166-1 Alpha-2 for country codes (US, MX, CA, etc.)
7. Prioritize kilograms for weights if multiple units available
8. Extract ALL line items if present
9. For addresses, extract both structured fields AND rawAddress
10. Extract all numbers without commas (e.g., 1000 not 1,000)

OUTPUT ONLY THE COMPLETED JSON, NO EXPLANATIONS OR MARKDOWN FORMATTING."""

    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8000,
            temperature=0,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith('```json'):
            response_text = response_text[7:]
        if response_text.startswith('```'):
            response_text = response_text[3:]
        if response_text.endswith('```'):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        # Validate it's valid JSON
        parsed = json.loads(response_text)
        return json.dumps(parsed, indent=4)

    except Exception as e:
        print(f"Error with Claude API: {str(e)}")
        return None

def process_file(file_id):
    """Process a single file"""

    print(f"\n{'='*80}")
    print(f"Processing file: {file_id}")
    print(f"{'='*80}\n")

    # Load file mapping
    df = pd.read_excel('filetType to fileID - October 2025.xlsx')

    # Get file info
    row = df[df['FILE_ID'] == file_id]
    if len(row) == 0:
        print(f"Error: File ID {file_id} not found in mapping")
        return False

    row = row.iloc[0]
    doc_type = row['FILE_TYPE']
    subtype = row['FILE_SUBTYPE']

    print(f"Document Type: {doc_type}")
    print(f"Subtype: {subtype}")

    # Check if template exists
    template_path = f'output/{file_id}.json'
    if not os.path.exists(template_path):
        print(f"Error: Template not found at {template_path}")
        return False

    # Load template
    with open(template_path, 'r', encoding='utf-8') as f:
        template = f.read()

    print(f"Template loaded: {len(template)} chars")

    # Get file content
    content, file_ext, original_file_path = get_file_content(file_id)
    if not content:
        print(f"Error: Original file not found")
        return False

    print(f"File type: {file_ext}")
    print(f"Content length: {len(content)} chars")

    # Extract data with Claude
    print("\nExtracting data with Claude...")
    extracted_data = extract_with_claude(template, content, doc_type, subtype)

    if not extracted_data:
        print("Error: Extraction failed")
        return False

    print("Extraction successful!")

    # Save extracted data
    output_path = f'output/{file_id}.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(extracted_data)

    print(f"Saved extracted data to: {output_path}")

    # Move both files to completed folder
    import shutil

    completed_json = f'output/completed/{file_id}.json'
    completed_original = f'output/completed/{os.path.basename(original_file_path)}'

    shutil.move(output_path, completed_json)
    shutil.move(original_file_path, completed_original)

    print(f"\nMoved to completed:")
    print(f"  - {completed_json}")
    print(f"  - {completed_original}")

    print(f"\n{'='*80}")
    print(f"COMPLETED: {file_id}")
    print(f"{'='*80}\n")

    return True

def get_next_file():
    """Get the next file to process from output folder"""
    output_files = [f for f in os.listdir('output') if f.endswith('.json')]
    if output_files:
        return output_files[0].replace('.json', '')
    return None

def main():
    print("="*80)
    print("SINGLE FILE PROCESSOR")
    print("="*80)

    # Get next file from output folder
    next_file = get_next_file()

    if not next_file:
        print("\nNo files to process in output folder!")
        return

    print(f"\nNext file to process: {next_file}")

    # Process the file
    success = process_file(next_file)

    if success:
        # Count remaining files
        remaining = len([f for f in os.listdir('output') if f.endswith('.json')])
        print(f"\nRemaining files: {remaining}")
    else:
        print("\nProcessing failed!")
        sys.exit(1)

if __name__ == '__main__':
    main()
