"""
Tool: Recurring Freelancers analysis
Category: Project Management and HR
Description: A component of the Recurring Freelancers analysis tool.
"""

import pandas as pd

df = pd.read_csv('Recurring Freelancers - NEW SHEET!!!.csv')

print("Column names:")
for i, col in enumerate(df.columns):
    print(f"{i}: '{col}' (repr: {repr(col)})")

print("\n\nFirst 3 rows:")
print(df.head(3))

print("\n\nSample values from row 2:")
for col in df.columns:
    print(f"{col}: {repr(df[col].iloc[1])}")
