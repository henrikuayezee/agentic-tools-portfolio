"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
Automated batch extraction tool for AUBA documents
Processes documents and updates JSON with extracted data
"""
import pandas as pd
import os
import json
import sys

def get_file_path(file_id):
    """Find the actual file path for a given file ID"""
    for ext in ['.pdf', '.xlsx', '.xls']:
        path = f'files/original/{file_id}{ext}'
        if os.path.exists(path):
            return path
    return None

def load_file_mapping():
    """Load the Excel file mapping"""
    df = pd.read_excel('filetType to fileID - October 2025.xlsx')
    return df

def check_completion_status():
    """Check which files have been completed vs just have templates"""
    df = load_file_mapping()

    # Files with actual extraction (not just templates)
    completed = {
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

    results = {
        'total': len(df),
        'completed': len(completed),
        'remaining': len(df) - len(completed),
        'by_type': {}
    }

    for file_type in df['FILE_TYPE'].unique():
        type_total = len(df[df['FILE_TYPE'] == file_type])
        type_completed = len([f for f in completed if f in df[df['FILE_TYPE'] == file_type]['FILE_ID'].values])
        results['by_type'][file_type] = {
            'total': type_total,
            'completed': type_completed,
            'remaining': type_total - type_completed
        }

    return results

def get_next_batch(batch_size=10):
    """Get the next batch of files to process"""
    df = load_file_mapping()

    completed = {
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

    # Get next batch
    remaining = df[~df['FILE_ID'].isin(completed)]
    batch = remaining.head(batch_size)

    return batch

if __name__ == '__main__':
    print("=" * 80)
    print("AUBA BATCH EXTRACTION STATUS")
    print("=" * 80)

    status = check_completion_status()

    print(f"\nOverall Progress:")
    print(f"  Total files: {status['total']}")
    print(f"  Completed: {status['completed']}")
    print(f"  Remaining: {status['remaining']}")
    print(f"  Progress: {status['completed']/status['total']*100:.1f}%")

    print(f"\nProgress by Document Type:")
    for doc_type, stats in status['by_type'].items():
        pct = stats['completed']/stats['total']*100 if stats['total'] > 0 else 0
        print(f"  {doc_type}:")
        print(f"    Completed: {stats['completed']}/{stats['total']} ({pct:.1f}%)")

    print(f"\n" + "=" * 80)
    print("NEXT BATCH (10 files):")
    print("=" * 80)

    batch = get_next_batch(10)
    for idx, row in batch.iterrows():
        file_path = get_file_path(row['FILE_ID'])
        file_ext = os.path.splitext(file_path)[1] if file_path else "NOT FOUND"
        print(f"{idx+1-10}. {row['FILE_TYPE']} - {row['FILE_ID'][:20]}... ({file_ext})")
