"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

import pandas as pd
import os
import shutil
from pathlib import Path

# Read the Excel file
excel_file = "filetType to fileID - October 2025.xlsx"
df = pd.read_excel(excel_file)

print("Excel columns:", df.columns.tolist())
print("\nFirst few rows:")
print(df.head())

# Get the mapping of fileID to fileType
file_mapping = {}
for _, row in df.iterrows():
    file_id = str(row['FILE_ID']).strip()
    file_type = str(row['FILE_TYPE']).strip()
    # Skip rows with invalid file types
    if file_type and file_type != 'nan':
        file_mapping[file_id] = file_type

print(f"\n\nTotal mappings found: {len(file_mapping)}")
print("\nUnique file types:")
unique_types = set(file_mapping.values())
for ft in sorted(unique_types):
    print(f"  - {ft}")

# Find all JSON files in output and output/completed
output_dir = Path("output")
json_files = []
json_files.extend(list(output_dir.glob("*.json")))
json_files.extend(list((output_dir / "completed").glob("*.json")))

print(f"\n\nTotal JSON files found: {len(json_files)}")

# Create subfolders for each file type
for file_type in unique_types:
    subfolder = output_dir / file_type
    subfolder.mkdir(exist_ok=True)
    print(f"Created/verified folder: {subfolder}")

# Move JSON files to their respective subfolders
moved_count = 0
not_found_count = 0
not_found_files = []

for json_file in json_files:
    # Extract the file ID (without .json extension)
    file_id = json_file.stem

    if file_id in file_mapping:
        file_type = file_mapping[file_id]
        destination = output_dir / file_type / json_file.name

        # Move the file
        shutil.move(str(json_file), str(destination))
        print(f"Moved: {json_file.name} -> {file_type}/")
        moved_count += 1
    else:
        not_found_count += 1
        not_found_files.append(json_file.name)
        print(f"WARNING: No mapping found for {json_file.name}")

print(f"\n\n=== SUMMARY ===")
print(f"Files moved: {moved_count}")
print(f"Files without mapping: {not_found_count}")

if not_found_files:
    print(f"\nFiles without mapping:")
    for f in not_found_files:
        print(f"  - {f}")
