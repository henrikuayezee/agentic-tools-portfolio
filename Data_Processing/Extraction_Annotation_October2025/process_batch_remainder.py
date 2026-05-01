"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

# Process remaining 7 files from batch 1
import sys

files_to_process = [
    ('6e63ea65-f787-4cbc-b446-c3b93050eec5', 'Purchase Order'),
    ('3945cc55-a5bd-4965-9726-2a0a2d567301', 'Packing List'),
    ('46c13404-1628-4c7f-847e-9f293a887236', 'Packing List'),
    ('e7d95b97-fca9-4814-b2ec-f590c5a98c04', 'Bill of Lading'),
    ('530d2d82-7e84-4e42-9a8f-4a48394b9302', 'Bill of Lading'),
    ('e8e4852b-bd0f-426a-ac33-ad577acc60db', 'Commercial Invoice'),
    ('5c60d6ea-8678-4a8f-b8c5-7a28ba9be930', 'Commercial Invoice')
]

print("Files remaining in Batch 1:")
for i, (file_id, doc_type) in enumerate(files_to_process, 4):
    print(f"{i}. {doc_type} - {file_id}")
