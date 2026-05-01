# CVAT Bounding Box Benchmark Tool

This tool evaluates bounding box annotations from multiple annotators against a ground truth benchmark.

## CVAT Export Format Required

**Export Format:** CVAT for images 1.1 (XML format)

When exporting from CVAT:
1. Go to your task
2. Click "Actions" → "Export task dataset"
3. Select format: **CVAT for images 1.1**
4. Download the export (you'll get annotations.xml)

## Folder Structure

```
Bounding Box/
├── cvat_bbox_benchmark.py       # Main benchmark tool (GUI)
├── Benchmark/
│   └── annotations.xml          # Ground truth annotations (your benchmark)
├── Submissions/
│   ├── 2/
│   │   └── annotations.xml      # Submission from annotator 2
│   ├── 3/
│   │   └── annotations.xml      # Submission from annotator 3
│   └── 4/
│       └── annotations.xml      # Submission from annotator 4
└── output/                      # Results will be saved here
    ├── bbox_benchmark_summary.csv    # Per-image metrics
    └── bbox_benchmark_aggregate.csv  # Per-submission summary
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
python cvat_bbox_benchmark.py
```

### 3. Use the GUI

1. **Benchmark XML:** Browse and select `Benchmark/annotations.xml`
2. **Submissions Folder:** Browse and select the `Submissions/` folder
3. **Output Folder:** Browse and select the `output/` folder
4. **IoU Threshold:** Adjust if needed (default 0.5 is standard)
   - 0.5 = boxes must overlap by at least 50% to be considered a match
   - Higher = stricter matching, Lower = more lenient
5. Click **"Run Benchmark Evaluation"**

### 4. View Results

Two CSV files will be generated in the output folder:

**bbox_benchmark_summary.csv:**
- One row per image per submission
- Detailed metrics for each image
- Columns: submission_folder, image_name, num_gt_boxes, num_pred_boxes, num_matches, precision, recall, f1_score, avg_iou, false_positives, false_negatives, per-class metrics

**bbox_benchmark_aggregate.csv:**
- One row per submission
- Summary statistics across all images
- Columns: submission_folder, num_images, total_gt_boxes, total_pred_boxes, total_matches, avg_precision, avg_recall, avg_f1_score, avg_iou, total_false_positives, total_false_negatives

## Metrics Explained

- **IoU (Intersection over Union):** Measures overlap between predicted and ground truth boxes (0 to 1, higher is better)
- **Precision:** Of all the boxes predicted, what percentage were correct? (True Positives / (True Positives + False Positives))
- **Recall:** Of all the ground truth boxes, what percentage were found? (True Positives / (True Positives + False Negatives))
- **F1-Score:** Harmonic mean of precision and recall (balanced metric)
- **False Positives:** Predicted boxes that don't match any ground truth
- **False Negatives:** Ground truth boxes that weren't detected

## Example Output Summary

```
Submission 2:
  Precision: 95.2%
  Recall: 92.8%
  F1 Score: 94.0%
  Avg IoU: 0.82
  Images evaluated: 50

Submission 3:
  Precision: 88.5%
  Recall: 85.3%
  F1 Score: 86.9%
  Avg IoU: 0.75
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
- opencv-python >= 4.8.0

## Tips

- **IoU Threshold:** Standard object detection uses 0.5, but you can adjust:
  - Use 0.3-0.4 for more lenient evaluation
  - Use 0.7-0.8 for stricter evaluation
- **Class-specific metrics:** The tool automatically calculates per-class IoU scores
- **Matching algorithm:** Uses greedy matching (highest IoU first)
- **Image names:** The tool automatically cleans image names to match between benchmark and submissions
