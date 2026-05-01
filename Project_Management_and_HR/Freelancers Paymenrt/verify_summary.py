"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

#!/usr/bin/env python
# -*- coding: utf-8 -*-

import csv
import re

summary_file = r'c:\Users\Henry\Desktop\Freelancers Paymenrt\Payment_Summary.csv'

total_usd = 0.0
total_ghs = 0.0
email_count = 0

with open(summary_file, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        email = row['Personal Email'].strip()
        amount = row['Total Amount Payable'].strip()

        if email:
            email_count += 1

        # Parse amounts
        # Handle formats like "$214.41", "GHS143.32", "GHS1,410.21", or "$X.XX + GHSX.XX"
        usd_pattern = r'\$([0-9,]+\.\d+)'
        ghs_pattern = r'GHS([0-9,]+\.\d+)'

        usd_matches = re.findall(usd_pattern, amount)
        ghs_matches = re.findall(ghs_pattern, amount)

        for match in usd_matches:
            total_usd += float(match.replace(',', ''))

        for match in ghs_matches:
            total_ghs += float(match.replace(',', ''))

print('='*60)
print('PAYMENT SUMMARY VERIFICATION')
print('='*60)
print(f'Unique email addresses: {email_count}')
print(f'Total USD: ${total_usd:,.2f}')
print(f'Total GHS: GHS{total_ghs:,.2f}')
print('='*60)
