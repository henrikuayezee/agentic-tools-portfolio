"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import csv
from collections import defaultdict
import re

def parse_amount(amount_str):
    """Parse amount string and return (currency, value)"""
    amount_str = amount_str.strip().replace(',', '')

    if amount_str.startswith('$'):
        return ('USD', float(amount_str[1:]))
    elif amount_str.startswith('GHS'):
        return ('GHS', float(amount_str[3:]))
    else:
        # Try to parse as number
        try:
            return ('UNKNOWN', float(amount_str))
        except:
            return (None, 0.0)

def process_csv_files():
    # Dictionary to store payment data: email -> {name, usd_total, ghs_total}
    payment_data = defaultdict(lambda: {'name': '', 'usd': 0.0, 'ghs': 0.0})

    csv_files = [
        r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - NEW SHEET!!!.csv',
        r'c:\Users\Henry\Desktop\Freelancers Paymenrt\20250204_AYA_OPS_Freelancers-Payment_v01 - Other Payments -NEW SHEET!!!.csv'
    ]

    for csv_file in csv_files:
        print(f"\nProcessing: {csv_file}")

        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                # Extract fields - note the space after "Name " in the header
                name = row.get('Name ', '').strip()
                email = row.get('Personal Email', '').strip().lower()  # Case-insensitive
                amount_str = row.get('Amount payable', '').strip()

                # Skip empty rows
                if not email or not amount_str:
                    continue

                # Parse the amount
                currency, value = parse_amount(amount_str)

                # Store the name (use first occurrence)
                if not payment_data[email]['name'] and name:
                    payment_data[email]['name'] = name

                # Add to the appropriate currency total
                if currency == 'USD':
                    payment_data[email]['usd'] += value
                elif currency == 'GHS':
                    payment_data[email]['ghs'] += value

                print(f"  {email}: {name} -> {currency} {value}")

    return payment_data

def format_amount(usd, ghs):
    """Format the total amount based on currencies present"""
    parts = []

    if usd > 0:
        parts.append(f"${usd:.2f}")

    if ghs > 0:
        parts.append(f"GHS{ghs:.2f}")

    if parts:
        return " + ".join(parts)
    else:
        return "$0.00"

def create_summary_csv(payment_data, output_file):
    """Create the payment summary CSV file"""

    # Sort by email for consistent output
    sorted_emails = sorted(payment_data.keys())

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)

        # Write header
        writer.writerow(['Name', 'Personal Email', 'Total Amount Payable'])

        # Write data rows
        for email in sorted_emails:
            data = payment_data[email]
            name = data['name']
            usd = data['usd']
            ghs = data['ghs']
            total_formatted = format_amount(usd, ghs)

            writer.writerow([name, email, total_formatted])

    print(f"\nSummary CSV created: {output_file}")

def print_statistics(payment_data):
    """Print statistics about the payment data"""
    unique_emails = len(payment_data)
    total_usd = sum(data['usd'] for data in payment_data.values())
    total_ghs = sum(data['ghs'] for data in payment_data.values())

    print("\n" + "="*60)
    print("PAYMENT SUMMARY STATISTICS")
    print("="*60)
    print(f"Unique email addresses found: {unique_emails}")
    print(f"Total USD amount: ${total_usd:.2f}")
    print(f"Total GHS amount: GHS{total_ghs:.2f}")
    print("="*60)

    return unique_emails, total_usd, total_ghs

def main():
    print("Starting payment processing...")

    # Process the CSV files
    payment_data = process_csv_files()

    # Create the summary CSV
    output_file = r'c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv'
    create_summary_csv(payment_data, output_file)

    # Print statistics
    print_statistics(payment_data)

    print("\nProcessing complete!")

if __name__ == '__main__':
    main()
