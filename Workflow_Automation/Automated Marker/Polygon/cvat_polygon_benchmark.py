"""
CVAT Polygon Benchmark Tool
Compares annotator polygon submissions against benchmark ground truth.
Works with CVAT XML export format containing polygons.
"""

import os
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from threading import Thread
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon as ShapelyPolygon
try:
    from shapely.validation import make_valid
except ImportError:
    # Shapely 2.x moved make_valid to the main module
    from shapely import make_valid

# Import contamination detector
try:
    from annotation_contamination_detector import ContaminationDetector
except ImportError:
    ContaminationDetector = None


class Polygon:
    """Represents a polygon annotation."""

    def __init__(self, points: List[Tuple[float, float]], label: str, attributes: Dict = None):
        """
        Initialize polygon.

        Args:
            points: List of (x, y) coordinate tuples
            label: Class label
            attributes: Optional attributes dict
        """
        self.points = points
        self.label = label
        self.attributes = attributes or {}

        # Create Shapely polygon for geometric operations
        try:
            self.shapely_polygon = ShapelyPolygon(points)
            # Ensure polygon is valid
            if not self.shapely_polygon.is_valid:
                self.shapely_polygon = make_valid(self.shapely_polygon)
        except Exception as e:
            # Fallback to empty polygon if creation fails
            self.shapely_polygon = ShapelyPolygon()

    @property
    def area(self) -> float:
        """Get polygon area."""
        return self.shapely_polygon.area

    @property
    def centroid(self) -> Tuple[float, float]:
        """Get polygon centroid."""
        c = self.shapely_polygon.centroid
        return (c.x, c.y)

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'points': self.points,
            'label': self.label,
            'area': self.area,
            'num_points': len(self.points)
        }

    def __repr__(self):
        return f"Polygon({self.label}, {len(self.points)} points, area={self.area:.1f})"


class CVATPolygonParser:
    """Parse CVAT XML annotations containing polygons."""

    @staticmethod
    def parse(xml_path: str) -> Dict[str, List[Polygon]]:
        """
        Parse CVAT XML to extract polygons.

        Args:
            xml_path: Path to annotations.xml

        Returns:
            Dict mapping image_name -> List[Polygon]
        """
        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        try:
            # Use UTF-8 encoding for XML parsing
            tree = ET.parse(xml_path, parser=ET.XMLParser(encoding='utf-8'))
            root = tree.getroot()

            image_to_polygons = {}

            # Parse each image
            for image in root.findall('.//image'):
                image_name = image.get('name', '')

                # Clean image name (remove path prefix, extension)
                if '/' in image_name:
                    image_name = image_name.split('/')[-1]
                image_name = image_name.replace('.jpg', '').replace('.png', '')

                polygons = []

                # Parse all polygons in this image
                for polygon_elem in image.findall('.//polygon'):
                    label = polygon_elem.get('label', '')
                    points_str = polygon_elem.get('points', '')

                    if points_str and label:
                        # Parse points string "x1,y1;x2,y2;x3,y3"
                        try:
                            points = []
                            for point_str in points_str.split(';'):
                                if ',' in point_str:
                                    x, y = point_str.split(',')
                                    points.append((float(x), float(y)))

                            if len(points) >= 3:  # Valid polygon needs at least 3 points
                                # Parse attributes
                                attributes = {}
                                for attr in polygon_elem.findall('.//attribute'):
                                    attr_name = attr.get('name', '')
                                    attr_value = attr.text
                                    if attr_name and attr_value:
                                        attributes[attr_name] = attr_value

                                polygon = Polygon(points, label, attributes)
                                polygons.append(polygon)
                        except (ValueError, IndexError):
                            continue

                image_to_polygons[image_name] = polygons

            return image_to_polygons

        except Exception as e:
            raise ValueError(f"Failed to parse XML: {e}")


class PolygonMetricsCalculator:
    """Calculate metrics for polygon comparison."""

    @staticmethod
    def calculate_iou(poly1: Polygon, poly2: Polygon) -> float:
        """
        Calculate Intersection over Union for two polygons.

        Args:
            poly1: First polygon
            poly2: Second polygon

        Returns:
            IoU score [0, 1]
        """
        try:
            intersection = poly1.shapely_polygon.intersection(poly2.shapely_polygon).area
            union = poly1.shapely_polygon.union(poly2.shapely_polygon).area

            if union == 0:
                return 0.0

            return float(intersection / union)
        except Exception:
            return 0.0

    @staticmethod
    def calculate_dice(poly1: Polygon, poly2: Polygon) -> float:
        """
        Calculate Dice coefficient for two polygons.

        Args:
            poly1: First polygon
            poly2: Second polygon

        Returns:
            Dice score [0, 1]
        """
        try:
            intersection = poly1.shapely_polygon.intersection(poly2.shapely_polygon).area
            total = poly1.area + poly2.area

            if total == 0:
                return 0.0

            return float(2 * intersection / total)
        except Exception:
            return 0.0

    @staticmethod
    def calculate_centroid_distance(poly1: Polygon, poly2: Polygon) -> float:
        """
        Calculate Euclidean distance between polygon centroids.

        Args:
            poly1: First polygon
            poly2: Second polygon

        Returns:
            Distance in pixels
        """
        c1x, c1y = poly1.centroid
        c2x, c2y = poly2.centroid
        return np.sqrt((c1x - c2x)**2 + (c1y - c2y)**2)


class PolygonMatcher:
    """Match predicted polygons to ground truth polygons."""

    @staticmethod
    def match_polygons(gt_polygons: List[Polygon],
                      pred_polygons: List[Polygon],
                      iou_threshold: float = 0.5) -> Dict:
        """
        Match predicted polygons to ground truth using IoU threshold.
        Uses greedy matching: highest IoU first.

        Args:
            gt_polygons: Ground truth polygons
            pred_polygons: Predicted polygons
            iou_threshold: Minimum IoU for a match

        Returns:
            Dict with matching results and metrics
        """
        metrics_calc = PolygonMetricsCalculator()

        # Filter polygons by class
        gt_by_class = {}
        pred_by_class = {}

        for poly in gt_polygons:
            if poly.label not in gt_by_class:
                gt_by_class[poly.label] = []
            gt_by_class[poly.label].append(poly)

        for poly in pred_polygons:
            if poly.label not in pred_by_class:
                pred_by_class[poly.label] = []
            pred_by_class[poly.label].append(poly)

        # Match polygons per class
        matches = []
        unmatched_gt = []
        unmatched_pred = []

        all_classes = set(gt_by_class.keys()) | set(pred_by_class.keys())

        for class_name in all_classes:
            gt_class = gt_by_class.get(class_name, [])
            pred_class = pred_by_class.get(class_name, [])

            # Create IoU matrix
            iou_matrix = np.zeros((len(gt_class), len(pred_class)))
            for i, gt_poly in enumerate(gt_class):
                for j, pred_poly in enumerate(pred_class):
                    iou_matrix[i, j] = metrics_calc.calculate_iou(gt_poly, pred_poly)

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
                    dice_score = metrics_calc.calculate_dice(gt_class[i], pred_class[j])
                    matches.append({
                        'gt_polygon': gt_class[i],
                        'pred_polygon': pred_class[j],
                        'iou': iou_score,
                        'dice': dice_score,
                        'class': class_name
                    })
                    matched_gt.add(i)
                    matched_pred.add(j)

            # Track unmatched polygons
            for i, poly in enumerate(gt_class):
                if i not in matched_gt:
                    unmatched_gt.append(poly)

            for j, poly in enumerate(pred_class):
                if j not in matched_pred:
                    unmatched_pred.append(poly)

        # Calculate metrics
        num_matches = len(matches)
        num_gt = len(gt_polygons)
        num_pred = len(pred_polygons)

        precision = num_matches / num_pred if num_pred > 0 else 0.0
        recall = num_matches / num_gt if num_gt > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        avg_iou = np.mean([m['iou'] for m in matches]) if matches else 0.0
        avg_dice = np.mean([m['dice'] for m in matches]) if matches else 0.0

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
            'avg_iou': avg_iou,
            'avg_dice': avg_dice
        }


class PolygonBenchmarkEvaluator:
    """Main benchmark evaluation engine for polygons."""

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
        self.benchmark_polygons = CVATPolygonParser.parse(str(self.benchmark_xml))

        if not self.benchmark_polygons:
            raise ValueError("No polygons found in benchmark XML")

        # Build suffix mapping for benchmark images
        self.benchmark_suffix_map = self._build_suffix_mapping(self.benchmark_polygons)

    def _build_suffix_mapping(self, image_polygons: Dict[str, List[Polygon]]) -> Dict[str, str]:
        """
        Build mapping of suffixes to full image names.
        E.g., {'_akshay-chauhan-uMx6jgmnR2s-unsplash': '9_akshay-chauhan-uMx6jgmnR2s-unsplash'}

        Args:
            image_polygons: Dict mapping image_name -> List[Polygon]

        Returns:
            Dict mapping suffix -> full image name
        """
        suffix_map = {}
        for image_name in image_polygons.keys():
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
        if submission_image_name in self.benchmark_polygons:
            return submission_image_name

        # Try suffix matching
        if '_' in submission_image_name:
            suffix = '_' + '_'.join(submission_image_name.split('_')[1:])
            if suffix in self.benchmark_suffix_map:
                return self.benchmark_suffix_map[suffix]

        return None

    def evaluate_all_submissions(self, iou_threshold: float = 0.5, progress_callback=None) -> List[Dict]:
        """
        Evaluate all submissions in submissions folder.

        Args:
            iou_threshold: IoU threshold for matching polygons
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
                submission_polygons = CVATPolygonParser.parse(str(submission_xml))
                total_images += len(submission_polygons)
            except Exception:
                continue

        current_image = 0

        for submission_folder in submission_folders:
            submission_xml = submission_folder / "annotations.xml"

            try:
                # Parse submission annotations
                submission_polygons = CVATPolygonParser.parse(str(submission_xml))

                # Detect contamination (multiple annotation types)
                contamination_results = {}
                if ContaminationDetector:
                    try:
                        detector = ContaminationDetector('polygon')
                        contamination_results = detector.detect_from_xml(str(submission_xml))
                    except Exception as e:
                        print(f"Warning: Contamination detection failed: {e}")

                results = []
                matcher = PolygonMatcher()

                # Process each submission image
                for submission_image_name in sorted(submission_polygons.keys()):
                    if progress_callback:
                        progress_callback(current_image, total_images,
                                        f"Processing {submission_folder.name}/{submission_image_name}")

                    # Get matching benchmark image using suffix matching
                    benchmark_image_name = self.get_benchmark_image_name(submission_image_name)

                    if benchmark_image_name:
                        gt_polygons = self.benchmark_polygons.get(benchmark_image_name, [])
                        pred_polygons = submission_polygons.get(submission_image_name, [])
                    else:
                        # No matching benchmark image
                        gt_polygons = []
                        pred_polygons = submission_polygons.get(submission_image_name, [])

                    # Match polygons
                    match_result = matcher.match_polygons(gt_polygons, pred_polygons, iou_threshold)

                    result = {
                        'image_name': submission_image_name,
                        'benchmark_image_name': benchmark_image_name if benchmark_image_name else 'no_match',
                        'num_gt_polygons': match_result['num_gt'],
                        'num_pred_polygons': match_result['num_pred'],
                        'num_matches': match_result['num_matches'],
                        'precision': match_result['precision'],
                        'recall': match_result['recall'],
                        'f1_score': match_result['f1_score'],
                        'avg_iou': match_result['avg_iou'],
                        'avg_dice': match_result['avg_dice'],
                        'num_false_positives': len(match_result['unmatched_pred']),
                        'num_false_negatives': len(match_result['unmatched_gt']),
                        'status': 'success'
                    }

                    # Add per-class metrics
                    class_metrics = {}
                    for match in match_result['matches']:
                        class_name = match['class']
                        if class_name not in class_metrics:
                            class_metrics[class_name] = {'ious': [], 'dices': [], 'count': 0}
                        class_metrics[class_name]['ious'].append(match['iou'])
                        class_metrics[class_name]['dices'].append(match['dice'])
                        class_metrics[class_name]['count'] += 1

                    for class_name, metrics in class_metrics.items():
                        result[f'{class_name}_avg_iou'] = np.mean(metrics['ious'])
                        result[f'{class_name}_avg_dice'] = np.mean(metrics['dices'])
                        result[f'{class_name}_count'] = metrics['count']

                    # Add contamination information
                    if contamination_results:
                        contamination_info = contamination_results.get(
                            submission_image_name.replace('.jpg', '').replace('.png', ''),
                            {'contaminated': False, 'extra_types': [], 'found_types': []}
                        )
                        result['contaminated'] = contamination_info['contaminated']
                        result['extra_annotation_types'] = ','.join(contamination_info['extra_types'])
                        result['found_annotation_types'] = ','.join(contamination_info['found_types'])
                    else:
                        result['contaminated'] = False
                        result['extra_annotation_types'] = ''
                        result['found_annotation_types'] = 'polygon'

                    result['submission_folder'] = submission_folder.name
                    results.append(result)
                    current_image += 1

                all_results.extend(results)

            except Exception as e:
                print(f"Error evaluating {submission_folder.name}: {e}")
                continue

        return all_results


class ReportGenerator:
    """Generate CSV reports for polygon evaluation."""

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
                                      'recall', 'f1_score', 'avg_iou', 'avg_dice'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        # Reorder columns
        base_cols = ['submission_folder', 'image_name', 'benchmark_image_name', 'num_gt_polygons', 'num_pred_polygons',
                    'num_matches', 'precision', 'recall', 'f1_score', 'avg_iou', 'avg_dice',
                    'num_false_positives', 'num_false_negatives', 'status',
                    'contaminated', 'extra_annotation_types', 'found_annotation_types']

        # Add class-specific columns
        class_cols = [col for col in df.columns if '_avg_iou' in col or '_avg_dice' in col or '_count' in col]

        ordered_cols = base_cols + sorted(class_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format percentages
        for col in ['precision', 'recall', 'f1_score', 'avg_iou', 'avg_dice']:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

        # Format class metrics
        for col in df.columns:
            if '_avg_iou' in col or '_avg_dice' in col:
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
                                      'avg_recall', 'avg_f1_score', 'avg_iou', 'avg_dice'])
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
                'total_gt_polygons': sub_df['num_gt_polygons'].sum(),
                'total_pred_polygons': sub_df['num_pred_polygons'].sum(),
                'total_matches': sub_df['num_matches'].sum(),
                'avg_precision': sub_df['precision'].mean(),
                'avg_recall': sub_df['recall'].mean(),
                'avg_f1_score': sub_df['f1_score'].mean(),
                'avg_iou': sub_df['avg_iou'].mean(),
                'avg_dice': sub_df['avg_dice'].mean(),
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
        for col in ['avg_precision', 'avg_recall', 'avg_f1_score', 'avg_iou', 'avg_dice', 'contamination_rate']:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)

        agg_df.to_csv(output_path, index=False, encoding='utf-8')


class PolygonBenchmarkGUI:
    """GUI application for polygon benchmark evaluation."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Polygon Benchmark Tool")
        self.root.geometry("900x750")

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
        title = ttk.Label(main_frame, text="CVAT Polygon Benchmark",
                         font=("Arial", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        subtitle = ttk.Label(main_frame,
                            text="Compare annotator polygon submissions against benchmark ground truth",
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
        ttk.Label(main_frame, text="(Path to benchmark annotations.xml file with polygons)",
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
        ttk.Label(main_frame, text="(Minimum IoU for matching polygons, typically 0.5)",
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
            self.log("CVAT POLYGON BENCHMARK STARTED")
            self.log("=" * 60)

            # Initialize evaluator
            evaluator = PolygonBenchmarkEvaluator(
                self.benchmark_xml.get(),
                self.submissions_folder.get()
            )

            self.log(f"\nBenchmark XML: {self.benchmark_xml.get()}")
            self.log(f"Submissions folder: {self.submissions_folder.get()}")
            self.log(f"IoU threshold: {self.iou_threshold.get():.2f}")
            self.log(f"\nBenchmark images: {len(evaluator.benchmark_polygons)}")

            total_bench_polygons = sum(len(polys) for polys in evaluator.benchmark_polygons.values())
            self.log(f"Total benchmark polygons: {total_bench_polygons}")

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
            summary_csv = output_path / "polygon_benchmark_summary.csv"
            ReportGenerator.generate_summary_report(results, str(summary_csv))
            self.log(f"\nGenerated summary report: {summary_csv}")

            # Aggregate report
            aggregate_csv = output_path / "polygon_benchmark_aggregate.csv"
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
                tab_name = get_tab_name("Polygon", "summary")
                uploader.upload_results("Polygon", summary_df, "summary", tab_name)
                self.log(f"Uploaded summary to Google Sheets: {tab_name}")

                # Upload aggregate
                aggregate_df = pd.read_csv(aggregate_csv)
                tab_name = get_tab_name("Polygon", "aggregate")
                uploader.upload_results("Polygon", aggregate_df, "aggregate", tab_name)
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
                    avg_dice = sub_df['avg_dice'].mean()

                    self.log(f"\n{sub_folder}:")
                    self.log(f"  Precision: {avg_precision:.2%}")
                    self.log(f"  Recall: {avg_recall:.2%}")
                    self.log(f"  F1 Score: {avg_f1:.2%}")
                    self.log(f"  Avg IoU: {avg_iou:.2%}")
                    self.log(f"  Avg Dice: {avg_dice:.2%}")
                    self.log(f"  Images evaluated: {len(sub_df)}")

            self.log("\n" + "=" * 60)
            self.log("BENCHMARK EVALUATION COMPLETED")
            self.log("=" * 60)

            self.root.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Benchmark evaluation completed!\n\n"
                f"Results saved to:\n{output_path}\n\n"
                f"Files:\n- polygon_benchmark_summary.csv\n- polygon_benchmark_aggregate.csv"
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
    app = PolygonBenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
