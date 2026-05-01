# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for CVAT Benchmark Tool - Unified
This builds a standalone executable with all dependencies bundled.

Usage:
    pyinstaller cvat_benchmark_tool.spec

Output:
    dist/CVAT_Benchmark_Tool/  (folder containing executable and dependencies)
"""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Get the current directory
spec_root = os.path.abspath(SPECPATH)

# Analysis - collect all Python files and dependencies
a = Analysis(
    ['unified_benchmark_tool.py'],  # Main entry point
    pathex=[spec_root],
    binaries=[],
    datas=[
        # Include all benchmark tool Python files
        ('cvat_segmentation_benchmark.py', '.'),
        ('cvat_bbox_benchmark.py', '.'),
        ('cvat_polygon_benchmark.py', '.'),
        ('cvat_keypoint_benchmark.py', '.'),
        ('cvat_polyline_benchmark.py', '.'),
        ('workspace_manager.py', '.'),
        ('google_sheets_uploader.py', '.'),

        # Include configuration files
        ('config.json', '.'),

        # Include credentials folder if it exists
        ('credentials', 'credentials') if os.path.exists(os.path.join(spec_root, 'credentials')) else ('config.json', '.'),
    ],
    hiddenimports=[
        # Core dependencies
        'numpy',
        'cv2',
        'pandas',
        'tkinter',
        'shapely',
        'scipy',

        # Google Sheets (optional but include)
        'gspread',
        'google.auth',
        'google.oauth2',

        # Tkinter submodules
        'tkinter.filedialog',
        'tkinter.messagebox',
        'tkinter.ttk',
        'tkinter.scrolledtext',

        # Standard library that sometimes needs explicit import
        'xml.etree.ElementTree',
        'json',
        'pathlib',
        'threading',
        'collections',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude unnecessary modules to reduce size
        'matplotlib',
        'IPython',
        'notebook',
        'PIL',
    ],
    noarchive=False,
)

# PYZ - Python zip archive
pyz = PYZ(a.pure)

# EXE - Main executable
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CVAT_Benchmark_Tool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Set to False for windowed mode (no console), True for debugging
    disable_windowing_in_mac_app=False,
    # icon='icon.ico',  # Uncomment and provide icon file if you have one
)

# COLLECT - Collect all files into distribution folder
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CVAT_Benchmark_Tool',
)

# For macOS: Create .app bundle
# Uncomment the following for macOS distribution
# app = BUNDLE(
#     coll,
#     name='CVAT_Benchmark_Tool.app',
#     icon='icon.icns',
#     bundle_identifier='com.yourcompany.cvatbenchmark',
# )
