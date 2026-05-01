"""
Tool: Fi Stats Generator
Category: Data Processing
Description: A component of the Fi Stats Generator tool.
"""

import sys
import os

print("Simple PyInstaller Extractor", file=sys.stderr)
print(f"Python: {sys.version}", file=sys.stderr)

exe = "Fi_stats.exe"
print(f"Checking {exe}...", file=sys.stderr)

if os.path.exists(exe):
    size = os.path.getsize(exe)
    print(f"File size: {size} bytes", file=sys.stderr)

    with open(exe, 'rb') as f:
        # Read start and end
        header = f.read(100)
        print(f"First bytes: {header[:50].hex()}", file=sys.stderr)

        f.seek(-100, 2)
        tail = f.read()
        print(f"Last bytes: {tail[-50:].hex()}", file=sys.stderr)

        # Look for PyInstaller marker
        f.seek(0)
        data = f.read()

        if b'PYZ' in data:
            print("Found PYZ marker - this is likely PyInstaller", file=sys.stderr)

        if b'python' in data.lower()[:10000]:
            print("Found 'python' in header", file=sys.stderr)

    print("Done!", file=sys.stderr)
else:
    print(f"ERROR: {exe} not found", file=sys.stderr)
