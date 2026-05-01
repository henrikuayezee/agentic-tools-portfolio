"""
Annotation Type Registry
Central registry of all supported annotation types and their configurations.
"""

from typing import Dict, Any


# =========================================================================
# Annotation Type Registry
# =========================================================================

ANNOTATION_TYPES: Dict[str, Dict[str, Any]] = {
    "Segmentation": {
        "display_name": "Segmentation (Pixel Masks)",
        "description": "Pixel-level semantic/instance segmentation mask comparison",
        "evaluator_class": None,  # Will be set when evaluators are imported
        "input_format": "masks",  # Expects SegmentationClass/*.png folder
        "threshold_name": None,
        "threshold_range": None,  # (min, max, default)
        "metrics": [
            "IoU (Intersection over Union)",
            "Dice Coefficient",
            "Per-Class IoU"
        ],
        "use_cases": [
            "Semantic segmentation quality control",
            "Instance segmentation evaluation",
            "Annotator performance comparison",
            "Training data quality assessment"
        ],
        "file_requirements": {
            "benchmark": "Folder containing SegmentationClass/ and labelmap.txt",
            "submission": "Folder containing SegmentationClass/ and labelmap.txt"
        }
    },

    "Bounding Box": {
        "display_name": "Bounding Box (Rectangles)",
        "description": "Object detection bounding box comparison",
        "evaluator_class": None,
        "input_format": "xml",  # CVAT XML format
        "threshold_name": "IoU Threshold",
        "threshold_range": (0.1, 0.9, 0.5),  # Standard COCO uses 0.5
        "metrics": [
            "IoU (Intersection over Union)",
            "Precision",
            "Recall",
            "F1-Score",
            "mAP (mean Average Precision)"
        ],
        "use_cases": [
            "Object detection model evaluation",
            "Annotator quality assessment",
            "Dataset quality control",
            "Training data validation"
        ],
        "file_requirements": {
            "benchmark": "annotations.xml (CVAT format)",
            "submission": "annotations.xml (CVAT format)"
        }
    },

    "Polygon": {
        "display_name": "Polygon (Shapes)",
        "description": "Polygon shape boundary comparison",
        "evaluator_class": None,
        "input_format": "xml",
        "threshold_name": "IoU Threshold",
        "threshold_range": (0.1, 0.9, 0.5),
        "metrics": [
            "IoU (Intersection over Union)",
            "Boundary F1-Score",
            "Precision",
            "Recall",
            "Average Boundary Distance"
        ],
        "use_cases": [
            "Instance segmentation (polygon format)",
            "Object boundary detection",
            "Shape annotation quality",
            "Precise object delineation"
        ],
        "file_requirements": {
            "benchmark": "annotations.xml (CVAT format)",
            "submission": "annotations.xml (CVAT format)"
        }
    },

    "Keypoint": {
        "display_name": "Keypoint (Pose/Skeleton)",
        "description": "Keypoint/skeleton pose estimation comparison",
        "evaluator_class": None,
        "input_format": "xml",
        "threshold_name": "OKS Threshold",
        "threshold_range": (0.1, 0.9, 0.5),  # Standard COCO uses 0.5-0.95
        "metrics": [
            "OKS (Object Keypoint Similarity)",
            "PCK (Percentage of Correct Keypoints)",
            "Precision",
            "Recall",
            "Per-Keypoint Error",
            "Two-Pass Matching (label mismatches)"
        ],
        "use_cases": [
            "Human pose estimation",
            "Skeleton annotation quality",
            "Keypoint detection evaluation",
            "Annotator training assessment"
        ],
        "file_requirements": {
            "benchmark": "annotations.xml (CVAT format with keypoints)",
            "submission": "annotations.xml (CVAT format with keypoints)"
        },
        "special_features": [
            "Two-pass matching to distinguish label errors vs missing keypoints",
            "Automatic keypoint clustering into instances",
            "Per-keypoint error analysis"
        ]
    },

    "Polyline": {
        "display_name": "Polyline (Lines/Paths)",
        "description": "Polyline path and trajectory comparison",
        "evaluator_class": None,
        "input_format": "xml",
        "threshold_name": "Distance Threshold (pixels)",
        "threshold_range": (10, 200, 50),
        "metrics": [
            "Average Point-to-Line Distance",
            "Hausdorff Distance (worst-case)",
            "Length Similarity",
            "Precision",
            "Recall"
        ],
        "use_cases": [
            "Road/lane marking annotation",
            "Crack detection and tracing",
            "Path/trajectory tracking",
            "Infrastructure mapping (wires, cables)",
            "Natural features (rivers, boundaries)"
        ],
        "file_requirements": {
            "benchmark": "annotations.xml (CVAT format with polylines)",
            "submission": "annotations.xml (CVAT format with polylines)"
        },
        "threshold_guidance": {
            "high_precision": "10-20 pixels (lane detection, circuits)",
            "medium_precision": "30-50 pixels (road centerlines, paths)",
            "low_precision": "60-100 pixels (rough boundaries)"
        }
    }
}


def get_annotation_type_names():
    """
    Get list of all annotation type names.

    Returns:
        List of annotation type names
    """
    return list(ANNOTATION_TYPES.keys())


def get_annotation_type_config(type_name: str) -> Dict[str, Any]:
    """
    Get configuration for specific annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        Configuration dictionary

    Raises:
        KeyError: If type_name not found
    """
    if type_name not in ANNOTATION_TYPES:
        raise KeyError(f"Unknown annotation type: {type_name}")
    return ANNOTATION_TYPES[type_name]


def register_evaluator_class(type_name: str, evaluator_class):
    """
    Register an evaluator class for an annotation type.

    Args:
        type_name: Name of annotation type
        evaluator_class: Evaluator class to register
    """
    if type_name in ANNOTATION_TYPES:
        ANNOTATION_TYPES[type_name]["evaluator_class"] = evaluator_class


def get_evaluator_class(type_name: str):
    """
    Get evaluator class for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        Evaluator class

    Raises:
        KeyError: If type not found
        ValueError: If evaluator not registered
    """
    config = get_annotation_type_config(type_name)
    evaluator_class = config.get("evaluator_class")

    if evaluator_class is None:
        raise ValueError(f"Evaluator not registered for type: {type_name}")

    return evaluator_class


def get_threshold_config(type_name: str) -> tuple:
    """
    Get threshold configuration for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        Tuple of (threshold_name, min, max, default) or (None, None, None, None)
    """
    config = get_annotation_type_config(type_name)
    threshold_name = config.get("threshold_name")
    threshold_range = config.get("threshold_range")

    if threshold_name and threshold_range:
        return (threshold_name, *threshold_range)
    else:
        return (None, None, None, None)


def get_display_name(type_name: str) -> str:
    """
    Get display name for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        Display name
    """
    config = get_annotation_type_config(type_name)
    return config.get("display_name", type_name)


def get_description(type_name: str) -> str:
    """
    Get description for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        Description
    """
    config = get_annotation_type_config(type_name)
    return config.get("description", "")


def get_metrics(type_name: str) -> list:
    """
    Get list of metrics for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        List of metric names
    """
    config = get_annotation_type_config(type_name)
    return config.get("metrics", [])


def get_use_cases(type_name: str) -> list:
    """
    Get list of use cases for annotation type.

    Args:
        type_name: Name of annotation type

    Returns:
        List of use cases
    """
    config = get_annotation_type_config(type_name)
    return config.get("use_cases", [])
