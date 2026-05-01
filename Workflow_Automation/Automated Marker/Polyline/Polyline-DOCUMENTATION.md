# CVAT Polyline Benchmark Tool - Complete Documentation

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

The CVAT Polyline Benchmark Tool evaluates polyline/path annotation quality by comparing annotator submissions against ground truth. It calculates precision, recall, F1-score, distance-based metrics (Hausdorff, average distance), and length similarity.

**What are polylines?**
- Polylines are sequences of connected line segments used to trace paths, boundaries, or linear features
- Each polyline has multiple points (vertices) connected by straight lines
- Common uses: roads, lanes, cracks, wires, rivers, trajectories

**Use Cases:**
- **Road/Lane marking** - Tracing centerlines, lane boundaries, road edges
- **Defect detection** - Marking cracks in pavement, walls, structures
- **Path/Trajectory tracking** - Movement paths, routes, trails
- **Infrastructure** - Power lines, cables, pipelines
- **Natural features** - Rivers, coastlines, boundaries

---

## Installation & Setup

### Prerequisites
- Python 3.7 or higher

### Installation
```bash
cd "Polyline"
pip install -r ../requirements.txt
```

### Required Packages
- numpy >= 1.24.0
- pandas >= 2.0.0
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
   - Download the ZIP file
   - Extract and locate `annotations.xml`

3. **Export Submissions:**
   - Repeat the above process for each annotator's task
   - Use the same format: **"CVAT for images 1.1"**

### What You'll Get

After extraction, you'll find:
```
extracted_folder/
├── annotations.xml      # REQUIRED - Contains polyline annotations
├── images/              # Optional - Original images
└── ...
```

**XML Structure Example:**
```xml
<image name="road_001.jpg">
  <polyline label="Road Centerline" points="100.5,200.3;150.2,220.8;200.1,240.5">
  </polyline>
  <polyline label="Lane Marking" points="95.0,195.0;145.0,215.0;195.0,235.0">
  </polyline>
</image>
```

**Points Format:** `x1,y1;x2,y2;x3,y3;...`
- Each point is separated by semicolon (`;`)
- X and Y coordinates separated by comma (`,`)
- Minimum 2 points required for valid polyline

---

## Folder Structure

Organize your files as follows:

```
Polyline/
├── cvat_polyline_benchmark.py    # Main tool
├── DOCUMENTATION.md               # This file
├── README.md                      # Quick reference
├── Benchmark/
│   └── annotations.xml            # Ground truth polylines (REQUIRED)
├── Submissions/                   # All submissions go here
│   ├── annotator_1/               # Submission folder 1
│   │   └── annotations.xml        # REQUIRED
│   ├── annotator_2/               # Submission folder 2
│   │   └── annotations.xml        # REQUIRED
│   ├── annotator_3/               # Submission folder 3
│   │   └── annotations.xml        # REQUIRED
│   └── ...
└── output/                        # Results saved here
    ├── polyline_benchmark_summary.csv
    └── polyline_benchmark_aggregate.csv
```

### Important Notes:
- Each submission must have its own folder inside `Submissions/`
- Each folder must contain an `annotations.xml` file
- Use meaningful folder names (e.g., annotator name, ID, or batch number)
- Image names can have different prefixes (tool handles suffix matching automatically)

---

## How to Use

### Method 1: GUI (Recommended)

1. **Run the tool:**
   ```bash
   python cvat_polyline_benchmark.py
   ```

2. **In the GUI window:**
   - **Benchmark XML:** Click "Browse" → Select `Benchmark/annotations.xml`
   - **Submissions Folder:** Click "Browse" → Select `Submissions/` (parent folder containing all submissions)
   - **Output Folder:** Click "Browse" → Select `output/`
   - **Distance Threshold:** Adjust slider (default: 50 pixels)
     - Lower = stricter matching (10-30 for high precision tasks)
     - Higher = more lenient (50-100 for general tasks)
   - Click **"Run Benchmark Evaluation"**

3. **Monitor Progress:**
   - Progress bar shows completion percentage (0-100%)
   - Progress label shows current processing status
   - Example: "Processing annotator_1/road_005.jpg (25/100)"
   - Log window shows detailed progress messages

4. **Completion:**
   - Success message appears when done
   - Check `output/` folder for CSV files

### Method 2: Command Line (Python Script)

```python
from cvat_polyline_benchmark import PolylineBenchmarkEvaluator, ReportGenerator

# Initialize evaluator
evaluator = PolylineBenchmarkEvaluator(
    benchmark_xml="Benchmark/annotations.xml",
    submissions_folder="Submissions"
)

# Run evaluation with custom distance threshold
results = evaluator.evaluate_all_submissions(distance_threshold=50.0)

# Generate reports
ReportGenerator.generate_summary_report(results, "output/summary.csv")
ReportGenerator.generate_aggregate_report(results, "output/aggregate.csv")

print(f"Evaluated {len(results)} images")
```

---

## Output Files

The tool generates two CSV files with different formats:

### 1. polyline_benchmark_summary.csv
- **Format:** One row per image per submission
- **Columns:** Detailed per-image metrics including precision, recall, distance metrics, per-class metrics
- **Best for:**
  - Detailed per-image analysis
  - Identifying problematic images
  - Per-class performance analysis
- **Size:** Larger file (one row per image)

### 2. polyline_benchmark_aggregate.csv
- **Format:** One row per submission
- **Columns:** Aggregated summary statistics across all images
- **Best for:**
  - Quick annotator comparison
  - Overall quality assessment
  - High-level performance overview
- **Size:** Small file (one row per submission)

---

## CSV Column Definitions

### Summary CSV (Per-Image Metrics)

#### Basic Information

**`submission_folder`** (Text)
- Name of the submission folder
- Example: `"annotator_1"`, `"batch_002"`, `"john_smith"`
- Use: Identifies which annotator's work this is
- Note: Folder name should identify the annotator or batch

**`image_name`** (Text)
- Image filename without extension
- Example: `"82_road_centerline_001"`
- Use: Identifies which image is being evaluated
- Note: Prefix numbers (e.g., `82_`) may differ between benchmark and submission

**`benchmark_image_name`** (Text)
- Matching benchmark image name
- Example: `"9_road_centerline_001"`
- Shows that suffix-based matching worked
- Value: `"no_match"` if no corresponding benchmark image found
- Use: Verify correct image matching

**`status`** (Text)
- Evaluation status for this image
- Values:
  - `"success"` - Image evaluated successfully
  - `"error"` - Evaluation failed
  - `"missing_benchmark"` - No matching benchmark image found
- Use: Filter out failed evaluations
- Action: Investigate any non-"success" statuses

---

#### Polyline Count Columns

**`num_gt_polylines`** (Integer ≥ 0)
- Number of polylines in ground truth for this image
- Example: `5` means benchmark has 5 polylines
- Use: Understand annotation complexity
- Note: Counts total polylines across all classes

**`num_pred_polylines`** (Integer ≥ 0)
- Number of polylines annotator marked in this image
- Example: `4` means annotator drew 4 polylines
- Compare to `num_gt_polylines`:
  - Equal: Right count ✅
  - Less: Missed some polylines ⚠️
  - More: Added extra polylines ⚠️

**`num_matches`** (Integer ≥ 0)
- Number of polylines successfully matched
- Example: `4` out of 5 polylines matched
- Matching criteria:
  1. Same class label (e.g., both "Road")
  2. Average distance ≤ threshold (default 50 pixels)
  3. Greedy matching (lowest distance first)

---

#### Performance Metrics

**`precision`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all polylines I drew, what % were correct?"
- Formula: `num_matches / num_pred_polylines`
- Example: `0.8000` = 80% (4 matches / 5 predictions)
- **Interpretation:**
  - 1.0: Perfect - every polyline drawn correctly ✅
  - 0.9+: Excellent - very few extra polylines
  - 0.8-0.9: Good - some extra polylines
  - < 0.8: Poor - many extra/incorrect polylines ❌

**Low Precision Causes:**
- Drawing extra polylines that don't exist
- Tracing wrong objects as polylines
- Duplicating polylines

**`recall`** (Float: 0.0000 to 1.0000)
- **Question:** "Of all polylines that exist, what % did I find?"
- Formula: `num_matches / num_gt_polylines`
- Example: `0.8000` = 80% (4 matches / 5 ground truth)
- **Interpretation:**
  - 1.0: Perfect - found every polyline ✅
  - 0.9+: Excellent - missed very few
  - 0.8-0.9: Good - missed some polylines
  - < 0.8: Poor - missed many polylines ❌

**Low Recall Causes:**
- Missing polylines in the image
- Incomplete annotation work
- Polylines traced too differently (beyond threshold)

**`f1_score`** (Float: 0.0000 to 1.0000)
- Balanced score combining precision and recall
- Formula: `2 × (precision × recall) / (precision + recall)`
- Example: `0.8000` = balanced performance
- **Interpretation:**
  - 0.9+: Excellent overall quality
  - 0.8-0.9: Good quality
  - 0.7-0.8: Acceptable quality
  - < 0.7: Poor quality
- Use: Single metric for overall polyline detection quality

---

#### Distance-Based Metrics (Quality of Tracing)

**`avg_distance`** (Float, in pixels)
- **Average point-to-line distance** between matched polylines
- Measures how closely annotated polylines follow ground truth
- Example: `15.50` = polylines are off by ~15.5 pixels on average
- **Formula:**
  - For each point on polyline 1, find closest distance to polyline 2
  - For each point on polyline 2, find closest distance to polyline 1
  - Average all these distances
- **Interpretation:**
  - < 10 pixels: Excellent tracing accuracy ✅
  - 10-20 pixels: Good accuracy
  - 20-40 pixels: Acceptable accuracy
  - 40-60 pixels: Poor accuracy ⚠️
  - > 60 pixels: Very poor - significant deviation ❌

**What it means in practice:**
- **5 pixels:** Nearly perfect alignment (professional quality)
- **15 pixels:** Minor wobbles, generally good tracing
- **30 pixels:** Noticeable offset or shaky tracing
- **50 pixels:** Significantly off the true path

**`avg_hausdorff`** (Float, in pixels)
- **Hausdorff distance** - maximum distance from any point to nearest point
- Measures **worst-case deviation**
- Example: `45.00` = furthest point is 45 pixels away
- **Formula:**
  - Find max distance from any polyline 1 point to nearest polyline 2 segment
  - Find max distance from any polyline 2 point to nearest polyline 1 segment
  - Take the maximum of these two values
- **Interpretation:**
  - < 20 pixels: Excellent - no major outliers ✅
  - 20-40 pixels: Good - small outliers
  - 40-80 pixels: Acceptable - some outliers
  - > 80 pixels: Poor - major deviations ❌

**Hausdorff vs Average Distance:**
- **Average distance:** Overall accuracy
- **Hausdorff:** Catches outliers and worst mistakes
- Example scenario:
  - `avg_distance = 10` (good overall)
  - `avg_hausdorff = 80` (one section way off!)
  - Interpretation: Mostly accurate but has one bad segment

**`avg_length_similarity`** (Float: 0.0000 to 1.0000)
- Measures if polylines have similar total length
- Formula: `min(length1, length2) / max(length1, length2)`
- Example: `0.8500` = 85% length match
- **Interpretation:**
  - 0.95-1.0: Excellent - full path traced ✅
  - 0.85-0.95: Good - minor length difference
  - 0.70-0.85: Acceptable - some length mismatch
  - < 0.70: Poor - significantly incomplete or over-traced ❌

**What it indicates:**
- **1.0:** Exact same length - perfect start/end points
- **0.9:** Minor difference - slightly short or long
- **0.7:** One polyline is 70% the length of the other
- **0.5:** One polyline is only half the length (very incomplete)

**Common causes of low length similarity:**
- Annotator stopped tracing early (incomplete path)
- Annotator extended beyond actual feature (over-traced)
- Wrong start or end points
- Traced only visible portion vs full feature

---

#### Error Counts

**`num_false_positives`** (Integer ≥ 0)
- Polylines marked but WRONG (don't match ground truth)
- Formula: `num_pred_polylines - num_matches`
- Example: `1` = one extra/incorrect polyline
- **Causes:**
  - Drew polylines that don't exist
  - Traced wrong objects
  - Duplicated polylines
  - Polyline too far from ground truth (> threshold)

**`num_false_negatives`** (Integer ≥ 0)
- Polylines MISSED (exist in ground truth but not found)
- Formula: `num_gt_polylines - num_matches`
- Example: `1` = missed one polyline
- **Causes:**
  - Didn't see the feature
  - Skipped some polylines
  - Traced too differently (beyond threshold)
  - Incomplete work

---

#### Per-Class Metrics

For each class in your annotations (e.g., "Road", "Lane", "Crack"):

**`{ClassName}_avg_distance`** (Float, in pixels)
- Average distance for this specific class
- Example: `Road_avg_distance = 12.30` = roads traced with 12.3px accuracy
- Use: Identify which classes are harder to annotate

**`{ClassName}_avg_hausdorff`** (Float, in pixels)
- Average Hausdorff distance for this class
- Example: `Lane_avg_hausdorff = 35.50`
- Use: Find classes with consistency issues

**`{ClassName}_length_similarity`** (Float: 0.0000 to 1.0000)
- Average length similarity for this class
- Example: `Crack_length_similarity = 0.7500` = cracks traced 75% of full length
- Use: Identify if certain classes are commonly incomplete

**`{ClassName}_count`** (Integer ≥ 0)
- Number of matched polylines for this class in this image
- Example: `Road_count = 3` = 3 roads matched
- Use: Understand per-class distribution

**Example per-class columns:**
```csv
Road_avg_distance,Road_avg_hausdorff,Road_length_similarity,Road_count
12.30,35.20,0.95,3
```

---

### Aggregate CSV (Per-Submission Summary)

**`submission_folder`** (Text)
- Submission identifier
- Example: `"annotator_1"`

**`num_images`** (Integer)
- Total images evaluated for this submission
- Example: `150` images

**`total_gt_polylines`** (Integer)
- Total polylines in ground truth across all images
- Example: `450` polylines total

**`total_pred_polylines`** (Integer)
- Total polylines annotated by this submission
- Example: `430` polylines drawn

**`total_matches`** (Integer)
- Total successfully matched polylines
- Example: `410` matched

**`avg_precision`** (Float: 0.0000 to 1.0000)
- Average precision across all images
- Formula: `mean(precision for each image)`
- Example: `0.9200` = 92% average precision

**`avg_recall`** (Float: 0.0000 to 1.0000)
- Average recall across all images
- Formula: `mean(recall for each image)`
- Example: `0.9100` = 91% average recall

**`avg_f1_score`** (Float: 0.0000 to 1.0000)
- Average F1 score across all images
- Formula: `mean(f1_score for each image)`
- Example: `0.9150` = 91.5% average F1

**`avg_distance`** (Float, in pixels)
- Average of all average distances
- Formula: `mean(avg_distance for each image)`
- Example: `18.50` = average 18.5px offset across all polylines
- **Primary metric for tracing accuracy**

**`avg_hausdorff`** (Float, in pixels)
- Average of all Hausdorff distances
- Formula: `mean(avg_hausdorff for each image)`
- Example: `45.20` = average worst-case 45.2px deviation
- **Metric for consistency/outliers**

**`avg_length_similarity`** (Float: 0.0000 to 1.0000)
- Average length similarity across all images
- Formula: `mean(avg_length_similarity for each image)`
- Example: `0.8900` = 89% average length match
- **Metric for completeness**

**`total_false_positives`** (Integer)
- Sum of all false positives across images
- Example: `20` extra polylines total

**`total_false_negatives`** (Integer)
- Sum of all false negatives across images
- Example: `40` missed polylines total

---

## Metrics Explained

### 1. Average Distance (Point-to-Line Distance)

**What it measures:**
- How closely annotated polylines follow the ground truth path
- Average of all point-to-line segment distances

**How it's calculated:**
```
For polyline P1 and polyline P2:
  1. For each point in P1:
     - Find minimum distance to any segment in P2
     - Add to total_distance

  2. For each point in P2:
     - Find minimum distance to any segment in P1
     - Add to total_distance

  3. Average Distance = total_distance / total_points
```

**Visual Example:**
```
Ground Truth:    *----*----*----*
                      ↕ 10px
Annotated:       *----*----*----*

Average Distance ≈ 10 pixels (parallel offset)
```

**Interpretation Guidelines:**

| Distance (pixels) | Rating | Meaning |
|------------------|--------|---------|
| < 5 | Excellent ⭐⭐⭐⭐⭐ | Nearly perfect tracing, professional quality |
| 5-10 | Very Good ⭐⭐⭐⭐ | High quality, minor variations |
| 10-20 | Good ⭐⭐⭐ | Acceptable quality, some wobbles |
| 20-40 | Acceptable ⭐⭐ | Noticeable deviation, usable |
| 40-60 | Poor ⭐ | Significant offset, needs improvement |
| > 60 | Very Poor ❌ | Major deviation, incorrect tracing |

**Note:** Acceptable range depends on use case:
- **High precision tasks** (lane detection, circuit traces): < 10 pixels
- **Medium precision** (road centerlines, paths): 10-30 pixels
- **Low precision** (rough boundaries, general paths): 30-60 pixels

---

### 2. Hausdorff Distance

**What it measures:**
- **Worst-case deviation** between two polylines
- Maximum distance from any point on one polyline to the nearest point on the other
- Catches outliers that average distance might miss

**How it's calculated:**
```
For polyline P1 and polyline P2:
  1. For each point in P1:
     - Find minimum distance to any segment in P2
     - Track maximum of these distances → max_dist_1_to_2

  2. For each point in P2:
     - Find minimum distance to any segment in P1
     - Track maximum of these distances → max_dist_2_to_1

  3. Hausdorff Distance = max(max_dist_1_to_2, max_dist_2_to_1)
```

**Visual Example:**
```
Ground Truth:    *----*----*----*
                           ↕ 50px (one bad point!)
Annotated:       *----*----*
                           *  (outlier)

Average Distance ≈ 15 pixels (seems good)
Hausdorff Distance ≈ 50 pixels (catches the outlier!)
```

**Interpretation:**

| Hausdorff (pixels) | Rating | Meaning |
|-------------------|--------|---------|
| < 20 | Excellent | No major outliers, consistent tracing |
| 20-40 | Good | Small outliers, generally consistent |
| 40-80 | Acceptable | Moderate outliers, some problematic segments |
| 80-150 | Poor | Large outliers, inconsistent quality |
| > 150 | Very Poor | Severe outliers, major errors |

**When Hausdorff is much larger than average distance:**
- Indicates outlier points or segments
- Most of polyline is good, but some parts are way off
- Common causes:
  - One endpoint placed incorrectly
  - One segment traced very wrong
  - Extra loop or detour in the path

**Example scenario:**
```
avg_distance = 12 pixels (good!)
avg_hausdorff = 85 pixels (poor!)

Interpretation: Overall tracing is good (12px), but there's at
least one point/segment that's 85 pixels away from where it
should be. Annotator probably made a mistake in one section.
```

---

### 3. Length Similarity

**What it measures:**
- Whether polylines have similar total length
- Detects incomplete or over-traced paths
- Ratio of shorter to longer polyline

**How it's calculated:**
```
Length of P1 = sum of all segment lengths in P1
Length of P2 = sum of all segment lengths in P2

Length Similarity = min(Length_P1, Length_P2) / max(Length_P1, Length_P2)

Range: 0.0 to 1.0 (1.0 = identical lengths)
```

**Visual Examples:**

**Example 1: Perfect Match**
```
Ground Truth:    *----------*----------*  (length = 200px)
Annotated:       *----------*----------*  (length = 200px)

Length Similarity = 200 / 200 = 1.0 (100%)
```

**Example 2: Incomplete Path**
```
Ground Truth:    *----------*----------*  (length = 200px)
Annotated:       *----------*             (length = 100px)

Length Similarity = 100 / 200 = 0.5 (50%)
Interpretation: Annotator only traced half the path
```

**Example 3: Over-traced Path**
```
Ground Truth:    *----------*             (length = 100px)
Annotated:       *----------*----------*  (length = 200px)

Length Similarity = 100 / 200 = 0.5 (50%)
Interpretation: Annotator extended beyond actual feature
```

**Interpretation Guidelines:**

| Length Similarity | Rating | Meaning |
|------------------|--------|---------|
| 0.95-1.0 | Excellent ✅ | Full path traced correctly |
| 0.90-0.95 | Very Good | Minor start/end point differences |
| 0.85-0.90 | Good | Small length mismatch |
| 0.70-0.85 | Acceptable | Moderate length difference |
| 0.50-0.70 | Poor | Significantly incomplete or over-traced |
| < 0.50 | Very Poor | Major length mismatch |

**Common causes of low length similarity:**

| Cause | Example | Length Similarity |
|-------|---------|------------------|
| Stopped early | Traced 70% of road | 0.70 |
| Wrong start point | Started too late | 0.80 |
| Wrong end point | Ended too early | 0.85 |
| Extended too far | Traced beyond feature | 0.75 |
| Traced only visible part | Ignored occluded sections | 0.60 |

**Important notes:**
- Length similarity **does NOT** measure path accuracy (use avg_distance for that)
- High length similarity with high avg_distance = wrong path but right length
- Low length similarity with low avg_distance = right path but incomplete

**Example combinations:**
```
Scenario 1: Good tracing, incomplete
  avg_distance = 8px (excellent accuracy)
  length_similarity = 0.6 (only 60% of path)
  → Annotator traced accurately but stopped early

Scenario 2: Poor tracing, full length
  avg_distance = 45px (poor accuracy)
  length_similarity = 0.95 (95% length match)
  → Annotator traced full path but with low accuracy

Scenario 3: Perfect work
  avg_distance = 6px (excellent)
  length_similarity = 0.98 (98% match)
  → Professional quality annotation ✅
```

---

### 4. Precision, Recall, F1-Score

**Standard object detection metrics applied to polylines**

#### Precision
```
Precision = True Positives / (True Positives + False Positives)
          = Matched Polylines / Total Predicted Polylines
```

**Question answered:** "Of all the polylines I drew, how many were correct?"

**Example:**
- Drew 10 polylines
- 8 matched ground truth
- 2 were extra/wrong
- Precision = 8/10 = 0.80 (80%)

**High Precision, Low Recall:**
- Annotator is **careful** but **misses some**
- Only draws polylines they're confident about
- Conservative annotation style

#### Recall
```
Recall = True Positives / (True Positives + False Negatives)
       = Matched Polylines / Total Ground Truth Polylines
```

**Question answered:** "Of all the polylines that exist, how many did I find?"

**Example:**
- 12 polylines in ground truth
- Found 8 of them
- Missed 4
- Recall = 8/12 = 0.67 (67%)

**Low Precision, High Recall:**
- Annotator is **thorough** but **not accurate**
- Finds most features but draws extra lines
- Aggressive annotation style

#### F1-Score
```
F1 = 2 × (Precision × Recall) / (Precision + Recall)
```

**Balanced metric** that considers both precision and recall

**Quality Guidelines:**

| F1 Score | Rating | Meaning |
|----------|--------|---------|
| 0.95-1.0 | Excellent | Nearly perfect detection |
| 0.90-0.95 | Very Good | High quality work |
| 0.80-0.90 | Good | Acceptable quality |
| 0.70-0.80 | Acceptable | Needs improvement |
| < 0.70 | Poor | Significant issues |

---

### Matching Strategy

**How polylines are matched:**

1. **Class-based filtering**
   - Only polylines with same label can match
   - "Road" only matches "Road", not "Lane"

2. **Distance calculation**
   - Calculate average distance between each GT-pred pair
   - Only consider pairs where distance ≤ threshold

3. **Greedy matching**
   - Sort all valid pairs by distance (lowest first)
   - Match pair with lowest distance
   - Remove matched polylines from consideration
   - Repeat until no valid pairs remain

**Distance Threshold (Default: 50 pixels):**
- Polylines must have `avg_distance ≤ threshold` to match
- Adjust based on your task:
  - **Precision tasks** (lanes, circuits): 10-30 pixels
  - **General tasks** (roads, paths): 40-60 pixels
  - **Rough tasks** (boundaries): 60-100 pixels

**Example Matching:**
```
Ground Truth Polylines:  GT1(Road), GT2(Road), GT3(Lane)
Predicted Polylines:     P1(Road), P2(Road), P3(Lane), P4(Road)

Step 1: Filter by class
  Road: GT1, GT2 vs P1, P2, P4
  Lane: GT3 vs P3

Step 2: Calculate distances
  GT1-P1: 15px ✓
  GT1-P2: 45px ✓
  GT1-P4: 80px ✗ (> threshold)
  GT2-P1: 35px ✓
  GT2-P2: 20px ✓
  GT2-P4: 55px ✗
  GT3-P3: 25px ✓

Step 3: Greedy matching (lowest distance first)
  Match GT1-P1 (15px) → Remove GT1, P1
  Match GT2-P2 (20px) → Remove GT2, P2
  Match GT3-P3 (25px) → Remove GT3, P3

Result:
  Matches: 3 (GT1-P1, GT2-P2, GT3-P3)
  Unmatched GT: 0
  Unmatched Pred: 1 (P4 is false positive)
```

---

## Interpreting Results

### Quality Benchmarks

**Overall Quality Table:**

| Metric | Excellent | Good | Acceptable | Poor | Very Poor |
|--------|-----------|------|------------|------|-----------|
| **Precision** | > 0.95 | 0.85-0.95 | 0.70-0.85 | 0.60-0.70 | < 0.60 |
| **Recall** | > 0.95 | 0.85-0.95 | 0.70-0.85 | 0.60-0.70 | < 0.60 |
| **F1 Score** | > 0.95 | 0.85-0.95 | 0.70-0.85 | 0.60-0.70 | < 0.60 |
| **Avg Distance** | < 10px | 10-20px | 20-40px | 40-60px | > 60px |
| **Hausdorff** | < 20px | 20-40px | 40-80px | 80-150px | > 150px |
| **Length Sim** | > 0.95 | 0.85-0.95 | 0.70-0.85 | 0.50-0.70 | < 0.50 |

---

### Analysis Workflows

#### 1. Evaluate Overall Submission Quality

```python
import pandas as pd

# Load aggregate report
agg = pd.read_csv('output/polyline_benchmark_aggregate.csv')

# Display key metrics
print(agg[['submission_folder', 'avg_precision', 'avg_recall',
           'avg_f1_score', 'avg_distance', 'avg_length_similarity']])
```

**Example Output:**
```
submission_folder  avg_precision  avg_recall  avg_f1_score  avg_distance  avg_length_similarity
annotator_1        0.9500         0.9200      0.9350        12.50         0.9400
annotator_2        0.8200         0.7800      0.8000        35.20         0.8100
annotator_3        0.7000         0.8500      0.7700        45.50         0.7500
```

**Interpretation:**
- **annotator_1:** Excellent quality (F1=0.935, dist=12.5px) ⭐⭐⭐⭐⭐
- **annotator_2:** Good quality (F1=0.80, dist=35.2px) ⭐⭐⭐
- **annotator_3:** Acceptable, high recall but lower precision ⭐⭐

---

#### 2. Identify Problem Images

```python
# Load summary report
summary = pd.read_csv('output/polyline_benchmark_summary.csv')

# Find images with poor distance metrics
problem_images = summary[summary['avg_distance'] > 40]
print(problem_images[['submission_folder', 'image_name', 'avg_distance',
                      'avg_hausdorff', 'avg_length_similarity']])

# Find images with low F1 score
low_f1 = summary[summary['f1_score'] < 0.7]
print(low_f1[['submission_folder', 'image_name', 'f1_score',
              'num_false_positives', 'num_false_negatives']])
```

**Use:** Identify which specific images need review or re-annotation

---

#### 3. Per-Class Performance Analysis

```python
# Get all class-specific distance columns
distance_cols = [col for col in summary.columns if '_avg_distance' in col]

# Calculate average distance per class
for col in distance_cols:
    class_name = col.replace('_avg_distance', '')
    avg_dist = summary[col].mean()
    print(f"{class_name}: {avg_dist:.2f} pixels")
```

**Example Output:**
```
Road: 15.23 pixels        ✅ Easy to trace
Lane: 22.45 pixels        ✅ Moderate difficulty
Crack: 38.67 pixels       ⚠️ Challenging
Wire: 45.89 pixels        ⚠️ Very challenging
```

**Interpretation:**
- **Road:** Easy class, good accuracy
- **Lane:** Acceptable accuracy
- **Crack:** More difficult, needs attention
- **Wire:** Hardest class, may need better guidelines

**Action:** Provide additional training for challenging classes

---

#### 4. Compare Annotators

```python
# Group by submission folder
comparison = summary.groupby('submission_folder').agg({
    'avg_distance': ['mean', 'std', 'min', 'max'],
    'avg_hausdorff': ['mean', 'std'],
    'avg_length_similarity': 'mean',
    'precision': 'mean',
    'recall': 'mean'
})

print(comparison)
```

**Example Output:**
```
                 avg_distance                      avg_hausdorff        avg_length_sim  precision  recall
                 mean    std   min    max          mean      std      mean               mean       mean
annotator_1      12.5   3.2   8.1   18.3          25.4      5.2      0.94               0.95       0.92
annotator_2      35.2   12.8  15.2  68.5          67.8      22.3     0.81               0.82       0.78
annotator_3      45.5   18.5  20.1  95.3          92.5      35.7     0.75               0.70       0.85
```

**Interpretation:**
- **annotator_1:** Consistent high quality (low std, low distance)
- **annotator_2:** Moderate quality with some variance
- **annotator_3:** Inconsistent (high std), finds polylines but less accurate

---

### Common Patterns and What They Mean

#### Pattern 1: High Quality Work ✅
```
avg_distance: 10 pixels
avg_hausdorff: 25 pixels
avg_length_similarity: 0.95
precision: 0.95
recall: 0.93
f1_score: 0.94
```
**Meaning:** Excellent work! Accurate tracing, complete paths, few errors
**Action:** Use as reference quality benchmark

---

#### Pattern 2: Incomplete Work ⚠️
```
avg_distance: 15 pixels          (good accuracy)
avg_length_similarity: 0.65      (poor - only 65% length)
recall: 0.70                     (missing polylines)
precision: 0.90                  (what they drew is correct)
```
**Meaning:** Annotator traces accurately but doesn't complete full paths or misses some polylines
**Causes:**
- Rushed work
- Stopping annotation early
- Not tracing occluded portions

**Action:**
- Training on completeness
- Clear guidelines on when to stop tracing
- Motivation to complete all polylines

---

#### Pattern 3: Inaccurate Tracing ⚠️
```
avg_distance: 45 pixels          (poor accuracy)
avg_hausdorff: 95 pixels         (major outliers)
avg_length_similarity: 0.92      (good - full length)
recall: 0.88                     (finds most polylines)
precision: 0.85                  (some extras)
```
**Meaning:** Annotator finds polylines and traces full length but with poor accuracy
**Causes:**
- Shaky/imprecise mouse control
- Not zooming in enough
- Rushing through annotation
- Insufficient understanding of requirements

**Action:**
- Training on precision techniques
- Encourage zooming in
- Provide examples of good vs poor tracing
- Slow down, prioritize quality over speed

---

#### Pattern 4: Outlier Issues ⚠️
```
avg_distance: 12 pixels          (excellent)
avg_hausdorff: 85 pixels         (poor - large outliers!)
```
**Meaning:** Overall good but has specific segments/points way off
**Causes:**
- Misclicked endpoints
- One segment traced very wrong
- Extra loops or detours

**Action:**
- Review specific images to find outliers
- Training on careful endpoint placement
- Quality check process

---

#### Pattern 5: Over-Annotation ⚠️
```
precision: 0.65                  (low - many wrong polylines)
recall: 0.95                     (high - finds everything)
num_false_positives: high
```
**Meaning:** Annotator is thorough but draws too many extra polylines
**Causes:**
- Aggressive annotation style
- Marking uncertain features
- Duplicating polylines
- Not understanding what should be annotated

**Action:**
- Training on what NOT to annotate
- Clear inclusion/exclusion criteria
- Examples of false positives

---

#### Pattern 6: Conservative Annotation ⚠️
```
precision: 0.95                  (high - what they drew is correct)
recall: 0.65                     (low - missing many)
num_false_negatives: high
```
**Meaning:** Annotator is careful but misses many polylines
**Causes:**
- Too conservative
- Only annotating very obvious features
- Not zooming in to find subtle polylines

**Action:**
- Encourage thoroughness
- Training on finding subtle features
- Examples of commonly missed polylines

---

### Real-World Example Analysis

**Scenario: Road Lane Marking Project**

**Aggregate Results:**
```csv
submission,num_images,avg_precision,avg_recall,avg_f1,avg_distance,avg_hausdorff,avg_length_sim
team_A,200,0.92,0.89,0.90,15.5,32.0,0.91
team_B,200,0.78,0.85,0.81,28.3,65.5,0.83
team_C,200,0.85,0.72,0.78,22.1,48.2,0.75
```

**Analysis:**

**Team A - High Quality ⭐⭐⭐⭐⭐**
- F1: 0.90 (excellent)
- Distance: 15.5px (very accurate lane tracing)
- Hausdorff: 32px (consistent, no major outliers)
- Length: 0.91 (complete lane markings)
- **Verdict:** Production-ready quality
- **Action:** Use as gold standard

**Team B - Acceptable Quality ⭐⭐⭐**
- F1: 0.81 (good)
- Distance: 28.3px (moderate accuracy)
- Hausdorff: 65.5px (some outlier segments)
- Length: 0.83 (some incomplete markings)
- **Issues:** Moderate tracing accuracy, some outliers
- **Action:** Review training materials, provide examples

**Team C - Needs Improvement ⭐⭐**
- F1: 0.78 (acceptable)
- Recall: 0.72 (missing lanes!)
- Length: 0.75 (only 75% of full length)
- **Issues:** Missing lanes, incomplete tracing
- **Action:** Focus on completeness training

**Per-Class Breakdown for Team B:**
```python
Road_avg_distance: 18.5 pixels      ✅ Good
Lane_avg_distance: 25.2 pixels      ✅ Acceptable
Centerline_avg_distance: 42.8 pixels ❌ Poor
```
**Finding:** Team B struggles with centerlines specifically
**Action:** Additional training on centerline annotation

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: "No polylines found in benchmark XML"
**Error Message:**
```
ValueError: No polylines found in benchmark XML
```

**Cause:**
- Benchmark XML doesn't contain any `<polyline>` elements
- Wrong annotation type (might have boxes/polygons instead)
- XML file is empty or corrupted

**Solution:**
1. Open benchmark `annotations.xml` in text editor
2. Search for `<polyline` - should find matches
3. Verify you exported "CVAT for images 1.1" format
4. Ensure task actually contains polyline annotations, not other types

**Correct XML structure:**
```xml
<annotations>
  <image name="image_001.jpg">
    <polyline label="Road" points="100,200;150,220;200,240">
    </polyline>
  </image>
</annotations>
```

---

#### Issue 2: All avg_distance values are very high
**Symptom:** All distances > 100 pixels, even though annotations look similar

**Possible Causes:**

**Cause A: Different coordinate systems**
- Benchmark and submission exported at different resolutions
- One set rescaled/resized

**Solution:**
- Ensure all tasks use same image resolution
- Re-export from CVAT using same settings
- Verify image dimensions match

**Cause B: Wrong class labels**
- Submission uses different label names than benchmark
- Example: "road" vs "Road" (case sensitive!)

**Solution:**
- Check class label consistency
- Use exact same label names (case-sensitive)
- Review labelmap/classes in both benchmark and submission

**Cause C: Images not matching**
- Comparing different images entirely

**Solution:**
- Check `benchmark_image_name` column
- Verify suffix matching is working
- Ensure image names have consistent suffixes

---

#### Issue 3: High hausdorff but low avg_distance
**Symptom:**
```
avg_distance: 12 pixels (good)
avg_hausdorff: 95 pixels (bad)
```

**Meaning:** This is expected behavior, not a bug!
- Overall tracing is accurate (avg_distance)
- But has at least one major outlier point/segment (hausdorff)

**Common Causes:**
- One endpoint placed incorrectly
- One segment has major deviation
- Extra loop in the path

**Solution:**
1. Find specific problematic images:
   ```python
   problems = df[(df['avg_distance'] < 20) & (df['avg_hausdorff'] > 70)]
   ```
2. Manually review those images
3. Look for outlier points/segments
4. Provide feedback on specific issues

---

#### Issue 4: Low length_similarity but everything looks good
**Symptom:**
```
avg_length_similarity: 0.60
But visually, polylines look correctly traced
```

**Possible Causes:**

**Cause A: Different start/end points**
- Benchmark traces full visible path
- Submission stops at occluded area
- Both are technically "correct" interpretations

**Solution:**
- Clarify annotation guidelines
- Specify when to stop tracing
- Define how to handle occlusions

**Cause B: Extra detail points**
- Submission has many extra vertices for curves
- Benchmark uses fewer points
- Same visual path, different implementations

**Impact:** Length calculation includes all segments, more points = longer total length

**Solution:**
- This is usually acceptable
- Length similarity measures endpoint placement more than vertex count
- If problematic, specify vertex placement guidelines

---

#### Issue 5: num_matches always 0
**Symptom:** No polylines matching despite visible overlap

**Possible Causes:**

**Cause 1: Distance threshold too strict**
- Current threshold: 50 pixels
- Actual distances: 55-80 pixels
- No matches because all exceed threshold

**Solution:**
```python
# In GUI: Increase distance threshold slider
# In code:
results = evaluator.evaluate_all_submissions(distance_threshold=80.0)
```

**Cause 2: Class label mismatch**
- Benchmark labels: "Road", "Lane"
- Submission labels: "road", "lane"
- Case-sensitive matching fails

**Solution:**
- Check exact label names in both XMLs
- Ensure case matches exactly
- Standardize label names

**Cause 3: Image name mismatch**
- No matching benchmark images found
- Check `benchmark_image_name` column shows "no_match"

**Solution:**
- Verify image names
- Check suffix matching logic
- Ensure consistent naming convention

---

#### Issue 6: "Failed to parse XML" error
**Error Message:**
```
ValueError: Failed to parse XML: ...
```

**Possible Causes:**
- XML file is corrupted
- Invalid XML structure
- Encoding issues (special characters)

**Solution:**
1. Open XML in browser or text editor to verify structure
2. Check for special characters in filenames or labels
3. Ensure proper UTF-8 encoding
4. Try re-exporting from CVAT

**Validation:**
```python
import xml.etree.ElementTree as ET

try:
    tree = ET.parse('Benchmark/annotations.xml')
    print("XML is valid!")
except Exception as e:
    print(f"XML parsing failed: {e}")
```

---

#### Issue 7: Missing some polylines in CSV
**Symptom:** CSV has fewer polylines than expected

**Cause:**
- Polylines with < 2 points are skipped (invalid)
- Points string is malformed or empty

**Solution:**
1. Check XML for polylines with empty or invalid points:
   ```xml
   <!-- Valid -->
   <polyline points="100,200;150,220;200,240">

   <!-- Invalid - only 1 point -->
   <polyline points="100,200">

   <!-- Invalid - empty -->
   <polyline points="">
   ```
2. Ensure all polylines have at least 2 points
3. Re-annotate invalid polylines in CVAT

---

## Advanced Features

### Suffix-Based Image Matching

The tool automatically handles different image name prefixes:

**Example:**
- Benchmark: `9_road_centerline_001.jpg`
- Submission: `57_road_centerline_001.jpg`

These will match because suffix `_road_centerline_001` is the same.

**How it works:**
1. Extracts suffix after first underscore
2. Creates mapping: `_road_centerline_001` → `9_road_centerline_001`
3. Matches submission `57_road_centerline_001` using suffix lookup

**When it helps:**
- CVAT tasks with different ID prefixes
- Re-imported tasks with new numbering
- Merged datasets with inconsistent naming

**Requirements:**
- Image names must have at least one underscore
- Suffix after first underscore must match
- Format: `{prefix}_{suffix}`

---

### Per-Class Evaluation

The tool automatically evaluates each class separately:

**Example classes:**
- "Road"
- "Lane Marking"
- "Centerline"
- "Boundary"

**Per-class metrics in CSV:**
- `{ClassName}_avg_distance`: Average distance for this class
- `{ClassName}_avg_hausdorff`: Hausdorff distance for this class
- `{ClassName}_length_similarity`: Length similarity for this class
- `{ClassName}_count`: Number of matched polylines for this class

**Use cases:**
- Identify which classes are hardest to annotate
- Compare annotator performance per class
- Adjust training based on class-specific issues

**Example analysis:**
```python
import pandas as pd

summary = pd.read_csv('output/polyline_benchmark_summary.csv')

# Get all classes
distance_cols = [col for col in summary.columns if '_avg_distance' in col]

for col in distance_cols:
    class_name = col.replace('_avg_distance', '')
    distances = summary[col].dropna()

    print(f"\n{class_name}:")
    print(f"  Mean: {distances.mean():.2f}px")
    print(f"  Std: {distances.std():.2f}px")
    print(f"  Min: {distances.min():.2f}px")
    print(f"  Max: {distances.max():.2f}px")
```

---

### Progress Tracking

**Determinate Progress Bar:**
- Shows actual percentage (0% to 100%)
- Updates in real-time as images are processed
- Example: "Processing annotator_1/road_005.jpg (25/150)"

**What it shows:**
- `annotator_1` = Current submission folder
- `road_005.jpg` = Current image
- `(25/150)` = Image 25 out of 150 total

**Log output provides:**
- Total benchmark images/polylines
- Per-submission statistics
- Final summary with precision/recall/F1

---

## Tips and Best Practices

### 1. Organize Submissions Clearly

Use meaningful folder names:
- ✅ Good: `annotator_john`, `team_A`, `batch_001`
- ❌ Bad: `test`, `new`, `folder1`

### 2. Set Appropriate Distance Threshold

**Task-based recommendations:**

| Task Type | Recommended Threshold | Reasoning |
|-----------|---------------------|-----------|
| Lane detection | 10-20 pixels | High precision needed |
| Road centerlines | 30-50 pixels | Moderate precision |
| Crack detection | 15-30 pixels | Detail important |
| Power lines | 40-60 pixels | General accuracy ok |
| General paths | 50-100 pixels | Approximate tracing |

**Consider:**
- Image resolution (higher res = can use lower threshold)
- Feature width (thin lines = need lower threshold)
- Use case requirements (safety-critical = strict)

### 3. Understand Your Metrics

**Primary metrics by use case:**

**For Detection (finding polylines):**
- Focus on: Precision, Recall, F1-Score
- Goal: High F1 (> 0.90)

**For Tracing Quality (accuracy):**
- Focus on: avg_distance, avg_hausdorff
- Goal: Low distance (task-dependent)

**For Completeness:**
- Focus on: avg_length_similarity, recall
- Goal: High similarity (> 0.90)

### 4. Regular Quality Checks

**Recommended workflow:**
1. Run evaluation after each batch of annotations
2. Review aggregate report for overall trends
3. Identify problem annotators/images
4. Provide specific feedback
5. Re-evaluate after corrections

### 5. Use Both CSV Formats

**Summary CSV (per-image):**
- Identify specific problem images
- Per-class deep dive
- Find outliers
- Detailed quality analysis

**Aggregate CSV (per-submission):**
- Quick annotator comparison
- Overall quality trends
- Report generation
- High-level decisions

### 6. Visualize Results

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load data
summary = pd.read_csv('output/polyline_benchmark_summary.csv')

# Plot distance distribution
plt.figure(figsize=(10, 6))
summary.boxplot(column='avg_distance', by='submission_folder')
plt.ylabel('Average Distance (pixels)')
plt.title('Distance Distribution by Annotator')
plt.suptitle('')  # Remove automatic title
plt.show()

# Plot precision vs recall
plt.figure(figsize=(8, 6))
for sub in summary['submission_folder'].unique():
    sub_df = summary[summary['submission_folder'] == sub]
    plt.scatter(sub_df['recall'], sub_df['precision'], label=sub, alpha=0.6)
plt.xlabel('Recall')
plt.ylabel('Precision')
plt.title('Precision-Recall by Annotator')
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()
```

### 7. Document Your Guidelines

**Create clear annotation guidelines:**
- When to start/stop tracing
- How to handle occlusions
- Vertex placement frequency
- Class definitions
- Quality standards

**Include examples:**
- Good annotations
- Common mistakes
- Edge cases
- Class-specific examples

### 8. Iterative Improvement

```python
# Track improvement over time
batches = ['batch_001', 'batch_002', 'batch_003']

for batch in batches:
    results = evaluate_batch(batch)
    print(f"{batch}: F1={results['f1']:.2f}, Dist={results['avg_dist']:.1f}px")

# Example output:
# batch_001: F1=0.78, Dist=45.2px  (baseline)
# batch_002: F1=0.84, Dist=32.1px  (after training)
# batch_003: F1=0.91, Dist=18.5px  (mastery!)
```

---

## Support

For issues, questions, or suggestions:
1. Check this documentation thoroughly
2. Review error messages in the log window
3. Verify folder structure matches documentation
4. Check XML format is "CVAT for images 1.1"
5. Ensure image names match between benchmark and submission

---

## Appendix: Quick Reference

### Metric Quick Reference

| Metric | Range | Good Value | What it Measures |
|--------|-------|------------|-----------------|
| Precision | 0-1 | > 0.90 | % of drawn polylines that are correct |
| Recall | 0-1 | > 0.90 | % of actual polylines that were found |
| F1 Score | 0-1 | > 0.90 | Balanced detection quality |
| Avg Distance | pixels | < 20px | How closely polyline follows ground truth |
| Hausdorff | pixels | < 40px | Worst-case deviation |
| Length Similarity | 0-1 | > 0.90 | Whether full path was traced |

### Command Reference

```bash
# Run GUI
python cvat_polyline_benchmark.py

# Install dependencies
pip install -r ../requirements.txt

# Quick Python usage
python
>>> from cvat_polyline_benchmark import PolylineBenchmarkEvaluator
>>> evaluator = PolylineBenchmarkEvaluator("Benchmark/annotations.xml", "Submissions")
>>> results = evaluator.evaluate_all_submissions()
```

### File Format Reference

**Required Export Format:** CVAT for images 1.1

**Folder Structure:**
```
Benchmark/annotations.xml          ← Ground truth
Submissions/{name}/annotations.xml ← Each submission
output/                            ← Results
```

**CSV Outputs:**
- `polyline_benchmark_summary.csv` - Per-image details
- `polyline_benchmark_aggregate.csv` - Per-submission summary

---

**Last Updated:** 2025-10-30
**Tool Version:** 1.0
**Compatible CVAT Export:** CVAT for images 1.1
