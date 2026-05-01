"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

import os
import json
import shutil
from anthropic import Anthropic

# Initialize Anthropic client
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# Paths
base_dir = r"c:\Users\Henry\Desktop\Extraction_Annotation_October2025"
original_dir = os.path.join(base_dir, "files", "original")
output_dir = os.path.join(base_dir, "output")
completed_dir = os.path.join(output_dir, "completed")

# Reference file for format
reference_file = os.path.join(completed_dir, "2e36d582-3d44-4a68-a27b-be54c0403478.json")

# Read reference format
with open(reference_file, 'r', encoding='utf-8') as f:
    reference_json = f.read()

# Remaining PO IDs to process
remaining_po_ids = [
    "276d630c-e3bc-4593-a3b9-4d372656ddd9",
    "47b7955c-f45a-4d78-92e5-01d20e73d278",
    "bf401665-1f32-42f2-8255-1a1e2bd08d76",
    "c37e6f1f-8675-4620-9dec-da8d3df7d370",
    "c5ab2779-f0a0-4d96-ac1b-196f00c99443",
    "d6b0c20d-8238-4924-b0c8-7a4758c98168",
    "dd01e78b-5aec-4da0-aa2a-7c6abc64cad1",
    "f36ba032-0814-4386-8342-35127e6d49be",
    "fc028bdb-ed7a-4772-ba91-19be95ce781c",
    "fdd2efb8-1ccd-44a9-81b1-36c35720ff68"
]

extraction_prompt = """You are an expert at extracting structured data from Purchase Order documents.

Extract ALL information from this Purchase Order document following these STRICT FORMAT REQUIREMENTS:

**FORMAT RULES:**
1. If data exists in the document → use the actual value
2. If data is missing or not found → use type annotation: str, int, bool, list[str], dict[str, str | list]
3. NEVER use: null, "", [], 0, {}, or any empty values
4. For nested objects/arrays, follow the same rules recursively

**REFERENCE FORMAT (use this structure exactly):**
```json
{
    "purchaseOrderNumber": str,
    "purchaseOrderDate": str,

    "totalValue": {
        "amount": str,
        "currency": str
    },

    "seller": {
        "name": str,
        "address": {
            "street": str,
            "city": str,
            "country": str,
            "state": str,
            "postalCode": str,
            "rawAddress": str
        },
        "taxId": str,
        "contact": {
            "name": str,
            "email": str
        }
    },

    "buyer": {
        "name": str,
        "address": {
            "street": str,
            "city": str,
            "country": str,
            "state": str,
            "postalCode": str,
            "rawAddress": str
        },
        "taxId": str,
        "contact": {
            "name": str,
            "email": str
        }
    },

    "items": [
        {
            "description": str,
            "individualQuantity": str,
            "packagedQuantity": str,
            "packageType": str,
            "packageLength": str,
            "packageWidth": str,
            "packageHeight": str,
            "packagedGrossWeight": str,
            "packagedNetWeight": str,
            "container_number": str,
            "isHazardousMaterial": bool,
            "categoryDescription": str,
            "htsCode": str,
            "hsCode": str,
            "weightUnitOfMeasure": str,
            "totalValue": {
                "amount": str,
                "currency": str
            },
            "unitValue": {
                "amount": str,
                "currency": str
            },
            "po_number": str,
            "invoice_number": str,
            "identificationNumbers": dict[str, str | list]
        }
    ],

    "paymentTerms": str,
    "incoterm": str
}
```

**IMPORTANT:**
- Extract ALL line items from the document
- Use type annotations (str, int, bool, etc.) for missing fields
- Return ONLY valid JSON, no markdown formatting
- Preserve exact values from the document (numbers, dates, codes)
- For addresses, include both structured fields AND rawAddress

Return the extracted data as valid JSON."""

def extract_purchase_order(file_path):
    """Extract Purchase Order data using Claude API with PDF support."""

    # Read the PDF file
    with open(file_path, 'rb') as f:
        pdf_data = f.read()

    import base64
    pdf_base64 = base64.b64encode(pdf_data).decode('utf-8')

    # Call Claude API with PDF
    message = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=16000,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_base64
                        }
                    },
                    {
                        "type": "text",
                        "text": extraction_prompt
                    }
                ]
            }
        ]
    )

    # Extract JSON from response
    response_text = message.content[0].text

    # Remove markdown code blocks if present
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0].strip()
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0].strip()

    # Parse JSON
    extracted_data = json.loads(response_text)

    return extracted_data

# Process each remaining PO
successful = 0
failed = []

for idx, po_id in enumerate(remaining_po_ids, 1):
    print(f"\n[{idx}/10] Processing {po_id}...")

    # Find the PDF file
    pdf_path = os.path.join(original_dir, f"{po_id}.pdf")

    if not os.path.exists(pdf_path):
        print(f"  ERROR: File not found at {pdf_path}")
        failed.append(po_id)
        continue

    try:
        # Extract data
        print(f"  Extracting data from PDF...")
        extracted_data = extract_purchase_order(pdf_path)

        # Write to output directory
        output_file = os.path.join(output_dir, f"{po_id}.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, indent=4, ensure_ascii=False)
        print(f"  Written to output: {po_id}.json")

        # Move to completed directory
        completed_file = os.path.join(completed_dir, f"{po_id}.json")
        shutil.move(output_file, completed_file)
        print(f"  Moved to completed: {po_id}.json")

        successful += 1

    except Exception as e:
        print(f"  ERROR: {str(e)}")
        failed.append(po_id)
        continue

print(f"\n{'='*60}")
print(f"PROCESSING COMPLETE")
print(f"{'='*60}")
print(f"Successfully processed: {successful}/10")
if failed:
    print(f"Failed: {len(failed)}")
    for f_id in failed:
        print(f"  - {f_id}")
else:
    print(f"All 10 Purchase Orders processed successfully!")
