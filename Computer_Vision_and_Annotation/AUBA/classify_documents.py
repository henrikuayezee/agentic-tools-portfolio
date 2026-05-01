"""
Tool: AUBA
Category: Computer Vision and Annotation
Description: A component of the AUBA tool.
"""

import os
import pandas as pd
import PyPDF2
import re
import json
from pathlib import Path

# Base directory
base_dir = r"c:\Users\Henry\Desktop\AUBA\downloaded_files"

# Document classification rules based on keywords and patterns
def classify_document(text, filename):
    """
    Classify a document based on its content
    Returns: (file_type, subtype_json)
    """
    text_lower = text.lower()

    # Bill of Lading / Waybills
    if any(keyword in text_lower for keyword in ['bill of lading', 'b/l', 'waybill', 'house bill']):
        if 'ocean' in text_lower or 'vessel' in text_lower or 'container' in text_lower or 'port of loading' in text_lower:
            return ('Bill of Lading', '{"modeOfTransport": "ocean", "country": "Other"}')
        elif 'air waybill' in text_lower or 'awb' in text_lower or 'iata' in text_lower:
            if 'iata' in text_lower:
                return ('Bill of Lading', '{"modeOfTransport": "air", "country": "Other", "airWaybillSubtype": "iata"}')
            else:
                return ('Bill of Lading', '{"modeOfTransport": "air", "country": "Other", "airWaybillSubtype": "other"}')
        elif 'carta porte' in text_lower:
            if 'mexico' in text_lower or 'méxico' in text_lower or 'mex' in text_lower:
                return ('Bill of Lading', '{"modeOfTransport": "ground", "country": "MX"}')
            elif 'guatemala' in text_lower or 'gt' in text_lower:
                return ('Bill of Lading', '{"modeOfTransport": "ground", "country": "GT"}')
        else:
            return ('Bill of Lading', '{"modeOfTransport": "ground", "country": "Other"}')

    # Certificate of Origin
    if 'certificate of origin' in text_lower or 'certificado de origen' in text_lower:
        if 'china' in text_lower or 'chile' in text_lower:
            return ('Certificate of Origin', '{"certificateOfOriginType": "China"}')
        elif 'usmca' in text_lower or 'nafta' in text_lower:
            return ('Certificate of Origin', '{"certificateOfOriginType": "USMCA"}')
        else:
            return ('Certificate of Origin', '{"certificateOfOriginType": "Other"}')

    # Commercial Invoice
    if any(keyword in text_lower for keyword in ['commercial invoice', 'factura', 'invoice']):
        # Check if it's a proforma invoice first
        if 'proforma' in text_lower or 'pro forma' in text_lower:
            return ('Proforma Invoice', '{}')
        # Check subtypes
        if any(keyword in text_lower for keyword in ['freight', 'transport', 'logistics', 'shipping fee']):
            return ('Commercial Invoice', '{"commercialInvoiceSubtype": "logistics"}')
        elif any(keyword in text_lower for keyword in ['hs code', 'tariff', 'customs', 'aduana']):
            return ('Commercial Invoice', '{"commercialInvoiceSubtype": "customs"}')
        elif any(keyword in text_lower for keyword in ['goods', 'merchandise', 'product', 'item', 'quantity', 'qty']):
            return ('Commercial Invoice', '{"commercialInvoiceSubtype": "goods"}')
        else:
            return ('Commercial Invoice', '{"commercialInvoiceSubtype": "other"}')

    # Customs Document
    if 'pedimento' in text_lower:
        if 'simplificado' in text_lower or 'simplified' in text_lower:
            return ('Customs Document', '{"customsDocumentSubtype": "Simplified Mexican Pedimento"}')
        else:
            return ('Customs Document', '{"customsDocumentSubtype": "Mexican Pedimento"}')
    elif 'doda' in text_lower or 'documento de operación para despacho aduanero' in text_lower:
        return ('Customs Document', '{"customsDocumentSubtype": "DODA"}')

    # Packing List
    if 'packing list' in text_lower or 'lista de empaque' in text_lower or 'packing slip' in text_lower:
        if any(keyword in text_lower for keyword in ['container', 'vessel', 'ocean', 'port']):
            return ('Packing List', '{"modeOfTransport": "ocean"}')
        elif any(keyword in text_lower for keyword in ['truck', 'driver', 'license plate', 'placas']):
            return ('Packing List', '{"modeOfTransport": "ground"}')
        elif any(keyword in text_lower for keyword in ['awb', 'air waybill', 'flight']):
            return ('Packing List', '{"modeOfTransport": "air"}')
        else:
            return ('Packing List', '{"modeOfTransport": "other"}')

    # Purchase Order
    if 'purchase order' in text_lower or 'orden de compra' in text_lower or 'p.o.' in text_lower or 'po#' in text_lower:
        return ('Purchase Order', '{}')

    # Proforma Invoice
    if 'proforma' in text_lower or 'pro forma' in text_lower:
        return ('Proforma Invoice', '{}')

    # Arrival Notice
    if 'arrival notice' in text_lower or 'aviso de llegada' in text_lower:
        return ('Arrival Notice', '{}')

    # Advice of Shipment
    if any(keyword in text_lower for keyword in ['advice of shipment', 'shipment advice', 'advance shipment notice', 'asn']):
        return ('Advice of Shipment', '{}')

    # Payment Receipts
    if any(keyword in text_lower for keyword in ['payment receipt', 'recibo de pago', 'nota de cobro', 'nota de caja']):
        return ('Payment Receipts', '{}')

    # Labels
    if 'label' in text_lower or 'etiqueta' in text_lower:
        return ('Labels', '{}')

    # Technical Specifications
    if any(keyword in text_lower for keyword in ['technical specification', 'especificación técnica', 'spec sheet', 'datasheet']):
        return ('Technical Specifications', '{}')

    # Default to Other
    return ('Other', '{}')


def extract_pdf_text(pdf_path):
    """Extract text from PDF page by page"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            pages_text = []
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text = page.extract_text()
                pages_text.append(text)
            return pages_text
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
        return []


def detect_document_boundaries(pages_text, file_type):
    """
    Detect when a new document starts in a multi-page PDF
    Returns a list of document numbers for each page
    """
    if len(pages_text) <= 1:
        return [1] * len(pages_text)

    document_numbers = [1]
    current_doc = 1

    for i in range(1, len(pages_text)):
        # Look for indicators of a new document
        current_text = pages_text[i].lower()
        prev_text = pages_text[i-1].lower()

        # Check for "page 1 of X" or similar patterns
        if re.search(r'page\s*1\s*of', current_text) or re.search(r'página\s*1\s*de', current_text):
            current_doc += 1
        # Check if document numbers appear and reset
        elif file_type == 'Bill of Lading':
            # Look for BOL number changes
            bol_pattern = r'b/?l\s*#?:?\s*(\w+)'
            prev_match = re.search(bol_pattern, prev_text)
            curr_match = re.search(bol_pattern, current_text)
            if prev_match and curr_match and prev_match.group(1) != curr_match.group(1):
                current_doc += 1

        document_numbers.append(current_doc)

    return document_numbers


def process_excel_file(excel_path):
    """Process Excel file and classify each sheet"""
    results = []
    try:
        # Try to read all sheets
        excel_file = pd.ExcelFile(excel_path)
        sheet_names = excel_file.sheet_names

        for sheet_num, sheet_name in enumerate(sheet_names, start=1):
            df = pd.read_excel(excel_path, sheet_name=sheet_name)
            # Convert dataframe to text for classification
            text = ' '.join(df.astype(str).values.flatten())

            file_type, subtype = classify_document(text, os.path.basename(excel_path))

            filename = os.path.basename(excel_path).replace('.xlsx', '').replace('.xls', '')
            results.append({
                'uuid': filename,
                'page': sheet_num,
                'file_type': file_type,
                'subtype': subtype,
                'document': 1  # For Excel, typically one document per sheet
            })
    except Exception as e:
        print(f"Error processing Excel file {excel_path}: {e}")

    return results


def process_pdf_file(pdf_path):
    """Process PDF file and classify each page"""
    results = []
    pages_text = extract_pdf_text(pdf_path)

    if not pages_text:
        return results

    # Classify first page to determine file type
    first_page_type, first_page_subtype = classify_document(pages_text[0], os.path.basename(pdf_path))

    # Detect document boundaries
    document_numbers = detect_document_boundaries(pages_text, first_page_type)

    filename = os.path.basename(pdf_path).replace('.pdf', '')

    for page_num, (page_text, doc_num) in enumerate(zip(pages_text, document_numbers), start=1):
        file_type, subtype = classify_document(page_text, os.path.basename(pdf_path))

        results.append({
            'uuid': filename,
            'page': page_num,
            'file_type': file_type,
            'subtype': subtype,
            'document': doc_num
        })

    return results


def main():
    # List of files to process
    files_to_process = [
        "00075928-ca2e-4906-a9a0-8d42239764e3.xlsx",
        "007352d3-d6fa-47cb-82be-c1669340e5c7.xls",
        "009b5539-0d5c-4496-a109-281e911abbd4.pdf",
        # ... (all 100 files)
    ]

    all_results = []

    # Get all files from the directory
    all_files = os.listdir(base_dir)

    for filename in sorted(all_files):
        file_path = os.path.join(base_dir, filename)

        if not os.path.isfile(file_path):
            continue

        print(f"Processing: {filename}")

        if filename.endswith('.pdf'):
            results = process_pdf_file(file_path)
            all_results.extend(results)
        elif filename.endswith(('.xlsx', '.xls')):
            results = process_excel_file(file_path)
            all_results.extend(results)

    # Create output CSV
    output_path = r"c:\Users\Henry\Desktop\AUBA\classifications.csv"
    with open(output_path, 'w', encoding='utf-8') as f:
        for result in all_results:
            line = f"{result['uuid']},{result['page']},{result['file_type']},{result['subtype']},{result['document']}\n"
            f.write(line)

    print(f"\nClassification complete! Results saved to: {output_path}")
    print(f"Total classifications: {len(all_results)}")


if __name__ == "__main__":
    main()
