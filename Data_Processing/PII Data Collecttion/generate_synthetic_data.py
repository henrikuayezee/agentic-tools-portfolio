"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""

import random
import datetime
import string

def random_digits(n):
    return "".join(random.choices(string.digits, k=n))

def random_letters(n):
    return "".join(random.choices(string.ascii_uppercase, k=n))

def random_alphanumeric(n):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=n))

def generate_pan():
    return random_letters(5) + random_digits(4) + random_letters(1)

def generate_mobile():
    return "9" + random_digits(9)

def generate_aadhaar():
    return random_digits(12)

def generate_dob(min_age=18, max_age=80):
    start_date = datetime.date.today() - datetime.timedelta(days=max_age*365)
    end_date = datetime.date.today() - datetime.timedelta(days=min_age*365)
    random_days = random.randint(0, (end_date - start_date).days)
    return (start_date + datetime.timedelta(days=random_days)).strftime("%d-%m-%Y")

def generate_email(name):
    return f"{name.lower().replace(' ', '.')}{random_digits(2)}@gmail.com"

def generate_name():
    first_names = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan", "Diya", "Saanvi", "Ananya", "Aadhya", "Pari", "Anika", "Navya", "Angel", "Myra", "Riya"]
    last_names = ["Sharma", "Verma", "Gupta", "Malhotra", "Bhatia", "Saxena", "Mehta", "Jain", "Singh", "Yadav", "Kumar", "Das", "Rao", "Nair", "Patel"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def generate_address():
    cities = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Ahmedabad", "Chennai", "Kolkata", "Surat", "Pune", "Jaipur"]
    states = {"Mumbai": "Maharashtra", "Delhi": "Delhi", "Bangalore": "Karnataka", "Hyderabad": "Telangana", "Ahmedabad": "Gujarat", "Chennai": "Tamil Nadu", "Kolkata": "West Bengal", "Surat": "Gujarat", "Pune": "Maharashtra", "Jaipur": "Rajasthan"}
    city = random.choice(cities)
    state = states[city]
    
    house_no = random.randint(1, 999)
    streets = ["MG Road", "Station Road", "Park Street", "Main Road", "Market Road", "Nehru Nagar", "Gandhi Marg"]
    
    return {
        "Line1": f"Flat {house_no}, {random.choice(streets)}",
        "Line2": f"Near {random.choice(['Temple', 'School', 'Park', 'Hospital'])}",
        "City": city,
        "District": city,
        "State": state,
        "Pin": random_digits(6),
        "Country": "India"
    }

def fill_sbi_form(filename):
    name = generate_name()
    address = generate_address()
    dob = generate_dob()
    pan = generate_pan()
    mobile = generate_mobile()
    email = generate_email(name)
    
    content = f"""ACCOUNT OPENING FORM FOR RESIDENT INDIVIDUAL (PART -I)
(Must be accompanied with Terms and Conditions)
CUSTOMER INFORMATION SHEET (CIF Creation/Amendment)

Date: {datetime.date.today().strftime("%d-%m-%Y")}
Branch Name: {address['City']} Main Branch        Branch Code: {random_digits(5)}

Fields marked asterisk (*) are mandatory.
Customer ID: {random_digits(9)}
Account No: {random_digits(11)}
Application Type: [X] New  [ ] Update
Account Type: [X] Normal  [ ] Small  [ ] Minor
CKYC No: {random_digits(14)}
Staff: [ ]  PF NO: _________

A. Personal Details
1. Name*: {name.upper()}
2. Date of Birth*: {dob}
3. Gender*: [X] Male [ ] Female [ ] Third Gender
4. Marital Status: [X] Married [ ] Unmarried [ ] Others
5. No. of Dependents: {random.randint(0, 3)}
6. Name of Father/Mother/Spouse*: {generate_name().upper()}  (Relationship: Father)
7. Name of Guardian: ____________________ (Relationship: ________)
8. Nationality: [X] In-Indian [ ] Others
9. Citizenship: Indian
10. Occupation Type: [X] Pvt. Sector
Employee ID: {random_alphanumeric(6)}
Place of Posting: {address['City']}
11. Organization's Name: {random_letters(3)} CORP PVT LTD
Designation / Profession: Software Engineer
Nature of Business: IT Services
12. Annual Income* Rs.: {random.randint(5, 25)}00000
13. Net Worth (approx value) Rs.: {random.randint(10, 50)}00000
14. Source of Funds: [X] Salary [ ] Business Income [ ] Annual
15. Religion: [X] Hindu [ ] Muslim [ ] Christian [ ] Sikh [ ] Others
16. Category: [X] General [ ] OBC [ ] SC [ ] ST
17. Person with Disability: [ ] Yes [X] No
18. Educational Qualification: [X] Graduate (Gen.)
19. Please Tick the Applicable box*: [ ] Politically Exposed Person [ ] Related to Politically Exposed Person [X] None
20. Country of Tax Residence in India only and not in any other country or territory outside India*: [X] Yes
21. PAN*: {pan}

B. Contact Details
Mobile No.: {mobile}
Email ID: {email}
STD Tel. (Off): 0{random_digits(2)}-{random_digits(8)}
Tel. (Res): _________________

C. Proof of Identity/Address (Officially Valid Documents)
[X] A-Passport  [X] E-KVC
Document No.: {random_letters(1)}{random_digits(7)} (Passport)
Issued By: Govt of India
Issue Date: {generate_dob(min_age=2, max_age=10)}
Expiry Date: {generate_dob(max_age=-5, min_age=-10)}  (Future date)

D. Address Details (Current)
Address type*: [X] Residential / Business
Address*: {address['Line1']}
{address['Line2']}
City/Village*: {address['City']}
District*: {address['District']}
State*: {address['State']}
Pin*: {address['Pin']}
Country Name*: {address['Country']}

E. Address Details (Correspondence)
[X] Same as Current/Overseas Address

F. If the Officially Valid Document (OVD) does not contain current address
(Not applicable)

G. DECLARATION CUM UNDERTAKING CUM SELF-CERTIFICATION
I have read the copy of Terms and Conditions...
YES [X] NO [ ]

Signature/Thumb impression of the Applicant:
(Signed by {name})
Place: {address['City']}
Date: {datetime.date.today().strftime("%d-%m-%Y")}

H. FOR OFFICE USE
Documents received: [X] Self-certified [X] True Copies
Risk Category: [ ] High [X] Medium [ ] Low
Date: {datetime.date.today().strftime("%d-%m-%Y")}
Signature of Bank Official: (Verified)
"""
    with open(filename, 'w') as f:
        f.write(content)
    print(f"Generated {filename}")

def fill_hdfc_form(filename):
    name = generate_name()
    dob = generate_dob(min_age=21, max_age=55)
    pan = generate_pan()
    mobile = generate_mobile()
    email = generate_email(name)
    
    content = f"""DIGITAL APPLICATION - CREDIT CARDS (VERSION 1.3)
HDFC BANK

Source Code: {random_digits(4)}   Promo: {random_letters(3)}
Br/Team Code: {random_digits(4)}
SM Code: {random_letters(1)}{random_digits(4)}
LG Code: {random_letters(2)}{random_digits(3)}
LC1 Code: {random_digits(5)}   LC2 Code: {random_digits(5)}
CRM Lead No: {random_digits(10)}

To
The Manager,
HDFC Bank Credit Cards Division, P.O.Box 8654, Thiruvanmiyur P.O, Chennai - 600 041

Dear Sir / Madam,
I, Mr./Ms. {name} verify and agree that I have applied for a HDFC Bank
Credit Card through Digital Application with required documents for processing.

Please mention the relevant images/documents uploaded in Digital Application:
Photograph*: [X] Yes [ ] No
ID Proof*: AADHAAR ({generate_aadhaar()})
Address Proof*: PASSPORT
Income Proof*: SALARY SLIP
Others: ____________________

Please provide the details as mentioned in Digital Application:
DOB (mandatory): {dob}
Email (Non mandatory): {email}
PAN Number*: {pan}
Mobile No*: {mobile}

DECLARATION
I/We hereby apply for HDFC Bank International Credit Card(s) and declare that the information included in this application is true and correct...

Primary Applicant's Signature:
(Signed by {name})

Date: {datetime.date.today().strftime("%d-%m-%Y")}

Signature of DSA/HBL Rep:
(Signed by Agent)
DSA/HBL Rep Emp ID: {random_digits(6)}
Name: {generate_name()}

Acknowledgement of Credit Card Application
We acknowledge the receipt of your application for a credit card from HDFC Bank
HBL/DSA Name: {generate_name()}
Mobile No of HBL/DSA: {generate_mobile()}
Date: {datetime.date.today().strftime("%d-%m-%Y")}

Reference Number: {random_digits(16)}
Tracks your Credit Card status: www.hdfcbank.com -> Cards -> Credit Cards -> Track Your Credit Card
"""
    with open(filename, 'w') as f:
        f.write(content)
    print(f"Generated {filename}")

if __name__ == "__main__":
    fill_sbi_form("c:/Users/Henry/Desktop/PII Data Collecttion/filled_sbi_account_opening_form.txt")
    fill_hdfc_form("c:/Users/Henry/Desktop/PII Data Collecttion/filled_hdfc_credit_card_application.txt")
