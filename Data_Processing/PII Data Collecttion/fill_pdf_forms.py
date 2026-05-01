"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""

import io
import random
import datetime
import string
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from pypdf import PdfReader, PdfWriter

# --- Data Generation Constants ---
FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan", "Diya", "Saanvi", "Ananya", "Aadhya", "Pari", "Anika", "Navya", "Angel", "Myra", "Riya"]
LAST_NAMES = ["Sharma", "Verma", "Gupta", "Malhotra", "Bhatia", "Saxena", "Mehta", "Jain", "Singh", "Yadav", "Kumar", "Das", "Rao", "Nair", "Patel"]
CITIES = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Ahmedabad", "Chennai", "Kolkata", "Surat", "Pune", "Jaipur"]
STATES = {"Mumbai": "Maharashtra", "Delhi": "Delhi", "Bangalore": "Karnataka", "Hyderabad": "Telangana", "Ahmedabad": "Gujarat", "Chennai": "Tamil Nadu", "Kolkata": "West Bengal", "Surat": "Gujarat", "Pune": "Maharashtra", "Jaipur": "Rajasthan"}
STREETS = ["MG Road", "Station Road", "Park Street", "Main Road", "Market Road", "Nehru Nagar", "Gandhi Marg"]

def random_digits(n): return "".join(random.choices(string.digits, k=n))
def random_letters(n): return "".join(random.choices(string.ascii_uppercase, k=n))
def random_alphanumeric(n): return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def generate_data():
    city = random.choice(CITIES)
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    return {
        "name": name,
        "father_name": f"{random.choice(FIRST_NAMES)} {name.split()[-1]}",
        "dob": "15-08-1990", # Simplified
        "pan": random_letters(5) + random_digits(4) + random_letters(1),
        "mobile": "9" + random_digits(9),
        "email": f"{name.lower().replace(' ', '.')}@gmail.com",
        "address_line1": f"Flat {random.randint(1, 999)}, {random.choice(STREETS)}",
        "city": city,
        "district": city,
        "state": STATES[city],
        "pin": random_digits(6),
        "country": "India",
        "date": datetime.date.today().strftime("%d-%m-%Y"),
        "customer_id": random_digits(9),
        "account_no": random_digits(11),
        "branch_code": random_digits(5),
        "emp_id": random_alphanumeric(6),
        "aadhaar": random_digits(12),
        "passport": random_letters(1) + random_digits(7)
    }

def draw_spaced_text(c, x, y, text, spacing):
    for char in text:
        c.drawString(x, y, char)
        x += spacing

def draw_spaced_text(c, x, y, text, spacing):
    for char in text:
        c.drawString(x, y, char)
        x += spacing

def create_overlay_sbi(data, output_pdf_path):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    c.setFont("Helvetica", 10)
    
    # --- Page 1 ---
    # Date (Top Right)
    date_str = data['date'].replace("-", "") # DDMMYYYY
    # Boxes start approx x=450. Spacing approx 13.
    draw_spaced_text(c, 452, 737, date_str, 13.5) 
    
    # Branch Name
    c.drawString(45, 715, f"{data['city']} Main Branch") 
    # Branch Code
    draw_spaced_text(c, 442, 715, data['branch_code'], 13.5)

    # Customer ID (Left) - Boxes are same size as Name
    draw_spaced_text(c, 178, 686, data['customer_id'], 13.2)
    
    # Account No
    draw_spaced_text(c, 178, 665, data['account_no'], 13.2)
    
    # Name (SECTION 1)
    draw_spaced_text(c, 178, 608, data['name'].upper(), 13.2)
    
    # DOB (Section 2)
    dob_parts = data['dob'].split("-") # DD-MM-YYYY
    dob_str = "".join(dob_parts)
    draw_spaced_text(c, 180, 574, dob_str, 13.2) 
    
    # Gender (Male tick)
    c.drawString(442, 574, "X")
    
    # Father Name
    draw_spaced_text(c, 203, 538, data['father_name'].upper(), 13.2)
    
    # Occupation (Pvt Sector) 
    c.drawString(530, 484, "X") # Pvt Sector box
    
    # Organization
    c.drawString(180, 405, "TECH SOLUTIONS PVT LTD")
    c.drawString(530, 405, "ENGINEER") 
    
    # Annual Income (Section 12)
    c.drawString(180, 350, "12,00,000")
    
    # PAN (Section 21)
    draw_spaced_text(c, 180, 150, data['pan'], 13.2)
    
    # Contact (Bottom)
    draw_spaced_text(c, 160, 95, data['mobile'], 13.2)
    c.drawString(400, 95, data['email'])
    
    c.showPage() # End Page 1
    
    # --- Page 2 ---
    c.setFont("Helvetica", 10)
    
    # Section C: Proof of Identity (Passport tick)
    c.drawString(48, 772, "X") 
    
    # Doc No
    draw_spaced_text(c, 170, 750, data['passport'], 13.2)
    c.drawString(170, 730, "GOVT OF INDIA")
    
    # Section D: Address (Residential tick)
    c.drawString(205, 680, "X") # Adjusted Y?
    # Grid P2: Residential is near Y=680? Screenshot shows it's Section D.
    # Previous run had it at 680 and it looked High?
    # No, screenshot showed "X" floating near top of section D.
    
    # Address Lines
    draw_spaced_text(c, 170, 659, data['address_line1'].upper(), 13.2) 
    draw_spaced_text(c, 170, 615, data['city'].upper(), 13.2) 
    c.drawString(480, 615, data['district'].upper())
    
    draw_spaced_text(c, 170, 595, data['state'].upper(), 13.2)
    draw_spaced_text(c, 440, 595, data['pin'], 13.2)
    c.drawString(500, 595, "INDIA")
    
    # Section G: Declaration
    c.drawString(180, 290, data['city']) # Place
    draw_spaced_text(c, 480, 290, data['date'].replace("-",""), 13.2) # Date
    
    c.save()
    packet.seek(0)
    return PdfReader(packet)

def create_overlay_hdfc(data, output_pdf_path):
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    c.setFont("Helvetica", 10)
    
    # --- Page 1 ---
    # Top codes
    c.drawString(70, 775, random_digits(4))
    c.drawString(240, 775, random_letters(3))
    
    # Name
    # "I, Mr./Ms __________" 
    c.drawString(160, 642, data['name']) # Moved right and adjusted Y
    
    # Photograph Tick
    c.drawString(135, 608, "X")
    
    # Proofs
    c.drawString(180, 592, f"AADHAAR ({data['aadhaar']})")
    c.drawString(460, 592, "PASSPORT")
    c.drawString(180, 575, "SALARY SLIP")
    
    # Details
    c.drawString(150, 536, data['dob']) 
    c.drawString(420, 536, data['email']) 
    c.drawString(150, 516, data['pan']) 
    c.drawString(420, 516, data['mobile']) 
    
    # Signature
    c.drawString(80, 250, f"(Signed by {data['name']})")
    c.drawString(250, 250, data['date'])
    
    # Agent
    c.drawString(480, 200, "AGENT JOHN DOE")
    
    c.save()
    packet.seek(0)
    return PdfReader(packet)

def fill_pdf(original_pdf_path, output_pdf_path, overlay_func, data):
    original_pdf = PdfReader(original_pdf_path)
    overlay_pdf = overlay_func(data, output_pdf_path)
    writer = PdfWriter()
    
    # Iterate through pages
    for i in range(len(original_pdf.pages)):
        page = original_pdf.pages[i]
        # Apply overlay if it exists for this page
        if i < len(overlay_pdf.pages):
            page.merge_page(overlay_pdf.pages[i])
        writer.add_page(page)
        
    with open(output_pdf_path, "wb") as f:
        writer.write(f)
    print(f"Generated {output_pdf_path}")

if __name__ == "__main__":
    data = generate_data()
    print("Generating data for:", data['name'])
    
    fill_pdf("241123-Common Deposit Account Opening Form_ English.pdf", "filled_sbi_form.pdf", create_overlay_sbi, data)
    fill_pdf("download.pdf", "filled_hdfc_form.pdf", create_overlay_hdfc, data)
