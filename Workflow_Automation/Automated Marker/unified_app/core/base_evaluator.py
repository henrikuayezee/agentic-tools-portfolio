"""
Base Evaluator Abstract Class
Provides common interface for all annotation type evaluators.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
import os


class BaseEvaluator(ABC):
    """
    Abstract base class for all annotation type evaluators.

    All specific evaluators (Segmentation, BBox, Polygon, etc.)
    inherit from this class and implement the abstract methods.
    """

    def __init__(self, benchmark_path: str, submissions_folder: str):
        """
        Initialize evaluator with benchmark and submissions paths.

        Args:
            benchmark_path: Path to benchmark (file or folder depending on type)
            submissions_folder: Path to folder containing all submissions
        """
        self.benchmark_path = Path(benchmark_path)
        self.submissions_folder = Path(submissions_folder)

        # Validate paths
        if not self.benchmark_path.exists():
            raise FileNotFoundError(f"Benchmark path not found: {benchmark_path}")

        if not self.submissions_folder.exists():
            raise FileNotFoundError(f"Submissions folder not found: {submissions_folder}")

        # These will be populated by subclasses
        self.benchmark_data = None
        self.benchmark_suffix_map = {}

    # =========================================================================
    # Abstract Methods - Must be implemented by subclasses
    # =========================================================================

    @abstractmethod
    def parse_benchmark(self) -> Any:
        """
        Parse benchmark annotations.

        Returns:
            Parsed benchmark data (format depends on annotation type)
        """
        pass

    @abstractmethod
    def parse_submission(self, submission_path: Path) -> Any:
        """
        Parse a single submission.

        Args:
            submission_path: Path to submission folder

        Returns:
            Parsed submission data (format depends on annotation type)
        """
        pass

    @abstractmethod
    def evaluate_image(self,
                       image_name: str,
                       gt_data: Any,
                       pred_data: Any,
                       threshold: Optional[float] = None) -> Dict[str, Any]:
        """
        Evaluate a single image.

        Args:
            image_name: Name of the image
            gt_data: Ground truth data for this image
            pred_data: Prediction data for this image
            threshold: Optional threshold parameter (meaning varies by type)

        Returns:
            Dictionary with evaluation metrics
        """
        pass

    @abstractmethod
    def get_default_threshold(self) -> Optional[float]:
        """
        Get default threshold value for this annotation type.

        Returns:
            Default threshold value, or None if not applicable
        """
        pass

    @abstractmethod
    def get_threshold_range(self) -> Optional[tuple]:
        """
        Get valid threshold range (min, max, default).

        Returns:
            Tuple of (min, max, default) or None if not applicable
        """
        pass

    # =========================================================================
    # Common Methods - Shared by all subclasses
    # =========================================================================

    def get_benchmark_image_name(self, submission_image_name: str) -> Optional[str]:
        """
        Get matching benchmark image name using suffix matching.

        Handles cases where benchmark and submission have different prefixes:
        - Benchmark: "9_road_001.jpg"
        - Submission: "57_road_001.jpg"
        Both match because suffix "_road_001" is the same.

        Args:
            submission_image_name: Image name from submission

        Returns:
            Matching benchmark image name, or None if no match
        """
        # Try exact match first
        if submission_image_name in self.benchmark_data:
            return submission_image_name

        # Try suffix matching
        if '_' in submission_image_name:
            suffix = '_' + '_'.join(submission_image_name.split('_')[1:])
            if suffix in self.benchmark_suffix_map:
                return self.benchmark_suffix_map[suffix]

        return None

    def build_suffix_mapping(self, image_names: List[str]) -> Dict[str, str]:
        """
        Build mapping of suffixes to full image names.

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

    def find_submission_folders(self) -> List[Path]:
        """
        Find all valid submission folders.

        Returns:
            List of submission folder paths
        """
        # Subclasses can override this to add specific validation
        submission_folders = [
            f for f in self.submissions_folder.iterdir()
            if f.is_dir() and self.is_valid_submission(f)
        ]
        return submission_folders

    def is_valid_submission(self, submission_folder: Path) -> bool:
        """
        Check if a folder is a valid submission.
        Default: checks if folder is a directory.
        Subclasses can override for specific validation.

        Args:
            submission_folder: Path to check

        Returns:
            True if valid submission, False otherwise
        """
        return submission_folder.is_dir()

    def evaluate_all_submissions(self,
                                threshold: Optional[float] = None,
                                progress_callback: Optional[Callable] = None) -> List[Dict[str, Any]]:
        """
        Evaluate all submissions against benchmark.
        Common workflow shared by all evaluators.

        Args:
            threshold: Evaluation threshold (meaning varies by type)
            progress_callback: Optional callback(current, total, message)

        Returns:
            List of result dictionaries
        """
        # Use default threshold if not provided
        if threshold is None:
            threshold = self.get_default_threshold()

        # Parse benchmark
        self.benchmark_data = self.parse_benchmark()

        # Build suffix mapping if benchmark_data is dict-like
        if isinstance(self.benchmark_data, dict):
            self.benchmark_suffix_map = self.build_suffix_mapping(
                list(self.benchmark_data.keys())
            )

        # Find all submission folders
        submission_folders = self.find_submission_folders()

        if not submission_folders:
            raise ValueError(f"No valid submission folders found in {self.submissions_folder}")

        # Count total images for progress tracking
        total_images = 0
        submission_image_counts = {}

        for submission_folder in submission_folders:
            try:
                submission_data = self.parse_submission(submission_folder)
                if isinstance(submission_data, dict):
                    image_count = len(submission_data)
                else:
                    image_count = 1  # Single evaluation
                submission_image_counts[submission_folder] = image_count
                total_images += image_count
            except Exception as e:
                print(f"Warning: Could not parse {submission_folder.name}: {e}")
                submission_image_counts[submission_folder] = 0

        # Evaluate each submission
        all_results = []
        current_image = 0

        for submission_folder in submission_folders:
            if submission_image_counts[submission_folder] == 0:
                continue

            try:
                submission_data = self.parse_submission(submission_folder)

                # Get image names to evaluate
                if isinstance(submission_data, dict):
                    image_names = sorted(submission_data.keys())
                else:
                    # Single evaluation case
                    image_names = [submission_folder.name]

                # Evaluate each image
                for image_name in image_names:
                    if progress_callback:
                        progress_callback(
                            current_image,
                            total_images,
                            f"Processing {submission_folder.name}/{image_name}"
                        )

                    # Get ground truth
                    benchmark_image_name = self.get_benchmark_image_name(image_name)

                    if benchmark_image_name and isinstance(self.benchmark_data, dict):
                        gt_data = self.benchmark_data.get(benchmark_image_name)
                    else:
                        gt_data = None

                    # Get prediction
                    if isinstance(submission_data, dict):
                        pred_data = submission_data.get(image_name)
                    else:
                        pred_data = submission_data

                    # Evaluate
                    result = self.evaluate_image(
                        image_name,
                        gt_data,
                        pred_data,
                        threshold
                    )

                    # Add metadata
                    result['submission_folder'] = submission_folder.name
                    result['image_name'] = image_name
                    result['benchmark_image_name'] = benchmark_image_name if benchmark_image_name else 'no_match'

                    all_results.append(result)
                    current_image += 1

            except Exception as e:
                print(f"Error evaluating {submission_folder.name}: {e}")
                continue

        return all_results

    def get_annotation_type_name(self) -> str:
        """
        Get the name of this annotation type.
        Default: class name without "Evaluator" suffix.

        Returns:
            Annotation type name (e.g., "Segmentation", "BoundingBox")
        """
        class_name = self.__class__.__name__
        return class_name.replace('Evaluator', '')
