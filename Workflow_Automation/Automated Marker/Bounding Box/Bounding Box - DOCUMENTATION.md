# CVAT Bounding Box Benchmark Tool - Complete Documentation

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

The CVAT Bounding Box Benchmark Tool evaluates object detection quality by comparing predicted bounding boxes against ground truth annotations. It calculates precision, recall, F1-score, and IoU metrics on a per-class basis.

**Use Cases:**
- Object detection quality control
- Annotator performance comparison
- Detection model evaluation
- Training data quality assessment

---

## Installation & Setup

### Prerequisites
- Python 3.7 or higher
- Required packages

### Installation
```bash
cd "Bounding Box"
pip install -r ../requirements.txt
```

### Required Packages
- numpy >= 1.24.0
- pandas >= 2.0.0
- opencv-python >= 4.8.0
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
An `annotations.xml` file containing bounding box coordinates in CVAT XML format.

---

## Folder Structure

```
Bounding Box/
├── cvat_bbox_benchmark.py        # Main tool
├── DOCUMENTATION.md               # This file
├── Benchmark/
│   └── 19907/                     # Benchmark folder
│       └── annotations.xml        # Ground truth
├── Submissions/
│   ├── 19881/                     # Submission 1
│   │   └── annotations.xml
│   ├── 19890/                     # Submission 2
│   │   └── annotations.xml
│   └── 19894/                     # Submission 3
│       └── annotations.xml
└── output/                        # Results
    ├── bbox_benchmark_summary.csv
    └── bbox_benchmark_aggregate.csv
```

---

## How to Use

### GUI Method (Recommended)

1. **Run the tool:**
   ```bash
   python cvat_bbox_benchmark.py
   ```

2. **In the GUI:**
   - **Benchmark XML:** Select `Benchmark/19907/annotations.xml`
   - **Submissions Folder:** Select `Submissions/`
   - **Output Folder:** Select `output/`
   - **IoU Threshold:** Adjust (default 0.5 = 50% overlap required)
   - Click **"Run Benchmark Evaluation"**

3. **Monitor Progress:**
   - Progress bar: 0% to 100%
   - Progress label: "Processing 19881/76_image.jpg (45/150)"
   - Log shows detailed messages

---

## Output Files

### 1. bbox_benchmark_summary.csv
- **Format:** One row per image per submission
- **Columns:** Per-image detailed metrics
- **Use:** Identify problematic images, per-image analysis

### 2. bbox_benchmark_aggregate.csv
- **Format:** One row per submission
- **Columns:** Summary statistics
- **Use:** Compare annotators, overall quality assessment

---

## CSV Column Definitions

### Summary CSV (Per-Image Metrics)

#### Basic Information

**`submission_folder`** (Text)
- Name of the submission folder
- Example: `"19881"`, `"19890"`, `"19894"`
- Use: Identifies which annotator's work
- Note: Should be unique identifier for each annotator

**`image_name`** (Text)
- Image filename from submission
- Example: `"76_akshay-chauhan-uMx6jgmnR2s-unsplash"`
- Note: May have different prefix than benchmark (e.g., `76_` vs `9_`)

**`benchmark_image_name`** (Text)
- Matching benchmark image filename
- Example: `"9_akshay-chauhan-uMx6jgmnR2s-unsplash"`
- Use: Verify correct image matching
- Value `"no_match"`: No benchmark image found for this submission

---

#### Box Count Columns

**`num_gt_boxes`** (Integer ≥ 0)
- Number of ground truth boxes in benchmark
- Example: `22` means 22 objects in ground truth
- Use: Understand image complexity
- Note: Counts ALL boxes across all classes

**`num_pred_boxes`** (Integer ≥ 0)
- Number of boxes annotator drew
- Example: `8` means annotator drew 8 boxes
- Compare to `num_gt_boxes`:
  - If `num_pred_boxes < num_gt_boxes`: Annotator missed some objects
  - If `num_pred_boxes > num_gt_boxes`: Annotator drew extra boxes
  - If `num_pred_boxes = num_gt_boxes`: Right count (but may not be correct boxes)

**`num_matches`** (Integer ≥ 0)
- Number of boxes that successfully matched
- Example: `7` means 7 boxes matched between prediction and ground truth
- Matching criteria:
  1. Same class label (e.g., both "Person")
  2. IoU ≥ threshold (default 0.5)
- Formula: `num_matches ≤ min(num_gt_boxes, num_pred_boxes)`

---

#### Performance Metrics

**`precision`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all the boxes the annotator drew, what percentage were correct?"
- Formula: `num_matches / num_pred_boxes`
- Range: 0.0 = all wrong, 1.0 = all correct
- Example: `0.8750` = 87.5% of predicted boxes were correct (7 matches out of 8 predictions)
- **Interpretation:**
  - **1.0000 (100%):** Perfect - every box drawn was correct
  - **0.9000+ (90%+):** Excellent - very few false positives
  - **0.8000-0.9000 (80-90%):** Good - acceptable false positive rate
  - **0.6000-0.8000 (60-80%):** Moderate - some extra boxes drawn
  - **< 0.6000 (60%):** Poor - many false positives

**What affects precision:**
- **Lower precision means:**
  - Annotator drew boxes that shouldn't be there
  - Used wrong class labels
  - Drew boxes that overlap too little with ground truth

**`recall`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all the correct boxes, what percentage did the annotator find?"
- Formula: `num_matches / num_gt_boxes`
- Range: 0.0 = found nothing, 1.0 = found everything
- Example: `0.3182` = 31.82% of ground truth boxes were found (7 matches out of 22 ground truth)
- **Interpretation:**
  - **1.0000 (100%):** Perfect - found every object
  - **0.9000+ (90%+):** Excellent - very few misses
  - **0.8000-0.9000 (80-90%):** Good - acceptable miss rate
  - **0.6000-0.8000 (60-80%):** Moderate - missed some objects
  - **< 0.6000 (60%):** Poor - missed many objects

**What affects recall:**
- **Lower recall means:**
  - Annotator missed many objects
  - Didn't see some objects
  - Drew boxes with too little overlap

**`f1_score`** (Float: 0.0000 to 1.0000)
- **Question:** "What's the overall balance between precision and recall?"
- Formula: `2 × (precision × recall) / (precision + recall)`
- Harmonic mean of precision and recall
- Example: `0.4667` = 46.67% balanced score
- **Interpretation:**
  - **0.9000+ (90%+):** Excellent overall performance
  - **0.8000-0.9000 (80-90%):** Good performance
  - **0.6000-0.8000 (60-80%):** Acceptable performance
  - **< 0.6000 (60%):** Poor performance

**Why F1 is useful:**
- Balances precision and recall
- Single metric for overall quality
- Example scenarios:
  - **High precision (0.95), Low recall (0.40), F1 (0.57):** Annotator is careful but misses many objects
  - **Low precision (0.40), High recall (0.95), F1 (0.56):** Annotator finds most objects but draws many extras
  - **High precision (0.90), High recall (0.90), F1 (0.90):** Excellent work on both counts

**`avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU (Intersection over Union) of all matched boxes
- Formula: `mean(IoU for each matched box)`
- Measures: How accurately boxes are positioned
- Example: `0.7585` = 75.85% average overlap for matched boxes
- **Interpretation:**
  - **0.9000+ (90%+):** Excellent box positioning
  - **0.7500-0.9000 (75-90%):** Good positioning
  - **0.5000-0.7500 (50-75%):** Acceptable positioning
  - **< 0.5000 (50%):** Poor positioning (barely above threshold)

**Note:** `avg_iou` only counts MATCHED boxes. It doesn't penalize missed or extra boxes - that's what precision/recall do.

---

#### Error Counts

**`num_false_positives`** (Integer ≥ 0)
- Number of boxes annotator drew that were WRONG
- Formula: `num_pred_boxes - num_matches`
- Example: `1` means 1 extra/wrong box (8 predicted - 7 matched)
- **Causes:**
  - Drew box where no object exists
  - Used wrong class label
  - Box overlap too small (IoU < threshold)
  - Duplicate boxes on same object
- **Interpretation:**
  - 0: Perfect precision
  - 1-2: Very good
  - 3-5: Acceptable
  - > 5: Poor - too many mistakes

**`num_false_negatives`** (Integer ≥ 0)
- Number of ground truth boxes annotator MISSED
- Formula: `num_gt_boxes - num_matches`
- Example: `15` means 15 missed boxes (22 ground truth - 7 matched)
- **Causes:**
  - Didn't see the object
  - Forgot to annotate
  - Drew box but with wrong class
  - Drew box with too little overlap
- **Interpretation:**
  - 0: Perfect recall
  - 1-2: Very good
  - 3-5: Acceptable
  - > 5: Poor - missed too many

---

#### Status

**`status`** (Text)
- Evaluation status
- Values:
  - `"success"`: Evaluated successfully
  - `"error"`: Evaluation failed
  - `"missing_benchmark"`: No matching benchmark image
- Use: Filter out failed evaluations

---

#### Per-Class Metrics (Dynamic Columns)

For each class found in the data:

**`{ClassName}_avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU for matched boxes of this class
- Example columns: `Person_avg_iou`, `Car_avg_iou`
- Example value: `Person_avg_iou = 0.7585` = Person boxes averaged 75.85% overlap
- Use: Understand which classes are well-annotated
- Empty: If class not present in this image

**`{ClassName}_count`** (Integer ≥ 0)
- Number of matched boxes for this class
- Example: `Person_count = 7` means 7 Person boxes matched
- Use: See distribution of matches per class

---

### Aggregate CSV (Per-Submission Summary)

**`submission_folder`** (Text)
- Submission identifier
- Example: `"19881"`

**`num_images`** (Integer)
- Total images evaluated
- Example: `10` means 10 images processed

**`total_gt_boxes`** (Integer)
- Sum of ground truth boxes across ALL images
- Example: `141` boxes total in benchmark

**`total_pred_boxes`** (Integer)
- Sum of predicted boxes across ALL images
- Example: `56` boxes drawn by annotator

**`total_matches`** (Integer)
- Sum of matched boxes across ALL images
- Example: `55` boxes matched correctly

**`avg_precision`** (Float: 0.0000 to 1.0000)
- Average precision across all images
- Formula: `mean(precision for each image)`
- Example: `0.9750` = 97.5% average precision

**`avg_recall`** (Float: 0.0000 to 1.0000)
- Average recall across all images
- Formula: `mean(recall for each image)`
- Example: `0.3638` = 36.38% average recall

**`avg_f1_score`** (Float: 0.0000 to 1.0000)
- Average F1-score across all images
- Example: `0.5205` = 52.05% balanced performance

**`avg_iou`** (Float: 0.0000 to 1.0000)
- Average IoU for all matched boxes across all images
- Example: `0.8366` = 83.66% average overlap quality

**`total_false_positives`** (Integer)
- Sum of false positives across all images
- Example: `1` extra box total

**`total_false_negatives`** (Integer)
- Sum of false negatives across all images
- Example: `86` missed boxes total

---

## Metrics Explained

### IoU (Intersection over Union)

**For Bounding Boxes:**

```
Box A (Ground Truth):    Box B (Prediction):      Intersection:          Union:
┌──────────┐            ┌──────────┐             ┌─────┐                ┌──────────────┐
│          │            │          │             │     │                │              │
│          │            │          │             │  ■  │                │      ■       │
│          │            │          │             │     │                │              │
└──────────┘            └──────────┘             └─────┘                └──────────────┘

IoU = Area(Intersection) / Area(Union) = 0.65 (example)
```

**Calculation:**
1. Find intersection rectangle (overlapping area)
2. Find union (total area covered by both boxes)
3. IoU = Intersection / Union

**Standard Thresholds:**
- **0.5:** Standard for object detection (COCO, Pascal VOC)
- **0.7:** Strict matching
- **0.3:** Lenient matching

---

### Precision vs Recall

**Precision:** Quality of predictions
- "What you predicted, was it correct?"
- High precision = Few false alarms
- Low precision = Many wrong boxes drawn

**Recall:** Completeness of predictions
- "Did you find everything?"
- High recall = Found most objects
- Low recall = Missed many objects

**Trade-off:**
- **Conservative annotator:** High precision, low recall (careful but incomplete)
- **Aggressive annotator:** Low precision, high recall (thorough but sloppy)
- **Best annotator:** High precision, high recall (careful AND complete)

---

### F1-Score

Balances precision and recall:

```
F1 = 2 × (Precision × Recall) / (Precision + Recall)
```

**Examples:**
- Precision=0.9, Recall=0.9 → F1=0.90 (excellent)
- Precision=0.9, Recall=0.5 → F1=0.64 (unbalanced)
- Precision=0.5, Recall=0.9 → F1=0.64 (unbalanced)
- Precision=0.7, Recall=0.7 → F1=0.70 (balanced moderate)

---

## Interpreting Results

### Example Scenarios

#### Scenario 1: Careful But Incomplete
```csv
submission,avg_precision,avg_recall,avg_f1_score,avg_iou
19881,0.9750,0.3638,0.5205,0.8366
```

**Analysis:**
- **Precision 97.5%:** Almost every box drawn was correct ✅
- **Recall 36.4%:** But missed 64% of objects ❌
- **IoU 83.7%:** When they draw, very accurate ✅

**Interpretation:** Annotator is very careful (high precision, high IoU) but incomplete (low recall). Likely:
- Only annotates obvious objects
- Misses small or partially occluded objects
- Conservative approach

**Action:** Encourage to mark ALL objects, even if uncertain

---

#### Scenario 2: Thorough But Sloppy
```csv
submission,avg_precision,avg_recall,avg_f1_score,avg_iou
19894,0.5663,0.8250,0.6633,0.8869
```

**Analysis:**
- **Precision 56.6%:** Many wrong boxes drawn ❌
- **Recall 82.5%:** But found most objects ✅
- **IoU 88.7%:** When correct, very accurate ✅

**Interpretation:** Annotator finds most objects (high recall) but draws extras or uses wrong labels (low precision). Likely:
- Marks everything they see (good)
- But also marks things that aren't there or uses wrong classes (bad)

**Action:** Review class definitions, reduce false positives

---

#### Scenario 3: Moderate Performance
```csv
submission,avg_precision,avg_recall,avg_f1_score,avg_iou
19890,0.1231,0.0727,0.0914,0.1510
```

**Analysis:**
- All metrics very low ❌❌❌

**Interpretation:** Poor quality work. Possible causes:
- Didn't understand task
- Wrong annotations uploaded
- Serious quality issues

**Action:** Review with annotator, possible re-training needed

---

### Analysis Queries

#### 1. Find Best Annotator
```python
import pandas as pd

agg = pd.read_csv('bbox_benchmark_aggregate.csv')
best = agg.loc[agg['avg_f1_score'].idxmax()]
print(f"Best annotator: {best['submission_folder']} with F1={best['avg_f1_score']}")
```

#### 2. Find Problem Images
```python
summary = pd.read_csv('bbox_benchmark_summary.csv')
problems = summary[summary['f1_score'] < 0.5]
print(problems[['submission_folder', 'image_name', 'f1_score']])
```

#### 3. Class-Specific Performance
```python
summary = pd.read_csv('bbox_benchmark_summary.csv')

# Find Person class performance
person_iou = summary['Person_avg_iou'].dropna().mean()
print(f"Average Person IoU: {person_iou:.4f}")
```

---

## Troubleshooting

### Issue 1: All zeros in output
**Symptom:** precision=0, recall=0, num_matches=0

**Cause:** Image names don't match between benchmark and submission

**Solution:**
- Check `benchmark_image_name` column
- Tool uses suffix matching (e.g., `9_image.jpg` matches `76_image.jpg`)
- Ensure suffix after first `_` is the same

---

### Issue 2: Low recall but high precision
**Symptom:** precision>0.9, recall<0.4

**Meaning:** Annotator is too conservative

**Action:** Encourage marking ALL objects

---

### Issue 3: Low precision but high recall
**Symptom:** precision<0.6, recall>0.8

**Meaning:** Annotator draws too many boxes

**Action:** Review false positives, clarify class definitions

---

**Last Updated:** 2025-10-29
**Tool Version:** 1.0
**Compatible CVAT Export:** CVAT for images 1.1
