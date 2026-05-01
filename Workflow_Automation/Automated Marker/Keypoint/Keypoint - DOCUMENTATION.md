# CVAT Keypoint Benchmark Tool - Complete Documentation

## Table of Contents
1. [Overview](#overview)
2. [Installation & Setup](#installation--setup)
3. [CVAT Export Instructions](#cvat-export-instructions)
4. [Folder Structure](#folder-structure)
5. [How to Use](#how-to-use)
6. [Output Files](#output-files)
7. [CSV Column Definitions](#csv-column-definitions)
8. [Metrics Explained](#metrics-explained)
9. [Two-Pass Matching](#two-pass-matching)
10. [Interpreting Results](#interpreting-results)
11. [Troubleshooting](#troubleshooting)

---

## Overview

The CVAT Keypoint Benchmark Tool evaluates pose/skeleton annotation quality by comparing predicted keypoints against ground truth. It calculates precision, recall, F1-score, OKS (Object Keypoint Similarity), and PCK (Percentage of Correct Keypoints) metrics.

**Special Feature:** **Two-Pass Matching** - Distinguishes between wrong labels vs completely missing keypoints.

**Use Cases:**
- Human pose estimation quality control
- Skeleton annotation evaluation
- Keypoint detection model evaluation
- Annotator training and assessment

---

## Installation & Setup

### Prerequisites
- Python 3.7 or higher

### Installation
```bash
cd "Keypoint"
pip install -r ../requirements.txt
```

### Required Packages
- numpy >= 1.24.0
- pandas >= 2.0.0
- tkinter (usually included)

---

## CVAT Export Instructions

### Step-by-Step Export

1. **Log into CVAT** and navigate to your task

2. **Export Benchmark:**
   - Click **"Actions"** → **"Export task dataset"**
   - Select format: **"CVAT for images 1.1"**
   - Download annotations.xml

3. **Export Submissions:**
   - Repeat for each annotator
   - Same format: **"CVAT for images 1.1"**

### What You'll Get
An `annotations.xml` containing individual keypoint elements:

**XML Example:**
```xml
<points label="Right Elbow" points="3257.39,2195.02" occluded="0"/>
<points label="Left Wrist" points="4849.53,3069.82" occluded="0"/>
```

**Note:** Keypoints are exported as individual `<points>` elements, not grouped in `<skeleton>` elements.

---

## Folder Structure

```
Keypoint/
├── cvat_keypoint_benchmark.py    # Main tool
├── DOCUMENTATION.md               # This file
├── TWO_PASS_MATCHING.md          # Two-pass details
├── Benchmark/
│   └── kevin.a/
│       └── annotations.xml
├── Submissions/
│   ├── davideneh/
│   │   └── annotations.xml
│   ├── Elias/
│   │   └── annotations.xml
│   ├── johnmuk/
│   │   └── annotations.xml
│   ├── JoyNjonge/
│   │   └── annotations.xml
│   └── Wanza_1992/
│       └── annotations.xml
└── output/
    ├── keypoint_benchmark_summary.csv
    └── keypoint_benchmark_aggregate.csv
```

---

## How to Use

### GUI Method

1. **Run:**
   ```bash
   python cvat_keypoint_benchmark.py
   ```

2. **In GUI:**
   - **Benchmark XML:** Select benchmark annotations.xml
   - **Submissions Folder:** Select Submissions/
   - **Output Folder:** Select output/
   - **OKS Threshold:** Default 0.5 (standard)
   - Click **"Run Benchmark Evaluation"**

3. **Monitor Progress:**
   - Progress: 0-100%
   - Status: "Processing davideneh/9_image.jpg (5/20)"

---

## Output Files

### 1. keypoint_benchmark_summary.csv
- One row per image per submission
- Detailed per-image metrics
- Two-pass matching results

### 2. keypoint_benchmark_aggregate.csv
- One row per submission
- Summary statistics
- Total two-pass counts

---

## CSV Column Definitions

### Summary CSV (Per-Image Metrics)

#### Basic Information

**`submission_folder`** (Text)
- Submission identifier
- Example: `"davideneh"`, `"Elias"`, `"johnmuk"`

**`image_name`** (Text)
- Image filename from submission
- Example: `"82_pexels-cliff-booth-4056723"`

**`benchmark_image_name`** (Text)
- Matching benchmark image
- Example: `"9_pexels-cliff-booth-4056723"`
- Shows suffix-based matching worked

---

#### Instance Count Columns

**`num_gt_instances`** (Integer ≥ 0)
- Number of people/objects in ground truth
- Example: `2` means 2 people in benchmark
- Use: Understand scene complexity
- **Note:** Tool automatically clusters keypoints into instances

**What are instances?**
- Each instance = one person/object with multiple keypoints
- Example: Image with 2 people → 2 instances
- Each instance has keypoints like "Left Elbow", "Right Knee", etc.

**`num_pred_instances`** (Integer ≥ 0)
- Number of instances annotator marked
- Example: `2` means annotator marked 2 people
- Compare to `num_gt_instances`:
  - Equal: Right count
  - Less: Missed some people
  - More: Marked extra people

**`num_matches`** (Integer ≥ 0)
- Number of instances successfully matched
- Example: `2` means both people matched
- Matching criteria:
  1. OKS ≥ threshold (default 0.5)
  2. Greedy matching (highest OKS first)

---

#### Performance Metrics

**`precision`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all instances marked, what % were correct?"
- Formula: `num_matches / num_pred_instances`
- Example: `1.0000` = 100% (2 matches / 2 predictions)
- **Interpretation:**
  - 1.0: Perfect - every person marked correctly
  - 0.9+: Excellent
  - 0.8-0.9: Good
  - < 0.8: Poor

**`recall`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all people in image, what % were found?"
- Formula: `num_matches / num_gt_instances`
- Example: `1.0000` = 100% (2 matches / 2 ground truth)
- **Interpretation:**
  - 1.0: Perfect - found everyone
  - 0.9+: Excellent
  - 0.8-0.9: Good
  - < 0.8: Poor - missed people

**`f1_score`** (Float: 0.0000 to 1.0000)
- Balanced score
- Formula: `2 × (precision × recall) / (precision + recall)`
- Example: `1.0000` = perfect balance

**`avg_oks`** (Float: 0.0000 to 1.0000)
- **Average Object Keypoint Similarity**
- **Most important metric for keypoints!**
- Formula: Complex - accounts for:
  - Distance between corresponding keypoints
  - Instance scale (larger people = more tolerance)
  - Keypoint difficulty (some points harder to locate)
- Example: `0.8500` = 85% OKS
- **Interpretation:**
  - 0.9+: Excellent keypoint accuracy
  - 0.8-0.9: Good accuracy
  - 0.6-0.8: Acceptable accuracy
  - < 0.6: Poor accuracy

**What OKS measures:**
- How well keypoints align with ground truth
- Automatically adjusts for person size
- More forgiving for large people, strict for small people

**`avg_pck`** (Float: 0.0000 to 1.0000)
- **Average Percentage of Correct Keypoints**
- More intuitive than OKS
- A keypoint is "correct" if distance < threshold × scale
- Example: `0.9200` = 92% of keypoints within acceptable range
- **Interpretation:**
  - 0.9+: Excellent
  - 0.8-0.9: Good
  - 0.7-0.8: Acceptable
  - < 0.7: Poor

---

#### Error Counts (Instance-Level)

**`num_false_positives`** (Integer ≥ 0)
- Instances marked but WRONG
- Formula: `num_pred_instances - num_matches`
- Example: `0` = no extra instances

**`num_false_negatives`** (Integer ≥ 0)
- Instances MISSED
- Formula: `num_gt_instances - num_matches`
- Example: `0` = didn't miss anyone

---

#### **TWO-PASS MATCHING COLUMNS** ⭐

These columns provide deeper insight into annotation errors:

**`exact_label_matches`** (Integer ≥ 0)
- Number of keypoints with **CORRECT label AND position**
- Example: `150` keypoints perfect
- This is what you want - perfect matches!

**What counts:**
- Benchmark: "Left Ankle" at (100, 200)
- Submission: "Left Ankle" at (105, 203)
- ✅ Exact match!

**`label_mismatches`** (Integer ≥ 0)
- Keypoints at **RIGHT position but WRONG label**
- Example: `15` mislabeled keypoints
- This means annotator FOUND the keypoint but used wrong name

**What counts:**
- Benchmark: "Left Ankle" at (100, 200)
- Submission: "Right Ankle" at (105, 203)
- ⚠️ Label mismatch - found keypoint but confused left/right!

**Common causes:**
- Left/right confusion
- Confused similar keypoints (elbow vs wrist)
- Used wrong naming convention

**`missing_keypoints`** (Integer ≥ 0)
- Keypoints **COMPLETELY MISSING** (no keypoint nearby)
- Example: `20` missing keypoints
- Annotator didn't mark these at all

**What counts:**
- Benchmark: "Left Ankle" at (100, 200)
- Submission: Nothing within 50 pixels
- ❌ Completely missed!

**Common causes:**
- Didn't see keypoint
- Occluded/hidden
- Lazy annotation (skipped some)

**`extra_keypoints`** (Integer ≥ 0)
- Keypoints that **SHOULDN'T BE THERE**
- Example: `5` extra keypoints
- Annotator marked keypoints where none exist

**Common causes:**
- Over-annotation
- Marked occluded keypoints that shouldn't be marked
- Duplicate keypoints

---

#### Per-Keypoint Error Columns

For each keypoint type (e.g., "Left Elbow", "Right Knee"):

**`{Keypoint}_avg_error`** (Float, in pixels)
- Average distance error for this keypoint
- Example: `Left_Elbow_avg_error = 12.50` = 12.5 pixels off on average
- **Interpretation:**
  - < 10 pixels: Excellent
  - 10-20 pixels: Good
  - 20-50 pixels: Acceptable
  - > 50 pixels: Poor

**Use:** Identify which keypoints are hardest to annotate

---

#### Status

**`status`** (Text)
- `"success"`: Evaluated
- `"error"`: Failed
- `"missing_benchmark"`: No match

---

### Aggregate CSV (Per-Submission Summary)

**`submission_folder`** (Text)
- Submission ID

**`num_images`** (Integer)
- Images evaluated

**`total_gt_instances`** (Integer)
- Total people across all images

**`total_pred_instances`** (Integer)
- Total instances marked

**`total_matches`** (Integer)
- Total matched instances

**`avg_precision`** (Float: 0.0000 to 1.0000)
- Average precision

**`avg_recall`** (Float: 0.0000 to 1.0000)
- Average recall

**`avg_f1_score`** (Float: 0.0000 to 1.0000)
- Average F1

**`avg_oks`** (Float: 0.0000 to 1.0000)
- Average OKS score
- **Primary metric for overall keypoint quality**

**`avg_pck`** (Float: 0.0000 to 1.0000)
- Average PCK score

**`total_false_positives`** (Integer)
- Total extra instances

**`total_false_negatives`** (Integer)
- Total missed instances

---

#### Two-Pass Totals

**`total_exact_label_matches`** (Integer)
- Sum of exact matches across all images
- Higher = better accuracy

**`total_label_mismatches`** (Integer)
- Sum of mislabeled keypoints
- Higher = labeling confusion issue

**`total_missing_keypoints`** (Integer)
- Sum of missing keypoints
- Higher = incomplete work

**`total_extra_keypoints`** (Integer)
- Sum of extra keypoints
- Higher = over-annotation issue

---

## Metrics Explained

### OKS (Object Keypoint Similarity)

**Most important metric for keypoints!**

**Formula:**
```
OKS = mean(exp(-distance² / (2 × scale² × sigma²))) for all visible keypoints

Where:
- distance = Euclidean distance between keypoints
- scale = √(person_width × person_height)
- sigma = keypoint-specific constant (0.05 default)
```

**What it means:**
- Accounts for person size (larger people = more tolerance)
- Accounts for keypoint difficulty (some points harder)
- Industry standard (used in COCO dataset)

**Interpretation:**
- OKS > 0.9: Excellent alignment
- OKS 0.7-0.9: Good alignment
- OKS 0.5-0.7: Moderate alignment
- OKS < 0.5: Poor alignment

---

### PCK (Percentage of Correct Keypoints)

**More intuitive than OKS**

**Formula:**
```
For each keypoint:
  distance = distance to ground truth
  threshold = 0.5 × scale (default)

  if distance < threshold:
    keypoint is "correct"

PCK = (# correct keypoints) / (# total keypoints)
```

**Example:**
- 10 keypoints total
- 9 within threshold
- PCK = 0.9 (90% correct)

---

### Two-Pass Matching

**Why it's important:**

Traditional matching only tells you:
- ✅ Keypoint correct
- ❌ Keypoint wrong

Two-pass matching tells you:
- ✅ **Exact match** - correct label + position
- ⚠️ **Label mismatch** - found keypoint but wrong label
- ❌ **Missing** - no keypoint nearby
- ❌ **Extra** - keypoint shouldn't exist

**See TWO_PASS_MATCHING.md for full details**

---

## Two-Pass Matching

### How It Works

**Pass 1: Strict Matching**
- Match keypoints with EXACT same label
- "Left Ankle" only matches "Left Ankle"
- Creates list of exact matches

**Pass 2: Spatial Matching**
- For remaining unmatched keypoints
- Find ANY keypoint within 50 pixels
- Marks as label mismatch

**Distance Threshold:** 50 pixels (default)

---

### Interpreting Two-Pass Results

#### Pattern 1: Excellent Work
```
exact_label_matches: 280
label_mismatches: 5
missing_keypoints: 10
extra_keypoints: 2
```
**Meaning:** Great work! 280 perfect, very few errors

---

#### Pattern 2: Label Confusion
```
exact_label_matches: 150
label_mismatches: 80     ← HIGH!
missing_keypoints: 15
extra_keypoints: 5
```
**Meaning:** Annotator FINDS keypoints but uses WRONG LABELS
**Action:** Training on left/right distinction, keypoint names

---

#### Pattern 3: Incomplete Work
```
exact_label_matches: 120
label_mismatches: 10
missing_keypoints: 120   ← HIGH!
extra_keypoints: 5
```
**Meaning:** Annotator MISSING many keypoints
**Action:** Completeness training, motivation

---

#### Pattern 4: Over-Annotating
```
exact_label_matches: 200
label_mismatches: 15
missing_keypoints: 20
extra_keypoints: 100     ← HIGH!
```
**Meaning:** Adding TOO MANY keypoints
**Action:** Training on when NOT to annotate (occlusion)

---

## Interpreting Results

### Example Scenarios

#### Scenario 1: Perfect Annotator
```csv
submission,avg_oks,avg_pck,exact,mislabeled,missing,extra
Elias,0.9200,0.9500,450,5,10,3
```
**Analysis:**
- OKS 92%: Excellent keypoint accuracy ✅
- PCK 95%: 95% of keypoints correct ✅
- 450 exact matches, only 5 mislabeled ✅

**Action:** Use as reference quality

---

#### Scenario 2: Label Confusion
```csv
submission,avg_oks,avg_pck,exact,mislabeled,missing,extra
davideneh,0.7500,0.8000,250,80,30,10
```
**Analysis:**
- OKS 75%: Acceptable accuracy
- 80 mislabeled: High labeling errors ⚠️

**Cause:** Left/right confusion or keypoint name confusion

**Action:** Review labeling guidelines

---

#### Scenario 3: Incomplete
```csv
submission,avg_oks,avg_pck,exact,mislabeled,missing,extra
johnmuk,0.6000,0.6500,180,15,150,8
```
**Analysis:**
- 150 missing: Missed many keypoints ❌
- OKS only 60%

**Cause:** Rushed work, didn't mark all keypoints

**Action:** Completeness training

---

### Analysis Workflows

#### 1. Find Hardest Keypoints
```python
import pandas as pd

summary = pd.read_csv('keypoint_benchmark_summary.csv')

# Get all error columns
error_cols = [col for col in summary.columns if '_avg_error' in col]

# Average error per keypoint
for col in error_cols:
    avg = summary[col].mean()
    print(f"{col}: {avg:.2f} pixels")
```

**Example Output:**
```
Left_Elbow_avg_error: 15.23 pixels
Right_Knee_avg_error: 25.67 pixels  ← Hardest!
Nose_avg_error: 8.45 pixels         ← Easiest!
```

---

#### 2. Compare Annotators by Two-Pass
```python
agg = pd.read_csv('keypoint_benchmark_aggregate.csv')

print(agg[['submission_folder', 'total_exact_label_matches',
           'total_label_mismatches', 'total_missing_keypoints']])
```

---

## Troubleshooting

### Issue 1: num_gt_instances always 1
**Symptom:** Every image shows 1 instance even with multiple people

**Cause:** Tool clusters individual keypoints into instances

**Solution:** This is expected behavior - tool groups keypoints spatially

---

### Issue 2: High label_mismatches
**Symptom:** Many keypoints mislabeled

**Cause:** Left/right confusion, naming inconsistencies

**Solution:**
- Review annotation guidelines
- Provide clearer examples
- Training on common confusions

---

### Issue 3: Distance threshold too small/large
**Symptom:** Too many/few label mismatches detected

**Current:** 50 pixels hardcoded

**Solution:** If needed, can be adjusted in code (line 424)

---

## Tips

### 1. OKS Threshold
- **0.5:** Standard (COCO uses 0.5-0.95 range)
- **0.7:** Strict
- **0.3:** Lenient

### 2. Understanding Instance Clustering
Tool automatically groups keypoints by:
- Finding max count of any keypoint label
- Clustering by spatial proximity

### 3. Keypoint Visibility
Tool respects `occluded` flag in XML:
- Only visible keypoints counted
- Occluded keypoints ignored

---

**Last Updated:** 2025-10-29
**Tool Version:** 1.0 with Two-Pass Matching
**Compatible CVAT Export:** CVAT for images 1.1
