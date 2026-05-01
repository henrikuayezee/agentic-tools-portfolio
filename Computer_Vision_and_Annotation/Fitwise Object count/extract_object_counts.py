"""
Tool: Fitwise Object count
Category: Computer Vision and Annotation
Description: A component of the Fitwise Object count tool.
"""

import json
import csv
from pathlib import Path
from collections import defaultdict

# Base directory
base_dir = Path(r"c:\Users\Henry\Desktop\Fitwise Object count")

# Folders to process
folders = ["side", "wide", "tight"]

# Results storage
results = []

print("Processing annotations from each folder...\n")

for folder in folders:
    json_file = base_dir / folder / "annotations" / "instances_default.json"

    if not json_file.exists():
        print(f"Warning: {json_file} not found, skipping...")
        continue

    print(f"Processing: {folder}...")

    try:
        # Load JSON file
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # COCO format typically has 'images' and 'annotations' keys
        images = data.get('images', [])
        annotations = data.get('annotations', [])

        print(f"  - Found {len(images)} images")
        print(f"  - Found {len(annotations)} annotations")

        # Count annotations per image
        image_counts = defaultdict(int)

        # Create a mapping of image_id to image info
        image_info = {}
        for img in images:
            image_id = img.get('id')
            file_name = img.get('file_name', '')
            image_info[image_id] = file_name
            image_counts[image_id] = 0  # Initialize with 0

        # Count annotations for each image
        for ann in annotations:
            image_id = ann.get('image_id')
            if image_id in image_counts:
                image_counts[image_id] += 1

        # Add to results
        for image_id, count in image_counts.items():
            file_name = image_info.get(image_id, f"image_{image_id}")
            results.append({
                'folder': folder,
                'image_name': file_name,
                'object_count': count
            })

        print(f"  - Processed {len(image_counts)} images\n")

    except Exception as e:
        print(f"Error processing {folder}: {str(e)}\n")
        continue

# Write results to CSV
output_csv = base_dir / "object_counts.csv"

print(f"Writing results to {output_csv}...")

with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
    fieldnames = ['folder', 'image_name', 'object_count']
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

    writer.writeheader()
    for row in results:
        writer.writerow(row)

print(f"\nSuccess! Created CSV with {len(results)} entries.")
print(f"Output file: {output_csv}")

# Print summary statistics
print("\n=== Summary Statistics ===")
for folder in folders:
    folder_data = [r for r in results if r['folder'] == folder]
    if folder_data:
        total_objects = sum(r['object_count'] for r in folder_data)
        total_images = len(folder_data)
        avg_objects = total_objects / total_images if total_images > 0 else 0
        print(f"\n{folder.upper()}:")
        print(f"  Images: {total_images}")
        print(f"  Total objects: {total_objects}")
        print(f"  Average objects per image: {avg_objects:.2f}")
