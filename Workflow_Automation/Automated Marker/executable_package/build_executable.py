"""
Build Script for CVAT Benchmark Tool
Automates the process of building a standalone executable.

Usage:
    python build_executable.py

Requirements:
    - PyInstaller must be installed: pip install pyinstaller
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def check_pyinstaller():
    """Check if PyInstaller is installed."""
    try:
        import PyInstaller
        print(f"✓ PyInstaller found (version {PyInstaller.__version__})")
        return True
    except ImportError:
        print("✗ PyInstaller not found!")
        print("\nPlease install PyInstaller:")
        print("  pip install pyinstaller")
        return False


def check_dependencies():
    """Check if all required dependencies are installed."""
    required = [
        'numpy',
        'cv2',
        'pandas',
        'shapely',
        'scipy',
    ]

    optional = [
        'gspread',
        'google.auth',
    ]

    print("\nChecking dependencies...")

    all_found = True
    for module in required:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError:
            print(f"  ✗ {module} - REQUIRED")
            all_found = False

    for module in optional:
        try:
            __import__(module)
            print(f"  ✓ {module} (optional)")
        except ImportError:
            print(f"  ○ {module} (optional, not found)")

    if not all_found:
        print("\nMissing required dependencies!")
        print("Install them with:")
        print("  pip install -r requirements.txt")
        return False

    return True


def clean_build_folders():
    """Clean previous build artifacts."""
    folders_to_clean = ['build', 'dist']

    print("\nCleaning previous build artifacts...")
    for folder in folders_to_clean:
        if os.path.exists(folder):
            print(f"  Removing {folder}/")
            shutil.rmtree(folder)

    # Remove spec file artifacts
    for file in Path('.').glob('*.spec~'):
        file.unlink()

    print("  ✓ Clean complete")


def build_executable():
    """Build the executable using PyInstaller."""
    print("\n" + "=" * 60)
    print("Building CVAT Benchmark Tool Executable")
    print("=" * 60)

    # Check PyInstaller
    if not check_pyinstaller():
        return False

    # Check dependencies
    if not check_dependencies():
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            return False

    # Clean previous builds
    clean_build_folders()

    # Run PyInstaller
    print("\nBuilding executable with PyInstaller...")
    print("This may take a few minutes...\n")

    try:
        result = subprocess.run(
            ['pyinstaller', 'cvat_benchmark_tool.spec'],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("\n" + "=" * 60)
            print("✓ BUILD SUCCESSFUL!")
            print("=" * 60)
            print("\nExecutable location:")
            print(f"  {os.path.abspath('dist/CVAT_Benchmark_Tool/')}")
            print("\nExecutable file:")

            if sys.platform == 'win32':
                exe_path = 'dist/CVAT_Benchmark_Tool/CVAT_Benchmark_Tool.exe'
                print(f"  {os.path.abspath(exe_path)}")
            else:
                exe_path = 'dist/CVAT_Benchmark_Tool/CVAT_Benchmark_Tool'
                print(f"  {os.path.abspath(exe_path)}")

            print("\nTo distribute:")
            print("  1. Zip the entire 'dist/CVAT_Benchmark_Tool/' folder")
            print("  2. Share the zip file")
            print("  3. Recipients extract and run the executable")
            print("\n" + "=" * 60)
            return True
        else:
            print("\n" + "=" * 60)
            print("✗ BUILD FAILED!")
            print("=" * 60)
            print("\nError output:")
            print(result.stderr)
            return False

    except FileNotFoundError:
        print("\n✗ Error: pyinstaller command not found!")
        print("Make sure PyInstaller is installed and in your PATH")
        return False
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        return False


def main():
    """Main entry point."""
    print("CVAT Benchmark Tool - Build Script")
    print("=" * 60)

    success = build_executable()

    if success:
        print("\nBuild complete! Ready to distribute.")
        sys.exit(0)
    else:
        print("\nBuild failed. Please check errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
