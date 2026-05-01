"""
CVAT Polyline Benchmark Tool
Compares annotator polyline submissions against benchmark ground truth.
Works with CVAT XML export format containing polylines.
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

# Import contamination detector
try:
    from annotation_contamination_detector import ContaminationDetector
except ImportError:
    ContaminationDetector = None


class Polyline:
    """Represents a polyline annotation."""

    def __init__(self, points: List[Tuple[float, float]], label: str, attributes: Dict = None):
        """
        Initialize polyline.

        Args:
            points: List of (x, y) coordinate tuples
            label: Class label
            attributes: Optional attributes dict
        """
        self.points = points
        self.label = label
        self.attributes = attributes or {}

    @property
    def length(self) -> float:
        """Calculate total length of polyline."""
        if len(self.points) < 2:
            return 0.0

        total_length = 0.0
        for i in range(len(self.points) - 1):
            p1 = self.points[i]
            p2 = self.points[i + 1]
            segment_length = np.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)
            total_length += segment_length

        return total_length

    @property
    def bounding_box(self) -> Tuple[float, float, float, float]:
        """Get bounding box (min_x, min_y, max_x, max_y)."""
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))

    @property
    def center(self) -> Tuple[float, float]:
        """Get center point."""
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (np.mean(xs), np.mean(ys))

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'points': self.points,
            'label': self.label,
            'length': self.length,
            'num_points': len(self.points)
        }

    def __repr__(self):
        return f"Polyline({self.label}, {len(self.points)} points, length={self.length:.1f})"


class CVATPolylineParser:
    """Parse CVAT XML annotations containing polylines."""

    @staticmethod
    def parse(xml_path: str) -> Dict[str, List[Polyline]]:
        """
        Parse CVAT XML to extract polylines.

        Args:
            xml_path: Path to annotations.xml

        Returns:
            Dict mapping image_name -> List[Polyline]
        """
        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        try:
            # Use UTF-8 encoding for XML parsing
            tree = ET.parse(xml_path, parser=ET.XMLParser(encoding='utf-8'))
            root = tree.getroot()

            image_to_polylines = {}

            # Parse each image
            for image in root.findall('.//image'):
                image_name = image.get('name', '')

                # Clean image name (remove path prefix, extension)
                if '/' in image_name:
                    image_name = image_name.split('/')[-1]
                image_name = image_name.replace('.jpg', '').replace('.png', '')

                polylines = []

                # Parse all polylines in this image
                for polyline_elem in image.findall('.//polyline'):
                    label = polyline_elem.get('label', '')
                    points_str = polyline_elem.get('points', '')

                    if points_str and label:
                        # Parse points string "x1,y1;x2,y2;x3,y3"
                        try:
                            points = []
                            for point_str in points_str.split(';'):
                                if ',' in point_str:
                                    x, y = point_str.split(',')
                                    points.append((float(x), float(y)))

                            if len(points) >= 2:  # Valid polyline needs at least 2 points
                                # Parse attributes
                                attributes = {}
                                for attr in polyline_elem.findall('.//attribute'):
                                    attr_name = attr.get('name', '')
                                    attr_value = attr.text
                                    if attr_name and attr_value:
                                        attributes[attr_name] = attr_value

                                polyline = Polyline(points, label, attributes)
                                polylines.append(polyline)
                        except (ValueError, IndexError):
                            continue

                image_to_polylines[image_name] = polylines

            return image_to_polylines

        except Exception as e:
            raise ValueError(f"Failed to parse XML: {e}")


class PolylineMetricsCalculator:
    """Calculate metrics for polyline comparison."""

    @staticmethod
    def point_to_segment_distance(point: Tuple[float, float],
                                  seg_start: Tuple[float, float],
                                  seg_end: Tuple[float, float]) -> float:
        """
        Calculate minimum distance from point to line segment.

        Args:
            point: (x, y) point
            seg_start: Segment start point
            seg_end: Segment end point

        Returns:
            Minimum distance in pixels
        """
        px, py = point
        x1, y1 = seg_start
        x2, y2 = seg_end

        # Vector from start to end
        dx = x2 - x1
        dy = y2 - y1

        if dx == 0 and dy == 0:
            # Segment is a point
            return np.sqrt((px - x1)**2 + (py - y1)**2)

        # Parameter t for projection onto line
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx**2 + dy**2)))

        # Closest point on segment
        closest_x = x1 + t * dx
        closest_y = y1 + t * dy

        return np.sqrt((px - closest_x)**2 + (py - closest_y)**2)

    @staticmethod
    def hausdorff_distance(poly1: Polyline, poly2: Polyline) -> float:
        """
        Calculate Hausdorff distance between two polylines.

        Hausdorff distance is the maximum distance from any point on one polyline
        to the nearest point on the other polyline.

        Args:
            poly1: First polyline
            poly2: Second polyline

        Returns:
            Hausdorff distance in pixels
        """
        calc = PolylineMetricsCalculator()

        # Distance from poly1 to poly2
        max_dist_1_to_2 = 0.0
        for point in poly1.points:
            min_dist = float('inf')
            for i in range(len(poly2.points) - 1):
                dist = calc.point_to_segment_distance(point, poly2.points[i], poly2.points[i + 1])
                min_dist = min(min_dist, dist)
            max_dist_1_to_2 = max(max_dist_1_to_2, min_dist)

        # Distance from poly2 to poly1
        max_dist_2_to_1 = 0.0
        for point in poly2.points:
            min_dist = float('inf')
            for i in range(len(poly1.points) - 1):
                dist = calc.point_to_segment_distance(point, poly1.points[i], poly1.points[i + 1])
                min_dist = min(min_dist, dist)
            max_dist_2_to_1 = max(max_dist_2_to_1, min_dist)

        return max(max_dist_1_to_2, max_dist_2_to_1)

    @staticmethod
    def average_distance(poly1: Polyline, poly2: Polyline) -> float:
        """
        Calculate average point-to-line distance between two polylines.

        Args:
            poly1: First polyline
            poly2: Second polyline

        Returns:
            Average distance in pixels
        """
        calc = PolylineMetricsCalculator()

        total_dist = 0.0
        count = 0

        # Average distance from poly1 points to poly2
        for point in poly1.points:
            min_dist = float('inf')
            for i in range(len(poly2.points) - 1):
                dist = calc.point_to_segment_distance(point, poly2.points[i], poly2.points[i + 1])
                min_dist = min(min_dist, dist)
            total_dist += min_dist
            count += 1

        # Average distance from poly2 points to poly1
        for point in poly2.points:
            min_dist = float('inf')
            for i in range(len(poly1.points) - 1):
                dist = calc.point_to_segment_distance(point, poly1.points[i], poly1.points[i + 1])
                min_dist = min(min_dist, dist)
            total_dist += min_dist
            count += 1

        return total_dist / count if count > 0 else 0.0

    @staticmethod
    def length_similarity(poly1: Polyline, poly2: Polyline) -> float:
        """
        Calculate length similarity ratio.

        Args:
            poly1: First polyline
            poly2: Second polyline

        Returns:
            Similarity score [0, 1], 1 = same length
        """
        len1 = poly1.length
        len2 = poly2.length

        if len1 == 0 and len2 == 0:
            return 1.0
        if len1 == 0 or len2 == 0:
            return 0.0

        return min(len1, len2) / max(len1, len2)

    @staticmethod
    def center_distance(poly1: Polyline, poly2: Polyline) -> float:
        """
        Calculate distance between polyline centers.

        Args:
            poly1: First polyline
            poly2: Second polyline

        Returns:
            Distance in pixels
        """
        c1x, c1y = poly1.center
        c2x, c2y = poly2.center
        return np.sqrt((c1x - c2x)**2 + (c1y - c2y)**2)


class PolylineMatcher:
    """Match predicted polylines to ground truth polylines."""

    @staticmethod
    def match_polylines(gt_polylines: List[Polyline],
                       pred_polylines: List[Polyline],
                       distance_threshold: float = 50.0) -> Dict:
        """
        Match predicted polylines to ground truth using distance threshold.
        Uses greedy matching: lowest average distance first.

        Args:
            gt_polylines: Ground truth polylines
            pred_polylines: Predicted polylines
            distance_threshold: Maximum average distance for a match

        Returns:
            Dict with matching results and metrics
        """
        metrics_calc = PolylineMetricsCalculator()

        # Filter polylines by class
        gt_by_class = {}
        pred_by_class = {}

        for poly in gt_polylines:
            if poly.label not in gt_by_class:
                gt_by_class[poly.label] = []
            gt_by_class[poly.label].append(poly)

        for poly in pred_polylines:
            if poly.label not in pred_by_class:
                pred_by_class[poly.label] = []
            pred_by_class[poly.label].append(poly)

        # Match polylines per class
        matches = []
        unmatched_gt = []
        unmatched_pred = []

        all_classes = set(gt_by_class.keys()) | set(pred_by_class.keys())

        for class_name in all_classes:
            gt_class = gt_by_class.get(class_name, [])
            pred_class = pred_by_class.get(class_name, [])

            # Create distance matrix
            dist_matrix = np.zeros((len(gt_class), len(pred_class)))
            for i, gt_poly in enumerate(gt_class):
                for j, pred_poly in enumerate(pred_class):
                    dist_matrix[i, j] = metrics_calc.average_distance(gt_poly, pred_poly)

            # Greedy matching
            matched_gt = set()
            matched_pred = set()

            # Sort by distance (lowest first)
            dist_pairs = []
            for i in range(len(gt_class)):
                for j in range(len(pred_class)):
                    if dist_matrix[i, j] <= distance_threshold:
                        dist_pairs.append((dist_matrix[i, j], i, j))

            dist_pairs.sort()

            for avg_dist, i, j in dist_pairs:
                if i not in matched_gt and j not in matched_pred:
                    hausdorff = metrics_calc.hausdorff_distance(gt_class[i], pred_class[j])
                    length_sim = metrics_calc.length_similarity(gt_class[i], pred_class[j])
                    center_dist = metrics_calc.center_distance(gt_class[i], pred_class[j])

                    matches.append({
                        'gt_polyline': gt_class[i],
                        'pred_polyline': pred_class[j],
                        'avg_distance': avg_dist,
                        'hausdorff_distance': hausdorff,
                        'length_similarity': length_sim,
                        'center_distance': center_dist,
                        'class': class_name
                    })
                    matched_gt.add(i)
                    matched_pred.add(j)

            # Track unmatched polylines
            for i, poly in enumerate(gt_class):
                if i not in matched_gt:
                    unmatched_gt.append(poly)

            for j, poly in enumerate(pred_class):
                if j not in matched_pred:
                    unmatched_pred.append(poly)

        # Calculate metrics
        num_matches = len(matches)
        num_gt = len(gt_polylines)
        num_pred = len(pred_polylines)

        precision = num_matches / num_pred if num_pred > 0 else 0.0
        recall = num_matches / num_gt if num_gt > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        avg_distance = np.mean([m['avg_distance'] for m in matches]) if matches else 0.0
        avg_hausdorff = np.mean([m['hausdorff_distance'] for m in matches]) if matches else 0.0
        avg_length_sim = np.mean([m['length_similarity'] for m in matches]) if matches else 0.0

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
            'avg_distance': avg_distance,
            'avg_hausdorff': avg_hausdorff,
            'avg_length_similarity': avg_length_sim
        }


class PolylineBenchmarkEvaluator:
    """Main benchmark evaluation engine for polylines."""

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
        self.benchmark_polylines = CVATPolylineParser.parse(str(self.benchmark_xml))

        if not self.benchmark_polylines:
            raise ValueError("No polylines found in benchmark XML")

        # Build suffix mapping for benchmark images
        self.benchmark_suffix_map = self._build_suffix_mapping(self.benchmark_polylines)

    def _build_suffix_mapping(self, image_polylines: Dict[str, List[Polyline]]) -> Dict[str, str]:
        """
        Build mapping of suffixes to full image names.

        Args:
            image_polylines: Dict mapping image_name -> List[Polyline]

        Returns:
            Dict mapping suffix -> full image name
        """
        suffix_map = {}
        for image_name in image_polylines.keys():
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
        if submission_image_name in self.benchmark_polylines:
            return submission_image_name

        # Try suffix matching
        if '_' in submission_image_name:
            suffix = '_' + '_'.join(submission_image_name.split('_')[1:])
            if suffix in self.benchmark_suffix_map:
                return self.benchmark_suffix_map[suffix]

        return None

    def evaluate_all_submissions(self, distance_threshold: float = 50.0, progress_callback=None) -> List[Dict]:
        """
        Evaluate all submissions in submissions folder.

        Args:
            distance_threshold: Distance threshold for matching polylines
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
                submission_polylines = CVATPolylineParser.parse(str(submission_xml))
                total_images += len(submission_polylines)
            except Exception:
                continue

        current_image = 0

        for submission_folder in submission_folders:
            submission_xml = submission_folder / "annotations.xml"

            try:
                # Parse submission annotations
                submission_polylines = CVATPolylineParser.parse(str(submission_xml))

                # Detect contamination (multiple annotation types)
                contamination_results = {}
                if ContaminationDetector:
                    try:
                        detector = ContaminationDetector('polyline')
                        contamination_results = detector.detect_from_xml(str(submission_xml))
                    except Exception as e:
                        print(f"Warning: Contamination detection failed: {e}")

                results = []
                matcher = PolylineMatcher()

                # Process each submission image
                for submission_image_name in sorted(submission_polylines.keys()):
                    if progress_callback:
                        progress_callback(current_image, total_images,
                                        f"Processing {submission_folder.name}/{submission_image_name}")

                    # Get matching benchmark image using suffix matching
                    benchmark_image_name = self.get_benchmark_image_name(submission_image_name)

                    if benchmark_image_name:
                        gt_polylines = self.benchmark_polylines.get(benchmark_image_name, [])
                        pred_polylines = submission_polylines.get(submission_image_name, [])
                    else:
                        # No matching benchmark image
                        gt_polylines = []
                        pred_polylines = submission_polylines.get(submission_image_name, [])

                    # Match polylines
                    match_result = matcher.match_polylines(gt_polylines, pred_polylines, distance_threshold)

                    result = {
                        'image_name': submission_image_name,
                        'benchmark_image_name': benchmark_image_name if benchmark_image_name else 'no_match',
                        'num_gt_polylines': match_result['num_gt'],
                        'num_pred_polylines': match_result['num_pred'],
                        'num_matches': match_result['num_matches'],
                        'precision': match_result['precision'],
                        'recall': match_result['recall'],
                        'f1_score': match_result['f1_score'],
                        'avg_distance': match_result['avg_distance'],
                        'avg_hausdorff': match_result['avg_hausdorff'],
                        'avg_length_similarity': match_result['avg_length_similarity'],
                        'num_false_positives': len(match_result['unmatched_pred']),
                        'num_false_negatives': len(match_result['unmatched_gt']),
                        'status': 'success'
                    }

                    # Add per-class metrics
                    class_metrics = {}
                    for match in match_result['matches']:
                        class_name = match['class']
                        if class_name not in class_metrics:
                            class_metrics[class_name] = {
                                'distances': [],
                                'hausdorffs': [],
                                'length_sims': [],
                                'count': 0
                            }
                        class_metrics[class_name]['distances'].append(match['avg_distance'])
                        class_metrics[class_name]['hausdorffs'].append(match['hausdorff_distance'])
                        class_metrics[class_name]['length_sims'].append(match['length_similarity'])
                        class_metrics[class_name]['count'] += 1

                    for class_name, metrics in class_metrics.items():
                        result[f'{class_name}_avg_distance'] = np.mean(metrics['distances'])
                        result[f'{class_name}_avg_hausdorff'] = np.mean(metrics['hausdorffs'])
                        result[f'{class_name}_length_similarity'] = np.mean(metrics['length_sims'])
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
                        result['found_annotation_types'] = 'polyline'

                    result['submission_folder'] = submission_folder.name
                    results.append(result)
                    current_image += 1

                all_results.extend(results)

            except Exception as e:
                print(f"Error evaluating {submission_folder.name}: {e}")
                continue

        return all_results


class ReportGenerator:
    """Generate CSV reports for polyline evaluation."""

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
                                      'recall', 'f1_score', 'avg_distance'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        # Reorder columns
        base_cols = ['submission_folder', 'image_name', 'benchmark_image_name', 'num_gt_polylines',
                    'num_pred_polylines', 'num_matches', 'precision', 'recall', 'f1_score',
                    'avg_distance', 'avg_hausdorff', 'avg_length_similarity',
                    'num_false_positives', 'num_false_negatives', 'status',
                    'contaminated', 'extra_annotation_types', 'found_annotation_types']

        # Add class-specific columns
        class_cols = [col for col in df.columns if ('_avg_distance' in col or '_avg_hausdorff' in col or
                                                     '_length_similarity' in col or '_count' in col)]

        ordered_cols = base_cols + sorted(class_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format metrics
        format_cols = ['precision', 'recall', 'f1_score', 'avg_length_similarity']
        for col in format_cols:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float, np.number)) and not pd.isna(x) else x)

        # Format distance columns
        distance_cols = [col for col in df.columns if '_distance' in col or '_hausdorff' in col or '_similarity' in col]
        for col in distance_cols:
            if col not in format_cols:  # Skip already formatted columns
                df[col] = df[col].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float, np.number)) and not pd.isna(x) else x)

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
                                      'avg_recall', 'avg_f1_score', 'avg_distance'])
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
                'total_gt_polylines': sub_df['num_gt_polylines'].sum(),
                'total_pred_polylines': sub_df['num_pred_polylines'].sum(),
                'total_matches': sub_df['num_matches'].sum(),
                'avg_precision': sub_df['precision'].mean(),
                'avg_recall': sub_df['recall'].mean(),
                'avg_f1_score': sub_df['f1_score'].mean(),
                'avg_distance': sub_df['avg_distance'].mean(),
                'avg_hausdorff': sub_df['avg_hausdorff'].mean(),
                'avg_length_similarity': sub_df['avg_length_similarity'].mean(),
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

        # Format metrics
        format_cols = ['avg_precision', 'avg_recall', 'avg_f1_score', 'avg_length_similarity', 'contamination_rate']
        for col in format_cols:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].apply(lambda x: f"{x:.4f}" if isinstance(x, (int, float, np.number)) and not pd.isna(x) else x)

        distance_cols = ['avg_distance', 'avg_hausdorff']
        for col in distance_cols:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float, np.number)) and not pd.isna(x) else x)

        agg_df.to_csv(output_path, index=False, encoding='utf-8')


class PolylineBenchmarkGUI:
    """GUI application for polyline benchmark evaluation."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Polyline Benchmark Tool")
        self.root.geometry("900x750")

        # Variables
        self.benchmark_xml = tk.StringVar()
        self.submissions_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.distance_threshold = tk.DoubleVar(value=50.0)

        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title
        title = ttk.Label(main_frame, text="CVAT Polyline Benchmark",
                         font=("Arial", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        subtitle = ttk.Label(main_frame,
                            text="Compare annotator polyline submissions against benchmark ground truth",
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
        ttk.Label(main_frame, text="(Path to benchmark annotations.xml file with polylines)",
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

        # Distance Threshold
        row += 1
        ttk.Label(main_frame, text="Distance Threshold:").grid(row=row, column=0, sticky=tk.W, pady=5)
        threshold_frame = ttk.Frame(main_frame)
        threshold_frame.grid(row=row, column=1, sticky=tk.W, pady=5)

        ttk.Scale(threshold_frame, from_=10, to=200, variable=self.distance_threshold,
                 orient=tk.HORIZONTAL, length=200).pack(side=tk.LEFT)
        threshold_label = ttk.Label(threshold_frame, text="50")
        threshold_label.pack(side=tk.LEFT, padx=10)

        # Update label when threshold changes
        def update_threshold_label(*args):
            threshold_label.config(text=f"{self.distance_threshold.get():.0f}")
        self.distance_threshold.trace('w', update_threshold_label)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Maximum average distance (pixels) for matching polylines, typically 50)",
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
            self.log("CVAT POLYLINE BENCHMARK STARTED")
            self.log("=" * 60)

            # Initialize evaluator
            evaluator = PolylineBenchmarkEvaluator(
                self.benchmark_xml.get(),
                self.submissions_folder.get()
            )

            self.log(f"\nBenchmark XML: {self.benchmark_xml.get()}")
            self.log(f"Submissions folder: {self.submissions_folder.get()}")
            self.log(f"Distance threshold: {self.distance_threshold.get():.0f} pixels")
            self.log(f"\nBenchmark images: {len(evaluator.benchmark_polylines)}")

            total_bench_polylines = sum(len(polys) for polys in evaluator.benchmark_polylines.values())
            self.log(f"Total benchmark polylines: {total_bench_polylines}")

            # Run evaluation
            self.log("\n" + "=" * 60)
            self.log("EVALUATING SUBMISSIONS")
            self.log("=" * 60)

            results = evaluator.evaluate_all_submissions(
                self.distance_threshold.get(),
                progress_callback=self.update_progress
            )

            self.log(f"\nTotal evaluations: {len(results)}")

            # Generate reports
            output_path = Path(self.output_folder.get())

            # Summary report
            summary_csv = output_path / "polyline_benchmark_summary.csv"
            ReportGenerator.generate_summary_report(results, str(summary_csv))
            self.log(f"\nGenerated summary report: {summary_csv}")

            # Aggregate report
            aggregate_csv = output_path / "polyline_benchmark_aggregate.csv"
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
                tab_name = get_tab_name("Polyline", "summary")
                uploader.upload_results("Polyline", summary_df, "summary", tab_name)
                self.log(f"Uploaded summary to Google Sheets: {tab_name}")

                # Upload aggregate
                aggregate_df = pd.read_csv(aggregate_csv)
                tab_name = get_tab_name("Polyline", "aggregate")
                uploader.upload_results("Polyline", aggregate_df, "aggregate", tab_name)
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
                    avg_dist = sub_df['avg_distance'].mean()
                    avg_length_sim = sub_df['avg_length_similarity'].mean()

                    self.log(f"\n{sub_folder}:")
                    self.log(f"  Precision: {avg_precision:.2%}")
                    self.log(f"  Recall: {avg_recall:.2%}")
                    self.log(f"  F1 Score: {avg_f1:.2%}")
                    self.log(f"  Avg Distance: {avg_dist:.2f} pixels")
                    self.log(f"  Length Similarity: {avg_length_sim:.2%}")
                    self.log(f"  Images evaluated: {len(sub_df)}")

            self.log("\n" + "=" * 60)
            self.log("BENCHMARK EVALUATION COMPLETED")
            self.log("=" * 60)

            self.root.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Benchmark evaluation completed!\n\n"
                f"Results saved to:\n{output_path}\n\n"
                f"Files:\n- polyline_benchmark_summary.csv\n- polyline_benchmark_aggregate.csv"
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
    app = PolylineBenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
