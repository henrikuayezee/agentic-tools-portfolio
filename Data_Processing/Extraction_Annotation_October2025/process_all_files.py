"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
Process all documents for AUBA Information Extraction project
"""
import pandas as pd
import json
import os
from pathlib import Path
import PyPDF2
import re
from datetime import datetime

# Load the file type mapping
df = pd.read_excel('filetType to fileID - October 2025.xlsx')

# Already processed files
processed_files = {
    '258ba722-d995-477d-82d4-2be09a58e9fc',
    'e7073776-3a49-457b-bd1c-0fca14aaf02a',
    'a3e9ee52-0a30-4d61-b554-b7f7cff0caca',
    '0abac6af-42a6-4bd6-8cc3-084969741e99',
    '252d7248-4794-4686-8d95-0c4435647120',
    '4fe094aa-23f7-4a5c-b7f1-651b400f59df',
    '11661405-164b-453e-8e50-4d7288fbad38'
}

# Template file mapping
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
        'ground_mx': 'template/Bill of Lading  Waybill  - {modeOfTransport ground, country MX}.json',
        'ground_other': 'template/Bill of Lading  Waybill  - {modeOfTransport ground, country Other}.json',
        'air': 'template/Air Bill of Lading Air Waybill  - {modeOfTransport air, country Other, airWaybillSubtype iata}.json'
    },
    'Commercial Invoice': 'template/Commercial Invoice.json'
}

def load_template(file_type, subtype_info):
    """Load the appropriate template based on file type and subtype"""
    template_path = None

    if file_type == 'Customs Document':
        if 'Mexican Pedimento' in str(subtype_info) and 'Simplified' not in str(subtype_info):
            template_path = template_mapping[file_type]['Mexican Pedimento']
        elif 'Simplified' in str(subtype_info):
            template_path = template_mapping[file_type]['Simplified Mexican Pedimento']
        elif 'DODA' in str(subtype_info):
            template_path = template_mapping[file_type]['DODA']
    elif file_type == 'Bill of Lading':
        if 'ocean' in str(subtype_info):
            template_path = template_mapping[file_type]['ocean']
        elif 'ground' in str(subtype_info) and 'MX' in str(subtype_info):
            template_path = template_mapping[file_type]['ground_mx']
        elif 'ground' in str(subtype_info):
            template_path = template_mapping[file_type]['ground_other']
        elif 'air' in str(subtype_info) or 'rail' in str(subtype_info):
            template_path = template_mapping[file_type]['air']
    elif file_type in template_mapping:
        template_path = template_mapping[file_type]

    if template_path and os.path.exists(template_path):
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()

    return "{}"

def get_file_path(file_id):
    """Find the file path for a given file ID"""
    # Check for PDF
    pdf_path = f'files/original/{file_id}.pdf'
    if os.path.exists(pdf_path):
        return pdf_path

    # Check for Excel
    xlsx_path = f'files/original/{file_id}.xlsx'
    if os.path.exists(xlsx_path):
        return xlsx_path

    return None

# Filter to unprocessed files
df_to_process = df[~df['FILE_ID'].isin(processed_files)]

print(f"Total files to process: {len(df_to_process)}")
print(f"Already processed: {len(processed_files)}")
print(f"\nFile type distribution:")
print(df_to_process['FILE_TYPE'].value_counts())

# Create output tracking
processing_results = []

for idx, row in df_to_process.iterrows():
    file_id = row['FILE_ID']
    file_type = row['FILE_TYPE']
    file_subtype = row['FILE_SUBTYPE']

    file_path = get_file_path(file_id)

    if not file_path:
        print(f"❌ File not found: {file_id}")
        processing_results.append({
            'FILE_ID': file_id,
            'FILE_TYPE': file_type,
            'FILE_SUBTYPE': file_subtype,
            'STATUS': 'file_not_found'
        })
        continue

    # Load template
    template = load_template(file_type, file_subtype)

    # For now, just copy the template structure to output
    output_path = f'output/{file_id}.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(template)

    processing_results.append({
        'FILE_ID': file_id,
        'FILE_TYPE': file_type,
        'FILE_SUBTYPE': str(file_subtype) if pd.notna(file_subtype) else '',
        'STATUS': 'template_created'
    })

    if (idx + 1) % 10 == 0:
        print(f"Processed {idx + 1}/{len(df_to_process)} files...")

print(f"\n✅ Created templates for {len(processing_results)} files")

# Update CSV tracker
csv_data = []

# Add already processed files
for file_id in processed_files:
    row = df[df['FILE_ID'] == file_id].iloc[0]
    csv_data.append({
        'FILE_ID': file_id,
        'FILE_TYPE': row['FILE_TYPE'],
        'FILE_SUBTYPE': str(row['FILE_SUBTYPE']) if pd.notna(row['FILE_SUBTYPE']) else '',
        'STATUS': 'completed'
    })

# Add newly processed files
csv_data.extend(processing_results)

# Write to CSV
csv_df = pd.DataFrame(csv_data)
csv_df.to_csv('output/processing_tracker.csv', index=False)

print(f"\n📊 Updated tracking CSV with {len(csv_df)} total files")
print(f"\n✅ All processing complete!")
