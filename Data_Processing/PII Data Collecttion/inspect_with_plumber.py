"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""


import pdfplumber

def inspect_pdf(pdf_path, search_words):
    print(f"--- Inspecting {pdf_path} ---")
    with pdfplumber.open(pdf_path) as pdf:
        # Check first 2 pages
        for i, page in enumerate(pdf.pages[:1]):
            print(f"Page {i+1} size: {page.width}x{page.height}")
            words = page.extract_words()
            print(f"Total words found: {len(words)}")
            for w in words[:20]:
                print(f"Word: {w['text']} at {w['x0']},{w['top']}")

sbi_pdf = "241123-Common Deposit Account Opening Form_ English.pdf"
hdfc_pdf = "download.pdf"

# Search terms for SBI
sbi_terms = ["Date", "Name", "Birth", "PAN", "Mobile", "Email"]
inspect_pdf(sbi_pdf, sbi_terms)

# Search terms for HDFC
hdfc_terms = ["Date", "Name", "AADHAAR", "PAN", "Mobile", "Email", "Signature"]
inspect_pdf(hdfc_pdf, hdfc_terms)
