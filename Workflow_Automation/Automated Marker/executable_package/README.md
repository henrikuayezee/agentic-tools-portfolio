# CVAT Benchmark Tool - Unified Edition

**All-in-one tool for evaluating CVAT annotation quality across all annotation types**

## What's This?

A single application with 5 built-in benchmark tools:
- 🎨 **Segmentation** - Pixel-level masks (IoU, Dice)
- 📦 **Bounding Box** - Object detection boxes (IoU, mAP)
- 🔷 **Polygon** - Shape boundaries (IoU, Boundary F1)
- 🎯 **Keypoint** - Pose/skeleton points (OKS, PCK)
- 📈 **Polyline** - Lines/paths (Distance, Hausdorff)

## Quick Start (3 Steps)

### Option A: Run from Source (Recommended for Development)

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the tool:**
   ```bash
   python unified_benchmark_tool.py
   ```

3. **First-run setup:**
   - Select a folder where all benchmark data will be stored
   - The tool will automatically create the folder structure
   - Start using the tool!

### Option B: Build Executable (For Distribution)

1. **Install PyInstaller:**
   ```bash
   pip install pyinstaller
   ```

2. **Build the executable:**
   ```bash
   python build_executable.py
   ```
   Or manually:
   ```bash
   pyinstaller cvat_benchmark_tool.spec
   ```

3. **Find your executable:**
   - Windows: `dist/CVAT_Benchmark_Tool.exe`
   - macOS/Linux: `dist/CVAT_Benchmark_Tool`

4. **Share the entire `dist/` folder** with your team!

## How It Works

### First Time You Run:

1. Tool asks you to select a **workspace folder**
2. Tool automatically creates this structure:
   ```
   [Your Workspace]/
   ├── Segmentation/
   │   ├── Benchmark/      ← Put ground truth here
   │   ├── Submissions/    ← Put annotator work here (in subfolders 2/, 3/, etc.)
   │   └── output/         ← Results appear here
   ├── Bounding Box/
   │   ├── Benchmark/
   │   ├── Submissions/
   │   └── output/
   ├── Polygon/
   │   └── ... (same structure)
   ├── Keypoint/
   │   └── ...
   └── Polyline/
       └── ...
   ```
3. Tool remembers this location - you never need to select folders again!

### Every Time After:

1. Open the tool
2. Click the tab for your annotation type
3. All paths are already set - just click "Run Benchmark"!
4. Results appear in the `output/` folder

## Features

✅ **One-Time Setup** - Select workspace once, never worry about paths again
✅ **Auto-Folder Creation** - Tool creates all necessary folders automatically
✅ **Tabbed Interface** - Switch between annotation types with one click
✅ **Path Memory** - Remembers your workspace between sessions
✅ **Clean Organization** - Everything in one place, neatly organized
✅ **Easy Sharing** - Build executable and share with non-technical users
✅ **Menu Options** - Change workspace, reset config, view help

## File Structure

```
executable_package/
├── unified_benchmark_tool.py          # Main application
├── workspace_manager.py               # Handles first-run setup
├── cvat_segmentation_benchmark.py     # Segmentation tool
├── cvat_bbox_benchmark.py             # Bounding box tool
├── cvat_polygon_benchmark.py          # Polygon tool
├── cvat_keypoint_benchmark.py         # Keypoint tool
├── cvat_polyline_benchmark.py         # Polyline tool
├── google_sheets_uploader.py          # (Optional) Upload results to Sheets
├── config.json                        # Google Sheets config
├── credentials/                       # (Optional) Google service account
├── requirements.txt                   # Python dependencies
├── build_executable.py                # Build script
└── cvat_benchmark_tool.spec           # PyInstaller config
```

## Using Each Tool

### 1. Segmentation
- Export benchmark as "Segmentation mask 1.1" format
- Place in `Segmentation/Benchmark/`
- Place submissions in `Segmentation/Submissions/2/`, `Submissions/3/`, etc.
- Click "Run Benchmark Evaluation"

### 2. Bounding Box
- Export benchmark with annotations.xml
- Place in `Bounding Box/Benchmark/`
- Place submissions in `Bounding Box/Submissions/2/`, etc.
- Click "Run Benchmark Evaluation"

### 3. Polygon
- Same as Bounding Box (uses CVAT XML format)

### 4. Keypoint
- Same as Bounding Box (uses CVAT XML format)
- Supports two-pass matching for improved accuracy

### 5. Polyline
- Same as Bounding Box (uses CVAT XML format)

## Menu Options

### File Menu
- **Open Workspace Folder** - Browse your workspace in file explorer
- **Exit** - Close the application

### Settings Menu
- **Change Workspace...** - Select a different workspace location
- **Reset Workspace Configuration** - Clear config and start fresh

### Help Menu
- **About** - Version and tool information
- **Workspace Structure** - View folder organization help

## Configuration

### Workspace Config
The tool saves its configuration in `workspace_config.json`:
```json
{
  "workspace_root": "C:/Users/YourName/CVAT_Benchmarks",
  "created_folders": [ ... ]
}
```

**To reset:** Use Settings > Reset Workspace Configuration

### Google Sheets (Optional)
If you want to auto-upload results to Google Sheets:
1. Set up a Google service account
2. Place credentials in `credentials/service-account-key.json`
3. Edit `config.json` with your sheet URL
4. Tools will automatically upload when enabled

## Building Executable

### Windows:
```bash
python build_executable.py
```
Creates: `dist/CVAT_Benchmark_Tool.exe` (single folder distribution)

### Distribution:
1. Zip the entire `dist/CVAT_Benchmark_Tool/` folder
2. Share the zip file
3. Recipients extract and run the .exe file
4. No Python installation needed!

### Customizing the Build:
Edit `cvat_benchmark_tool.spec` to:
- Change executable name
- Add/remove files
- Modify icon
- Adjust build options

## Troubleshooting

### "Module not found" errors
- Make sure all 5 benchmark .py files are in the same folder
- When building executable, ensure all files are included in spec file

### "Workspace not found"
- Use Settings > Change Workspace to select a new location
- Or delete `workspace_config.json` to trigger first-run setup

### Tool won't load in tab
- Check that the corresponding .py file exists
- Verify Python dependencies are installed
- Look for error messages in the error tab

### Executable won't run
- Make sure entire dist folder is distributed (not just .exe)
- On Windows: Antivirus might block - add exception if needed
- Try running from command line to see error messages

## System Requirements

- **Python:** 3.7 or higher
- **OS:** Windows, macOS, or Linux
- **RAM:** 4GB minimum (8GB recommended for large datasets)
- **Storage:** Varies by dataset size

## Dependencies

All automatically installed with `pip install -r requirements.txt`:
- numpy - Numerical computing
- opencv-python - Image processing
- pandas - Data analysis
- shapely - Geometric operations
- scipy - Scientific computing
- gspread - Google Sheets (optional)
- google-auth - Google auth (optional)
- pyinstaller - Executable building (optional)

## Support

### For Questions:
1. Check the workspace structure (Help > Workspace Structure)
2. Review individual tool documentation in their folders
3. Check error messages in the log window

### For Issues:
- Verify file formats match CVAT export formats
- Ensure folder structure is correct
- Check that all dependencies are installed

## Version History

**v2.0** (Current)
- Unified interface with tabbed design
- Automatic workspace management
- One-time folder selection
- Menu bar with settings
- Executable build support

**v1.0**
- Individual tools in separate folders

## License

[Your License Here]

---

**Ready to use!** Just run the tool and follow the first-run setup wizard.
