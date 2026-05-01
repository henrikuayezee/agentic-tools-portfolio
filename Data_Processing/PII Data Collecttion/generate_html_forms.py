"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""


import pypdfium2 as pdfium
import io
import os

# Constants
SBI_PDF = "241123-Common Deposit Account Opening Form_ English.pdf"
HDFC_PDF = "download.pdf"
SCALE = 2.0 # 144 DPI (72 * 2)

def render_pdf_to_images(pdf_path, prefix):
    pdf = pdfium.PdfDocument(pdf_path)
    images = []
    print(f"Processing {pdf_path}, pages: {len(pdf)}")
    for i, page in enumerate(pdf):
        # Render to PIL image
        bitmap = page.render(scale=SCALE)
        pil_image = bitmap.to_pil()
        # Save
        image_name = f"{prefix}_page_{i+1}.jpg"
        pil_image.save(image_name, quality=90)
        images.append((image_name, page.get_size())) # size is width, height in points?
    return images

def generate_html(images, data, form_type):
    placements = []
    
    # Helper to add fields
    def add(page, x_pt, y_pt, text, spacing=0):
         # Convert points to mm
         # x_pt is from left. y_pt is from bottom.
         # BUT we need to know the page height in points to flip Y.
         # Standard A4 height is 841.89 pt.
         page_height_pt = 841.89
         
         x_mm = x_pt * 0.352778
         y_mm = (page_height_pt - y_pt) * 0.352778
         # Adjust for font baseline (approx 10pt = 3.5mm)
         y_mm -= 2.5 
         
         placements.append({'p': page, 'x': x_mm, 'y': y_mm, 'text': text, 'spacing': spacing})

    if form_type == "SBI":
        date_str = data['date'].replace("-", "")
        # Date: 452, 737
        add(0, 452, 737, date_str, 13.5)
        
        # Branch Name: 45, 715
        add(0, 45, 715, f"{data['city']} Main Branch")
        # Branch Code: 442, 715
        add(0, 442, 715, data['branch_code'], 13.5)
        
        # Cust ID: 178, 686
        add(0, 178, 686, data['customer_id'], 13.2)
        # Account: 178, 665
        add(0, 178, 665, data['account_no'], 13.2)
        
        # Name: 178, 608
        add(0, 178, 608, data['name'].upper(), 13.2)
        
        # DOB: 180, 574
        dob_str = "".join(data['dob'].split("-"))
        add(0, 180, 574, dob_str, 13.2)
        # Gender: 442, 574
        add(0, 442, 574, "X")
        
        # Father: 203, 538
        add(0, 203, 538, data['father_name'].upper(), 13.2)
        
        # Pvt Sector: 530, 484
        add(0, 530, 484, "X")
        
        # Org: 180, 405
        add(0, 180, 405, "TECH SOLUTIONS PVT LTD")
        # Desig: 530, 405
        add(0, 530, 405, "ENGINEER")
        
        # Income: 180, 350
        add(0, 180, 350, "12,00,000")
        
        # PAN: 180, 150
        add(0, 180, 150, data['pan'], 13.2)
        
        # Mobile: 160, 95
        add(0, 160, 95, data['mobile'], 13.2)
        # Email: 400, 95
        add(0, 400, 95, data['email'])
        
    elif form_type == "HDFC":
        date_str = data['date'].replace("-", "")
        # HDFC Coords
        add(0, 70, 775, "1234") 
        add(0, 240, 775, "DUJ")
        
        add(0, 160, 642, data['name'])
        add(0, 135, 608, "X")
        
        add(0, 180, 592, f"AADHAAR ({data['aadhaar']})")
        add(0, 460, 592, "PASSPORT")
        add(0, 180, 575, "SALARY SLIP")
        
        add(0, 150, 536, data['dob'])
        add(0, 420, 536, data['email'])
        add(0, 150, 516, data['pan'])
        add(0, 420, 516, data['mobile'])
        
        add(0, 80, 250, f"(Signed by {data['name']})")
        add(0, 250, 250, data['date'])
        add(0, 480, 200, "AGENT JOHN DOE")

    html_parts = []
    html_parts.append('''
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @page { size: A4; margin: 0; }
            body { margin: 0; padding: 0; -webkit-print-color-adjust: exact; }
            .page { 
                width: 210mm; 
                height: 297mm; 
                position: relative; 
                page-break-after: always; 
                overflow: hidden;
                background-size: 100% 100%;
                background-repeat: no-repeat;
            }
            .field {
                position: absolute;
                font-family: Helvetica, Arial, sans-serif;
                font-size: 10pt;
                white-space: pre;
                color: #000;
                font-weight: bold;
                line-height: 1;
            }
        </style>
    </head>
    <body>
    ''') 
    
    for i, (img_path, size_pt) in enumerate(images):
        # We process 'sbi_page_X.jpg'
        # Since we use mm, we just set the background image
        # AND we must assume the image covers the page perfectly.
        # size_pt from PDF is 595x841 usually.
        
        html_parts.append(f'<div class="page" style="background-image: url({img_path});">')
        
        page_placements = [p for p in placements if p['p'] == i]
        
        for p in page_placements:
            style = f"left: {p['x']}mm; top: {p['y']}mm;"
            if p['spacing'] > 0:
                # Spacing in points approx to spacing in mm
                # 13.5 pt * 0.352 = 4.7mm
                # letter-spacing in CSS adds to the right of each char.
                # If we want characters to be 4.7mm apart (start to start),
                # we need letter-spacing = 4.7mm - char_width.
                # Char width for 10pt font is approx 2mm?
                # Let's try setting letter-spacing to p['spacing']*0.35 mm
                # But we should subtract a bit.
                sp_mm = p['spacing'] * 0.352 - 2.0
                if sp_mm < 0: sp_mm = 0
                style += f" letter-spacing: {sp_mm}mm;"
            
            html_parts.append(f'<div class="field" style="{style}">{p["text"]}</div>')
        
        html_parts.append('</div>')
        
    html_parts.append('</body></html>')
    return "\n".join(html_parts)

# Main execution
def main():
    # Synthetic Data
    data = {
        "name": "Reyansh Mehta",
        "date": "30-01-2026",
        "city": "Mumbai",
        "branch_code": "04012",
        "customer_id": "87392019",
        "account_no": "9382019283",
        "dob": "15-08-1990",
        "father_name": "Vihaan Mehta",
        "pan": "AVMIT3313M",
        "mobile": "9459140188",
        "email": "***REDACTED_EMAIL***",
        "aadhaar": "617004891101",
        "address_line1": "Flat 502, Gandhi Marg",
        "district": "Mumbai City",
        "state": "Maharashtra",
        "pin": "400001",
        "passport": "Z1234567"
    }
    
    # SBI
    sbi_images = render_pdf_to_images(SBI_PDF, "sbi")
    sbi_html = generate_html(sbi_images, data, "SBI")
    with open("filled_sbi.html", "w") as f:
        f.write(sbi_html)
        
    # HDFC
    hdfc_images = render_pdf_to_images(HDFC_PDF, "hdfc")
    hdfc_html = generate_html(hdfc_images, data, "HDFC")
    with open("filled_hdfc.html", "w") as f:
        f.write(hdfc_html)
        
    print("Generated HTML files.")

if __name__ == "__main__":
    main()
