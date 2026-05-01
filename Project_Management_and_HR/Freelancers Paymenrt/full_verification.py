"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import csv
from decimal import Decimal
import re

def parse_amount(amount_str):
    """Parse amount string and return (currency, value)"""
    if not amount_str or amount_str.strip() == '':
        return None, Decimal('0')

    amount_str = amount_str.strip()

    if amount_str.startswith('$'):
        value_str = amount_str.replace('$', '').replace(',', '')
        return 'USD', Decimal(value_str)
    elif amount_str.startswith('GHS'):
        value_str = amount_str.replace('GHS', '').replace(',', '')
        return 'GHS', Decimal(value_str)
    else:
        return None, Decimal('0')

def sum_file(filename, amount_col):
    """Sum all amounts in a file by currency"""
    usd_total = Decimal('0')
    ghs_total = Decimal('0')
    email_set = set()
    row_count = 0

    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            email = row.get('Personal Email', '').strip().lower()
            if email:
                email_set.add(email)

            amount_str = row.get(amount_col, '').strip()
            currency, value = parse_amount(amount_str)

            if currency == 'USD':
                usd_total += value
            elif currency == 'GHS':
                ghs_total += value

    return usd_total, ghs_total, len(email_set), row_count

def sum_summary_file(filename):
    """Sum amounts in summary file"""
    usd_total = Decimal('0')
    ghs_total = Decimal('0')
    email_set = set()
    row_count = 0

    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            email = row.get('Personal Email', '').strip().lower()
            if email:
                email_set.add(email)

            amount_str = row.get('Total Amount Payable', '').strip()

            # Split by ' + ' to handle combined amounts
            parts = amount_str.split(' + ')

            for part in parts:
                currency, value = parse_amount(part)
                if currency == 'USD':
                    usd_total += value
                elif currency == 'GHS':
                    ghs_total += value

    return usd_total, ghs_total, len(email_set), row_count

# Process files
print("=" * 60)
print("FULL VERIFICATION OF PAYMENT DATA")
print("=" * 60)

print("\n1. NEW SHEET:")
new_usd, new_ghs, new_emails, new_rows = sum_file(
    r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv",
    "Amount payable"
)
print(f"   Rows: {new_rows}")
print(f"   Unique emails: {new_emails}")
print(f"   USD: ${new_usd:,.2f}")
print(f"   GHS: GHS{new_ghs:,.2f}")

print("\n2. OTHER PAYMENTS:")
other_usd, other_ghs, other_emails, other_rows = sum_file(
    r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv",
    "Amount payable"
)
print(f"   Rows: {other_rows}")
print(f"   Unique emails: {other_emails}")
print(f"   USD: ${other_usd:,.2f}")
print(f"   GHS: GHS{other_ghs:,.2f}")

print("\n3. YOUR PAYMENT SUMMARY:")
summary_usd, summary_ghs, summary_emails, summary_rows = sum_summary_file(
    r"c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv"
)
print(f"   Rows: {summary_rows}")
print(f"   Unique emails: {summary_emails}")
print(f"   USD: ${summary_usd:,.2f}")
print(f"   GHS: GHS{summary_ghs:,.2f}")

print("\n" + "=" * 60)
print("COMPARISON:")
print("=" * 60)

# Calculate expected totals
expected_usd = new_usd + other_usd
expected_ghs = new_ghs + other_ghs

print(f"\nExpected totals (NEW SHEET + OTHER PAYMENTS):")
print(f"   USD: ${expected_usd:,.2f}")
print(f"   GHS: GHS{expected_ghs:,.2f}")

print(f"\nActual totals (YOUR SUMMARY):")
print(f"   USD: ${summary_usd:,.2f}")
print(f"   GHS: GHS{summary_ghs:,.2f}")

print(f"\nDifferences:")
usd_diff = summary_usd - expected_usd
ghs_diff = summary_ghs - expected_ghs
print(f"   USD: ${usd_diff:,.2f} {'✓ MATCH' if abs(usd_diff) < 0.01 else '✗ MISMATCH'}")
print(f"   GHS: GHS{ghs_diff:,.2f} {'✓ MATCH' if abs(ghs_diff) < 0.01 else '✗ MISMATCH'}")

# Check for duplicate emails across files
print("\n" + "=" * 60)
print("CHECKING FOR OVERLAPPING EMAILS:")
print("=" * 60)

# Get all emails from each file
new_emails_list = set()
other_emails_list = set()

with open(r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv", 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        email = row.get('Personal Email', '').strip().lower()
        if email:
            new_emails_list.add(email)

with open(r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv", 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        email = row.get('Personal Email', '').strip().lower()
        if email:
            other_emails_list.add(email)

overlap = new_emails_list & other_emails_list
all_unique = new_emails_list | other_emails_list

print(f"Unique emails in NEW SHEET: {len(new_emails_list)}")
print(f"Unique emails in OTHER PAYMENTS: {len(other_emails_list)}")
print(f"Emails appearing in BOTH files: {len(overlap)}")
print(f"Total unique emails across both files: {len(all_unique)}")

if overlap:
    print(f"\nEmails that appear in both files:")
    for email in sorted(overlap):
        print(f"   - {email}")

print("\n" + "=" * 60)
