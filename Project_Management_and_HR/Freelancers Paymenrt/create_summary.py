"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import csv
from collections import defaultdict
from decimal import Decimal

# File paths
input_files = [
    "20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv",
    "20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv"
]
output_file = "Payment_Summary.csv"

# Store payments by email: {email: {usd_total, ghs_total, name}}
email_payments = defaultdict(lambda: {
    'name': '',
    'usd_total': Decimal('0'),
    'ghs_total': Decimal('0')
})

def parse_amount(amount_str):
    """Parse amount string and return (currency, value)"""
    if not amount_str or amount_str.strip() == '':
        return None, Decimal('0')

    amount_str = amount_str.strip()

    # Check if it's USD (starts with $) or GHS
    if amount_str.startswith('$'):
        value_str = amount_str.replace('$', '').replace(',', '').strip()
        return 'USD', Decimal(value_str)
    elif amount_str.startswith('GHS'):
        value_str = amount_str.replace('GHS', '').replace(',', '').strip()
        return 'GHS', Decimal(value_str)
    else:
        # Try to parse as number
        try:
            value_str = amount_str.replace(',', '').strip()
            return 'USD', Decimal(value_str)
        except:
            return None, Decimal('0')

# Process each input file
for filename in input_files:
    print(f"Processing: {filename}")
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                email = row.get('Personal Email', '').strip().lower()
                if not email:
                    continue

                # Get name (first occurrence)
                if not email_payments[email]['name']:
                    email_payments[email]['name'] = row.get('Name ', '').strip()

                # Parse and add amount
                amount_str = row.get('Amount payable', '').strip()
                currency, value = parse_amount(amount_str)

                if currency == 'USD':
                    email_payments[email]['usd_total'] += value
                elif currency == 'GHS':
                    email_payments[email]['ghs_total'] += value

        print(f"  ✓ Processed successfully")
    except Exception as e:
        print(f"  ✗ Error: {e}")

# Generate summary
print(f"\nGenerating summary with {len(email_payments)} unique emails...")

summary_rows = []
total_usd = Decimal('0')
total_ghs = Decimal('0')

for email, data in sorted(email_payments.items()):
    # Format amount
    amount_parts = []

    if data['usd_total'] > 0:
        amount_parts.append(f"${data['usd_total']:.2f}")
        total_usd += data['usd_total']

    if data['ghs_total'] > 0:
        amount_parts.append(f"GHS{data['ghs_total']:,.2f}")
        total_ghs += data['ghs_total']

    # Combine amounts
    if len(amount_parts) > 1:
        amount_payable = " + ".join(amount_parts)
    elif len(amount_parts) == 1:
        amount_payable = amount_parts[0]
    else:
        amount_payable = "$0.00"

    summary_rows.append({
        'Name': data['name'],
        'Personal Email': email,
        'Total Amount Payable': amount_payable
    })

# Write summary to CSV
print(f"Writing summary to {output_file}...")
with open(output_file, 'w', encoding='utf-8', newline='') as f:
    fieldnames = ['Name', 'Personal Email', 'Total Amount Payable']
    writer = csv.DictWriter(f, fieldnames=fieldnames)

    writer.writeheader()
    writer.writerows(summary_rows)

print("\n" + "="*60)
print("SUMMARY COMPLETE!")
print("="*60)
print(f"Unique emails: {len(summary_rows)}")
print(f"Total USD: ${total_usd:,.2f}")
print(f"Total GHS: GHS{total_ghs:,.2f}")
print(f"\nSummary saved to: {output_file}")
print("="*60)
