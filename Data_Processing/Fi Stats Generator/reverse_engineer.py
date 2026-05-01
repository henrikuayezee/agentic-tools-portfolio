"""
Tool: Fi Stats Generator
Category: Data Processing
Description: A component of the Fi Stats Generator tool.
"""

#!/usr/bin/env python3
"""
Complete reverse engineering tool for PyInstaller executables
"""
import os
import sys
import struct
import marshal
import dis
import importlib.util

# Output file for logging
output_log = open("reverse_engineering_log.txt", "w", encoding="utf-8")

def log(message):
    """Write message to both console and log file"""
    print(message)
    output_log.write(message + "\n")
    output_log.flush()

log("=" * 80)
log("PyInstaller Executable Reverse Engineering Tool")
log("=" * 80)

log(f"\nPython version: {sys.version}")
log(f"Current directory: {os.getcwd()}")

# Step 1: Check if executable exists
exe_path = "Fi_stats.exe"
if not os.path.exists(exe_path):
    log(f"ERROR: {exe_path} not found!")
    output_log.close()
    sys.exit(1)

file_size = os.path.getsize(exe_path)
log(f"\n✓ Found {exe_path}")
log(f"  File size: {file_size:,} bytes")

# Step 2: Check for PyInstaller signature
log("\n" + "=" * 80)
log("Step 1: Analyzing executable structure")
log("=" * 80)

try:
    with open(exe_path, 'rb') as f:
        # PyInstaller adds a magic signature at the end
        # Check last 4096 bytes for PyInstaller cookie
        f.seek(max(0, file_size - 4096))
        tail_data = f.read()

        if b'MEI\x0c\x0b\n\r\x0e' in tail_data or b'python' in tail_data.lower():
            log("✓ Detected potential PyInstaller executable")
        else:
            log("⚠ Warning: May not be a PyInstaller executable")

        # Look for Python version info
        f.seek(0)
        header_data = f.read(4096)
        if b'python3' in header_data.lower():
            log("✓ Detected Python 3.x")
        elif b'python2' in header_data.lower():
            log("✓ Detected Python 2.x")

except Exception as e:
    log(f"Error analyzing file: {e}")

# Step 3: Extract using pyinstxtractor
log("\n" + "=" * 80)
log("Step 2: Extracting PyInstaller archive")
log("=" * 80)

# Inline simple PyInstaller extractor
def extract_pyinstaller():
    """Simple PyInstaller extractor"""
    try:
        import struct

        with open(exe_path, 'rb') as f:
            # Find the overlay (PyInstaller archive)
            # Look for the magic signature
            data = f.read()

            # Search for MAGIC pattern
            magic = b'MEI\014\013\012\015\016'
            pos = data.rfind(magic)

            if pos == -1:
                log("✗ Could not find PyInstaller magic signature")
                return False

            log(f"✓ Found PyInstaller signature at offset: {pos}")

            # Parse the cookie
            f.seek(pos + len(magic))
            pkg_len, toc_offset, toc_len, pyvers = struct.unpack('!4I', f.read(16))

            log(f"  Archive length: {pkg_len}")
            log(f"  TOC offset: {toc_offset}")
            log(f"  TOC length: {toc_len}")
            log(f"  Python version: {pyvers}")

            # Create extraction directory
            extract_dir = f"{exe_path}_extracted"
            os.makedirs(extract_dir, exist_ok=True)
            log(f"\n✓ Created extraction directory: {extract_dir}")

            # Extract TOC
            archive_start = pos + len(magic) + 16
            f.seek(archive_start + toc_offset)
            toc_data = f.read(toc_len)

            # Parse TOC entries and extract files
            toc_pos = 0
            extracted_count = 0

            while toc_pos < len(toc_data):
                # Read entry: name_len, compression, data_len, data_offset, name
                entry_len = struct.unpack('!I', toc_data[toc_pos:toc_pos+4])[0]
                toc_pos += 4

                if entry_len == 0:
                    break

                entry_data = toc_data[toc_pos:toc_pos+entry_len]
                toc_pos += entry_len

                # Parse entry
                name_len = entry_data[0]
                name = entry_data[1:1+name_len].decode('utf-8', errors='ignore')

                offset = struct.unpack('!I', entry_data[1+name_len:5+name_len])[0]
                size = struct.unpack('!I', entry_data[5+name_len:9+name_len])[0]

                # Extract file
                f.seek(archive_start + offset)
                file_data = f.read(size)

                # Save to disk
                output_path = os.path.join(extract_dir, name)
                os.makedirs(os.path.dirname(output_path), exist_ok=True)

                with open(output_path, 'wb') as out_f:
                    out_f.write(file_data)

                extracted_count += 1
                log(f"  Extracted: {name} ({size} bytes)")

            log(f"\n✓ Extracted {extracted_count} files")
            return True

    except Exception as e:
        log(f"✗ Extraction failed: {e}")
        import traceback
        log(traceback.format_exc())
        return False

# Try extraction
extracted = extract_pyinstaller()

# Step 4: Look for .pyc files and attempt decompilation
if extracted:
    log("\n" + "=" * 80)
    log("Step 3: Searching for Python bytecode files")
    log("=" * 80)

    extract_dir = f"{exe_path}_extracted"
    pyc_files = []

    for root, dirs, files in os.walk(extract_dir):
        for file in files:
            if file.endswith('.pyc') or file.endswith('.pyo') or 'Fi_stats' in file or 'fi_stats' in file:
                full_path = os.path.join(root, file)
                pyc_files.append(full_path)
                log(f"  Found: {full_path}")

    if pyc_files:
        log(f"\n✓ Found {len(pyc_files)} potential Python files")
        log("\nAttempting to decompile...")

        for pyc_file in pyc_files:
            log(f"\n{'='*80}")
            log(f"Analyzing: {os.path.basename(pyc_file)}")
            log(f"{'='*80}")

            try:
                with open(pyc_file, 'rb') as f:
                    data = f.read()

                    # Try to find and load the code object
                    # PyInstaller may have stripped the .pyc header
                    try:
                        # Try with header
                        f.seek(0)
                        magic = f.read(4)
                        timestamp = f.read(4)
                        size = f.read(4)
                        code_obj = marshal.load(f)
                    except:
                        # Try without header (raw marshal)
                        try:
                            code_obj = marshal.loads(data)
                        except:
                            # Try skipping various header sizes
                            for skip in [0, 8, 12, 16]:
                                try:
                                    code_obj = marshal.loads(data[skip:])
                                    break
                                except:
                                    continue

                    if code_obj:
                        log("\n✓ Successfully loaded code object")
                        log("\nDisassembly:")
                        log("-" * 80)

                        # Save disassembly to separate file
                        dis_file = pyc_file + ".dis.txt"
                        with open(dis_file, 'w') as dis_out:
                            dis.dis(code_obj, file=dis_out)

                        # Also write to log (truncated)
                        import io
                        dis_output = io.StringIO()
                        dis.dis(code_obj, file=dis_output)
                        dis_text = dis_output.getvalue()

                        # Write first 2000 chars to log
                        log(dis_text[:2000])
                        if len(dis_text) > 2000:
                            log(f"\n... (truncated, see {dis_file} for full output)")

                        log(f"\n✓ Full disassembly saved to: {dis_file}")

            except Exception as e:
                log(f"✗ Error processing {pyc_file}: {e}")
                import traceback
                log(traceback.format_exc())
    else:
        log("\n⚠ No .pyc files found")

log("\n" + "=" * 80)
log("Reverse engineering complete!")
log("=" * 80)
log(f"\nResults saved to: {os.path.abspath('reverse_engineering_log.txt')}")

output_log.close()
