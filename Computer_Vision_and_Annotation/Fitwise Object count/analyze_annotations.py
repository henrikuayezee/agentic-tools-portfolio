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

# Read a sample to understand structure
sample_file = base_dir / "side" / "annotations" / "instances_default.json"

print("Analyzing JSON structure...")
with open(sample_file, 'r') as f:
    data = json.load(f)

print(f"Keys in JSON: {list(data.keys())}")
print(f"\nNumber of images: {len(data.get('images', []))}")
print(f"Number of annotations: {len(data.get('annotations', []))}")

# Show sample image entry
if data.get('images'):
    print(f"\nSample image entry:")
    print(json.dumps(data['images'][0], indent=2))

# Show sample annotation entry
if data.get('annotations'):
    print(f"\nSample annotation entry:")
    print(json.dumps(data['annotations'][0], indent=2))
