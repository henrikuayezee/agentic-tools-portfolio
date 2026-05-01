"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

#!/usr/bin/env python
# -*- coding: utf-8 -*-

import csv
from collections import defaultdict

# Files to process
file1 = r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv'
file2 = r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv'
output_file = r'c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv'

# Data structure: email -> {name, usd_total, ghs_total}
payments = {}

def parse_amount(amount_str):
    """Parse amount and return (currency, value)"""
    amount_str = amount_str.strip().replace(',', '')

    if amount_str.startswith('$'):
        return 'USD', float(amount_str[1:])
    elif amount_str.startswith('GHS'):
        return 'GHS', float(amount_str[3:])
    return None, 0.0

# Process both files
for filepath in [file1, file2]:
    print(f'Processing: {filepath}')
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get('Name ', '').strip()
                email = row.get('Personal Email', '').strip().lower()
                amount_str = row.get('Amount payable', '').strip()

                if not email or not amount_str:
                    continue

                currency, value = parse_amount(amount_str)

                # Initialize email entry if needed
                if email not in payments:
                    payments[email] = {'name': name, 'usd': 0.0, 'ghs': 0.0}

                # Use first occurrence of name
                if not payments[email]['name']:
                    payments[email]['name'] = name

                # Add to totals
                if currency == 'USD':
                    payments[email]['usd'] += value
                elif currency == 'GHS':
                    payments[email]['ghs'] += value
    except Exception as e:
        print(f'Error processing {filepath}: {e}')

# Create summary CSV
print(f'\nCreating summary: {output_file}')
with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['Name', 'Personal Email', 'Total Amount Payable'])

    # Sort by email
    for email in sorted(payments.keys()):
        data = payments[email]
        name = data['name']
        usd = data['usd']
        ghs = data['ghs']

        # Format amount
        parts = []
        if usd > 0:
            parts.append(f'${usd:.2f}')
        if ghs > 0:
            parts.append(f'GHS{ghs:.2f}')

        total = ' + '.join(parts) if parts else '$0.00'

        writer.writerow([name, email, total])

# Calculate statistics
unique_count = len(payments)
total_usd = sum(p['usd'] for p in payments.values())
total_ghs = sum(p['ghs'] for p in payments.values())

print('\n' + '='*60)
print('PAYMENT SUMMARY STATISTICS')
print('='*60)
print(f'Unique email addresses: {unique_count}')
print(f'Total USD: ${total_usd:.2f}')
print(f'Total GHS: GHS{total_ghs:.2f}')
print('='*60)
print(f'\nSummary saved to: {output_file}')
