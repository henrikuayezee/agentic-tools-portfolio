# CVAT Polygon Benchmark Tool

This tool evaluates polygon annotations from multiple annotators against a ground truth benchmark.

## CVAT Export Format Required

**Export Format:** CVAT for images 1.1 (XML format)

When exporting from CVAT:
1. Go to your task
2. Click **"Actions"** → **"Export task dataset"**
3. Select format: **"CVAT for images 1.1"**
4. Download the export

## Folder Structure

```
Polygon/
├── cvat_polygon_benchmark.py    # Main benchmark tool (GUI)
├── Benchmark/
│   └── annotations.xml           # Ground truth annotations (your benchmark)
├── Submissions/
│   ├── 2/
│   │   └── annotations.xml       # Submission from annotator 2
│   ├── 3/
│   │   └── annotations.xml       # Submission from annotator 3
│   └── 4/
│       └── annotations.xml       # Submission from annotator 4
└── output/                       # Results will be saved here
    ├── polygon_benchmark_summary.csv    # Per-image metrics
    └── polygon_benchmark_aggregate.csv  # Per-submission summary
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
python cvat_polygon_benchmark.py
```

### 3. Use the GUI

1. **Benchmark XML:** Browse and select `Benchmark/annotations.xml`
2. **Submissions Folder:** Browse and select the `Submissions/` folder
3. **Output Folder:** Browse and select the `output/` folder
4. **IoU Threshold:** Adjust if needed (default 0.5 is standard)
   - 0.5 = polygons must overlap by at least 50% to be considered a match
   - Higher = stricter matching, Lower = more lenient
5. Click **"Run Benchmark Evaluation"**

### 4. View Results

Two CSV files will be generated in the output folder:

**polygon_benchmark_summary.csv:**
- One row per image per submission
- Detailed metrics for each image
- Columns: submission_folder, image_name, benchmark_image_name, num_gt_polygons, num_pred_polygons, num_matches, precision, recall, f1_score, avg_iou, avg_dice, false_positives, false_negatives, per-class metrics

**polygon_benchmark_aggregate.csv:**
- One row per submission
- Summary statistics across all images
- Columns: submission_folder, num_images, total_gt_polygons, total_pred_polygons, total_matches, avg_precision, avg_recall, avg_f1_score, avg_iou, avg_dice, total_false_positives, total_false_negatives

## Metrics Explained

### Polygon-Specific Metrics

- **IoU (Intersection over Union):** Measures overlap between predicted and ground truth polygons (0 to 1, higher is better)
  - Calculated using polygon area intersection / union
  - More accurate than bounding box IoU for irregular shapes

- **Dice Coefficient:** Alternative similarity metric (0 to 1, higher is better)
  - Formula: 2 × (intersection area) / (sum of areas)
  - More sensitive to size differences than IoU

### Standard Detection Metrics

- **Precision:** Of all the polygons predicted, what percentage were correct? (True Positives / (True Positives + False Positives))
- **Recall:** Of all the ground truth polygons, what percentage were found? (True Positives / (True Positives + False Negatives))
- **F1-Score:** Harmonic mean of precision and recall (balanced metric)
- **False Positives:** Predicted polygons that don't match any ground truth
- **False Negatives:** Ground truth polygons that weren't detected

### Matching Strategy

Two polygons match if:
1. **Same class label** (e.g., both are "Person")
2. **IoU ≥ threshold** (default 0.5)

The tool uses **greedy matching** (highest IoU first) and **suffix-based image name matching** to handle different image prefixes.

## Example Output Summary

```
Submission 2:
  Precision: 95.2%  ✅ Clean work
  Recall: 92.8%     ✅ Found most polygons
  F1 Score: 94.0%   ✅ Excellent overall
  Avg IoU: 0.82     ✅ Accurate shapes
  Avg Dice: 0.88    ✅ Good overlap
  Images evaluated: 50

Submission 3:
  Precision: 88.5%
  Recall: 85.3%
  F1 Score: 86.9%
  Avg IoU: 0.75
  Avg Dice: 0.82
  Images evaluated: 50
```

## Requirements

Install dependencies:
```bash
pip install -r ../requirements.txt
```

Required packages:
- numpy >= 1.24.0
- pandas >= 2.0.0
- shapely >= 2.0.0

## Features

- ✅ **UTF-8 support** - Handles filenames with special characters
- ✅ **Suffix-based matching** - Matches images with different prefixes (e.g., `9_image.jpg` matches `76_image.jpg`)
- ✅ **Progress tracking** - Real-time progress bar showing which image is being processed
- ✅ **Per-class metrics** - Separate evaluation for each object class
- ✅ **Robust geometry** - Uses Shapely for accurate polygon operations
- ✅ **Invalid polygon handling** - Automatically fixes self-intersecting or invalid polygons

## Tips

- **IoU Threshold:** Standard polygon detection uses 0.5, but you can adjust:
  - Use 0.3-0.4 for more lenient evaluation
  - Use 0.6-0.7 for stricter evaluation

- **Polygon Quality:**
  - Higher IoU = better shape accuracy
  - Higher Dice = better size matching

- **Image matching:** The tool automatically handles different image prefixes using suffix matching
