"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

import pandas as pd
import json
import os
import shutil
from pathlib import Path
import pdfplumber
import re

# Setup paths
BASE_DIR = Path(r"C:\Users\Henry\Desktop\Extraction_Annotation_October2025")
EXCEL_FILE = BASE_DIR / "filetType to fileID - October 2025.xlsx"
ORIGINAL_FILES = BASE_DIR / "files" / "original"
OUTPUT_DIR = BASE_DIR / "output" / "completed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Read the Excel file
df = pd.read_excel(EXCEL_FILE)

# Get already completed file IDs
completed_ids = {f.stem for f in OUTPUT_DIR.glob("*.json")}
print(f"Found {len(completed_ids)} completed files")

# Filter for Purchase Orders not yet completed
po_df = df[df['FILE_TYPE'] == 'Purchase Order'].copy()
po_df = po_df[~po_df['FILE_ID'].isin(completed_ids)]

# Get next 10 POs
next_10 = po_df.head(10)
print(f"\nProcessing next {len(next_10)} Purchase Order files:")
print(next_10[['FILE_ID']].to_string())

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF file"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
        return ""

def extract_text_from_excel(excel_path):
    """Extract text from Excel file"""
    try:
        df = pd.read_excel(excel_path, sheet_name=None)
        text = ""
        for sheet_name, sheet_df in df.items():
            text += f"Sheet: {sheet_name}\n"
            text += sheet_df.to_string() + "\n\n"
        return text
    except Exception as e:
        print(f"Error reading Excel {excel_path}: {e}")
        return ""

def extract_po_data(text, file_name):
    """Extract Purchase Order data from text"""

    # Initialize data structure with type annotations for missing data
    data = {
        "documentType": "Purchase Order",
        "supplier": {
            "name": "str",
            "address": "str",
            "taxId": "str",
            "contacts": "list[dict[str, str]]"
        },
        "buyer": {
            "name": "str",
            "address": "str",
            "taxId": "str",
            "contacts": "list[dict[str, str]]"
        },
        "purchaseOrderNumber": "str",
        "orderDate": "str",
        "deliveryDate": "str",
        "paymentTerms": "str",
        "currency": "str",
        "items": [],
        "subtotal": "str",
        "tax": "str",
        "total": "str",
        "shippingAddress": "str",
        "billingAddress": "str",
        "specialInstructions": "str",
        "approvals": "list[dict[str, str]]"
    }

    lines = text.split('\n')

    # Extract PO number
    for line in lines:
        po_match = re.search(r'(?:P\.?O\.?|ORDEN|ORDER|PEDIDO)[\s#:]+([A-Z0-9\-/]+)', line, re.IGNORECASE)
        if po_match:
            data["purchaseOrderNumber"] = po_match.group(1).strip()
            break

    # Extract dates
    date_patterns = [
        r'FECHA\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        r'DATE\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
    ]
    for line in lines:
        for pattern in date_patterns:
            date_match = re.search(pattern, line, re.IGNORECASE)
            if date_match:
                if 'order' in line.lower() or 'pedido' in line.lower():
                    data["orderDate"] = date_match.group(1)
                elif 'delivery' in line.lower() or 'entrega' in line.lower():
                    data["deliveryDate"] = date_match.group(1)

    # Extract supplier info
    supplier_keywords = ['proveedor', 'supplier', 'vendedor', 'vendor', 'de:', 'from:']
    for i, line in enumerate(lines):
        if any(keyword in line.lower() for keyword in supplier_keywords):
            # Look at next few lines for supplier info
            potential_name = ""
            potential_address = ""
            for j in range(i, min(i+5, len(lines))):
                if lines[j].strip() and not any(kw in lines[j].lower() for kw in ['comprador', 'buyer', 'para:', 'to:']):
                    if not potential_name:
                        potential_name = lines[j].strip()
                    else:
                        potential_address += lines[j].strip() + " "
            if potential_name and potential_name not in supplier_keywords:
                data["supplier"]["name"] = potential_name
            if potential_address.strip():
                data["supplier"]["address"] = potential_address.strip()
            break

    # Extract buyer info
    buyer_keywords = ['comprador', 'buyer', 'cliente', 'customer', 'para:', 'to:']
    for i, line in enumerate(lines):
        if any(keyword in line.lower() for keyword in buyer_keywords):
            potential_name = ""
            potential_address = ""
            for j in range(i, min(i+5, len(lines))):
                if lines[j].strip():
                    if not potential_name:
                        potential_name = lines[j].strip()
                    else:
                        potential_address += lines[j].strip() + " "
            if potential_name and potential_name not in buyer_keywords:
                data["buyer"]["name"] = potential_name
            if potential_address.strip():
                data["buyer"]["address"] = potential_address.strip()
            break

    # Extract items - look for table-like structures
    item_section = False
    for i, line in enumerate(lines):
        if any(keyword in line.lower() for keyword in ['descripcion', 'description', 'item', 'producto', 'product']):
            item_section = True
            continue

        if item_section and line.strip():
            # Try to extract item data
            # Look for patterns like: description | quantity | price
            parts = re.split(r'\s{2,}|\t|\|', line.strip())
            if len(parts) >= 2:
                item = {
                    "description": "str",
                    "quantity": "str",
                    "unitPrice": "str",
                    "totalPrice": "str",
                    "itemCode": "str",
                    "unit": "str"
                }

                # Try to identify what each part is
                for part in parts:
                    part = part.strip()
                    if part and not part.replace('.', '').replace(',', '').isdigit():
                        if item["description"] == "str":
                            item["description"] = part
                    elif re.match(r'^\d+$', part):
                        if item["quantity"] == "str":
                            item["quantity"] = part
                    elif re.match(r'^\d+[.,]\d+$', part):
                        if item["unitPrice"] == "str":
                            item["unitPrice"] = part
                        elif item["totalPrice"] == "str":
                            item["totalPrice"] = part

                if item["description"] != "str" or item["quantity"] != "str":
                    data["items"].append(item)

            # Stop if we hit totals
            if any(keyword in line.lower() for keyword in ['total', 'subtotal', 'suma']):
                break

    # Extract totals
    for line in lines:
        if 'subtotal' in line.lower():
            amount_match = re.search(r'[\$€£]?\s*([\d,]+\.?\d*)', line)
            if amount_match:
                data["subtotal"] = amount_match.group(1)
        elif re.search(r'\btotal\b', line.lower()):
            amount_match = re.search(r'[\$€£]?\s*([\d,]+\.?\d*)', line)
            if amount_match:
                data["total"] = amount_match.group(1)
        elif any(keyword in line.lower() for keyword in ['tax', 'iva', 'impuesto']):
            amount_match = re.search(r'[\$€£]?\s*([\d,]+\.?\d*)', line)
            if amount_match:
                data["tax"] = amount_match.group(1)

    # Extract currency
    currency_match = re.search(r'(USD|EUR|GBP|MXN|COP|PEN|CLP|\$|€|£)', text)
    if currency_match:
        currency_map = {'$': 'USD', '€': 'EUR', '£': 'GBP'}
        currency = currency_match.group(1)
        data["currency"] = currency_map.get(currency, currency)

    # Extract payment terms
    payment_keywords = ['pago', 'payment', 'terminos', 'terms']
    for line in lines:
        if any(keyword in line.lower() for keyword in payment_keywords):
            # Extract the payment terms from the line
            for keyword in payment_keywords:
                if keyword in line.lower():
                    parts = line.split(':')
                    if len(parts) > 1:
                        data["paymentTerms"] = parts[1].strip()
                    break
            if data["paymentTerms"] != "str":
                break

    return data

def process_file(file_id):
    """Process a single file"""
    print(f"\nProcessing: {file_id}")

    # Find the file in original directory - try both PDF and Excel
    file_path_pdf = ORIGINAL_FILES / f"{file_id}.pdf"
    file_path_xlsx = ORIGINAL_FILES / f"{file_id}.xlsx"
    file_path_xls = ORIGINAL_FILES / f"{file_id}.xls"

    file_path = None
    if file_path_pdf.exists():
        file_path = file_path_pdf
    elif file_path_xlsx.exists():
        file_path = file_path_xlsx
    elif file_path_xls.exists():
        file_path = file_path_xls

    if not file_path:
        print(f"  File not found: {file_id}.*")
        return False

    # Extract text based on file type
    if file_path.suffix.lower() == '.pdf':
        text = extract_text_from_pdf(file_path)
    elif file_path.suffix.lower() in ['.xlsx', '.xls']:
        text = extract_text_from_excel(file_path)
    else:
        print(f"  Unsupported file type: {file_path}")
        return False

    if not text:
        print(f"  No text extracted from file")
        return False

    # Extract PO data
    po_data = extract_po_data(text, file_path.name)

    # Write JSON output
    output_file = OUTPUT_DIR / f"{file_id}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(po_data, f, indent=2, ensure_ascii=False)

    print(f"  Successfully processed -> {output_file.name}")
    return True

# Process each file
successful = 0
failed = 0

for idx, row in next_10.iterrows():
    file_id = row['FILE_ID']

    try:
        if process_file(file_id):
            successful += 1
        else:
            failed += 1
    except Exception as e:
        print(f"Error processing {file_id}: {e}")
        import traceback
        traceback.print_exc()
        failed += 1

print(f"\n{'='*60}")
print(f"Processing complete!")
print(f"Successful: {successful}")
print(f"Failed: {failed}")
print(f"{'='*60}")
