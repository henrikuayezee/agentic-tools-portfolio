"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import csv
from decimal import Decimal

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

# Open output file
with open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\calc_output.txt', 'w', encoding='utf-8') as outfile:

    outfile.write("=" * 60 + "\n")
    outfile.write("FULL VERIFICATION OF PAYMENT DATA\n")
    outfile.write("=" * 60 + "\n")

    # Process NEW SHEET
    outfile.write("\n1. NEW SHEET:\n")
    new_usd = Decimal('0')
    new_ghs = Decimal('0')
    new_emails = set()
    new_rows = 0

    with open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            new_rows += 1
            email = row.get('Personal Email', '').strip().lower()
            if email:
                new_emails.add(email)

            amount_str = row.get('Amount payable', '').strip()
            currency, value = parse_amount(amount_str)

            if currency == 'USD':
                new_usd += value
            elif currency == 'GHS':
                new_ghs += value

    outfile.write(f"   Rows: {new_rows}\n")
    outfile.write(f"   Unique emails: {len(new_emails)}\n")
    outfile.write(f"   USD: ${new_usd:,.2f}\n")
    outfile.write(f"   GHS: GHS{new_ghs:,.2f}\n")

    # Process OTHER PAYMENTS
    outfile.write("\n2. OTHER PAYMENTS:\n")
    other_usd = Decimal('0')
    other_ghs = Decimal('0')
    other_emails = set()
    other_rows = 0

    with open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            other_rows += 1
            email = row.get('Personal Email', '').strip().lower()
            if email:
                other_emails.add(email)

            amount_str = row.get('Amount payable', '').strip()
            currency, value = parse_amount(amount_str)

            if currency == 'USD':
                other_usd += value
            elif currency == 'GHS':
                other_ghs += value

    outfile.write(f"   Rows: {other_rows}\n")
    outfile.write(f"   Unique emails: {len(other_emails)}\n")
    outfile.write(f"   USD: ${other_usd:,.2f}\n")
    outfile.write(f"   GHS: GHS{other_ghs:,.2f}\n")

    # Process PAYMENT SUMMARY
    outfile.write("\n3. YOUR PAYMENT SUMMARY:\n")
    summary_usd = Decimal('0')
    summary_ghs = Decimal('0')
    summary_emails = set()
    summary_rows = 0

    with open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            summary_rows += 1
            email = row.get('Personal Email', '').strip().lower()
            if email:
                summary_emails.add(email)

            amount_str = row.get('Total Amount Payable', '').strip()

            # Split by ' + ' to handle combined amounts
            parts = amount_str.split(' + ')

            for part in parts:
                currency, value = parse_amount(part)
                if currency == 'USD':
                    summary_usd += value
                elif currency == 'GHS':
                    summary_ghs += value

    outfile.write(f"   Rows: {summary_rows}\n")
    outfile.write(f"   Unique emails: {len(summary_emails)}\n")
    outfile.write(f"   USD: ${summary_usd:,.2f}\n")
    outfile.write(f"   GHS: GHS{summary_ghs:,.2f}\n")

    # COMPARISON
    outfile.write("\n" + "=" * 60 + "\n")
    outfile.write("COMPARISON:\n")
    outfile.write("=" * 60 + "\n")

    expected_usd = new_usd + other_usd
    expected_ghs = new_ghs + other_ghs

    outfile.write(f"\nExpected totals (NEW SHEET + OTHER PAYMENTS):\n")
    outfile.write(f"   USD: ${expected_usd:,.2f}\n")
    outfile.write(f"   GHS: GHS{expected_ghs:,.2f}\n")

    outfile.write(f"\nActual totals (YOUR SUMMARY):\n")
    outfile.write(f"   USD: ${summary_usd:,.2f}\n")
    outfile.write(f"   GHS: GHS{summary_ghs:,.2f}\n")

    outfile.write(f"\nDifferences:\n")
    usd_diff = summary_usd - expected_usd
    ghs_diff = summary_ghs - expected_ghs
    usd_match = "MATCH" if abs(usd_diff) < 0.01 else "MISMATCH"
    ghs_match = "MATCH" if abs(ghs_diff) < 0.01 else "MISMATCH"
    outfile.write(f"   USD: ${usd_diff:,.2f} {usd_match}\n")
    outfile.write(f"   GHS: GHS{ghs_diff:,.2f} {ghs_match}\n")

    # OVERLAPPING EMAILS
    outfile.write("\n" + "=" * 60 + "\n")
    outfile.write("CHECKING FOR OVERLAPPING EMAILS:\n")
    outfile.write("=" * 60 + "\n")

    overlap = new_emails & other_emails
    all_unique = new_emails | other_emails

    outfile.write(f"Unique emails in NEW SHEET: {len(new_emails)}\n")
    outfile.write(f"Unique emails in OTHER PAYMENTS: {len(other_emails)}\n")
    outfile.write(f"Emails appearing in BOTH files: {len(overlap)}\n")
    outfile.write(f"Total unique emails across both files: {len(all_unique)}\n")

    if overlap:
        outfile.write(f"\nEmails that appear in both files:\n")
        for email in sorted(overlap):
            outfile.write(f"   - {email}\n")

    outfile.write("\n" + "=" * 60 + "\n")
    outfile.write("DONE!\n")

print("Calculation complete! Output saved to calc_output.txt")
