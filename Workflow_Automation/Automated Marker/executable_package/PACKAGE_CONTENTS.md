# Executable Package Contents

## Overview
This folder contains everything needed to run or build the CVAT Benchmark Tool as a standalone executable.

## Files Included

### Main Application Files
- **unified_benchmark_tool.py** - Main application entry point
- **workspace_manager.py** - Handles first-run setup and workspace configuration

### Benchmark Tool Modules (5 tools)
- **cvat_segmentation_benchmark.py** - Segmentation evaluation
- **cvat_bbox_benchmark.py** - Bounding box evaluation
- **cvat_polygon_benchmark.py** - Polygon evaluation
- **cvat_keypoint_benchmark.py** - Keypoint evaluation
- **cvat_polyline_benchmark.py** - Polyline evaluation

### Supporting Files
- **google_sheets_uploader.py** - Optional Google Sheets integration
- **config.json** - Configuration for Google Sheets
- **credentials/** - Folder for Google service account credentials (optional)

### Build & Documentation
- **build_executable.py** - Automated build script
- **cvat_benchmark_tool.spec** - PyInstaller configuration
- **requirements.txt** - Python dependencies
- **README.md** - Complete documentation
- **QUICK_START.txt** - Quick reference guide
- **PACKAGE_CONTENTS.md** - This file

## How to Use

### For Users (Running the Tool)
```bash
# Install dependencies
pip install -r requirements.txt

# Run the tool
python unified_benchmark_tool.py
```

### For Developers (Building Executable)
```bash
# Install PyInstaller
pip install pyinstaller

# Build executable
python build_executable.py

# Output will be in: dist/CVAT_Benchmark_Tool/
```

### For Distribution
1. Build the executable (see above)
2. Zip the entire `dist/CVAT_Benchmark_Tool/` folder
3. Share with users - no Python installation required!

## Key Features

### 1. One-Time Workspace Setup
- First run: Select one folder
- Tool creates all necessary subfolders automatically
- Never select folders again!

### 2. Auto-Path Management
- All paths remembered in `workspace_config.json`
- Each tool knows where its data is
- No manual path selection needed

### 3. Unified Interface
- 5 tools in one application
- Tab-based navigation
- Consistent user experience

### 4. Easy Distribution
- Build once, share anywhere
- Standalone executable (no Python needed)
- Complete folder structure auto-created

## File Sizes (Approximate)

| File | Size |
|------|------|
| cvat_keypoint_benchmark.py | 47 KB |
| cvat_polyline_benchmark.py | 39 KB |
| cvat_bbox_benchmark.py | 35 KB |
| cvat_polygon_benchmark.py | 34 KB |
| cvat_segmentation_benchmark.py | 32 KB |
| google_sheets_uploader.py | 12 KB |
| unified_benchmark_tool.py | 10 KB |
| workspace_manager.py | 7 KB |
| README.md | 8 KB |
| build_executable.py | 5 KB |
| cvat_benchmark_tool.spec | 3 KB |
| QUICK_START.txt | 3 KB |

**Total Source Size:** ~250 KB
**Executable Size:** ~200-300 MB (with all dependencies)

## Dependencies

Required for all tools:
- numpy >= 1.24.0
- opencv-python >= 4.8.0
- pandas >= 2.0.0

Required for specific tools:
- shapely >= 2.0.0 (Polygon, Polyline)
- scipy >= 1.11.0 (Keypoint, Polyline)

Optional:
- gspread >= 5.12.0 (Google Sheets)
- google-auth >= 2.0.0 (Google Sheets)

Build-only:
- pyinstaller >= 5.13.0

## Configuration Files

### workspace_config.json
Auto-created on first run. Contains:
```json
{
  "workspace_root": "C:/path/to/workspace",
  "created_folders": [...]
}
```

**To reset:** Delete this file or use Settings > Reset Workspace

### config.json
Google Sheets configuration (optional):
```json
{
  "google_sheets": {
    "enabled": true,
    "sheet_url": "...",
    "credentials_path": "credentials/service-account-key.json",
    "tab_names": {...}
  }
}
```

## Folder Structure Created by Tool

When you run the tool for the first time and select a workspace:

```
[Your Workspace]/
├── Segmentation/
│   ├── Benchmark/      # Place ground truth here
│   ├── Submissions/    # Place submissions in 2/, 3/, 4/ subfolders
│   └── output/         # Results appear here
├── Bounding Box/
│   ├── Benchmark/
│   ├── Submissions/
│   └── output/
├── Polygon/
│   ├── Benchmark/
│   ├── Submissions/
│   └── output/
├── Keypoint/
│   ├── Benchmark/
│   ├── Submissions/
│   └── output/
└── Polyline/
    ├── Benchmark/
    ├── Submissions/
    └── output/
```

Total: 15 folders (5 types × 3 folders each)

## Distribution Checklist

When sharing with others:

- [ ] Build executable: `python build_executable.py`
- [ ] Test executable works on your machine
- [ ] Zip entire `dist/CVAT_Benchmark_Tool/` folder
- [ ] Include quick start instructions
- [ ] Test on target machine (if possible)
- [ ] Provide Google Sheets credentials (if using that feature)

## Platform Support

- **Windows:** Fully tested, .exe executable
- **macOS:** Should work, requires code signing for distribution
- **Linux:** Should work, executable without extension

## Notes

1. **Credentials:** The `credentials/` folder is included but may be empty. Users need to add their own Google service account key if using Sheets integration.

2. **First Run:** Users will see a setup wizard asking for workspace location. This is expected and only happens once.

3. **Path Handling:** All paths use forward slashes internally, converted automatically for Windows.

4. **Updates:** To update the tool, rebuild the executable and redistribute.

## Version Info

- **Tool Version:** 2.0
- **Package Date:** 2025-10-31
- **Python Version:** 3.7+ required
- **Build System:** PyInstaller 5.13.0+

---

**Ready to distribute!** Just build, zip, and share.
