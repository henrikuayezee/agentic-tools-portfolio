"""
Tool: Bulk Email Tool
Category: Workflow Automation
Description: A component of the Bulk Email Tool tool.
"""

import csv
import re

# Email validation regex pattern
email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

input_file = 'sample_recipients.csv'
output_file = 'sample_recipients.csv'
backup_file = 'sample_recipients_backup.csv'

valid_rows = []
invalid_rows = []
duplicate_rows = []
seen_emails = set()

# Read and validate
with open(input_file, 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    valid_rows.append(header)

    for row in reader:
        if len(row) >= 2:
            name = row[0]
            email = row[1].strip().lower()  # Convert to lowercase for comparison

            # Check if email is valid
            if not re.match(email_pattern, email):
                invalid_rows.append(row)
            # Check for duplicates
            elif email in seen_emails:
                duplicate_rows.append(row)
            else:
                seen_emails.add(email)
                valid_rows.append(row)

# Backup original
with open(backup_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(valid_rows + invalid_rows)

# Write cleaned data back to original file
with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(valid_rows)

print(f'✓ CSV cleaned successfully!')
print(f'Total rows processed: {len(valid_rows) + len(invalid_rows) + len(duplicate_rows) - 1}')
print(f'Valid emails kept: {len(valid_rows) - 1}')
print(f'Invalid emails removed: {len(invalid_rows)}')
print(f'Duplicate emails removed: {len(duplicate_rows)}')

if invalid_rows:
    print(f'\nInvalid entries removed:')
    for i, row in enumerate(invalid_rows[:10], 1):
        if len(row) >= 2:
            print(f'  {i}. {row[0]}: {row[1]}')
    if len(invalid_rows) > 10:
        print(f'  ... and {len(invalid_rows) - 10} more')

if duplicate_rows:
    print(f'\nDuplicate entries removed:')
    for i, row in enumerate(duplicate_rows[:10], 1):
        if len(row) >= 2:
            print(f'  {i}. {row[0]}: {row[1]}')
    if len(duplicate_rows) > 10:
        print(f'  ... and {len(duplicate_rows) - 10} more')

print(f'\n✓ Backup saved to: {backup_file}')
print(f'✓ Cleaned file: {output_file}')
