# CVAT Segmentation Benchmark Tool - Complete Documentation

## Table of Contents
1. [Overview](#overview)
2. [Installation & Setup](#installation--setup)
3. [CVAT Export Instructions](#cvat-export-instructions)
4. [Folder Structure](#folder-structure)
5. [How to Use](#how-to-use)
6. [Output Files](#output-files)
7. [CSV Column Definitions](#csv-column-definitions)
8. [Metrics Explained](#metrics-explained)
9. [Interpreting Results](#interpreting-results)
10. [Troubleshooting](#troubleshooting)

---

## Overview

The CVAT Segmentation Benchmark Tool evaluates pixel-level segmentation mask quality by comparing annotator submissions against a ground truth benchmark. It calculates IoU (Intersection over Union) and Dice coefficient metrics on a per-class basis.

**Use Cases:**
- Semantic segmentation quality control
- Instance segmentation evaluation
- Annotator performance comparison
- Training data quality assessment

---

## Installation & Setup

### Prerequisites
- Python 3.7 or higher
- Required packages (install via requirements.txt)

### Installation
```bash
cd "Segmentation"
pip install -r ../requirements.txt
```

### Required Packages
- numpy >= 1.24.0
- opencv-python >= 4.8.0
- pandas >= 2.0.0
- tkinter (usually included with Python)

---

## CVAT Export Instructions

### Step-by-Step Export Process

1. **Log into CVAT** and navigate to your task

2. **Export Benchmark (Ground Truth):**
   - Click on the task
   - Click **"Actions"** → **"Export task dataset"**
   - Select format: **"Segmentation mask 1.1"**
   - Click **"Export"**
   - Download the ZIP file
   - Extract the contents

3. **Export Submissions:**
   - Repeat the above process for each annotator's task
   - Use the same format: **"Segmentation mask 1.1"**

### What You'll Get
After extraction, you'll have a folder containing:
```
extracted_folder/
├── SegmentationClass/
│   ├── image1.png          # Segmentation masks
│   ├── image2.png
│   └── ...
├── labelmap.txt            # Color to class mapping (REQUIRED)
├── JPEGImages/             # Original images (optional)
└── ImageSets/              # Image lists (optional)
```

**IMPORTANT:** The `labelmap.txt` file is REQUIRED. It maps colors to class names.

---

## Folder Structure

Organize your files as follows:

```
Segmentation/
├── cvat_segmentation_benchmark.py    # Main tool
├── DOCUMENTATION.md                  # This file
├── Benchmark/
│   └── 1/                            # Benchmark folder (can be any name)
│       ├── SegmentationClass/
│       │   ├── mask1.png
│       │   ├── mask2.png
│       │   └── ...
│       └── labelmap.txt              # REQUIRED!
├── submission/                       # All submissions go here
│   ├── 19360/                        # Submission folder 1
│   │   ├── SegmentationClass/
│   │   │   ├── mask1.png
│   │   │   └── ...
│   │   └── labelmap.txt              # REQUIRED!
│   ├── 19370/                        # Submission folder 2
│   │   ├── SegmentationClass/
│   │   └── labelmap.txt
│   └── ...
└── output/                           # Results saved here
    ├── benchmark_results_wide.csv
    └── benchmark_results_long.csv
```

### Important Notes:
- Each submission must have its own folder inside `submission/`
- Each folder must contain `SegmentationClass/` directory with PNG masks
- Each folder must have a `labelmap.txt` file
- Mask filenames can have different prefixes (e.g., `9_image.png` vs `57_image.png`) - the tool handles this automatically

---

## How to Use

### Method 1: GUI (Recommended)

1. **Run the tool:**
   ```bash
   python cvat_segmentation_benchmark.py
   ```

2. **In the GUI window:**
   - **Benchmark Folder:** Click "Browse" → Select `Benchmark/1/` (the folder containing labelmap.txt)
   - **Submissions Folder:** Click "Browse" → Select `submission/` (parent folder containing all submissions)
   - **Output Folder:** Click "Browse" → Select `output/`
   - Click **"Run Benchmark Evaluation"**

3. **Monitor Progress:**
   - Progress bar shows completion percentage
   - Progress label shows current image being processed (e.g., "Processing 19360/57_image.png (45/150)")
   - Log window shows detailed progress messages

4. **Completion:**
   - Success message appears when done
   - Check `output/` folder for CSV files

### Method 2: Command Line
```python
from cvat_segmentation_benchmark import BenchmarkEvaluator, ReportGenerator

evaluator = BenchmarkEvaluator(
    benchmark_folder="Benchmark/1",
    submissions_folder="submission"
)

results = evaluator.evaluate_all_submissions()

ReportGenerator.generate_wide_format(results, "output/results_wide.csv")
ReportGenerator.generate_long_format(results, "output/results_long.csv")
```

---

## Output Files

The tool generates two CSV files with different formats:

### 1. benchmark_results_wide.csv
- **Format:** One row per image per submission
- **Columns:** submission_folder, image_name, overall_iou, per-class IoU columns
- **Best for:** Detailed per-image analysis, identifying problematic images
- **Size:** Larger file (one row per image)

### 2. benchmark_results_long.csv
- **Format:** One row per class per image per submission
- **Columns:** submission_folder, image_name, class_name, iou, dice, status
- **Best for:** Per-class analysis, pivot tables, statistical analysis
- **Size:** Larger file (one row per class per image)

---

## CSV Column Definitions

### Wide Format (benchmark_results_wide.csv)

#### Basic Columns

**`submission_folder`** (Text)
- Name of the submission folder
- Example: `"19360"`, `"19370"`
- Use: Identifies which annotator's work this is
- Note: Folder name should identify the annotator

**`image_name`** (Text)
- Image filename without extension
- Example: `"57_pexels-akshay-chauhan-uMx6jgmnR2s-unsplash"`
- Use: Identifies which image is being evaluated
- Note: Prefix numbers (e.g., `57_`) may differ between benchmark and submission

**`overall_iou`** (Float: 0.0000 to 1.0000)
- Average IoU across all classes for this image
- Formula: `mean(IoU for each class present in the image)`
- Range: 0.0 = no overlap, 1.0 = perfect match
- Example: `0.8524` = 85.24% average overlap
- **Good:** > 0.80
- **Acceptable:** 0.60 - 0.80
- **Poor:** < 0.60

**`num_classes_evaluated`** (Integer)
- Number of classes present in this image (excluding background)
- Example: `3` means 3 different object classes were found
- Use: Understand image complexity
- Note: Only counts classes in labelmap, ignores background

**`status`** (Text)
- Evaluation status for this image
- Values:
  - `"success"` - Image evaluated successfully
  - `"error"` - Evaluation failed (check error column)
  - `"missing_benchmark"` - No matching benchmark image found
- Use: Filter out failed evaluations
- Action: Investigate any non-"success" statuses

**`error`** (Text, may be empty)
- Error message if evaluation failed
- Example: `"No matching benchmark image"`, `"Failed to load mask: ..."`
- Use: Debug why certain images failed
- Empty for successful evaluations

#### Per-Class IoU Columns

For each class in your labelmap (e.g., "Person", "Car", "Bicycle"):

**`{ClassName}_iou`** (Float: 0.0000 to 1.0000)
- IoU score for this specific class in this image
- Example column names: `Person_iou`, `Car_iou`, `Bicycle_iou`
- Formula: `Intersection pixels / Union pixels` for this class
- Range: 0.0 = no overlap, 1.0 = perfect match
- **Excellent:** > 0.90
- **Good:** 0.80 - 0.90
- **Acceptable:** 0.60 - 0.80
- **Poor:** < 0.60
- Note: Empty if class not present in this image

**Example Wide Format Row:**
```csv
submission_folder,image_name,overall_iou,num_classes_evaluated,status,error,Person_iou,Car_iou,Bicycle_iou
19360,57_image,0.8234,2,success,,0.8756,0.7712,
```
This means:
- Submission from folder 19360
- Image "57_image"
- Overall IoU: 82.34%
- 2 classes evaluated (Person and Car)
- Person class: 87.56% IoU
- Car class: 77.12% IoU
- Bicycle class: not present in this image

---

### Long Format (benchmark_results_long.csv)

**`submission_folder`** (Text)
- Same as wide format
- Identifies the submission

**`image_name`** (Text)
- Same as wide format
- Identifies the image

**`class_name`** (Text)
- Name of the object class being evaluated
- Example: `"Person"`, `"Car"`, `"Bicycle"`
- From: labelmap.txt
- Use: Filter or group by specific classes

**`iou`** (Float: 0.0000 to 1.0000)
- IoU score for this class in this image
- Same calculation as `{ClassName}_iou` in wide format
- Formula: `(Intersection pixels) / (Union pixels)`
- Interpretation:
  - `1.0000` = Perfect match (100% overlap)
  - `0.8000` = Good match (80% overlap)
  - `0.5000` = Moderate match (50% overlap)
  - `0.0000` = No overlap

**`dice`** (Float: 0.0000 to 1.0000)
- Dice coefficient (alternative to IoU)
- Formula: `(2 × Intersection pixels) / (Prediction pixels + Ground truth pixels)`
- Range: 0.0 = no overlap, 1.0 = perfect match
- Note: Dice is more sensitive to size differences than IoU
- Relationship: `Dice = (2 × IoU) / (1 + IoU)`
- Use: Some prefer Dice over IoU (mathematically equivalent)

**`status`** (Text)
- Same as wide format
- Evaluation status

**Example Long Format Rows:**
```csv
submission_folder,image_name,class_name,iou,dice,status
19360,57_image,Person,0.8756,0.9335,success
19360,57_image,Car,0.7712,0.8709,success
19360,58_image,Person,0.9123,0.9543,success
```

---

## Metrics Explained

### IoU (Intersection over Union)

**What it measures:** Pixel-level overlap between predicted and ground truth masks

**Formula:**
```
IoU = (Pixels in both prediction AND ground truth) / (Pixels in prediction OR ground truth)
     = Intersection / Union
```

**Visual Example:**
```
Ground Truth Mask:    Predicted Mask:       Intersection:         Union:
  ████████              ████████              ████████              ████████████
  ████████              ████████              ████████              ████████████
  ████████                ████████              ████                ████████████
  ████████                ████████                                  ████████████

IoU = 8 pixels / 12 pixels = 0.6667 (66.67%)
```

**Interpretation:**
- **1.00 (100%):** Perfect match - every pixel matches exactly
- **0.90 (90%):** Excellent - minor edge differences
- **0.80 (80%):** Good - acceptable quality
- **0.70 (70%):** Acceptable - some discrepancies
- **0.60 (60%):** Poor - significant differences
- **< 0.50 (50%):** Very poor - mostly wrong

**Common in:** Object detection, segmentation challenges (like COCO, Pascal VOC)

---

### Dice Coefficient

**What it measures:** Similar to IoU but more sensitive to small objects

**Formula:**
```
Dice = (2 × Intersection) / (Prediction pixels + Ground truth pixels)
```

**Relationship to IoU:**
```
Dice = (2 × IoU) / (1 + IoU)

If IoU = 0.80, then Dice = (2 × 0.80) / (1 + 0.80) = 0.889
If IoU = 0.50, then Dice = (2 × 0.50) / (1 + 0.50) = 0.667
```

**Why use Dice?**
- More sensitive to size differences
- Penalizes mismatches more heavily
- Preferred in medical imaging
- Mathematically equivalent to F1-score

**Interpretation:** Same scale as IoU but usually higher values

---

### Overall IoU

**What it measures:** Average IoU across all classes in an image

**Formula:**
```
Overall IoU = mean(IoU for each class present)
```

**Example:**
```
Image has 3 classes:
- Person IoU: 0.85
- Car IoU: 0.75
- Bicycle IoU: 0.90

Overall IoU = (0.85 + 0.75 + 0.90) / 3 = 0.8333
```

**Use:** Quick assessment of overall segmentation quality per image

---

## Interpreting Results

### Quality Benchmarks

| Metric | Excellent | Good | Acceptable | Poor | Very Poor |
|--------|-----------|------|------------|------|-----------|
| Overall IoU | > 0.90 | 0.80-0.90 | 0.60-0.80 | 0.50-0.60 | < 0.50 |
| Per-Class IoU | > 0.90 | 0.80-0.90 | 0.60-0.80 | 0.50-0.60 | < 0.50 |
| Dice | > 0.95 | 0.89-0.95 | 0.75-0.89 | 0.67-0.75 | < 0.67 |

### Analysis Workflows

#### 1. Evaluate Overall Submission Quality
```python
import pandas as pd

# Load wide format
df = pd.read_csv('output/benchmark_results_wide.csv')

# Calculate average per submission
summary = df.groupby('submission_folder')['overall_iou'].agg(['mean', 'std', 'min', 'max'])
print(summary)
```

**Example Output:**
```
                  mean       std       min       max
submission_folder
19360            0.8234    0.0523    0.6123    0.9456
19370            0.7512    0.0892    0.5234    0.8923
```

**Interpretation:**
- 19360: Good quality (82.34% avg), consistent (5.23% std)
- 19370: Acceptable quality (75.12% avg), less consistent (8.92% std)

---

#### 2. Identify Problem Images
```python
# Find images with low IoU
problem_images = df[df['overall_iou'] < 0.60]
print(problem_images[['submission_folder', 'image_name', 'overall_iou']])
```

**Use:** Identify which images need re-annotation

---

#### 3. Per-Class Performance Analysis
```python
# Load long format for per-class analysis
df_long = pd.read_csv('output/benchmark_results_long.csv')

# Average IoU per class across all submissions
class_performance = df_long.groupby('class_name')['iou'].agg(['mean', 'std', 'count'])
print(class_performance)
```

**Example Output:**
```
            mean       std  count
class_name
Person     0.8523    0.0623    150
Car        0.7234    0.0892    120
Bicycle    0.6834    0.1123     45
```

**Interpretation:**
- Person: Easy to segment (85.23% avg)
- Car: Moderate difficulty (72.34% avg)
- Bicycle: Challenging (68.34% avg, high variance)

**Action:** Provide additional training for Bicycle class

---

#### 4. Compare Annotators
```python
# Compare submissions
comparison = df.groupby('submission_folder')['overall_iou'].describe()
print(comparison)
```

**Use:** Identify which annotators need retraining

---

### Common Patterns and What They Mean

**Pattern 1: High IoU, Low Variance**
```
overall_iou: mean=0.85, std=0.03
```
- **Meaning:** Consistent, high-quality work
- **Action:** Use as reference quality

**Pattern 2: Low IoU, Low Variance**
```
overall_iou: mean=0.55, std=0.04
```
- **Meaning:** Consistently poor work
- **Action:** Retrain annotator or review guidelines

**Pattern 3: Moderate IoU, High Variance**
```
overall_iou: mean=0.70, std=0.15
```
- **Meaning:** Inconsistent work - good on some images, poor on others
- **Action:** Review problem images, identify patterns

**Pattern 4: Class-Specific Issues**
```
Person IoU: 0.90 (good)
Car IoU: 0.85 (good)
Bicycle IoU: 0.45 (poor)
```
- **Meaning:** Specific class is challenging
- **Action:** Provide class-specific training or clearer guidelines

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: "No valid labelmap found"
**Error Message:**
```
ValueError: No valid labelmap found at Benchmark/1/labelmap.txt
```

**Cause:** labelmap.txt is missing or in wrong location

**Solution:**
1. Ensure labelmap.txt exists in benchmark folder
2. Check file is not empty
3. Verify format (see below)

**Correct labelmap.txt format:**
```
background:0:0:0
Person:192:96:96
Car:32:128:192
Bicycle:0:64:64
```

---

#### Issue 2: "Permission denied" when saving CSV
**Error Message:**
```
PermissionError: [Errno 13] Permission denied: 'output/benchmark_results_wide.csv'
```

**Cause:** CSV file is open in Excel or another program

**Solution:**
1. Close the CSV file
2. Run the tool again

---

#### Issue 3: All IoU scores are 0.0000
**Possible Causes:**
1. **Wrong color values:** Submission uses different colors than labelmap
2. **Image name mismatch:** Benchmark and submission have completely different names
3. **Empty masks:** Masks are all black (background)

**Solutions:**
1. Check labelmap.txt colors match mask colors
2. Verify suffix-based matching (e.g., `9_image.png` should match `57_image.png`)
3. Open a mask in image viewer - should see colored regions

---

#### Issue 4: "Failed to load mask" error
**Error Message:**
```
Failed to load mask: path/to/mask.png
```

**Possible Causes:**
1. **Unicode characters in filename:** e.g., `pexels-jakeline-guimarães-179061410.png`
2. **Corrupted PNG file**
3. **File doesn't exist**

**Solutions:**
1. Tool now handles Unicode - if still failing, try renaming file
2. Re-export from CVAT
3. Verify file exists at expected path

---

#### Issue 5: Missing classes in output
**Symptom:** Some classes from labelmap don't appear in CSV

**Cause:** Classes not present in any evaluated images

**Solution:** This is normal - only classes present in images appear in output

---

#### Issue 6: Status shows "missing_benchmark"
**Symptom:** Many images have status "missing_benchmark"

**Cause:** Image names don't match between benchmark and submission

**Solution:**
1. Check if benchmark image names have different prefix (e.g., `9_` vs `57_`)
2. Tool uses suffix matching - should work automatically
3. If still failing, ensure suffix after first underscore matches

---

## Advanced Features

### Suffix-Based Image Matching

The tool automatically handles different image prefixes:

**Example:**
- Benchmark: `9_pexels-image-12345.png`
- Submission: `57_pexels-image-12345.png`

These will match because suffix `_pexels-image-12345` is the same.

**How it works:**
1. Extracts suffix after first underscore
2. Creates mapping: `_pexels-image-12345` → `9_pexels-image-12345`
3. Matches submission `57_pexels-image-12345` using suffix lookup

---

### UTF-8 Filename Support

Handles special characters in filenames:
- `pexels-jakeline-guimarães-179061410.png` ✅
- `café_photo_été.png` ✅
- `señor_josé_123.png` ✅

**Technical:** Uses `np.fromfile` + `cv2.imdecode` to bypass OpenCV's Unicode limitations on Windows

---

### Progress Tracking

**Determinate Progress Bar:**
- Shows actual percentage (0% to 100%)
- Updates in real-time
- Example: "Processing 19360/57_image.png (45/150)"

**What it shows:**
- `19360` = Current submission folder
- `57_image.png` = Current image
- `(45/150)` = Image 45 out of 150 total

---

## Tips and Best Practices

### 1. Organize Submissions Clearly
Use meaningful folder names:
- ✅ Good: `annotator_john`, `batch_001`, `19360`
- ❌ Bad: `test`, `new`, `folder1`

### 2. Keep Benchmark Consistent
- Don't change benchmark between evaluations
- Version your benchmark (e.g., `Benchmark_v1`, `Benchmark_v2`)

### 3. Document Your Labelmap
Add comments in labelmap.txt:
```
# Background
background:0:0:0
# Objects
Person:192:96:96
Car:32:128:192
```

### 4. Regular Quality Checks
- Run evaluation after every batch
- Track metrics over time
- Identify trends early

### 5. Use Both CSV Formats
- **Wide format:** Quick overview, per-image analysis
- **Long format:** Statistical analysis, pivot tables, per-class deep dive

---

## Support

For issues, questions, or suggestions:
1. Check this documentation
2. Review error messages in the log
3. Verify folder structure matches documentation
4. Check labelmap.txt format

---

**Last Updated:** 2025-10-29
**Tool Version:** 1.0
**Compatible CVAT Export:** Segmentation mask 1.1
