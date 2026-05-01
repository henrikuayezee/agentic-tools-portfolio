# Troubleshooting Guide

## Common Issues and Solutions

### 1. "Module not found: shapely.validation" Error

**Symptoms:**
- Polygon tab shows error: "Module not found: No module named 'shapely.validation'"
- Error message: "Make sure Polygon folder exists with cvat_polygon_benchmark.py"

**Cause:**
- Shapely 2.x moved `make_valid` from `shapely.validation` to main `shapely` module
- Older code tried to import from the old location

**Solution:**
✅ **FIXED** - The polygon tool now handles both shapely 1.x and 2.x automatically

**If you still see this error:**
```bash
pip install --upgrade shapely>=2.0.0
```

---

### 2. Other Tools Not Loading

**Symptoms:**
- Tab shows "Error loading [Tool Name]"
- Red error message in tab area

**Check:**
1. All 5 Python files are in the executable_package folder
2. Dependencies are installed: `pip install -r requirements.txt`
3. No syntax errors in the Python files

**Test Each Tool:**
```bash
cd executable_package
python -c "import cvat_segmentation_benchmark"
python -c "import cvat_bbox_benchmark"
python -c "import cvat_polygon_benchmark"
python -c "import cvat_keypoint_benchmark"
python -c "import cvat_polyline_benchmark"
```

If any fail, the error message will tell you what's missing.

---

### 3. "Workspace not found" on Startup

**Symptoms:**
- Tool asks for workspace every time you run it
- Error about previous workspace not found

**Cause:**
- workspace_config.json missing or corrupted
- Workspace folder was moved or deleted

**Solution:**
1. Delete `workspace_config.json` in executable_package folder
2. Restart the tool
3. Select a new workspace location

---

### 4. Build Executable Fails

**Symptoms:**
- `python build_executable.py` fails
- PyInstaller errors

**Common Causes & Solutions:**

**"PyInstaller not found"**
```bash
pip install pyinstaller
```

**"Module not found" during build**
```bash
pip install -r requirements.txt
```

**"Hidden import errors"**
- Edit `cvat_benchmark_tool.spec`
- Add missing module to `hiddenimports` list

**Build but won't run**
- Check console output for errors
- Make sure entire dist folder is distributed (not just .exe)

---

### 5. Google Sheets Upload Fails

**Symptoms:**
- Tool works but doesn't upload to Google Sheets
- Credentials errors

**Solution:**
1. Check `credentials/service-account-key.json` exists
2. Verify `config.json` has correct sheet URL
3. Make sure service account has edit access to the sheet
4. Check `google_sheets_uploader.py` is in the folder

**Google Sheets is optional** - tools work fine without it!

---

### 6. First Run Setup Issues

**"Setup cancelled. Exiting application"**
- You clicked "No" or cancelled folder selection
- **Solution:** Run again and select a folder

**"Failed to create workspace structure"**
- Check folder permissions
- Make sure you have write access to the selected location
- Try selecting a different folder

---

### 7. Performance Issues

**Tool is slow or freezes**
- Large datasets take time (normal)
- Check available RAM
- Close other applications
- For huge datasets: process in smaller batches

**Progress not updating**
- Progress updates happen per image
- For very large images, may appear frozen temporarily
- Check log window for activity

---

### 8. Executable-Specific Issues

**Antivirus blocking executable**
- Windows Defender may flag PyInstaller executables
- Add exception for CVAT_Benchmark_Tool.exe
- Or run from source instead

**Missing DLL errors (Windows)**
- Install Visual C++ Redistributable
- Download from Microsoft website

**"Failed to execute script" error**
- Try running from command line to see full error
- Rebuild executable with console=True in spec file for debugging

---

## Version Compatibility

### Python Versions
- **Required:** Python 3.7+
- **Tested:** Python 3.9, 3.10, 3.11
- **Recommended:** Python 3.10

### Library Versions
- **numpy:** >= 1.24.0
- **opencv-python:** >= 4.8.0
- **pandas:** >= 2.0.0
- **shapely:** >= 2.0.0 (supports 1.x too)
- **scipy:** >= 1.11.0

### Operating Systems
- **Windows:** Fully tested ✅
- **macOS:** Should work ✅
- **Linux:** Should work ✅

---

## Debug Mode

### Run with More Verbose Output

**From Source:**
```bash
python unified_benchmark_tool.py
# Check terminal for error messages
```

**Test Individual Components:**
```bash
# Test workspace manager
python -c "from workspace_manager import WorkspaceManager; wm = WorkspaceManager(); print('OK')"

# Test each tool
python -c "import cvat_polygon_benchmark; print('Polygon OK')"
```

**Enable Console for Executable:**
Edit `cvat_benchmark_tool.spec`:
```python
console=True,  # Change from False to True
```
Rebuild, and executable will show console window with error messages.

---

## Getting Help

### Before Reporting Issues:
1. ✅ Check this troubleshooting guide
2. ✅ Verify all dependencies installed
3. ✅ Test imports work individually
4. ✅ Check file permissions
5. ✅ Try running from source (not executable)

### Useful Information to Provide:
- Python version: `python --version`
- OS and version
- Full error message
- Steps to reproduce
- Which tool/tab is affected

---

## Quick Fixes Summary

| Problem | Quick Fix |
|---------|-----------|
| Shapely error | Fixed in code (update from source) |
| Tool won't load | Check dependencies installed |
| Workspace issues | Delete workspace_config.json |
| Build fails | Install all requirements first |
| Slow performance | Normal for large datasets |
| Antivirus blocking | Add exception or run from source |

---

**Most issues are solved by:**
```bash
pip install -r requirements.txt
```

**Still stuck?** Try running from source first before building executable.
