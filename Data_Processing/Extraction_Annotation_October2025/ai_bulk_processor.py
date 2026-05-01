"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
AI-Assisted Bulk Document Processor for AUBA
Uses Claude API to extract data from documents intelligently
"""
import pandas as pd
import json
import os
import sys
from pathlib import Path
import PyPDF2
import time

# Configuration
COMPLETED_FILES = {
    '258ba722-d995-477d-82d4-2be09a58e9fc',
    'e7073776-3a49-457b-bd1c-0fca14aaf02a',
    'a3e9ee52-0a30-4d61-b554-b7f7cff0caca',
    '0abac6af-42a6-4bd6-8cc3-084969741e99',
    '252d7248-4794-4686-8d95-0c4435647120',
    '4fe094aa-23f7-4a5c-b7f1-651b400f59df',
    '11661405-164b-453e-8e50-4d7288fbad38',
    '982ac4b2-450e-41ad-9bc2-fe5e66863fb4',
    'cf1d8e75-54ee-48fd-b906-fcc401f27ddc',
    '8a56497b-d9b8-409e-b045-8ede3ee09509'
}

def load_template(doc_type, subtype=None):
    """Load the appropriate template for a document type"""
    template_mapping = {
        'Customs Document': {
            'Mexican Pedimento': 'template/Customs Document -  {customsDocumentSubtype Mexican Pedimento}.json',
            'Simplified Mexican Pedimento': 'template/Customs Document -  {customsDocumentSubtype Simplified Mexican Pedimento}.json',
            'DODA': 'template/Customs Document - {customsDocumentSubtype doda} .json'
        },
        'Purchase Order': 'template/Purchase Order.json',
        'Packing List': 'template/Packing List.json',
        'Bill of Lading': {
            'ocean': 'template/Bill of Lading  Waybill  - {modeOfTransport ocean, country Other}.json',
            'ground': 'template/Bill of Lading  Waybill  - {modeOfTransport ground, country MX}.json',
            'air': 'template/Air Bill of Lading Air Waybill  - {modeOfTransport air, country Other, airWaybillSubtype iata}.json'
        },
        'Commercial Invoice': 'template/Commercial Invoice.json'
    }

    template_path = None

    # Determine template path based on type and subtype
    if doc_type == 'Customs Document':
        if subtype and 'Mexican Pedimento' in str(subtype) and 'Simplified' not in str(subtype):
            template_path = template_mapping[doc_type]['Mexican Pedimento']
        elif subtype and 'Simplified' in str(subtype):
            template_path = template_mapping[doc_type]['Simplified Mexican Pedimento']
        elif subtype and 'DODA' in str(subtype):
            template_path = template_mapping[doc_type]['DODA']
    elif doc_type == 'Bill of Lading':
        if subtype and 'ocean' in str(subtype):
            template_path = template_mapping[doc_type]['ocean']
        elif subtype and 'ground' in str(subtype):
            template_path = template_mapping[doc_type]['ground']
        elif subtype and ('air' in str(subtype) or 'rail' in str(subtype)):
            template_path = template_mapping[doc_type]['air']
    elif doc_type in template_mapping:
        template_path = template_mapping[doc_type]

    if template_path and os.path.exists(template_path):
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()

    return None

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
            summary += f"First 5 rows:\n{df.head(5).to_string()}\n\n"

        return summary
    except Exception as e:
        return f"Error reading Excel: {str(e)}"

def get_file_content(file_id):
    """Get content from file"""
    for ext in ['.pdf', '.xlsx', '.xls']:
        file_path = f'files/original/{file_id}{ext}'
        if os.path.exists(file_path):
            if ext == '.pdf':
                return read_pdf_text(file_path), ext
            else:
                return read_excel_data(file_path), ext
    return None, None

def create_extraction_prompt(doc_type, subtype, template, file_content):
    """Create a prompt for Claude to extract data"""
    prompt = f"""You are extracting data from a {doc_type} document.

DOCUMENT TYPE: {doc_type}
SUBTYPE: {subtype if subtype else 'N/A'}

TEMPLATE STRUCTURE:
{template}

DOCUMENT CONTENT:
{file_content[:8000]}  # Limit to prevent token overflow

INSTRUCTIONS:
1. Extract data from the document content above
2. Fill in the template with extracted values
3. Keep field names exactly as in template
4. Leave fields as 'str', 'int', 'bool', 'list[str]', 'dict[str, str | list]' if no data found
5. Format dates as YYYY-MM-DD HH:MM:SS
6. Use ISO 3166-1 Alpha-2 for country codes
7. Prioritize kilograms for weights if multiple units available
8. Extract ALL line items if present

OUTPUT ONLY THE COMPLETED JSON, NO EXPLANATIONS."""

    return prompt

def process_batch(file_ids, df):
    """Process a batch of files"""
    print(f"\n{'='*80}")
    print(f"PROCESSING BATCH OF {len(file_ids)} FILES")
    print(f"{'='*80}\n")

    results = []

    for i, file_id in enumerate(file_ids, 1):
        try:
            # Get file info
            row = df[df['FILE_ID'] == file_id].iloc[0]
            doc_type = row['FILE_TYPE']
            subtype = row['FILE_SUBTYPE']

            print(f"{i}/{len(file_ids)} Processing: {doc_type} ({file_id[:20]}...)")

            # Get template
            template = load_template(doc_type, subtype)
            if not template:
                print(f"   [WARN] No template found")
                results.append({'file_id': file_id, 'status': 'no_template'})
                continue

            # Get file content
            content, file_ext = get_file_content(file_id)
            if not content:
                print(f"   [WARN] File not found")
                results.append({'file_id': file_id, 'status': 'file_not_found'})
                continue

            # For now, mark as ready for manual processing
            # In production, this would call Claude API
            output_path = f'output/{file_id}.json'

            # Check if already has template
            if os.path.exists(output_path):
                print(f"   [OK] Template exists, ready for AI extraction")
                results.append({
                    'file_id': file_id,
                    'status': 'ready_for_ai',
                    'doc_type': doc_type,
                    'file_type': file_ext
                })

        except Exception as e:
            print(f"   [ERROR] Error: {str(e)}")
            results.append({'file_id': file_id, 'status': 'error', 'error': str(e)})

    return results

def main():
    print("="*80)
    print("AI-ASSISTED BULK DOCUMENT PROCESSOR")
    print("="*80)

    # Load file mapping
    df = pd.read_excel('filetType to fileID - October 2025.xlsx')

    # Get remaining files
    remaining = df[~df['FILE_ID'].isin(COMPLETED_FILES)]

    print(f"\nTotal files: {len(df)}")
    print(f"Completed: {len(COMPLETED_FILES)}")
    print(f"Remaining: {len(remaining)}")

    # Process in batches
    batch_size = 20
    total_batches = (len(remaining) + batch_size - 1) // batch_size

    print(f"\nWill process {total_batches} batches of {batch_size} files each")

    all_results = []

    for batch_num in range(total_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, len(remaining))
        batch = remaining.iloc[start_idx:end_idx]

        print(f"\n{'='*80}")
        print(f"BATCH {batch_num + 1}/{total_batches}")
        print(f"{'='*80}")

        batch_results = process_batch(batch['FILE_ID'].tolist(), df)
        all_results.extend(batch_results)

        # Show batch summary
        ready_count = len([r for r in batch_results if r['status'] == 'ready_for_ai'])
        print(f"\nBatch {batch_num + 1} Summary: {ready_count}/{len(batch_results)} files ready")

    # Final summary
    print(f"\n{'='*80}")
    print("PROCESSING COMPLETE")
    print(f"{'='*80}")

    ready_files = [r for r in all_results if r['status'] == 'ready_for_ai']
    print(f"\nFiles ready for AI extraction: {len(ready_files)}")
    print(f"\nNext step: Run Claude API extraction on these files")

    # Save results
    results_df = pd.DataFrame(all_results)
    results_df.to_csv('output/ai_processing_queue.csv', index=False)
    print(f"\nResults saved to: output/ai_processing_queue.csv")

if __name__ == '__main__':
    main()
