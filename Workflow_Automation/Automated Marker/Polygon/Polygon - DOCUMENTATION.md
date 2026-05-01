# CVAT Polygon Benchmark Tool - Complete Documentation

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

The CVAT Polygon Benchmark Tool evaluates polygon annotation quality by comparing predicted polygons against ground truth annotations. It calculates precision, recall, F1-score, IoU, and Dice coefficient metrics for complex shape annotations.

**Use Cases:**
- Instance segmentation quality control (polygon-based)
- Object boundary annotation evaluation
- Irregular shape annotation assessment
- Training data quality for polygon-based models

**Polygon vs Segmentation:**
- **Polygon:** Vector-based (list of points defining boundary)
- **Segmentation:** Raster-based (pixel masks)
- **Advantage:** Polygons are resolution-independent and more compact

---

## Installation & Setup

### Prerequisites
- Python 3.7 or higher
- Required packages

### Installation
```bash
cd "Polygon"
pip install -r ../requirements.txt
```

### Required Packages
- numpy >= 1.24.0
- pandas >= 2.0.0
- shapely >= 2.0.0 (for geometric operations)
- tkinter (usually included with Python)

---

## CVAT Export Instructions

### Step-by-Step Export Process

1. **Log into CVAT** and navigate to your task

2. **Export Benchmark (Ground Truth):**
   - Click on the task
   - Click **"Actions"** → **"Export task dataset"**
   - Select format: **"CVAT for images 1.1"**
   - Click **"Export"**
   - Download the file (you'll get annotations.xml)

3. **Export Submissions:**
   - Repeat for each annotator's task
   - Use the same format: **"CVAT for images 1.1"**

### What You'll Get
An `annotations.xml` file containing polygon coordinates (list of x,y points) in CVAT XML format.

**XML Example:**
```xml
<polygon label="Bird" points="885.21,788.31;887.78,789.78;890.22,791.12;..."/>
```

---

## Folder Structure

```
Polygon/
├── cvat_polygon_benchmark.py     # Main tool
├── DOCUMENTATION.md               # This file
├── Benchmark/
│   └── 19707/                     # Benchmark folder
│       └── annotations.xml        # Ground truth
├── Submissions/
│   ├── 19679/                     # Submission 1
│   │   └── annotations.xml
│   ├── 19680/                     # Submission 2
│   │   └── annotations.xml
│   ├── 19688/                     # Submission 3
│   │   └── annotations.xml
│   └── 19692/                     # Submission 4
│       └── annotations.xml
└── output/                        # Results
    ├── polygon_benchmark_summary.csv
    └── polygon_benchmark_aggregate.csv
```

---

## How to Use

### GUI Method (Recommended)

1. **Run the tool:**
   ```bash
   python cvat_polygon_benchmark.py
   ```

2. **In the GUI:**
   - **Benchmark XML:** Select `Benchmark/19707/annotations.xml`
   - **Submissions Folder:** Select `Submissions/`
   - **Output Folder:** Select `output/`
   - **IoU Threshold:** Adjust (default 0.5 = 50% overlap required)
   - Click **"Run Benchmark Evaluation"**

3. **Monitor Progress:**
   - Progress bar: 0% to 100%
   - Progress label: "Processing 19680/82_chris-sabor-... (3/20)"
   - Log shows detailed messages

---

## Output Files

### 1. polygon_benchmark_summary.csv
- **Format:** One row per image per submission
- **Columns:** Per-image detailed metrics
- **Use:** Identify problematic images, detailed analysis

### 2. polygon_benchmark_aggregate.csv
- **Format:** One row per submission
- **Columns:** Summary statistics
- **Use:** Compare annotators, overall quality

---

## CSV Column Definitions

### Summary CSV (Per-Image Metrics)

#### Basic Information

**`submission_folder`** (Text)
- Name of the submission folder
- Example: `"19679"`, `"19680"`, `"19688"`
- Use: Identifies which annotator's work
- Note: Should uniquely identify each annotator

**`image_name`** (Text)
- Image filename from submission
- Example: `"82_chris-sabor-cE1XGVdaEhc-unsplash"`
- Note: May have different prefix than benchmark

**`benchmark_image_name`** (Text)
- Matching benchmark image filename
- Example: `"9_chris-sabor-cE1XGVdaEhc-unsplash"`
- Use: Verify correct image matching
- Value `"no_match"`: No benchmark found

---

#### Polygon Count Columns

**`num_gt_polygons`** (Integer ≥ 0)
- Number of ground truth polygons in benchmark
- Example: `5` means 5 polygon objects in ground truth
- Use: Understand annotation complexity
- Note: Each polygon represents one object instance

**`num_pred_polygons`** (Integer ≥ 0)
- Number of polygons annotator drew
- Example: `3` means annotator drew 3 polygons
- Compare to `num_gt_polygons`:
  - If `num_pred_polygons < num_gt_polygons`: Annotator missed some objects
  - If `num_pred_polygons > num_gt_polygons`: Annotator drew extra polygons
  - If `num_pred_polygons = num_gt_polygons`: Right count

**`num_matches`** (Integer ≥ 0)
- Number of polygons that successfully matched
- Example: `3` means 3 polygons matched
- Matching criteria:
  1. Same class label (e.g., both "Bird")
  2. IoU ≥ threshold (default 0.5)
- Formula: `num_matches ≤ min(num_gt_polygons, num_pred_polygons)`

---

#### Performance Metrics

**`precision`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all the polygons drawn, what percentage were correct?"
- Formula: `num_matches / num_pred_polygons`
- Range: 0.0 = all wrong, 1.0 = all correct
- Example: `1.0000` = 100% precision (3 matches out of 3 predictions)
- **Interpretation:**
  - **1.0000 (100%):** Perfect - every polygon was correct
  - **0.9000+ (90%+):** Excellent
  - **0.8000-0.9000 (80-90%):** Good
  - **0.6000-0.8000 (60-80%):** Acceptable
  - **< 0.6000 (60%):** Poor

**Lower precision means:**
- Drew polygons that shouldn't exist
- Wrong class labels
- Poor shape match (IoU too low)

**`recall`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all the ground truth polygons, what percentage were found?"
- Formula: `num_matches / num_gt_polygons`
- Range: 0.0 = found nothing, 1.0 = found everything
- Example: `0.6000` = 60% recall (3 matches out of 5 ground truth)
- **Interpretation:**
  - **1.0000 (100%):** Perfect - found every object
  - **0.9000+ (90%+):** Excellent
  - **0.8000-0.9000 (80-90%):** Good
  - **0.6000-0.8000 (60-80%):** Acceptable
  - **< 0.6000 (60%):** Poor

**Lower recall means:**
- Missed many objects
- Drew polygons with poor shape match
- Incomplete annotation

**`f1_score`** (Float: 0.0000 to 1.0000)
- **Question:** "What's the balanced quality score?"
- Formula: `2 × (precision × recall) / (precision + recall)`
- Harmonic mean of precision and recall
- Example: `0.7500` = 75% balanced score
- **Interpretation:**
  - **0.9000+ (90%+):** Excellent
  - **0.8000-0.9000 (80-90%):** Good
  - **0.6000-0.8000 (60-80%):** Acceptable
  - **< 0.6000 (60%):** Poor

**`avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU (Intersection over Union) of matched polygons
- Formula: `mean(IoU for each matched polygon)`
- Measures: How well polygon shapes match
- Example: `0.9571` = 95.71% average shape match
- **Interpretation:**
  - **0.9000+ (90%+):** Excellent shape accuracy
  - **0.7500-0.9000 (75-90%):** Good shape accuracy
  - **0.5000-0.7500 (50-75%):** Acceptable shape accuracy
  - **< 0.5000 (50%):** Poor shape accuracy

**Note:** Only counts MATCHED polygons. Doesn't penalize missed or extra polygons.

**`avg_dice`** (Float: 0.0000 to 1.0000)
- Average Dice coefficient of matched polygons
- Formula: `mean(Dice for each matched polygon)`
- Alternative to IoU, more sensitive to size differences
- Example: `0.9783` = 97.83% average Dice score
- **Interpretation:** Similar to IoU but usually higher values
- **Relationship:** `Dice = (2 × IoU) / (1 + IoU)`

**Why use Dice?**
- More sensitive to false positives/negatives
- Preferred in medical imaging
- Better for small objects

---

#### Error Counts

**`num_false_positives`** (Integer ≥ 0)
- Number of polygons drawn that were WRONG
- Formula: `num_pred_polygons - num_matches`
- Example: `0` means no extra polygons (3 predicted - 3 matched)
- **Causes:**
  - Drew polygon where none exists
  - Wrong class label
  - Shape overlap too small
- **Interpretation:**
  - 0: Perfect precision
  - 1-2: Very good
  - > 2: Poor

**`num_false_negatives`** (Integer ≥ 0)
- Number of ground truth polygons MISSED
- Formula: `num_gt_polygons - num_matches`
- Example: `2` means 2 missed polygons (5 ground truth - 3 matched)
- **Causes:**
  - Didn't see object
  - Forgot to annotate
  - Shape match too poor
- **Interpretation:**
  - 0: Perfect recall
  - 1-2: Very good
  - > 2: Poor

---

#### Status

**`status`** (Text)
- Evaluation status
- Values:
  - `"success"`: Evaluated successfully
  - `"error"`: Evaluation failed
  - `"missing_benchmark"`: No benchmark match
- Use: Filter out failed evaluations

---

#### Per-Class Metrics (Dynamic Columns)

For each class in the data:

**`{ClassName}_avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU for this class
- Example: `Bird_avg_iou = 0.9571` = Bird polygons averaged 95.71% IoU
- Use: See which classes are well-annotated
- Empty: If class not present

**`{ClassName}_avg_dice`** (Float: 0.0000 to 1.0000)
- Average Dice coefficient for this class
- Example: `Bird_avg_dice = 0.9783`
- Use: Alternative metric, especially for small objects

**`{ClassName}_count`** (Integer ≥ 0)
- Number of matched polygons for this class
- Example: `Bird_count = 3`
- Use: Distribution of matches per class

---

### Aggregate CSV (Per-Submission Summary)

**`submission_folder`** (Text)
- Submission identifier
- Example: `"19680"`

**`num_images`** (Integer)
- Total images evaluated
- Example: `5` means 5 images

**`total_gt_polygons`** (Integer)
- Sum of ground truth polygons across ALL images
- Example: `141` total polygons in benchmark

**`total_pred_polygons`** (Integer)
- Sum of predicted polygons across ALL images
- Example: `21` total polygons drawn

**`total_matches`** (Integer)
- Sum of matched polygons across ALL images
- Example: `8` polygons matched

**`avg_precision`** (Float: 0.0000 to 1.0000)
- Average precision across all images
- Example: `0.1231` = 12.31% average precision

**`avg_recall`** (Float: 0.0000 to 1.0000)
- Average recall across all images
- Example: `0.0727` = 7.27% average recall

**`avg_f1_score`** (Float: 0.0000 to 1.0000)
- Average F1-score across all images
- Example: `0.0914` = 9.14% balanced score

**`avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU for all matched polygons
- Example: `0.1510` = 15.10% average shape match

**`avg_dice`** (Float: 0.0000 to 1.0000)
- Average Dice coefficient for all matched polygons
- Example: `0.2623` = 26.23% average Dice

**`total_false_positives`** (Integer)
- Sum of false positives across all images
- Example: `13` extra polygons

**`total_false_negatives`** (Integer)
- Sum of false negatives across all images
- Example: `133` missed polygons

---

## Metrics Explained

### IoU for Polygons

**Calculation:**
1. Convert polygons to geometric shapes (using Shapely)
2. Calculate intersection area
3. Calculate union area
4. IoU = Intersection / Union

**Visual Example:**
```
Ground Truth:        Prediction:          Intersection:        Union:
    ████████            ████████              ████████           ████████████
  ██████████          ██████████            ██████████         ██████████████
  ██████████            ██████                ██████           ██████████████
    ████████              ████                  ████             ████████████

IoU = Intersection Area / Union Area
```

**For Irregular Shapes:**
- Handles concave polygons
- Accounts for holes
- More accurate than bounding box IoU

---

### Dice Coefficient

**Formula:**
```
Dice = (2 × Intersection Area) / (Area_A + Area_B)
```

**Comparison to IoU:**
```
IoU = 0.50 → Dice = 0.67
IoU = 0.75 → Dice = 0.86
IoU = 0.90 → Dice = 0.95
```

**When to use:**
- Small objects (more sensitive)
- Medical imaging (standard metric)
- Unbalanced datasets

---

### Matching Strategy

Two polygons match if:
1. **Same class label** (e.g., both "Bird")
2. **IoU ≥ threshold** (default 0.5)
3. **Greedy matching** - highest IoU matched first

**Example:**
```
Ground Truth:        Predictions:
  GT1 (Bird)          P1 (Bird) - IoU=0.85 with GT1
  GT2 (Bird)          P2 (Bird) - IoU=0.60 with GT2
                      P3 (Bird) - IoU=0.30 with GT1

Matching:
- GT1 ↔ P1 (IoU 0.85 > 0.5) ✓
- GT2 ↔ P2 (IoU 0.60 > 0.5) ✓
- P3 unmatched (IoU 0.30 < 0.5) → False Positive
```

---

## Interpreting Results

### Example Scenarios

#### Scenario 1: Excellent Work
```csv
submission,num_images,avg_precision,avg_recall,avg_f1_score,avg_iou,avg_dice
19688,5,1.0000,1.0000,1.0000,0.9571,0.9783
```

**Analysis:**
- **Precision 100%:** Every polygon correct ✅
- **Recall 100%:** Found every object ✅
- **IoU 95.71%:** Excellent shape accuracy ✅
- **Dice 97.83%:** Excellent by Dice too ✅

**Interpretation:** Gold standard annotation

**Action:** Use as reference quality

---

#### Scenario 2: Poor Performance
```csv
submission,num_images,avg_precision,avg_recall,avg_f1_score,avg_iou,avg_dice
19680,5,0.1231,0.0727,0.0914,0.1510,0.2623
```

**Analysis:**
- **Precision 12.31%:** Most polygons wrong ❌
- **Recall 7.27%:** Missed 93% of objects ❌
- **IoU 15.10%:** Very poor shape match ❌

**Interpretation:** Severe quality issues
- Possibly wrong annotations uploaded
- Didn't understand task
- Incomplete work

**Action:** Review with annotator, likely needs re-training or re-annotation

---

#### Scenario 3: Zero Annotations
```csv
submission,num_images,total_gt_polygons,total_pred_polygons,total_matches
19679,5,141,0,0
```

**Analysis:**
- **0 predicted polygons:** Annotator drew nothing ❌
- **141 ground truth:** Benchmark has 141 polygons

**Interpretation:**
- Annotator didn't complete task
- Wrong export uploaded
- Technical issue

**Action:** Check with annotator

---

### Analysis Workflows

#### 1. Compare Annotators
```python
import pandas as pd

agg = pd.read_csv('polygon_benchmark_aggregate.csv')
print(agg.sort_values('avg_f1_score', ascending=False))
```

#### 2. Find Problem Images
```python
summary = pd.read_csv('polygon_benchmark_summary.csv')
problems = summary[summary['f1_score'] < 0.5]
print(problems[['submission_folder', 'image_name', 'f1_score']])
```

#### 3. Class Performance
```python
summary = pd.read_csv('polygon_benchmark_summary.csv')

# Bird class performance
bird_iou = summary['Bird_avg_iou'].dropna().mean()
print(f"Average Bird IoU: {bird_iou:.4f}")
```

---

## Troubleshooting

### Issue 1: All metrics are zero
**Symptom:** precision=0, recall=0, avg_iou=0

**Possible Causes:**
1. No polygons drawn (check `num_pred_polygons`)
2. Wrong class labels
3. IoU threshold too high
4. Polygon shapes completely different

**Solutions:**
1. Verify polygons were actually drawn
2. Check class names match exactly
3. Lower IoU threshold temporarily to test
4. Visually inspect annotations in CVAT

---

### Issue 2: Low IoU but matched
**Symptom:** Polygons matched (num_matches > 0) but low avg_iou (< 0.6)

**Meaning:** Polygons found but shapes don't match well

**Causes:**
- Rough polygon boundaries
- Too few points in polygon
- Significant shape differences

**Action:** Review annotation guidelines for polygon precision

---

### Issue 3: Self-intersecting polygons
**Symptom:** Error about invalid geometry

**Cause:** Polygon crosses itself (invalid shape)

**Solution:** Tool auto-fixes using `make_valid()`, but may affect IoU

---

### Issue 4: Huge polygons with many points
**Symptom:** Slow evaluation, high memory

**Cause:** Very detailed polygons (1000+ points)

**Solution:** Consider simplifying polygons or use segmentation masks instead

---

## Advanced Features

### Shapely Integration

Tool uses Shapely library for geometric operations:
- Handles complex shapes (concave, holes)
- Automatic invalid polygon repair
- Accurate area calculations
- Robust intersection/union operations

### Polygon Validation

Automatically fixes:
- Self-intersecting polygons
- Invalid geometries
- Clockwise vs counter-clockwise ordering

### UTF-8 Support

Handles special characters in filenames:
- Works with international characters
- Properly encodes XML parsing

---

## Tips and Best Practices

### 1. Polygon Complexity
- **Simple shapes:** 10-20 points sufficient
- **Complex shapes:** 50-100 points
- **Very detailed:** 100+ points (may slow down)

### 2. IoU Threshold Selection
- **Standard:** 0.5 (50% overlap)
- **Strict:** 0.7 (for precise boundaries)
- **Lenient:** 0.3 (for rough shapes)

### 3. When to Use Polygons vs Segmentation
**Use Polygons:**
- Few objects per image
- Need vector format
- Complex but smooth boundaries
- Want compact representation

**Use Segmentation:**
- Many small objects
- Very irregular boundaries
- Pixel-level precision needed
- Already have mask data

---

**Last Updated:** 2025-10-29
**Tool Version:** 1.0
**Compatible CVAT Export:** CVAT for images 1.1
