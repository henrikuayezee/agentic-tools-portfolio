"""
CVAT Bounding Box Benchmark Tool
Compares annotator bounding box submissions against benchmark ground truth.
Works with CVAT XML export format containing bounding boxes.
"""

import os
import cv2
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from threading import Thread
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import xml.etree.ElementTree as ET

# Import contamination detector
try:
    from annotation_contamination_detector import ContaminationDetector
except ImportError:
    ContaminationDetector = None


class BoundingBox:
    """Represents a bounding box annotation."""

    def __init__(self, xtl: float, ytl: float, xbr: float, ybr: float,
                 label: str, attributes: Dict = None):
        """
        Initialize bounding box.

        Args:
            xtl: Top-left x coordinate
            ytl: Top-left y coordinate
            xbr: Bottom-right x coordinate
            ybr: Bottom-right y coordinate
            label: Class label
            attributes: Optional attributes dict
        """
        self.xtl = float(xtl)
        self.ytl = float(ytl)
        self.xbr = float(xbr)
        self.ybr = float(ybr)
        self.label = label
        self.attributes = attributes or {}

    @property
    def width(self) -> float:
        """Get box width."""
        return self.xbr - self.xtl

    @property
    def height(self) -> float:
        """Get box height."""
        return self.ybr - self.ytl

    @property
    def area(self) -> float:
        """Get box area."""
        return self.width * self.height

    @property
    def center(self) -> Tuple[float, float]:
        """Get box center coordinates."""
        return ((self.xtl + self.xbr) / 2, (self.ytl + self.ybr) / 2)

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'xtl': self.xtl,
            'ytl': self.ytl,
            'xbr': self.xbr,
            'ybr': self.ybr,
            'label': self.label,
            'width': self.width,
            'height': self.height,
            'area': self.area
        }

    def __repr__(self):
        return f"BBox({self.label}, [{self.xtl:.1f}, {self.ytl:.1f}, {self.xbr:.1f}, {self.ybr:.1f}])"


class CVATBBoxParser:
    """Parse CVAT XML annotations containing bounding boxes."""

    @staticmethod
    def parse(xml_path: str) -> Dict[str, List[BoundingBox]]:
        """
        Parse CVAT XML to extract bounding boxes.

        Args:
            xml_path: Path to annotations.xml

        Returns:
            Dict mapping image_name -> List[BoundingBox]
        """
        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        try:
            # Use UTF-8 encoding for XML parsing
            tree = ET.parse(xml_path, parser=ET.XMLParser(encoding='utf-8'))
            root = tree.getroot()

            image_to_boxes = {}

            # Parse each image
            for image in root.findall('.//image'):
                image_name = image.get('name', '')

                # Clean image name (remove path prefix, extension)
                if '/' in image_name:
                    image_name = image_name.split('/')[-1]
                image_name = image_name.replace('.jpg', '').replace('.png', '')

                boxes = []

                # Parse all boxes in this image
                for box in image.findall('.//box'):
                    label = box.get('label', '')
                    xtl = box.get('xtl')
                    ytl = box.get('ytl')
                    xbr = box.get('xbr')
                    ybr = box.get('ybr')

                    if all(v is not None for v in [xtl, ytl, xbr, ybr, label]):
                        # Parse attributes
                        attributes = {}
                        for attr in box.findall('.//attribute'):
                            attr_name = attr.get('name', '')
                            attr_value = attr.text
                            if attr_name and attr_value:
                                attributes[attr_name] = attr_value

                        bbox = BoundingBox(xtl, ytl, xbr, ybr, label, attributes)
                        boxes.append(bbox)

                image_to_boxes[image_name] = boxes

            return image_to_boxes

        except Exception as e:
            raise ValueError(f"Failed to parse XML: {e}")


class IoUCalculator:
    """Calculate IoU metrics for bounding boxes."""

    @staticmethod
    def calculate_iou(box1: BoundingBox, box2: BoundingBox) -> float:
        """
        Calculate Intersection over Union for two bounding boxes.

        Args:
            box1: First bounding box
            box2: Second bounding box

        Returns:
            IoU score [0, 1]
        """
        # Calculate intersection rectangle
        x_left = max(box1.xtl, box2.xtl)
        y_top = max(box1.ytl, box2.ytl)
        x_right = min(box1.xbr, box2.xbr)
        y_bottom = min(box1.ybr, box2.ybr)

        # Check if there is intersection
        if x_right < x_left or y_bottom < y_top:
            return 0.0

        # Calculate intersection area
        intersection_area = (x_right - x_left) * (y_bottom - y_top)

        # Calculate union area
        box1_area = box1.area
        box2_area = box2.area
        union_area = box1_area + box2_area - intersection_area

        if union_area == 0:
            return 0.0

        return float(intersection_area / union_area)

    @staticmethod
    def calculate_center_distance(box1: BoundingBox, box2: BoundingBox) -> float:
        """
        Calculate Euclidean distance between box centers.

        Args:
            box1: First bounding box
            box2: Second bounding box

        Returns:
            Distance in pixels
        """
        c1x, c1y = box1.center
        c2x, c2y = box2.center
        return np.sqrt((c1x - c2x)**2 + (c1y - c2y)**2)


class BoxMatcher:
    """Match predicted boxes to ground truth boxes."""

    @staticmethod
    def match_boxes(gt_boxes: List[BoundingBox],
                   pred_boxes: List[BoundingBox],
                   iou_threshold: float = 0.5) -> Dict:
        """
        Match predicted boxes to ground truth using IoU threshold.
        Uses greedy matching: highest IoU first.

        Args:
            gt_boxes: Ground truth boxes
            pred_boxes: Predicted boxes
            iou_threshold: Minimum IoU for a match

        Returns:
            Dict with matching results and metrics
        """
        iou_calc = IoUCalculator()

        # Filter boxes by class
        gt_by_class = {}
        pred_by_class = {}

        for box in gt_boxes:
            if box.label not in gt_by_class:
                gt_by_class[box.label] = []
            gt_by_class[box.label].append(box)

        for box in pred_boxes:
            if box.label not in pred_by_class:
                pred_by_class[box.label] = []
            pred_by_class[box.label].append(box)

        # Match boxes per class
        matches = []
        unmatched_gt = []
        unmatched_pred = []

        all_classes = set(gt_by_class.keys()) | set(pred_by_class.keys())

        for class_name in all_classes:
            gt_class = gt_by_class.get(class_name, [])
            pred_class = pred_by_class.get(class_name, [])

            # Create IoU matrix
            iou_matrix = np.zeros((len(gt_class), len(pred_class)))
            for i, gt_box in enumerate(gt_class):
                for j, pred_box in enumerate(pred_class):
                    iou_matrix[i, j] = iou_calc.calculate_iou(gt_box, pred_box)

            # Greedy matching
            matched_gt = set()
            matched_pred = set()

            # Sort by IoU (highest first)
            iou_pairs = []
            for i in range(len(gt_class)):
                for j in range(len(pred_class)):
                    if iou_matrix[i, j] >= iou_threshold:
                        iou_pairs.append((iou_matrix[i, j], i, j))

            iou_pairs.sort(reverse=True)

            for iou_score, i, j in iou_pairs:
                if i not in matched_gt and j not in matched_pred:
                    matches.append({
                        'gt_box': gt_class[i],
                        'pred_box': pred_class[j],
                        'iou': iou_score,
                        'class': class_name
                    })
                    matched_gt.add(i)
                    matched_pred.add(j)

            # Track unmatched boxes
            for i, box in enumerate(gt_class):
                if i not in matched_gt:
                    unmatched_gt.append(box)

            for j, box in enumerate(pred_class):
                if j not in matched_pred:
                    unmatched_pred.append(box)

        # Calculate metrics
        num_matches = len(matches)
        num_gt = len(gt_boxes)
        num_pred = len(pred_boxes)

        precision = num_matches / num_pred if num_pred > 0 else 0.0
        recall = num_matches / num_gt if num_gt > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        avg_iou = np.mean([m['iou'] for m in matches]) if matches else 0.0

        return {
            'matches': matches,
            'unmatched_gt': unmatched_gt,
            'unmatched_pred': unmatched_pred,
            'num_matches': num_matches,
            'num_gt': num_gt,
            'num_pred': num_pred,
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score,
            'avg_iou': avg_iou
        }


class BBoxBenchmarkEvaluator:
    """Main benchmark evaluation engine for bounding boxes."""

    def __init__(self, benchmark_xml: str, submissions_folder: str):
        """
        Initialize evaluator.

        Args:
            benchmark_xml: Path to benchmark annotations.xml
            submissions_folder: Path to folder containing submission folders
        """
        self.benchmark_xml = Path(benchmark_xml)
        self.submissions_folder = Path(submissions_folder)

        if not self.benchmark_xml.exists():
            raise FileNotFoundError(f"Benchmark XML not found: {benchmark_xml}")

        # Parse benchmark annotations
        self.benchmark_boxes = CVATBBoxParser.parse(str(self.benchmark_xml))

        if not self.benchmark_boxes:
            raise ValueError("No bounding boxes found in benchmark XML")

        # Build suffix mapping for benchmark images
        self.benchmark_suffix_map = self._build_suffix_mapping(self.benchmark_boxes)

    def _build_suffix_mapping(self, image_boxes: Dict[str, List[BoundingBox]]) -> Dict[str, str]:
        """
        Build mapping of suffixes to full image names.
        E.g., {'_akshay-chauhan-uMx6jgmnR2s-unsplash': '9_akshay-chauhan-uMx6jgmnR2s-unsplash'}

        Args:
            image_boxes: Dict mapping image_name -> List[BoundingBox]

        Returns:
            Dict mapping suffix -> full image name
        """
        suffix_map = {}
        for image_name in image_boxes.keys():
            if '_' in image_name:
                # Extract suffix (everything after first underscore)
                suffix = '_' + '_'.join(image_name.split('_')[1:])
                suffix_map[suffix] = image_name
        return suffix_map

    def get_benchmark_image_name(self, submission_image_name: str) -> Optional[str]:
        """
        Get matching benchmark image name using suffix matching.

        Args:
            submission_image_name: Image name from submission

        Returns:
            Matching benchmark image name, or None if no match
        """
        # Try exact match first
        if submission_image_name in self.benchmark_boxes:
            return submission_image_name

        # Try suffix matching
        if '_' in submission_image_name:
            suffix = '_' + '_'.join(submission_image_name.split('_')[1:])
            if suffix in self.benchmark_suffix_map:
                return self.benchmark_suffix_map[suffix]

        return None

    def evaluate_submission(self, submission_xml: str, iou_threshold: float = 0.5) -> List[Dict]:
        """
        Evaluate a single submission against benchmark.

        Args:
            submission_xml: Path to submission annotations.xml
            iou_threshold: IoU threshold for matching boxes

        Returns:
            List of result dicts, one per image
        """
        # Parse submission annotations
        submission_boxes = CVATBBoxParser.parse(submission_xml)

        # Detect contamination (multiple annotation types)
        contamination_results = {}
        if ContaminationDetector:
            try:
                detector = ContaminationDetector('box')
                contamination_results = detector.detect_from_xml(submission_xml)
            except Exception as e:
                print(f"Warning: Contamination detection failed: {e}")

        results = []
        matcher = BoxMatcher()

        # Get all images (union of benchmark and submission)
        all_images = set(self.benchmark_boxes.keys()) | set(submission_boxes.keys())

        for image_name in sorted(all_images):
            gt_boxes = self.benchmark_boxes.get(image_name, [])
            pred_boxes = submission_boxes.get(image_name, [])

            # Match boxes
            match_result = matcher.match_boxes(gt_boxes, pred_boxes, iou_threshold)

            result = {
                'image_name': image_name,
                'num_gt_boxes': match_result['num_gt'],
                'num_pred_boxes': match_result['num_pred'],
                'num_matches': match_result['num_matches'],
                'precision': match_result['precision'],
                'recall': match_result['recall'],
                'f1_score': match_result['f1_score'],
                'avg_iou': match_result['avg_iou'],
                'num_false_positives': len(match_result['unmatched_pred']),
                'num_false_negatives': len(match_result['unmatched_gt']),
                'status': 'success'
            }

            # Add per-class metrics
            class_metrics = {}
            for match in match_result['matches']:
                class_name = match['class']
                if class_name not in class_metrics:
                    class_metrics[class_name] = {'ious': [], 'count': 0}
                class_metrics[class_name]['ious'].append(match['iou'])
                class_metrics[class_name]['count'] += 1

            for class_name, metrics in class_metrics.items():
                result[f'{class_name}_avg_iou'] = np.mean(metrics['ious'])
                result[f'{class_name}_count'] = metrics['count']

            # Add contamination information
            if contamination_results:
                contamination_info = contamination_results.get(
                    image_name.replace('.jpg', '').replace('.png', ''),
                    {'contaminated': False, 'extra_types': [], 'found_types': []}
                )
                result['contaminated'] = contamination_info['contaminated']
                result['extra_annotation_types'] = ','.join(contamination_info['extra_types'])
                result['found_annotation_types'] = ','.join(contamination_info['found_types'])
            else:
                result['contaminated'] = False
                result['extra_annotation_types'] = ''
                result['found_annotation_types'] = 'box'

            results.append(result)

        return results

    def evaluate_all_submissions(self, iou_threshold: float = 0.5, progress_callback=None) -> List[Dict]:
        """
        Evaluate all submissions in submissions folder.

        Args:
            iou_threshold: IoU threshold for matching boxes
            progress_callback: Optional callback function(current, total, message)

        Returns:
            List of all results from all submissions
        """
        all_results = []

        # Find all submission folders containing annotations.xml
        submission_folders = [f for f in self.submissions_folder.iterdir()
                            if f.is_dir() and (f / "annotations.xml").exists()]

        # Count total images
        total_images = 0
        for submission_folder in submission_folders:
            submission_xml = submission_folder / "annotations.xml"
            try:
                submission_boxes = CVATBBoxParser.parse(str(submission_xml))
                total_images += len(submission_boxes)
            except Exception:
                continue

        current_image = 0

        for submission_folder in submission_folders:
            submission_xml = submission_folder / "annotations.xml"

            try:
                # Parse submission annotations
                submission_boxes = CVATBBoxParser.parse(str(submission_xml))

                results = []
                matcher = BoxMatcher()

                # Process each submission image
                for submission_image_name in sorted(submission_boxes.keys()):
                    if progress_callback:
                        progress_callback(current_image, total_images,
                                        f"Processing {submission_folder.name}/{submission_image_name}")

                    # Get matching benchmark image using suffix matching
                    benchmark_image_name = self.get_benchmark_image_name(submission_image_name)

                    if benchmark_image_name:
                        gt_boxes = self.benchmark_boxes.get(benchmark_image_name, [])
                        pred_boxes = submission_boxes.get(submission_image_name, [])
                    else:
                        # No matching benchmark image
                        gt_boxes = []
                        pred_boxes = submission_boxes.get(submission_image_name, [])

                    # Match boxes
                    match_result = matcher.match_boxes(gt_boxes, pred_boxes, iou_threshold)

                    result = {
                        'image_name': submission_image_name,
                        'benchmark_image_name': benchmark_image_name if benchmark_image_name else 'no_match',
                        'num_gt_boxes': match_result['num_gt'],
                        'num_pred_boxes': match_result['num_pred'],
                        'num_matches': match_result['num_matches'],
                        'precision': match_result['precision'],
                        'recall': match_result['recall'],
                        'f1_score': match_result['f1_score'],
                        'avg_iou': match_result['avg_iou'],
                        'num_false_positives': len(match_result['unmatched_pred']),
                        'num_false_negatives': len(match_result['unmatched_gt']),
                        'status': 'success'
                    }

                    # Add per-class metrics
                    class_metrics = {}
                    for match in match_result['matches']:
                        class_name = match['class']
                        if class_name not in class_metrics:
                            class_metrics[class_name] = {'ious': [], 'count': 0}
                        class_metrics[class_name]['ious'].append(match['iou'])
                        class_metrics[class_name]['count'] += 1

                    for class_name, metrics in class_metrics.items():
                        result[f'{class_name}_avg_iou'] = np.mean(metrics['ious'])
                        result[f'{class_name}_count'] = metrics['count']

                    result['submission_folder'] = submission_folder.name
                    results.append(result)
                    current_image += 1

                all_results.extend(results)

            except Exception as e:
                print(f"Error evaluating {submission_folder.name}: {e}")
                continue

        return all_results


class ReportGenerator:
    """Generate CSV reports for bounding box evaluation."""

    @staticmethod
    def generate_summary_report(results: List[Dict], output_path: str):
        """
        Generate summary report with per-image metrics.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
        """
        if not results:
            df = pd.DataFrame(columns=['submission_folder', 'image_name', 'precision',
                                      'recall', 'f1_score', 'avg_iou'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        # Reorder columns
        base_cols = ['submission_folder', 'image_name', 'benchmark_image_name', 'num_gt_boxes', 'num_pred_boxes',
                    'num_matches', 'precision', 'recall', 'f1_score', 'avg_iou',
                    'num_false_positives', 'num_false_negatives', 'status',
                    'contaminated', 'extra_annotation_types', 'found_annotation_types']

        # Add class-specific columns
        class_cols = [col for col in df.columns if '_avg_iou' in col or '_count' in col]

        ordered_cols = base_cols + sorted(class_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format percentages
        for col in ['precision', 'recall', 'f1_score', 'avg_iou']:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

        # Format class IoUs
        for col in df.columns:
            if '_avg_iou' in col:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

        df.to_csv(output_path, index=False, encoding='utf-8')

    @staticmethod
    def generate_aggregate_report(results: List[Dict], output_path: str):
        """
        Generate aggregate report with per-submission summary.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
        """
        if not results:
            df = pd.DataFrame(columns=['submission_folder', 'num_images', 'avg_precision',
                                      'avg_recall', 'avg_f1_score', 'avg_iou'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        if 'submission_folder' not in df.columns:
            return

        # Aggregate by submission folder
        agg_data = []
        for sub_folder in df['submission_folder'].unique():
            sub_df = df[df['submission_folder'] == sub_folder]

            agg_row = {
                'submission_folder': sub_folder,
                'num_images': len(sub_df),
                'total_gt_boxes': sub_df['num_gt_boxes'].sum(),
                'total_pred_boxes': sub_df['num_pred_boxes'].sum(),
                'total_matches': sub_df['num_matches'].sum(),
                'avg_precision': sub_df['precision'].mean(),
                'avg_recall': sub_df['recall'].mean(),
                'avg_f1_score': sub_df['f1_score'].mean(),
                'avg_iou': sub_df['avg_iou'].mean(),
                'total_false_positives': sub_df['num_false_positives'].sum(),
                'total_false_negatives': sub_df['num_false_negatives'].sum()
            }

            # Add contamination statistics
            if 'contaminated' in sub_df.columns:
                agg_row['num_contaminated_images'] = sub_df['contaminated'].sum()
                agg_row['contamination_rate'] = sub_df['contaminated'].mean()
            else:
                agg_row['num_contaminated_images'] = 0
                agg_row['contamination_rate'] = 0.0

            agg_data.append(agg_row)

        agg_df = pd.DataFrame(agg_data)

        # Format percentages
        for col in ['avg_precision', 'avg_recall', 'avg_f1_score', 'avg_iou', 'contamination_rate']:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)

        agg_df.to_csv(output_path, index=False)


class BBoxBenchmarkGUI:
    """GUI application for bounding box benchmark evaluation."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Bounding Box Benchmark Tool")
        self.root.geometry("900x700")

        # Variables
        self.benchmark_xml = tk.StringVar()
        self.submissions_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.iou_threshold = tk.DoubleVar(value=0.5)

        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title
        title = ttk.Label(main_frame, text="CVAT Bounding Box Benchmark",
                         font=("Arial", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        subtitle = ttk.Label(main_frame,
                            text="Compare annotator bounding box submissions against benchmark ground truth",
                            font=("Arial", 10))
        subtitle.grid(row=1, column=0, columnspan=3, pady=(0, 20))

        # Benchmark XML
        row = 2
        ttk.Label(main_frame, text="Benchmark XML:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.benchmark_xml, width=60).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.browse_benchmark).grid(
            row=row, column=2, padx=5, pady=5)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Path to benchmark annotations.xml file)",
                 font=("Arial", 8), foreground="gray").grid(
            row=row, column=1, sticky=tk.W)

        # Submissions Folder
        row += 1
        ttk.Label(main_frame, text="Submissions Folder:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.submissions_folder, width=60).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.browse_submissions).grid(
            row=row, column=2, padx=5, pady=5)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Parent folder containing submission folders, each with annotations.xml)",
                 font=("Arial", 8), foreground="gray").grid(
            row=row, column=1, sticky=tk.W)

        # Output Folder
        row += 1
        ttk.Label(main_frame, text="Output Folder:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_folder, width=60).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.browse_output).grid(
            row=row, column=2, padx=5, pady=5)

        # IoU Threshold
        row += 1
        ttk.Label(main_frame, text="IoU Threshold:").grid(row=row, column=0, sticky=tk.W, pady=5)
        threshold_frame = ttk.Frame(main_frame)
        threshold_frame.grid(row=row, column=1, sticky=tk.W, pady=5)

        ttk.Scale(threshold_frame, from_=0.1, to=0.9, variable=self.iou_threshold,
                 orient=tk.HORIZONTAL, length=200).pack(side=tk.LEFT)
        threshold_label = ttk.Label(threshold_frame, text="0.5")
        threshold_label.pack(side=tk.LEFT, padx=10)

        # Update label when threshold changes
        def update_threshold_label(*args):
            threshold_label.config(text=f"{self.iou_threshold.get():.2f}")
        self.iou_threshold.trace('w', update_threshold_label)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Minimum IoU for matching boxes, typically 0.5)",
                 font=("Arial", 8), foreground="gray").grid(
            row=row, column=1, sticky=tk.W)

        # Run Button
        row += 1
        self.run_button = ttk.Button(main_frame, text="Run Benchmark Evaluation",
                                     command=self.run_evaluation)
        self.run_button.grid(row=row, column=0, columnspan=3, pady=15)

        # Progress Bar
        row += 1
        self.progress = ttk.Progressbar(main_frame, mode='determinate', maximum=100)
        self.progress.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        # Progress Label
        row += 1
        self.progress_label = ttk.Label(main_frame, text="Ready", font=("Arial", 9))
        self.progress_label.grid(row=row, column=0, columnspan=3, pady=(0, 5))

        # Log Output
        row += 1
        ttk.Label(main_frame, text="Log:").grid(row=row, column=0, sticky=tk.W, pady=5)

        row += 1
        self.log_text = scrolledtext.ScrolledText(main_frame, height=20, width=90,
                                                   font=("Courier", 9))
        self.log_text.grid(row=row, column=0, columnspan=3,
                          sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        main_frame.rowconfigure(row, weight=1)

    def log(self, message: str):
        """Add message to log."""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def browse_benchmark(self):
        file = filedialog.askopenfilename(
            title="Select Benchmark annotations.xml",
            filetypes=[("XML files", "*.xml"), ("All files", "*.*")]
        )
        if file:
            self.benchmark_xml.set(file)

    def browse_submissions(self):
        folder = filedialog.askdirectory(title="Select Parent Folder of Submissions")
        if folder:
            self.submissions_folder.set(folder)

    def browse_output(self):
        folder = filedialog.askdirectory(title="Select Output Folder for Results")
        if folder:
            self.output_folder.set(folder)

    def update_progress(self, current: int, total: int, message: str):
        """Update progress bar and label from worker thread."""
        def update():
            if total > 0:
                progress_percent = (current / total) * 100
                self.progress['value'] = progress_percent
                self.progress_label.config(text=f"{message} ({current}/{total})")
            self.root.update_idletasks()

        self.root.after(0, update)

    def run_evaluation(self):
        """Run the evaluation."""
        # Validate inputs
        if not self.benchmark_xml.get():
            messagebox.showerror("Error", "Please select benchmark XML file")
            return
        if not self.submissions_folder.get():
            messagebox.showerror("Error", "Please select submissions folder")
            return
        if not self.output_folder.get():
            messagebox.showerror("Error", "Please select output folder")
            return

        # Run in thread
        self.run_button.config(state='disabled')
        self.progress['value'] = 0
        self.progress_label.config(text="Starting evaluation...")
        self.log_text.delete(1.0, tk.END)

        thread = Thread(target=self.evaluate)
        thread.daemon = True
        thread.start()

    def evaluate(self):
        """Main evaluation logic."""
        try:
            self.log("=" * 60)
            self.log("CVAT BOUNDING BOX BENCHMARK STARTED")
            self.log("=" * 60)

            # Initialize evaluator
            evaluator = BBoxBenchmarkEvaluator(
                self.benchmark_xml.get(),
                self.submissions_folder.get()
            )

            self.log(f"\nBenchmark XML: {self.benchmark_xml.get()}")
            self.log(f"Submissions folder: {self.submissions_folder.get()}")
            self.log(f"IoU threshold: {self.iou_threshold.get():.2f}")
            self.log(f"\nBenchmark images: {len(evaluator.benchmark_boxes)}")

            total_bench_boxes = sum(len(boxes) for boxes in evaluator.benchmark_boxes.values())
            self.log(f"Total benchmark boxes: {total_bench_boxes}")

            # Run evaluation
            self.log("\n" + "=" * 60)
            self.log("EVALUATING SUBMISSIONS")
            self.log("=" * 60)

            results = evaluator.evaluate_all_submissions(
                self.iou_threshold.get(),
                progress_callback=self.update_progress
            )

            self.log(f"\nTotal evaluations: {len(results)}")

            # Generate reports
            output_path = Path(self.output_folder.get())

            # Summary report
            summary_csv = output_path / "bbox_benchmark_summary.csv"
            ReportGenerator.generate_summary_report(results, str(summary_csv))
            self.log(f"\nGenerated summary report: {summary_csv}")

            # Aggregate report
            aggregate_csv = output_path / "bbox_benchmark_aggregate.csv"
            ReportGenerator.generate_aggregate_report(results, str(aggregate_csv))
            self.log(f"Generated aggregate report: {aggregate_csv}")

            # Upload to Google Sheets
            try:
                self.log("\n" + "=" * 60)
                self.log("UPLOADING TO GOOGLE SHEETS")
                self.log("=" * 60)

                import sys
                from pathlib import Path as PathLib
                parent_dir = PathLib(__file__).parent.parent
                sys.path.insert(0, str(parent_dir))

                from google_sheets_uploader import get_uploader, get_tab_name
                import pandas as pd

                uploader = get_uploader()

                # Upload summary
                summary_df = pd.read_csv(summary_csv)
                tab_name = get_tab_name("BoundingBox", "summary")
                uploader.upload_results("BoundingBox", summary_df, "summary", tab_name)
                self.log(f"Uploaded summary to Google Sheets: {tab_name}")

                # Upload aggregate
                aggregate_df = pd.read_csv(aggregate_csv)
                tab_name = get_tab_name("BoundingBox", "aggregate")
                uploader.upload_results("BoundingBox", aggregate_df, "aggregate", tab_name)
                self.log(f"Uploaded aggregate to Google Sheets: {tab_name}")

                self.log("\n[SUCCESS] Results uploaded to Google Sheets!")

            except Exception as upload_error:
                self.log(f"\n[WARNING] Failed to upload to Google Sheets: {str(upload_error)}")
                self.log("Local CSV files were saved successfully.")

            # Summary statistics
            self.log("\n" + "=" * 60)
            self.log("SUMMARY")
            self.log("=" * 60)

            df = pd.DataFrame(results)
            if not df.empty and 'submission_folder' in df.columns:
                for sub_folder in sorted(df['submission_folder'].unique()):
                    sub_df = df[df['submission_folder'] == sub_folder]
                    avg_precision = sub_df['precision'].mean()
                    avg_recall = sub_df['recall'].mean()
                    avg_f1 = sub_df['f1_score'].mean()
                    avg_iou = sub_df['avg_iou'].mean()

                    self.log(f"\n{sub_folder}:")
                    self.log(f"  Precision: {avg_precision:.2%}")
                    self.log(f"  Recall: {avg_recall:.2%}")
                    self.log(f"  F1 Score: {avg_f1:.2%}")
                    self.log(f"  Avg IoU: {avg_iou:.2%}")
                    self.log(f"  Images evaluated: {len(sub_df)}")

            self.log("\n" + "=" * 60)
            self.log("BENCHMARK EVALUATION COMPLETED")
            self.log("=" * 60)

            self.root.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Benchmark evaluation completed!\n\n"
                f"Results saved to:\n{output_path}\n\n"
                f"Files:\n- bbox_benchmark_summary.csv\n- bbox_benchmark_aggregate.csv"
            ))

        except Exception as e:
            self.log(f"\nERROR: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))

        finally:
            self.root.after(0, self.evaluation_complete)

    def evaluation_complete(self):
        """Called when evaluation is complete."""
        self.progress['value'] = 100
        self.progress_label.config(text="Complete!")
        self.run_button.config(state='normal')


def main():
    root = tk.Tk()
    app = BBoxBenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
