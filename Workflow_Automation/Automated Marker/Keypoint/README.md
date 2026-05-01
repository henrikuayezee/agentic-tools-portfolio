# CVAT Keypoint Benchmark Tool

This tool evaluates keypoint/skeleton annotations from multiple annotators against a ground truth benchmark.

## CVAT Export Format Required

**Export Format:** CVAT for images 1.1 (XML format)

When exporting from CVAT:
1. Go to your task
2. Click **"Actions"** → **"Export task dataset"**
3. Select format: **"CVAT for images 1.1"**
4. Download the export

## Folder Structure

```
Keypoint/
├── cvat_keypoint_benchmark.py   # Main benchmark tool (GUI)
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
    ├── keypoint_benchmark_summary.csv    # Per-image metrics
    └── keypoint_benchmark_aggregate.csv  # Per-submission summary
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
python cvat_keypoint_benchmark.py
```

### 3. Use the GUI

1. **Benchmark XML:** Browse and select `Benchmark/annotations.xml`
2. **Submissions Folder:** Browse and select the `Submissions/` folder
3. **Output Folder:** Browse and select the `output/` folder
4. **OKS Threshold:** Adjust if needed (default 0.5 is standard)
   - OKS = Object Keypoint Similarity
   - 0.5 = instances must have at least 50% OKS to be considered a match
   - Higher = stricter matching, Lower = more lenient
5. Click **"Run Benchmark Evaluation"**

### 4. View Results

Two CSV files will be generated in the output folder:

**keypoint_benchmark_summary.csv:**
- One row per image per submission
- Detailed metrics for each image
- Columns: submission_folder, image_name, benchmark_image_name, num_gt_instances, num_pred_instances, num_matches, precision, recall, f1_score, avg_oks, avg_pck, false_positives, false_negatives, per-keypoint average errors

**keypoint_benchmark_aggregate.csv:**
- One row per submission
- Summary statistics across all images
- Columns: submission_folder, num_images, total_gt_instances, total_pred_instances, total_matches, avg_precision, avg_recall, avg_f1_score, avg_oks, avg_pck, total_false_positives, total_false_negatives

## Metrics Explained

### Keypoint-Specific Metrics

**OKS (Object Keypoint Similarity):**
- Similar to IoU but for keypoints
- Measures how well predicted keypoints align with ground truth
- Range: 0 to 1 (higher is better)
- Accounts for:
  - Distance between corresponding keypoints
  - Instance scale (larger instances allow more tolerance)
  - Keypoint-specific difficulty (some keypoints are harder to localize)
- Formula: `OKS = mean(exp(-distance²/(2×scale²×sigma²)))` for all visible keypoints

**PCK (Percentage of Correct Keypoints):**
- Percentage of keypoints within an acceptable distance
- A keypoint is "correct" if distance < threshold × scale
- Range: 0 to 1 (higher is better)
- More intuitive than OKS

**Per-Keypoint Average Errors:**
- Average distance error (in pixels) for each keypoint type
- Example columns: `Left_Elbow_avg_error`, `Right_Knee_avg_error`
- Lower is better
- Helps identify which keypoints are hardest to annotate accurately

### Standard Detection Metrics

**Precision:** Of all the instances predicted, what percentage were correct?
- Formula: True Positives / (True Positives + False Positives)

**Recall:** Of all the ground truth instances, what percentage were found?
- Formula: True Positives / (True Positives + False Negatives)

**F1-Score:** Harmonic mean of precision and recall (balanced metric)

**False Positives:** Predicted instances that don't match any ground truth

**False Negatives:** Ground truth instances that weren't detected

### Matching Strategy

Two keypoint instances match if:
1. **OKS ≥ threshold** (default 0.5)
2. Uses **greedy matching** (highest OKS first)
3. Each instance can only match once

The tool uses **suffix-based image name matching** to handle different image prefixes.

## Example Output Summary

```
Submission 2:
  Precision: 94.2%  ✅ Clean work
  Recall: 88.5%     ✅ Found most instances
  F1 Score: 91.3%   ✅ Excellent overall
  Avg OKS: 0.85     ✅ Accurate keypoints
  Avg PCK: 0.92     ✅ Most keypoints correct
  Images evaluated: 50

Submission 3:
  Precision: 76.3%
  Recall: 71.2%
  F1 Score: 73.7%
  Avg OKS: 0.68
  Avg PCK: 0.78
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

## Features

- ✅ **UTF-8 support** - Handles filenames with special characters
- ✅ **Suffix-based matching** - Matches images with different prefixes
- ✅ **Progress tracking** - Real-time progress bar
- ✅ **Per-keypoint metrics** - See which keypoints have highest errors
- ✅ **OKS metric** - Industry-standard keypoint similarity measure
- ✅ **PCK metric** - Intuitive percentage of correct keypoints
- ✅ **Occlusion handling** - Automatically handles occluded/invisible keypoints

## Tips

**OKS Threshold:**
- Standard: 0.5 (50% similarity required)
- Lenient: 0.3-0.4 (for harder poses)
- Strict: 0.6-0.7 (for high-quality requirements)

**Understanding Results:**
- **High OKS** = keypoints are well-positioned
- **Low per-keypoint errors** = accurate localization
- **High PCK** = most keypoints within acceptable range

**Common Issues:**
- **High errors on certain keypoints:** Some keypoints are inherently harder (e.g., wrists, ankles)
- **Low recall:** Annotator missed instances
- **Low precision:** Annotator marked incorrect instances
