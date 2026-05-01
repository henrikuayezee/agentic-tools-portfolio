"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import sys

# Redirect stdout to file
sys.stdout = open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\verification_output.txt', 'w', encoding='utf-8')

# Now run the verification script
exec(open(r'c:\Users\Henry\Desktop\Freelancers Paymenrt\full_verification.py', 'r', encoding='utf-8').read())

# Close the file
sys.stdout.close()
