# CVAT Benchmark Tool - Unified Application

**One tool to evaluate all CVAT annotation types**

## Overview

This unified application evaluates annotation quality across all CVAT annotation types:
- **Segmentation** - Pixel-level masks (IoU, Dice)
- **Bounding Box** - Object detection boxes (IoU, mAP)
- **Polygon** - Shape boundaries (IoU, Boundary F1)
- **Keypoint** - Pose/skeleton points (OKS, PCK)
- **Polyline** - Lines/paths (Distance, Hausdorff)

## Features

✅ **Unified Interface** - One GUI for all annotation types
✅ **Modular Architecture** - Easy to extend and maintain
✅ **Consistent Reports** - Same CSV format across types
✅ **Flexible Matching** - Suffix-based image name matching
✅ **Progress Tracking** - Real-time progress updates
✅ **Batch Evaluation** - Evaluate multiple submissions at once

## Installation

```bash
cd unified_app
pip install -r requirements.txt
```

## Quick Start

```bash
# Run the GUI application
python unified_benchmark_tool.py
```

## Usage

1. **Select Annotation Type** from dropdown
2. **Browse** to select:
   - Benchmark (ground truth)
   - Submissions folder (containing all submissions)
   - Output folder (for results)
3. **Adjust threshold** if needed (type-dependent)
4. **Run Evaluation**
5. **View results** in output CSV files

## Architecture

```
unified_app/
├── core/                          # Shared core modules
│   ├── base_evaluator.py         # Abstract base class
│   ├── annotation_types.py       # Type registry
│   ├── report_generator.py       # CSV generation
│   └── utils.py                  # Shared utilities
├── evaluators/                    # Type-specific evaluators
│   ├── segmentation_evaluator.py
│   ├── bbox_evaluator.py
│   ├── polygon_evaluator.py
│   ├── keypoint_evaluator.py
│   └── polyline_evaluator.py
├── gui/                           # GUI components
│   ├── main_window.py
│   └── settings_panels.py
└── unified_benchmark_tool.py      # Main entry point
```

## Output Files

For each evaluation, two CSV files are generated:

### 1. Summary Report (`{type}_benchmark_summary.csv`)
- One row per image per submission
- Detailed metrics for each image
- Per-class breakdowns

### 2. Aggregate Report (`{type}_benchmark_aggregate.csv`)
- One row per submission
- Summary statistics across all images
- Quick comparison view

## Supported Annotation Types

### Segmentation
- **Format:** SegmentationClass/*.png + labelmap.txt
- **Metrics:** IoU, Dice, Per-Class IoU
- **Use:** Semantic/instance segmentation

### Bounding Box
- **Format:** CVAT XML (annotations.xml)
- **Metrics:** IoU, Precision, Recall, F1, mAP
- **Use:** Object detection

### Polygon
- **Format:** CVAT XML (annotations.xml)
- **Metrics:** IoU, Boundary F1, Precision, Recall
- **Use:** Instance segmentation, shape boundaries

### Keypoint
- **Format:** CVAT XML (annotations.xml)
- **Metrics:** OKS, PCK, Precision, Recall, Two-Pass Matching
- **Use:** Pose estimation, skeleton annotation

### Polyline
- **Format:** CVAT XML (annotations.xml)
- **Metrics:** Average Distance, Hausdorff, Length Similarity
- **Use:** Road marking, crack detection, path tracing

## Development Status

### ✅ Completed
- [x] Core architecture (BaseEvaluator, utilities)
- [x] Annotation type registry
- [x] Unified report generator
- [x] Folder structure

### 🔨 In Progress
- [ ] Migrate existing evaluators
- [ ] Build unified GUI
- [ ] Testing and integration

### 📋 Planned
- [ ] Comprehensive documentation
- [ ] CLI interface
- [ ] Batch processing mode
- [ ] Visualization dashboard

## Migration from Individual Tools

The individual tools (in separate folders) are still functional. This unified tool imports and uses their core logic, wrapped in a consistent interface.

**Benefits of Unified Tool:**
- Single installation
- Consistent user experience
- Easier maintenance
- Shared improvements across all types

## Contributing

When adding a new annotation type:

1. Create evaluator in `evaluators/{type}_evaluator.py`
2. Inherit from `BaseEvaluator`
3. Implement abstract methods
4. Register in `core/annotation_types.py`
5. Add to GUI dropdown

## Requirements

- Python 3.7+
- numpy >= 1.24.0
- pandas >= 2.0.0
- opencv-python >= 4.8.0 (for Segmentation/Polygon)
- tkinter (usually included with Python)

## License

[Your License Here]

## Support

For issues or questions:
1. Check the documentation in individual tool folders
2. Review error messages in the log window
3. Verify file formats match requirements

---

**Version:** 1.0.0 (In Development)
**Last Updated:** 2025-10-30
