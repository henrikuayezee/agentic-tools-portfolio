"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import csv
from collections import defaultdict
from decimal import Decimal
import re

# File paths
new_sheet_file = "20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv"
other_payments_file = "20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv"
summary_file = "20250204_AYA_OPS_Freelancers-Payment_v01 - Summary NEW SHEET!!!.csv"

# Data structure: {email_lower: {name, country, tier, month, usd_total, ghs_total}}
email_data = defaultdict(lambda: {
    'name': '',
    'country': '',
    'tier': '',
    'month': '',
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
        # Remove $ and commas
        value_str = amount_str.replace('$', '').replace(',', '')
        return 'USD', Decimal(value_str)
    elif amount_str.startswith('GHS'):
        # Remove GHS and commas
        value_str = amount_str.replace('GHS', '').replace(',', '')
        return 'GHS', Decimal(value_str)
    else:
        # Try to parse as number (default to USD)
        value_str = amount_str.replace(',', '')
        return 'USD', Decimal(value_str)

def process_csv(filename, name_col, email_col, amount_col, has_country=False, country_col=None,
                has_tier=False, tier_col=None, has_month=False, month_col=None):
    """Process a CSV file and aggregate amounts by email"""
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            email = row.get(email_col, '').strip()
            if not email:
                continue

            email_lower = email.lower()
            amount_str = row.get(amount_col, '').strip()

            # Parse amount
            currency, value = parse_amount(amount_str)

            # Update totals
            if currency == 'USD':
                email_data[email_lower]['usd_total'] += value
            elif currency == 'GHS':
                email_data[email_lower]['ghs_total'] += value

            # Store other info (use first occurrence)
            if not email_data[email_lower]['name']:
                email_data[email_lower]['name'] = row.get(name_col, '').strip()

            if has_country and country_col and not email_data[email_lower]['country']:
                email_data[email_lower]['country'] = row.get(country_col, '').strip()

            if has_tier and tier_col and not email_data[email_lower]['tier']:
                email_data[email_lower]['tier'] = row.get(tier_col, '').strip()

            if has_month and month_col and not email_data[email_lower]['month']:
                email_data[email_lower]['month'] = row.get(month_col, '').strip()

# Process NEW SHEET
print("Processing NEW SHEET...")
process_csv(
    new_sheet_file,
    name_col='Name ',
    email_col='Personal Email',
    amount_col='Amount payable',
    has_country=True,
    country_col='Country',
    has_tier=True,
    tier_col='Tier',
    has_month=True,
    month_col='Month'
)

# Process Other Payments
print("Processing Other Payments...")
process_csv(
    other_payments_file,
    name_col='Name ',
    email_col='Personal Email',
    amount_col='Amount payable',  # Note: lowercase 'p' to match the actual column name
    has_country=True,
    country_col='Country',
    has_tier=True,
    tier_col='Tier',
    has_month=True,
    month_col='Month'
)

# Generate summary
print("Generating summary...")
summary_rows = []

for email_lower, data in sorted(email_data.items()):
    # Format amount payable (combine USD and GHS)
    amount_parts = []

    if data['usd_total'] > 0:
        amount_parts.append(f"${data['usd_total']:.2f}")

    if data['ghs_total'] > 0:
        # Format with commas for thousands
        ghs_str = f"{data['ghs_total']:,.2f}"
        amount_parts.append(f"GHS{ghs_str}")

    # Combine with " + " if both currencies exist
    if len(amount_parts) > 1:
        amount_payable = " + ".join(amount_parts)
    elif len(amount_parts) == 1:
        amount_payable = amount_parts[0]
    else:
        amount_payable = "$0.00"

    summary_rows.append({
        'Name ': data['name'],
        'Personal Email': email_lower,  # Use lowercase for consistency
        'Country': data['country'],
        'Tier': data['tier'],
        'Month': data['month'],
        'Amount Payable': amount_payable
    })

# Write summary to CSV
print(f"Writing summary to {summary_file}...")
with open(summary_file, 'w', encoding='utf-8', newline='') as f:
    fieldnames = ['Name ', 'Personal Email', 'Country', 'Tier', 'Month', 'Amount Payable']
    writer = csv.DictWriter(f, fieldnames=fieldnames)

    writer.writeheader()
    writer.writerows(summary_rows)

print(f"\nSummary complete!")
print(f"Total unique emails: {len(summary_rows)}")
print(f"\nSummary saved to: {summary_file}")
