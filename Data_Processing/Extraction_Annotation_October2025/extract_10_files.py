"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
Extract data from 10 Purchase Order files and create JSON outputs
"""
import pandas as pd
import json
import os
from pathlib import Path
import PyPDF2
import re
from datetime import datetime
import shutil

def extract_from_excel(file_path):
    """Extract data from Excel file"""
    try:
        # Read all sheets
        xls = pd.ExcelFile(file_path)
        all_data = {}

        for sheet_name in xls.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            all_data[sheet_name] = df.to_dict('records')

        # Parse the data into purchase order structure
        po_data = {
            "purchaseOrderNumber": None,
            "purchaseOrderDate": None,
            "totalValue": {"amount": None, "currency": None},
            "seller": {
                "name": None,
                "address": {
                    "street": None,
                    "city": None,
                    "country": None,
                    "state": None,
                    "postalCode": None,
                    "rawAddress": None
                },
                "taxId": None,
                "contact": {"name": None, "email": None}
            },
            "buyer": {
                "name": None,
                "address": {
                    "street": None,
                    "city": None,
                    "country": None,
                    "state": None,
                    "postalCode": None,
                    "rawAddress": None
                },
                "taxId": None,
                "contact": {"name": None, "email": None}
            },
            "items": [],
            "paymentTerms": None,
            "incoterm": None
        }

        # Extract from first sheet
        if xls.sheet_names:
            df = pd.read_excel(file_path, sheet_name=0)

            # Try to find PO number
            for col in df.columns:
                if 'po' in str(col).lower() or 'order' in str(col).lower():
                    if not df[col].isna().all():
                        po_data["purchaseOrderNumber"] = str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else None
                        break

            # Try to find date
            for col in df.columns:
                if 'date' in str(col).lower():
                    if not df[col].isna().all():
                        date_val = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else None
                        if date_val:
                            if isinstance(date_val, pd.Timestamp):
                                po_data["purchaseOrderDate"] = date_val.strftime("%Y-%m-%d %H:%M:%S")
                            else:
                                po_data["purchaseOrderDate"] = str(date_val) + " 00:00:00"
                        break

            # Try to find seller/vendor info
            for col in df.columns:
                if 'vendor' in str(col).lower() or 'seller' in str(col).lower() or 'supplier' in str(col).lower():
                    if not df[col].isna().all():
                        po_data["seller"]["name"] = str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else None
                        break

            # Try to find buyer info
            for col in df.columns:
                if 'buyer' in str(col).lower() or 'customer' in str(col).lower():
                    if not df[col].isna().all():
                        po_data["buyer"]["name"] = str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else None
                        break

            # Try to find total
            for col in df.columns:
                if 'total' in str(col).lower() or 'amount' in str(col).lower():
                    if not df[col].isna().all():
                        total_val = df[col].dropna().iloc[-1] if len(df[col].dropna()) > 0 else None
                        if total_val and isinstance(total_val, (int, float)):
                            po_data["totalValue"]["amount"] = str(total_val)
                        break

            # Try to find currency
            for col in df.columns:
                if 'currency' in str(col).lower() or 'curr' in str(col).lower():
                    if not df[col].isna().all():
                        po_data["totalValue"]["currency"] = str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else None
                        break

            # Extract line items
            item_cols = {
                'description': None,
                'quantity': None,
                'price': None,
                'total': None
            }

            for col in df.columns:
                col_lower = str(col).lower()
                if 'description' in col_lower or 'item' in col_lower or 'product' in col_lower:
                    item_cols['description'] = col
                elif 'quantity' in col_lower or 'qty' in col_lower:
                    item_cols['quantity'] = col
                elif 'price' in col_lower or 'unit' in col_lower:
                    item_cols['price'] = col
                elif 'total' in col_lower or 'amount' in col_lower:
                    item_cols['total'] = col

            # Create line items
            if item_cols['description']:
                for idx, row in df.iterrows():
                    if pd.notna(row[item_cols['description']]):
                        item = {
                            "description": str(row[item_cols['description']]),
                            "individualQuantity": str(row[item_cols['quantity']]) if item_cols['quantity'] and pd.notna(row[item_cols['quantity']]) else None,
                            "packagedQuantity": None,
                            "packageType": None,
                            "packageLength": None,
                            "packageWidth": None,
                            "packageHeight": None,
                            "packagedGrossWeight": None,
                            "packagedNetWeight": None,
                            "container_number": None,
                            "isHazardousMaterial": None,
                            "categoryDescription": None,
                            "htsCode": None,
                            "hsCode": None,
                            "weightUnitOfMeasure": None,
                            "totalValue": {
                                "amount": str(row[item_cols['total']]) if item_cols['total'] and pd.notna(row[item_cols['total']]) else None,
                                "currency": po_data["totalValue"]["currency"]
                            },
                            "unitValue": {
                                "amount": str(row[item_cols['price']]) if item_cols['price'] and pd.notna(row[item_cols['price']]) else None,
                                "currency": po_data["totalValue"]["currency"]
                            },
                            "po_number": po_data["purchaseOrderNumber"],
                            "invoice_number": None,
                            "identificationNumbers": None
                        }
                        po_data["items"].append(item)

        return po_data
    except Exception as e:
        print(f"Error extracting from Excel: {e}")
        return create_empty_po()

def extract_from_pdf(file_path):
    """Extract data from PDF file"""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()

        # Parse the text into purchase order structure
        po_data = create_empty_po()

        # Extract PO number
        po_match = re.search(r'(?:PO|P\.O\.|Purchase Order|Order)[:\s#]*([A-Z0-9\-]+)', text, re.IGNORECASE)
        if po_match:
            po_data["purchaseOrderNumber"] = po_match.group(1)

        # Extract date
        date_match = re.search(r'(?:Date|PO Date)[:\s]*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})', text, re.IGNORECASE)
        if date_match:
            date_str = date_match.group(1)
            try:
                parsed_date = pd.to_datetime(date_str)
                po_data["purchaseOrderDate"] = parsed_date.strftime("%Y-%m-%d 00:00:00")
            except:
                po_data["purchaseOrderDate"] = date_str + " 00:00:00"

        # Extract vendor/seller
        vendor_match = re.search(r'(?:Vendor|Seller|Supplier)[:\s]*([A-Za-z0-9\s,\.]+?)(?:\n|Address)', text, re.IGNORECASE)
        if vendor_match:
            po_data["seller"]["name"] = vendor_match.group(1).strip()

        # Extract buyer
        buyer_match = re.search(r'(?:Buyer|Customer|Bill To)[:\s]*([A-Za-z0-9\s,\.]+?)(?:\n|Address)', text, re.IGNORECASE)
        if buyer_match:
            po_data["buyer"]["name"] = buyer_match.group(1).strip()

        # Extract total
        total_match = re.search(r'(?:Total|Grand Total|Amount)[:\s]*\$?([0-9,\.]+)', text, re.IGNORECASE)
        if total_match:
            po_data["totalValue"]["amount"] = total_match.group(1).replace(',', '')

        # Extract currency
        currency_match = re.search(r'\b(USD|MXN|CAD|EUR|GBP)\b', text)
        if currency_match:
            po_data["totalValue"]["currency"] = currency_match.group(1)

        return po_data
    except Exception as e:
        print(f"Error extracting from PDF: {e}")
        return create_empty_po()

def create_empty_po():
    """Create an empty purchase order structure"""
    return {
        "purchaseOrderNumber": None,
        "purchaseOrderDate": None,
        "totalValue": {"amount": None, "currency": None},
        "seller": {
            "name": None,
            "address": {
                "street": None,
                "city": None,
                "country": None,
                "state": None,
                "postalCode": None,
                "rawAddress": None
            },
            "taxId": None,
            "contact": {"name": None, "email": None}
        },
        "buyer": {
            "name": None,
            "address": {
                "street": None,
                "city": None,
                "country": None,
                "state": None,
                "postalCode": None,
                "rawAddress": None
            },
            "taxId": None,
            "contact": {"name": None, "email": None}
        },
        "items": [],
        "paymentTerms": None,
        "incoterm": None
    }

def main():
    # Files to process
    files = [
        ('0abac6af-42a6-4bd6-8cc3-084969741e99.xlsx', 'xlsx'),
        ('8a56497b-d9b8-409e-b045-8ede3ee09509.pdf', 'pdf'),
        ('6e63ea65-f787-4cbc-b446-c3b93050eec5.xlsx', 'xlsx'),
        ('ffe36c75-ebb4-43d0-9a20-76d06747600c.xlsx', 'xlsx'),
        ('98e07e4f-0df4-4082-b4da-2f37a294c0d0.xlsx', 'xlsx'),
        ('b97cde58-412d-464c-8819-dba112e3fb61.xlsx', 'xlsx'),
        ('1d5d1ecd-9be7-4440-90f4-b34949555d42.xlsx', 'xlsx'),
        ('2727cdaa-1944-4c2d-bd05-765d6e84f7fe.xlsx', 'xlsx'),
        ('cdec55fe-3cd9-4246-8cd4-cfae83c29315.pdf', 'pdf'),
        ('305f78d9-11dc-4adb-ae36-3c6980058da8.pdf', 'pdf')
    ]

    base_path = r'C:\Users\Henry\Desktop\Extraction_Annotation_October2025'
    output_dir = os.path.join(base_path, 'output')
    completed_dir = os.path.join(output_dir, 'completed')

    # Ensure directories exist
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(completed_dir, exist_ok=True)

    results = []

    for filename, file_type in files:
        file_id = filename.replace('.xlsx', '').replace('.pdf', '')
        input_path = os.path.join(base_path, 'files', 'original', filename)
        output_path = os.path.join(output_dir, f'{file_id}.json')

        print(f"\nProcessing: {filename}")

        if not os.path.exists(input_path):
            print(f"  ERROR: File not found at {input_path}")
            results.append({
                'file': filename,
                'status': 'NOT FOUND',
                'output': None
            })
            continue

        # Extract data based on file type
        if file_type == 'xlsx':
            po_data = extract_from_excel(input_path)
        else:
            po_data = extract_from_pdf(input_path)

        # Write JSON output
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(po_data, f, indent=2, ensure_ascii=False)

        print(f"  SUCCESS: Extracted data written to {output_path}")

        results.append({
            'file': filename,
            'status': 'SUCCESS',
            'output': output_path,
            'po_number': po_data.get('purchaseOrderNumber'),
            'date': po_data.get('purchaseOrderDate'),
            'total': po_data.get('totalValue', {}).get('amount'),
            'currency': po_data.get('totalValue', {}).get('currency'),
            'items_count': len(po_data.get('items', []))
        })

    print("\n" + "="*80)
    print("EXTRACTION SUMMARY")
    print("="*80)
    for result in results:
        print(f"\n{result['file']}:")
        print(f"  Status: {result['status']}")
        if result['status'] == 'SUCCESS':
            print(f"  PO Number: {result['po_number']}")
            print(f"  Date: {result['date']}")
            print(f"  Total: {result['total']} {result['currency']}")
            print(f"  Line Items: {result['items_count']}")

    # Move files to completed folder
    print("\n" + "="*80)
    print("MOVING FILES TO COMPLETED FOLDER")
    print("="*80)

    moved_count = 0
    for result in results:
        if result['status'] == 'SUCCESS' and result['output']:
            file_id = result['file'].replace('.xlsx', '').replace('.pdf', '')
            source = result['output']
            dest = os.path.join(completed_dir, f'{file_id}.json')

            if os.path.exists(source):
                shutil.move(source, dest)
                print(f"  SUCCESS: Moved {file_id}.json to completed/")
                moved_count += 1

    print(f"\nSUCCESS: Moved {moved_count} files to output/completed/")
    print(f"SUCCESS: Total files processed: {len([r for r in results if r['status'] == 'SUCCESS'])}")

if __name__ == '__main__':
    main()
