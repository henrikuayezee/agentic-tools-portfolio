"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""

import pypdf

def list_form_fields(input_pdf_path):
    reader = pypdf.PdfReader(input_pdf_path)
    fields = reader.get_fields()
    if fields:
        for field_name, value in fields.items():
            print(f"Field: {field_name}, Type: {value.get('/FT')}, Current Value: {value.get('/V')}")
    else:
        print("No form fields found.")

if __name__ == "__main__":
    print("--- SBI Form Fields ---")
    list_form_fields("241123-Common Deposit Account Opening Form_ English.pdf")
    print("\n--- HDFC Form Fields ---")
    list_form_fields("download.pdf")
