"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

#!/usr/bin/env python3
import csv
import sys
from collections import defaultdict
from decimal import Decimal

print("Starting payment summary generation...")
sys.stdout.flush()

# File paths
input_files = [
    r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv",
    r"c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv"
]
output_file = r"c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv"

# Store payments by email
email_payments = defaultdict(lambda: {
    'name': '',
    'usd': Decimal('0'),
    'ghs': Decimal('0')
})

def parse_amount(amount_str):
    """Parse amount string and return (currency, value)"""
    if not amount_str or not amount_str.strip():
        return None, Decimal('0')

    amount_str = amount_str.strip()

    try:
        if amount_str.startswith('$'):
            value_str = amount_str.replace('$', '').replace(',', '').strip()
            return 'USD', Decimal(value_str)
        elif amount_str.startswith('GHS'):
            value_str = amount_str.replace('GHS', '').replace(',', '').strip()
            return 'GHS', Decimal(value_str)
        else:
            return None, Decimal('0')
    except Exception as e:
        print(f"Error parsing amount '{amount_str}': {e}")
        return None, Decimal('0')

# Process each input file
for filename in input_files:
    print(f"\nProcessing: {filename.split(chr(92))[-1]}")
    sys.stdout.flush()

    try:
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            row_count = 0

            for row in reader:
                email = row.get('Personal Email', '').strip().lower()
                if not email:
                    continue

                # Store name (first occurrence)
                if not email_payments[email]['name']:
                    email_payments[email]['name'] = row.get('Name ', '').strip()

                # Parse and add amount
                amount_str = row.get('Amount payable', '').strip()
                currency, value = parse_amount(amount_str)

                if currency == 'USD':
                    email_payments[email]['usd'] += value
                elif currency == 'GHS':
                    email_payments[email]['ghs'] += value

                row_count += 1

        print(f"  ✓ Processed {row_count} rows")
        sys.stdout.flush()

    except Exception as e:
        print(f"  ✗ Error: {e}")
        sys.stdout.flush()

# Generate summary
print(f"\nGenerating summary with {len(email_payments)} unique emails...")
sys.stdout.flush()

total_usd = Decimal('0')
total_ghs = Decimal('0')

# Write summary to CSV
with open(output_file, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Name', 'Personal Email', 'Total Amount Payable'])

    for email in sorted(email_payments.keys()):
        data = email_payments[email]
        parts = []

        if data['usd'] > 0:
            parts.append(f"${data['usd']:.2f}")
            total_usd += data['usd']

        if data['ghs'] > 0:
            parts.append(f"GHS{data['ghs']:,.2f}")
            total_ghs += data['ghs']

        amount = ' + '.join(parts) if parts else '$0.00'
        writer.writerow([data['name'], email, amount])

print("\n" + "="*60)
print("SUMMARY COMPLETE!")
print("="*60)
print(f"Unique emails: {len(email_payments)}")
print(f"Total USD: ${total_usd:,.2f}")
print(f"Total GHS: GHS{total_ghs:,.2f}")
print(f"\nSummary saved to: Payment_Summary.csv")
print("="*60)
sys.stdout.flush()
