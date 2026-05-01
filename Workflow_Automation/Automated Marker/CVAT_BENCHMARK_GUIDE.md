# CVAT Segmentation Benchmark Tool - User Guide

## ✅ Tool is Complete and Ready to Use!

This tool compares annotator submissions against benchmark ground truth using CVAT "Segmentation mask 1.1" format.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Tool
```bash
python cvat_segmentation_benchmark.py
```

---

## 📁 Required Folder Structure

### Benchmark Folder (e.g., "1/")
```
1/                              ← Your benchmark (ground truth)
├── labelmap.txt                ← Class names and colors
├── JPEGImages/
│   └── CVAT/
│       ├── 84_1.jpg           ← Original images
│       └── 84_2.jpg
├── SegmentationClass/          ← WE USE THIS
│   └── CVAT/
│       ├── 84_1.png           ← Color-coded masks
│       └── 84_2.png
└── SegmentationObject/         (Not used)
```

### Submissions Folder Structure
```
submissions/                    ← Parent folder
├── 2/                         ← Annotator 1's submission
│   ├── labelmap.txt
│   ├── JPEGImages/CVAT/
│   └── SegmentationClass/CVAT/
│       ├── 84_1.png
│       └── 84_2.png
├── 3/                         ← Annotator 2's submission
│   └── SegmentationClass/CVAT/
│       ├── 84_1.png
│       └── 84_2.png
└── 4/                         ← Annotator 3's submission
    └── SegmentationClass/CVAT/
```

---

## 🎯 How to Use

### Step 1: Export from CVAT

**For Each Annotator:**
1. Go to CVAT job/task
2. Click "Actions" → "Export task dataset"
3. Select format: **"Segmentation mask 1.1"**
4. Download and extract
5. Save to folder (e.g., `2/`, `3/`, `4/`)

**For Benchmark:**
1. Export expert/ground truth annotations
2. Same format: **"Segmentation mask 1.1"**
3. Save to folder (e.g., `1/`)

### Step 2: Organize Folders

```
project/
├── 1/              ← Benchmark (your folder from export)
└── submissions/    ← Create this folder
    ├── 2/          ← Annotator 1 (their export folder)
    ├── 3/          ← Annotator 2
    └── 4/          ← Annotator 3
```

### Step 3: Run the Tool

1. Launch: `python cvat_segmentation_benchmark.py`
2. **Benchmark Folder**: Browse to `1/`
3. **Submissions Folder**: Browse to `submissions/`
4. **Output Folder**: Choose where to save results
5. Click **"Run Benchmark Evaluation"**

### Step 4: Check Results

Two CSV files will be generated:

**1. benchmark_results_wide.csv** (One row per image)
```csv
submission_folder,image_name,overall_iou,crop_iou,grass_patch_iou,weed1_iou,...
2,84_1.jpg,0.8523,0.9012,0.8234,0.7523,...
2,84_2.jpg,0.9012,0.9401,0.8923,0.8512,...
3,84_1.jpg,0.6234,0.7012,0.5834,0.5123,...
```

**2. benchmark_results_long.csv** (One row per class per image)
```csv
submission_folder,image_name,class_name,iou,dice,overall_iou
2,84_1.jpg,crop,0.9012,0.9234,0.8523
2,84_1.jpg,grass_patch,0.8234,0.8512,0.8523
2,84_1.jpg,weed_type_1,0.7523,0.7812,0.8523
2,84_2.jpg,crop,0.9401,0.9567,0.9012
...
```

---

## 📊 Understanding the Results

### IoU (Intersection over Union)
- **1.0 (100%)** = Perfect match
- **0.9 (90%)** = Excellent
- **0.8 (80%)** = Good
- **0.7 (70%)** = Acceptable
- **<0.6 (<60%)** = Poor

### Overall IoU
- **Average of all classes** present in the benchmark image
- **Excludes background** (focuses on actual annotations)
- Only counts classes that exist in the benchmark

### Example Interpretation

**Annotator 2:**
- Image 84_1.jpg: 85.23% match → Good quality
- Image 84_2.jpg: 90.12% match → Excellent quality
- Average: ~87.7% → **Strong performer**

**Annotator 3:**
- Image 84_1.jpg: 62.34% match → Below average
- Needs review and possible retraining

---

## ⚙️ What the Tool Does

### 1. Loads Benchmark
- Reads `labelmap.txt` to get class names and colors
- Loads color-coded masks from `SegmentationClass/CVAT/`

### 2. Loads Submissions
- For each submission folder (2/, 3/, 4/, etc.)
- Loads their masks for same images

### 3. Compares Pixel-by-Pixel
- Extracts each class by matching RGB colors
- Calculates IoU per class (intersection/union)
- Ignores background class
- Averages across all classes present

### 4. Generates Reports
- Wide format: Easy to read, one row per image
- Long format: Easy to analyze, filter by class

---

## 🎯 Key Features

✅ **Excludes Background** - Focuses on actual annotations
✅ **Per-Class Metrics** - See which classes are problematic
✅ **Color-Based Matching** - Uses CVAT's RGB color coding
✅ **Multiple Submissions** - Evaluate many annotators at once
✅ **Two CSV Formats** - Choose what works for your analysis
✅ **GUI Interface** - No command line needed
✅ **Progress Tracking** - See what's being processed
✅ **Error Handling** - Clear messages if something goes wrong

---

## ❓ Troubleshooting

### "No valid labelmap found"
- **Fix**: Ensure `labelmap.txt` exists in benchmark folder
- Check path: `1/labelmap.txt`

### "Submission masks not found"
- **Fix**: Verify folder structure
- Path should be: `submissions/2/SegmentationClass/CVAT/`

### "No matching benchmark image"
- **Issue**: Submission has image not in benchmark
- **Result**: Skipped, marked as "missing_benchmark" in CSV

### Low IoU scores despite good work
- **Check**: Are annotators using exact same class labels?
- **Check**: Is labelmap.txt identical across all exports?
- **Tip**: Class names are case-sensitive

### Different image sizes
- **Handled automatically**: Tool resizes submission to match benchmark

---

## 🔍 Advanced Usage

### Analyze Results in Excel/Python

**Find low performers:**
```python
import pandas as pd
df = pd.read_csv('benchmark_results_wide.csv')
low_performers = df[df['overall_iou'] < 0.7]
print(low_performers[['submission_folder', 'image_name', 'overall_iou']])
```

**Per-class analysis:**
```python
df = pd.read_csv('benchmark_results_long.csv')
class_avg = df.groupby('class_name')['iou'].mean()
print("Average IoU per class:")
print(class_avg.sort_values())
```

**Compare annotators:**
```python
df = pd.read_csv('benchmark_results_wide.csv')
annotator_avg = df.groupby('submission_folder')['overall_iou'].mean()
print("Average IoU per annotator:")
print(annotator_avg.sort_values(ascending=False))
```

---

## 📋 Checklist Before Running

- [ ] Benchmark exported from CVAT as "Segmentation mask 1.1"
- [ ] All submissions exported in same format
- [ ] Benchmark saved to folder (e.g., `1/`)
- [ ] Submissions organized in parent folder structure
- [ ] `labelmap.txt` exists in benchmark folder
- [ ] Mask files exist in `SegmentationClass/CVAT/` for all
- [ ] Dependencies installed (`pip install -r requirements.txt`)

---

## 🎓 Understanding Your Example

### Your Current Setup:
```
1/                          ← Benchmark
├── labelmap.txt           ← 11 classes defined
│   • crop
│   • grass_patch
│   • red_lettuce
│   • weed_type_! (and 1-5)
│   • type-unknown
│
├── JPEGImages/CVAT/
│   ├── 84_1.jpg          ← 3840x2160px
│   └── 84_2.jpg
│
└── SegmentationClass/CVAT/
    ├── 84_1.png          ← Color-coded mask
    └── 84_2.png
```

**When you run:**
- Tool will evaluate crop, grass_patch, red_lettuce, and all weed types
- Background will be ignored
- Each class IoU calculated separately
- Overall = average of classes present in each image

---

## 🚀 Next Steps

1. **Test with your data**
   - Use folder `1/` as benchmark
   - Create a submission folder with same structure
   - Run evaluation

2. **Set quality standards**
   - Decide minimum acceptable IoU (e.g., 75%)
   - Use this to approve/reject work

3. **Track over time**
   - Save results with dates
   - Monitor annotator improvement

4. **Feedback loop**
   - Share per-class scores with annotators
   - Show which classes need improvement

---

**You're ready to benchmark! Run the tool and see your results.** 🎯
