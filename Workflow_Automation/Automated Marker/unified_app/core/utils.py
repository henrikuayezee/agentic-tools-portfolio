"""
Utility functions shared across all evaluators.
"""

from pathlib import Path
from typing import Dict, List, Optional
import os


def suffix_matching(image_names: List[str]) -> Dict[str, str]:
    """
    Build mapping of suffixes to full image names for flexible matching.

    Handles cases where benchmark and submission have different prefixes:
    - Benchmark: "9_road_001.jpg"
    - Submission: "57_road_001.jpg"
    Both match because suffix "_road_001" is the same.

    Args:
        image_names: List of image names

    Returns:
        Dict mapping suffix -> full image name
    """
    suffix_map = {}
    for image_name in image_names:
        if '_' in image_name:
            # Extract suffix (everything after first underscore)
            suffix = '_' + '_'.join(image_name.split('_')[1:])
            suffix_map[suffix] = image_name
    return suffix_map


def validate_paths(benchmark_path: str,
                  submissions_folder: str,
                  output_folder: str) -> tuple:
    """
    Validate that all required paths exist or can be created.

    Args:
        benchmark_path: Path to benchmark
        submissions_folder: Path to submissions folder
        output_folder: Path to output folder

    Returns:
        Tuple of (Path, Path, Path) for validated paths

    Raises:
        FileNotFoundError: If benchmark or submissions don't exist
        ValueError: If paths are invalid
    """
    # Validate benchmark
    benchmark = Path(benchmark_path)
    if not benchmark.exists():
        raise FileNotFoundError(f"Benchmark path not found: {benchmark_path}")

    # Validate submissions folder
    submissions = Path(submissions_folder)
    if not submissions.exists():
        raise FileNotFoundError(f"Submissions folder not found: {submissions_folder}")
    if not submissions.is_dir():
        raise ValueError(f"Submissions path must be a directory: {submissions_folder}")

    # Validate/create output folder
    output = Path(output_folder)
    if not output.exists():
        output.mkdir(parents=True, exist_ok=True)
    if not output.is_dir():
        raise ValueError(f"Output path must be a directory: {output_folder}")

    return benchmark, submissions, output


def clean_image_name(image_name: str) -> str:
    """
    Clean image name by removing path prefix and extension.

    Args:
        image_name: Raw image name from annotation file

    Returns:
        Cleaned image name
    """
    # Remove path prefix if present
    if '/' in image_name:
        image_name = image_name.split('/')[-1]
    if '\\' in image_name:
        image_name = image_name.split('\\')[-1]

    # Remove common extensions
    for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff']:
        if image_name.lower().endswith(ext):
            image_name = image_name[:-len(ext)]
            break

    return image_name


def format_metric(value, metric_type: str = 'percentage') -> str:
    """
    Format a metric value for display or CSV output.

    Args:
        value: Numeric value to format
        metric_type: Type of metric ('percentage', 'pixels', 'count', 'ratio')

    Returns:
        Formatted string
    """
    if value is None or (isinstance(value, float) and value != value):  # Check for NaN
        return ''

    if metric_type == 'percentage':
        return f"{value:.4f}"
    elif metric_type == 'pixels':
        return f"{value:.2f}"
    elif metric_type == 'count':
        return f"{int(value)}"
    elif metric_type == 'ratio':
        return f"{value:.4f}"
    else:
        return str(value)


def get_submission_folders(submissions_path: Path,
                          validation_func=None) -> List[Path]:
    """
    Get all valid submission folders from submissions directory.

    Args:
        submissions_path: Path to submissions directory
        validation_func: Optional function to validate each folder

    Returns:
        List of valid submission folder paths
    """
    if not submissions_path.exists():
        return []

    submission_folders = []
    for item in submissions_path.iterdir():
        if not item.is_dir():
            continue

        # Apply validation if provided
        if validation_func is None or validation_func(item):
            submission_folders.append(item)

    return sorted(submission_folders)


def count_files_in_folder(folder: Path, pattern: str = '*') -> int:
    """
    Count files matching pattern in a folder.

    Args:
        folder: Folder path
        pattern: Glob pattern (default: '*' for all files)

    Returns:
        Number of matching files
    """
    if not folder.exists() or not folder.is_dir():
        return 0

    return len(list(folder.glob(pattern)))


def ensure_utf8_encoding(text: str) -> str:
    """
    Ensure text is properly UTF-8 encoded.

    Args:
        text: Input text

    Returns:
        UTF-8 encoded text
    """
    if isinstance(text, bytes):
        return text.decode('utf-8', errors='ignore')
    return text
