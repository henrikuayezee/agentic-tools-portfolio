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

def sum_file(filename, amount_col):
    """Sum all amounts in a file by currency"""
    usd_total = Decimal('0')
    ghs_total = Decimal('0')

    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            amount_str = row.get(amount_col, '').strip()
            currency, value = parse_amount(amount_str)

            if currency == 'USD':
                usd_total += value
            elif currency == 'GHS':
                ghs_total += value

    return usd_total, ghs_total

def sum_summary_file(filename):
    """Sum amounts in summary file (may have combined amounts like '$10.00 + GHS20.00')"""
    usd_total = Decimal('0')
    ghs_total = Decimal('0')

    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            amount_str = row.get('Amount Payable', '').strip()

            # Split by ' + ' to handle combined amounts
            parts = amount_str.split(' + ')

            for part in parts:
                currency, value = parse_amount(part)
                if currency == 'USD':
                    usd_total += value
                elif currency == 'GHS':
                    ghs_total += value

    return usd_total, ghs_total

# Process files
print("=" * 60)
print("VERIFICATION OF TOTALS")
print("=" * 60)

print("\n1. NEW SHEET:")
new_usd, new_ghs = sum_file(
    "20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv",
    "Amount payable"
)
print(f"   USD: ${new_usd:,.2f}")
print(f"   GHS: GHS{new_ghs:,.2f}")

print("\n2. OTHER PAYMENTS:")
other_usd, other_ghs = sum_file(
    "20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv",
    "Amount payable"
)
print(f"   USD: ${other_usd:,.2f}")
print(f"   GHS: GHS{other_ghs:,.2f}")

print("\n3. SUMMARY:")
summary_usd, summary_ghs = sum_summary_file(
    "20250204_AYA_OPS_Freelancers-Payment_v01 - Summary NEW SHEET!!!.csv"
)
print(f"   USD: ${summary_usd:,.2f}")
print(f"   GHS: GHS{summary_ghs:,.2f}")

print("\n" + "=" * 60)
print("COMPARISON:")
print("=" * 60)

# Calculate expected totals
expected_usd = new_usd + other_usd
expected_ghs = new_ghs + other_ghs

print(f"\nExpected (NEW SHEET + OTHER PAYMENTS):")
print(f"   USD: ${expected_usd:,.2f}")
print(f"   GHS: GHS{expected_ghs:,.2f}")

print(f"\nActual (SUMMARY):")
print(f"   USD: ${summary_usd:,.2f}")
print(f"   GHS: GHS{summary_ghs:,.2f}")

print(f"\nDifference:")
usd_diff = summary_usd - expected_usd
ghs_diff = summary_ghs - expected_ghs
print(f"   USD: ${usd_diff:,.2f} {'✓ MATCH' if usd_diff == 0 else '✗ MISMATCH'}")
print(f"   GHS: GHS{ghs_diff:,.2f} {'✓ MATCH' if ghs_diff == 0 else '✗ MISMATCH'}")

print("\n" + "=" * 60)
