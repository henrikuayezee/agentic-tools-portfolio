# CVAT Polyline Benchmark Tool

This tool evaluates polyline annotations (lines/paths) from multiple annotators against a ground truth benchmark.

## CVAT Export Format Required

**Export Format:** CVAT for images 1.1 (XML format)

When exporting from CVAT:
1. Go to your task
2. Click **"Actions"** → **"Export task dataset"**
3. Select format: **"CVAT for images 1.1"**
4. Download the export

## Folder Structure

```
Polyline/
├── cvat_polyline_benchmark.py   # Main benchmark tool (GUI)
├── Benchmark/
│   └── annotations.xml            # Ground truth annotations (your benchmark)
├── Submissions/
│   ├── 2/
│   │   └── annotations.xml        # Submission from annotator 2
│   ├── 3/
│   │   └── annotations.xml        # Submission from annotator 3
│   └── 4/
│       └── annotations.xml        # Submission from annotator 4
└── output/                        # Results will be saved here
    ├── polyline_benchmark_summary.csv    # Per-image metrics
    └── polyline_benchmark_aggregate.csv  # Per-submission summary
```

## How to Use

### 1. Prepare Your Data

**Benchmark (Ground Truth):**
- Export your benchmark task from CVAT as "CVAT for images 1.1"
- Place the `annotations.xml` file in the `Benchmark/` folder

**Submissions:**
- For each annotator, export their task as "CVAT for images 1.1"
- Create a folder for each submission (e.g., `Submissions/2/`, `Submissions/3/`)
- Place each annotator's `annotations.xml` in their respective folder

### 2. Run the Tool

```bash
python cvat_polyline_benchmark.py
```

### 3. Use the GUI

1. **Benchmark XML:** Browse and select `Benchmark/annotations.xml`
2. **Submissions Folder:** Browse and select the `Submissions/` folder
3. **Output Folder:** Browse and select the `output/` folder
4. **Distance Threshold:** Adjust if needed (default 50 pixels)
   - Maximum average distance for matching polylines
   - Lower = stricter matching, Higher = more lenient
5. Click **"Run Benchmark Evaluation"**

### 4. View Results

Two CSV files will be generated in the output folder:

**polyline_benchmark_summary.csv:**
- One row per image per submission
- Detailed metrics for each image
- Columns: submission_folder, image_name, benchmark_image_name, num_gt_polylines, num_pred_polylines, num_matches, precision, recall, f1_score, avg_distance, avg_hausdorff, avg_length_similarity, false_positives, false_negatives, per-class metrics

**polyline_benchmark_aggregate.csv:**
- One row per submission
- Summary statistics across all images
- Columns: submission_folder, num_images, total_gt_polylines, total_pred_polylines, total_matches, avg_precision, avg_recall, avg_f1_score, avg_distance, avg_hausdorff, avg_length_similarity, total_false_positives, total_false_negatives

## Metrics Explained

### Polyline-Specific Metrics

**Average Distance:**
- Average point-to-line distance between polylines
- Measures how closely the annotated line follows the ground truth
- In pixels - lower is better
- Example: 15.5 pixels means polylines are off by ~15 pixels on average

**Hausdorff Distance:**
- Maximum distance from any point on one polyline to the other
- Measures worst-case deviation
- In pixels - lower is better
- More sensitive to outliers than average distance
- Example: 50 pixels means the furthest point is 50 pixels away

**Length Similarity:**
- Ratio of shorter length to longer length
- Range: 0 to 1 (1 = same length)
- Measures if annotator traced full path vs partial
- Example: 0.85 means polylines have 85% length match

### Standard Detection Metrics

**Precision:** Of all the polylines predicted, what percentage were correct?
- Formula: True Positives / (True Positives + False Positives)

**Recall:** Of all the ground truth polylines, what percentage were found?
- Formula: True Positives / (True Positives + False Negatives)

**F1-Score:** Harmonic mean of precision and recall (balanced metric)

**False Positives:** Predicted polylines that don't match any ground truth

**False Negatives:** Ground truth polylines that weren't detected

### Matching Strategy

Two polylines match if:
1. **Same class label** (e.g., both are "Road")
2. **Average distance ≤ threshold** (default 50 pixels)

The tool uses **greedy matching** (lowest distance first) and **suffix-based image name matching** to handle different image prefixes.

## Example Output Summary

```
Submission 2:
  Precision: 95.2%     ✅ Clean work
  Recall: 92.8%        ✅ Found most polylines
  F1 Score: 94.0%      ✅ Excellent overall
  Avg Distance: 12.5   ✅ Very accurate tracing
  Length Similarity: 0.94  ✅ Complete paths
  Images evaluated: 50

Submission 3:
  Precision: 78.5%
  Recall: 75.3%
  F1 Score: 76.9%
  Avg Distance: 35.2   ⚠️ Moderate accuracy
  Length Similarity: 0.72  ⚠️ Some incomplete paths
  Images evaluated: 50
```

## Use Cases

Polylines are commonly used for:
- **Road/lane marking** - Tracing centerlines, lane boundaries
- **Cracks/defects** - Marking cracks in walls, pavement
- **Paths/trajectories** - Movement paths, routes
- **Wires/cables** - Power lines, cables
- **Rivers/boundaries** - Natural features

## Requirements

Install dependencies:
```bash
pip install -r ../requirements.txt
```

Required packages:
- numpy >= 1.24.0
- pandas >= 2.0.0

## Features

- ✅ **UTF-8 support** - Handles filenames with special characters
- ✅ **Suffix-based matching** - Matches images with different prefixes
- ✅ **Progress tracking** - Real-time progress bar
- ✅ **Per-class metrics** - Separate evaluation for each polyline class
- ✅ **Distance-based metrics** - Hausdorff and average distance
- ✅ **Length similarity** - Detect incomplete or over-traced paths

## Tips

**Distance Threshold:**
- Roads/lanes: 20-50 pixels (need precision)
- Cracks: 10-30 pixels (need high accuracy)
- General paths: 50-100 pixels (more lenient)
- Consider image resolution when setting

**Understanding Results:**
- **Low avg_distance** = accurate tracing along path
- **High hausdorff** = some points are very far off (outliers)
- **Low length_similarity** = incomplete or over-traced paths
- **High precision, low recall** = annotator is careful but misses some
- **Low precision, high recall** = annotator finds most but draws extra lines

**Common Issues:**
- **High distance:** Path traced incorrectly or offset
- **Low length similarity:** Annotator didn't trace full path
- **Missing polylines:** Annotator overlooked some lines
