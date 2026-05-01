"""
Tool: Fi Stats Generator
Category: Data Processing
Description: A component of the Fi Stats Generator tool.
"""

#!/usr/bin/env python3
"""
Script to extract and decompile PyInstaller executable
"""
import os
import sys
import subprocess

print("Starting extraction process...")
print(f"Python version: {sys.version}")
print(f"Current directory: {os.getcwd()}")

# Check if Fi_stats.exe exists
if os.path.exists("Fi_stats.exe"):
    print("Fi_stats.exe found!")
    print(f"File size: {os.path.getsize('Fi_stats.exe')} bytes")
else:
    print("ERROR: Fi_stats.exe not found!")
    sys.exit(1)

# Try to download pyinstxtractor if not present
if not os.path.exists("pyinstxtractor.py"):
    print("Downloading pyinstxtractor...")
    try:
        import urllib.request
        urllib.request.urlretrieve(
            'https://raw.githubusercontent.com/extremecoders-re/pyinstxtractor/master/pyinstxtractor.py',
            'pyinstxtractor.py'
        )
        print("Download complete!")
    except Exception as e:
        print(f"Error downloading: {e}")
        sys.exit(1)

# Run pyinstxtractor
print("\nRunning pyinstxtractor...")
try:
    result = subprocess.run(
        [sys.executable, 'pyinstxtractor.py', 'Fi_stats.exe'],
        capture_output=True,
        text=True
    )
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    print("Return code:", result.returncode)
except Exception as e:
    print(f"Error running pyinstxtractor: {e}")

# Check for extracted files
print("\nChecking for extracted files...")
extracted_dir = "Fi_stats.exe_extracted"
if os.path.exists(extracted_dir):
    print(f"Found extracted directory: {extracted_dir}")
    for root, dirs, files in os.walk(extracted_dir):
        for file in files:
            filepath = os.path.join(root, file)
            print(f"  - {filepath}")
else:
    print("No extracted directory found")

print("\nExtraction script complete!")
