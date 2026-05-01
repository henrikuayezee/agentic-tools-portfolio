"""
CVAT Keypoint Benchmark Tool
Compares annotator keypoint submissions against benchmark ground truth.
Works with CVAT XML export format containing keypoints/skeletons.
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


class Keypoint:
    """Represents a single keypoint annotation."""

    def __init__(self, x: float, y: float, label: str, visible: bool = True):
        """
        Initialize keypoint.

        Args:
            x: X coordinate
            y: Y coordinate
            label: Keypoint name/label
            visible: Whether keypoint is visible (not occluded)
        """
        self.x = float(x)
        self.y = float(y)
        self.label = label
        self.visible = visible

    def distance_to(self, other: 'Keypoint') -> float:
        """Calculate Euclidean distance to another keypoint."""
        return np.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'x': self.x,
            'y': self.y,
            'label': self.label,
            'visible': self.visible
        }

    def __repr__(self):
        vis_str = "visible" if self.visible else "occluded"
        return f"Keypoint({self.label}, ({self.x:.1f}, {self.y:.1f}), {vis_str})"


class KeypointInstance:
    """Represents a complete instance/skeleton with multiple keypoints."""

    def __init__(self, keypoints: List[Keypoint], instance_label: str = "person"):
        """
        Initialize keypoint instance.

        Args:
            keypoints: List of Keypoint objects
            instance_label: Label for the instance (e.g., "person")
        """
        self.keypoints = keypoints
        self.instance_label = instance_label

        # Create keypoint lookup by label
        self.keypoint_dict = {kp.label: kp for kp in keypoints}

    def get_keypoint(self, label: str) -> Optional[Keypoint]:
        """Get keypoint by label."""
        return self.keypoint_dict.get(label)

    def get_center(self) -> Tuple[float, float]:
        """Calculate center point of all visible keypoints."""
        visible_kps = [kp for kp in self.keypoints if kp.visible]
        if not visible_kps:
            return (0.0, 0.0)

        avg_x = np.mean([kp.x for kp in visible_kps])
        avg_y = np.mean([kp.y for kp in visible_kps])
        return (avg_x, avg_y)

    def __repr__(self):
        return f"KeypointInstance({self.instance_label}, {len(self.keypoints)} keypoints)"


class CVATKeypointParser:
    """Parse CVAT XML annotations containing keypoints."""

    @staticmethod
    def _cluster_keypoints_into_instances(all_keypoints: List[Keypoint]) -> List[KeypointInstance]:
        """
        Group individual keypoints into instances using spatial clustering.

        When keypoints are exported individually (not in skeletons), we need to
        figure out which keypoints belong to which person. We do this by:
        1. Grouping keypoints by label
        2. For each label with multiple points, cluster them spatially
        3. Assign each keypoint to the nearest instance

        Args:
            all_keypoints: List of all keypoints in the image

        Returns:
            List of KeypointInstance objects
        """
        if not all_keypoints:
            return []

        # Group keypoints by label
        keypoints_by_label = {}
        for kp in all_keypoints:
            if kp.label not in keypoints_by_label:
                keypoints_by_label[kp.label] = []
            keypoints_by_label[kp.label].append(kp)

        # Find a reference label to determine number of instances
        # Use the label with most keypoints (likely a common keypoint like nose, hip, etc.)
        max_count = max(len(kps) for kps in keypoints_by_label.values())
        num_instances = max_count

        if num_instances == 0:
            return []

        # Initialize instances
        instances = [[] for _ in range(num_instances)]

        # For each label, distribute keypoints to instances by proximity
        # Strategy: assign keypoints in order, trying to maintain spatial coherence
        for label, keypoints_list in keypoints_by_label.items():
            if len(keypoints_list) == num_instances:
                # Perfect match - assign in order
                for i, kp in enumerate(keypoints_list):
                    instances[i].append(kp)
            elif len(keypoints_list) < num_instances:
                # Fewer keypoints than instances - assign to closest instance centers
                for kp in keypoints_list:
                    # Find closest instance (by center of existing keypoints)
                    best_instance = 0
                    best_distance = float('inf')

                    for i, inst_kps in enumerate(instances):
                        if inst_kps:
                            # Calculate center of instance
                            center_x = np.mean([k.x for k in inst_kps])
                            center_y = np.mean([k.y for k in inst_kps])
                            dist = np.sqrt((kp.x - center_x)**2 + (kp.y - center_y)**2)

                            if dist < best_distance:
                                best_distance = dist
                                best_instance = i

                    instances[best_instance].append(kp)
            else:
                # More keypoints than instances - assign extras to closest instances
                # First assign one to each instance
                for i in range(num_instances):
                    if i < len(keypoints_list):
                        instances[i].append(keypoints_list[i])

                # Then assign remaining by proximity
                for kp in keypoints_list[num_instances:]:
                    best_instance = 0
                    best_distance = float('inf')

                    for i, inst_kps in enumerate(instances):
                        if inst_kps:
                            center_x = np.mean([k.x for k in inst_kps])
                            center_y = np.mean([k.y for k in inst_kps])
                            dist = np.sqrt((kp.x - center_x)**2 + (kp.y - center_y)**2)

                            if dist < best_distance:
                                best_distance = dist
                                best_instance = i

                    instances[best_instance].append(kp)

        # Create KeypointInstance objects
        result = []
        for inst_kps in instances:
            if inst_kps:  # Only create instance if it has keypoints
                result.append(KeypointInstance(inst_kps, 'person'))

        return result

    @staticmethod
    def parse(xml_path: str) -> Dict[str, List[KeypointInstance]]:
        """
        Parse CVAT XML to extract keypoints.

        Args:
            xml_path: Path to annotations.xml

        Returns:
            Dict mapping image_name -> List[KeypointInstance]
        """
        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        try:
            # Use UTF-8 encoding for XML parsing
            tree = ET.parse(xml_path, parser=ET.XMLParser(encoding='utf-8'))
            root = tree.getroot()

            image_to_instances = {}

            # Parse each image
            for image in root.findall('.//image'):
                image_name = image.get('name', '')

                # Clean image name (remove path prefix, extension)
                if '/' in image_name:
                    image_name = image_name.split('/')[-1]
                image_name = image_name.replace('.jpg', '').replace('.png', '')

                # Collect all keypoints for this image
                keypoints = []

                # Check for skeleton-based format (grouped keypoints)
                skeletons = image.findall('.//skeleton')
                if skeletons:
                    # Skeleton format: keypoints grouped per instance
                    instances = []
                    for skeleton in skeletons:
                        instance_label = skeleton.get('label', 'person')
                        skeleton_keypoints = []

                        for point in skeleton.findall('.//points'):
                            label = point.get('label', '')
                            coords_str = point.get('points', '')
                            occluded = point.get('occluded', '0')

                            if coords_str and label:
                                try:
                                    coords = coords_str.split(',')
                                    if len(coords) == 2:
                                        px, py = float(coords[0]), float(coords[1])
                                        visible = (occluded != '1')
                                        keypoint = Keypoint(px, py, label, visible)
                                        skeleton_keypoints.append(keypoint)
                                except (ValueError, IndexError):
                                    continue

                        if skeleton_keypoints:
                            instance = KeypointInstance(skeleton_keypoints, instance_label)
                            instances.append(instance)
                else:
                    # Individual points format: need to group keypoints into instances
                    all_keypoints = []
                    for point in image.findall('./points'):
                        label = point.get('label', '')
                        coords_str = point.get('points', '')
                        occluded = point.get('occluded', '0')

                        if coords_str and label:
                            try:
                                coords = coords_str.split(',')
                                if len(coords) == 2:
                                    px, py = float(coords[0]), float(coords[1])
                                    visible = (occluded != '1')
                                    keypoint = Keypoint(px, py, label, visible)
                                    all_keypoints.append(keypoint)
                            except (ValueError, IndexError):
                                continue

                    # Group keypoints into instances by label
                    # Group keypoints with same label by spatial proximity
                    instances = CVATKeypointParser._cluster_keypoints_into_instances(all_keypoints)

                image_to_instances[image_name] = instances

            return image_to_instances

        except Exception as e:
            raise ValueError(f"Failed to parse XML: {e}")


class KeypointMetrics:
    """Calculate metrics for keypoint comparison."""

    @staticmethod
    def calculate_oks(gt_instance: KeypointInstance,
                     pred_instance: KeypointInstance,
                     keypoint_sigmas: Dict[str, float] = None) -> float:
        """
        Calculate Object Keypoint Similarity (OKS).

        OKS is similar to IoU but for keypoints. It measures how well
        the predicted keypoints align with ground truth, accounting for
        keypoint localization difficulty.

        Args:
            gt_instance: Ground truth keypoint instance
            pred_instance: Predicted keypoint instance
            keypoint_sigmas: Dict of keypoint name -> sigma (default: 0.05 for all)

        Returns:
            OKS score [0, 1], higher is better
        """
        if keypoint_sigmas is None:
            # Default sigma - can be tuned per keypoint based on difficulty
            keypoint_sigmas = {}

        # Get scale factor (area of person bounding box)
        # Approximate using keypoint spread
        gt_xs = [kp.x for kp in gt_instance.keypoints if kp.visible]
        gt_ys = [kp.y for kp in gt_instance.keypoints if kp.visible]

        if not gt_xs or not gt_ys:
            return 0.0

        scale = np.sqrt((max(gt_xs) - min(gt_xs)) * (max(gt_ys) - min(gt_ys)))
        if scale == 0:
            scale = 1.0

        # Calculate OKS
        total_exp = 0.0
        num_visible = 0

        for gt_kp in gt_instance.keypoints:
            if not gt_kp.visible:
                continue

            pred_kp = pred_instance.get_keypoint(gt_kp.label)
            if pred_kp is None or not pred_kp.visible:
                continue

            # Distance between keypoints
            dist = gt_kp.distance_to(pred_kp)

            # Keypoint sigma (localization tolerance)
            sigma = keypoint_sigmas.get(gt_kp.label, 0.05)

            # OKS formula
            exp_term = np.exp(-dist**2 / (2 * scale**2 * sigma**2))
            total_exp += exp_term
            num_visible += 1

        if num_visible == 0:
            return 0.0

        return total_exp / num_visible

    @staticmethod
    def calculate_pck(gt_instance: KeypointInstance,
                     pred_instance: KeypointInstance,
                     threshold: float = 0.5) -> Tuple[float, Dict[str, bool]]:
        """
        Calculate Percentage of Correct Keypoints (PCK).

        A keypoint is "correct" if distance < threshold * scale

        Args:
            gt_instance: Ground truth instance
            pred_instance: Predicted instance
            threshold: Distance threshold (0.5 = within 50% of scale)

        Returns:
            (PCK score, dict of per-keypoint correctness)
        """
        # Get scale
        gt_xs = [kp.x for kp in gt_instance.keypoints if kp.visible]
        gt_ys = [kp.y for kp in gt_instance.keypoints if kp.visible]

        if not gt_xs or not gt_ys:
            return 0.0, {}

        scale = np.sqrt((max(gt_xs) - min(gt_xs)) * (max(gt_ys) - min(gt_ys)))
        if scale == 0:
            scale = 100.0  # Default scale

        correct_keypoints = {}
        num_correct = 0
        num_visible = 0

        for gt_kp in gt_instance.keypoints:
            if not gt_kp.visible:
                continue

            pred_kp = pred_instance.get_keypoint(gt_kp.label)

            if pred_kp is None or not pred_kp.visible:
                correct_keypoints[gt_kp.label] = False
                num_visible += 1
                continue

            dist = gt_kp.distance_to(pred_kp)
            is_correct = dist < (threshold * scale)

            correct_keypoints[gt_kp.label] = is_correct
            if is_correct:
                num_correct += 1
            num_visible += 1

        pck_score = num_correct / num_visible if num_visible > 0 else 0.0
        return pck_score, correct_keypoints

    @staticmethod
    def calculate_per_keypoint_errors(gt_instance: KeypointInstance,
                                     pred_instance: KeypointInstance) -> Dict[str, float]:
        """
        Calculate per-keypoint distance errors.

        Returns:
            Dict of keypoint_label -> distance error (in pixels)
        """
        errors = {}

        for gt_kp in gt_instance.keypoints:
            pred_kp = pred_instance.get_keypoint(gt_kp.label)

            if pred_kp is None:
                errors[gt_kp.label] = float('inf')  # Missing keypoint
            else:
                errors[gt_kp.label] = gt_kp.distance_to(pred_kp)

        return errors

    @staticmethod
    def two_pass_keypoint_matching(gt_instance: KeypointInstance,
                                   pred_instance: KeypointInstance,
                                   distance_threshold: float = 50.0) -> Dict:
        """
        Two-pass keypoint matching:
        Pass 1: Strict matching (exact label match)
        Pass 2: Lenient matching (spatial proximity for unmatched keypoints)

        Args:
            gt_instance: Ground truth instance
            pred_instance: Predicted instance
            distance_threshold: Max distance (pixels) for spatial matching in pass 2

        Returns:
            Dict with:
            - exact_matches: List of (gt_kp, pred_kp, distance) with correct labels
            - label_mismatches: List of (gt_kp, pred_kp, distance, correct_label, wrong_label)
            - unmatched_gt: List of gt keypoints with no match
            - unmatched_pred: List of pred keypoints with no match
        """
        gt_keypoints = gt_instance.keypoints
        pred_keypoints = pred_instance.keypoints

        exact_matches = []
        label_mismatches = []
        unmatched_gt = []
        unmatched_pred = list(pred_keypoints)  # Start with all pred keypoints

        # Pass 1: Strict matching (exact label match)
        for gt_kp in gt_keypoints:
            pred_kp = pred_instance.get_keypoint(gt_kp.label)

            if pred_kp is not None and pred_kp in unmatched_pred:
                distance = gt_kp.distance_to(pred_kp)
                exact_matches.append({
                    'gt_kp': gt_kp,
                    'pred_kp': pred_kp,
                    'distance': distance,
                    'label': gt_kp.label
                })
                unmatched_pred.remove(pred_kp)
            else:
                # No exact label match, save for pass 2
                unmatched_gt.append(gt_kp)

        # Pass 2: Spatial matching for remaining keypoints (label mismatch detection)
        still_unmatched_gt = []
        for gt_kp in unmatched_gt:
            # Find closest unmatched predicted keypoint
            closest_pred = None
            closest_distance = distance_threshold

            for pred_kp in unmatched_pred:
                distance = gt_kp.distance_to(pred_kp)
                if distance < closest_distance:
                    closest_distance = distance
                    closest_pred = pred_kp

            if closest_pred is not None:
                # Found a close keypoint with wrong label
                label_mismatches.append({
                    'gt_kp': gt_kp,
                    'pred_kp': closest_pred,
                    'distance': closest_distance,
                    'correct_label': gt_kp.label,
                    'wrong_label': closest_pred.label
                })
                unmatched_pred.remove(closest_pred)
            else:
                # No close keypoint at all
                still_unmatched_gt.append(gt_kp)

        return {
            'exact_matches': exact_matches,
            'label_mismatches': label_mismatches,
            'unmatched_gt': still_unmatched_gt,
            'unmatched_pred': unmatched_pred,
            'num_exact': len(exact_matches),
            'num_mislabeled': len(label_mismatches),
            'num_missing': len(still_unmatched_gt),
            'num_extra': len(unmatched_pred)
        }


class InstanceMatcher:
    """Match predicted instances to ground truth instances."""

    @staticmethod
    def match_instances(gt_instances: List[KeypointInstance],
                       pred_instances: List[KeypointInstance],
                       oks_threshold: float = 0.5) -> Dict:
        """
        Match predicted instances to ground truth using OKS threshold.
        Uses greedy matching: highest OKS first.

        Args:
            gt_instances: Ground truth instances
            pred_instances: Predicted instances
            oks_threshold: Minimum OKS for a match

        Returns:
            Dict with matching results and metrics
        """
        metrics_calc = KeypointMetrics()

        # Create OKS matrix
        oks_matrix = np.zeros((len(gt_instances), len(pred_instances)))
        for i, gt_inst in enumerate(gt_instances):
            for j, pred_inst in enumerate(pred_instances):
                oks_matrix[i, j] = metrics_calc.calculate_oks(gt_inst, pred_inst)

        # Greedy matching
        matches = []
        matched_gt = set()
        matched_pred = set()

        # Sort by OKS (highest first)
        oks_pairs = []
        for i in range(len(gt_instances)):
            for j in range(len(pred_instances)):
                if oks_matrix[i, j] >= oks_threshold:
                    oks_pairs.append((oks_matrix[i, j], i, j))

        oks_pairs.sort(reverse=True)

        for oks_score, i, j in oks_pairs:
            if i not in matched_gt and j not in matched_pred:
                pck_score, correct_kps = metrics_calc.calculate_pck(
                    gt_instances[i], pred_instances[j]
                )
                errors = metrics_calc.calculate_per_keypoint_errors(
                    gt_instances[i], pred_instances[j]
                )

                # Two-pass keypoint matching for detailed analysis
                two_pass_result = metrics_calc.two_pass_keypoint_matching(
                    gt_instances[i], pred_instances[j]
                )

                matches.append({
                    'gt_instance': gt_instances[i],
                    'pred_instance': pred_instances[j],
                    'oks': oks_score,
                    'pck': pck_score,
                    'per_keypoint_errors': errors,
                    'correct_keypoints': correct_kps,
                    'two_pass': two_pass_result
                })
                matched_gt.add(i)
                matched_pred.add(j)

        # Track unmatched instances
        unmatched_gt = [inst for i, inst in enumerate(gt_instances) if i not in matched_gt]
        unmatched_pred = [inst for i, inst in enumerate(pred_instances) if i not in matched_pred]

        # Calculate metrics
        num_matches = len(matches)
        num_gt = len(gt_instances)
        num_pred = len(pred_instances)

        precision = num_matches / num_pred if num_pred > 0 else 0.0
        recall = num_matches / num_gt if num_gt > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        avg_oks = np.mean([m['oks'] for m in matches]) if matches else 0.0
        avg_pck = np.mean([m['pck'] for m in matches]) if matches else 0.0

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
            'avg_oks': avg_oks,
            'avg_pck': avg_pck
        }


class KeypointBenchmarkEvaluator:
    """Main benchmark evaluation engine for keypoints."""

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
        self.benchmark_instances = CVATKeypointParser.parse(str(self.benchmark_xml))

        if not self.benchmark_instances:
            raise ValueError("No keypoint instances found in benchmark XML")

        # Build suffix mapping for benchmark images
        self.benchmark_suffix_map = self._build_suffix_mapping(self.benchmark_instances)

    def _build_suffix_mapping(self, image_instances: Dict[str, List[KeypointInstance]]) -> Dict[str, str]:
        """
        Build mapping of suffixes to full image names.

        Args:
            image_instances: Dict mapping image_name -> List[KeypointInstance]

        Returns:
            Dict mapping suffix -> full image name
        """
        suffix_map = {}
        for image_name in image_instances.keys():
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
        if submission_image_name in self.benchmark_instances:
            return submission_image_name

        # Try suffix matching
        if '_' in submission_image_name:
            suffix = '_' + '_'.join(submission_image_name.split('_')[1:])
            if suffix in self.benchmark_suffix_map:
                return self.benchmark_suffix_map[suffix]

        return None

    def evaluate_all_submissions(self, oks_threshold: float = 0.5, progress_callback=None) -> List[Dict]:
        """
        Evaluate all submissions in submissions folder.

        Args:
            oks_threshold: OKS threshold for matching instances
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
                submission_instances = CVATKeypointParser.parse(str(submission_xml))
                total_images += len(submission_instances)
            except Exception:
                continue

        current_image = 0

        for submission_folder in submission_folders:
            submission_xml = submission_folder / "annotations.xml"

            try:
                # Parse submission annotations
                submission_instances = CVATKeypointParser.parse(str(submission_xml))

                # Detect contamination (multiple annotation types)
                contamination_results = {}
                if ContaminationDetector:
                    try:
                        detector = ContaminationDetector('points')
                        contamination_results = detector.detect_from_xml(str(submission_xml))
                    except Exception as e:
                        print(f"Warning: Contamination detection failed: {e}")

                results = []
                matcher = InstanceMatcher()

                # Process each submission image
                for submission_image_name in sorted(submission_instances.keys()):
                    if progress_callback:
                        progress_callback(current_image, total_images,
                                        f"Processing {submission_folder.name}/{submission_image_name}")

                    # Get matching benchmark image using suffix matching
                    benchmark_image_name = self.get_benchmark_image_name(submission_image_name)

                    if benchmark_image_name:
                        gt_instances = self.benchmark_instances.get(benchmark_image_name, [])
                        pred_instances = submission_instances.get(submission_image_name, [])
                    else:
                        # No matching benchmark image
                        gt_instances = []
                        pred_instances = submission_instances.get(submission_image_name, [])

                    # Match instances
                    match_result = matcher.match_instances(gt_instances, pred_instances, oks_threshold)

                    # Aggregate two-pass matching metrics
                    total_exact_matches = 0
                    total_label_mismatches = 0
                    total_missing_keypoints = 0
                    total_extra_keypoints = 0

                    if match_result['matches']:
                        for match in match_result['matches']:
                            two_pass = match.get('two_pass', {})
                            total_exact_matches += two_pass.get('num_exact', 0)
                            total_label_mismatches += two_pass.get('num_mislabeled', 0)
                            total_missing_keypoints += two_pass.get('num_missing', 0)
                            total_extra_keypoints += two_pass.get('num_extra', 0)

                    result = {
                        'image_name': submission_image_name,
                        'benchmark_image_name': benchmark_image_name if benchmark_image_name else 'no_match',
                        'num_gt_instances': match_result['num_gt'],
                        'num_pred_instances': match_result['num_pred'],
                        'num_matches': match_result['num_matches'],
                        'precision': match_result['precision'],
                        'recall': match_result['recall'],
                        'f1_score': match_result['f1_score'],
                        'avg_oks': match_result['avg_oks'],
                        'avg_pck': match_result['avg_pck'],
                        'num_false_positives': len(match_result['unmatched_pred']),
                        'num_false_negatives': len(match_result['unmatched_gt']),
                        # Two-pass matching metrics
                        'exact_label_matches': total_exact_matches,
                        'label_mismatches': total_label_mismatches,
                        'missing_keypoints': total_missing_keypoints,
                        'extra_keypoints': total_extra_keypoints,
                        'status': 'success'
                    }

                    # Calculate per-keypoint average errors
                    if match_result['matches']:
                        all_keypoint_errors = {}
                        for match in match_result['matches']:
                            for kp_label, error in match['per_keypoint_errors'].items():
                                if kp_label not in all_keypoint_errors:
                                    all_keypoint_errors[kp_label] = []
                                if error != float('inf'):
                                    all_keypoint_errors[kp_label].append(error)

                        for kp_label, errors in all_keypoint_errors.items():
                            if errors:
                                result[f'{kp_label}_avg_error'] = np.mean(errors)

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
                        result['found_annotation_types'] = 'points'

                    result['submission_folder'] = submission_folder.name
                    results.append(result)
                    current_image += 1

                all_results.extend(results)

            except Exception as e:
                print(f"Error evaluating {submission_folder.name}: {e}")
                continue

        return all_results


class ReportGenerator:
    """Generate CSV reports for keypoint evaluation."""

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
                                      'recall', 'f1_score', 'avg_oks', 'avg_pck'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        # Reorder columns
        base_cols = ['submission_folder', 'image_name', 'benchmark_image_name', 'num_gt_instances',
                    'num_pred_instances', 'num_matches', 'precision', 'recall', 'f1_score',
                    'avg_oks', 'avg_pck', 'num_false_positives', 'num_false_negatives',
                    'exact_label_matches', 'label_mismatches', 'missing_keypoints', 'extra_keypoints', 'status',
                    'contaminated', 'extra_annotation_types', 'found_annotation_types']

        # Add per-keypoint error columns
        error_cols = [col for col in df.columns if '_avg_error' in col]

        ordered_cols = base_cols + sorted(error_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format metrics
        for col in ['precision', 'recall', 'f1_score', 'avg_oks', 'avg_pck']:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

        # Format error columns
        for col in error_cols:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: f"{x:.2f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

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
                                      'avg_recall', 'avg_f1_score', 'avg_oks', 'avg_pck'])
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
                'total_gt_instances': sub_df['num_gt_instances'].sum(),
                'total_pred_instances': sub_df['num_pred_instances'].sum(),
                'total_matches': sub_df['num_matches'].sum(),
                'avg_precision': sub_df['precision'].mean(),
                'avg_recall': sub_df['recall'].mean(),
                'avg_f1_score': sub_df['f1_score'].mean(),
                'avg_oks': sub_df['avg_oks'].mean(),
                'avg_pck': sub_df['avg_pck'].mean(),
                'total_false_positives': sub_df['num_false_positives'].sum(),
                'total_false_negatives': sub_df['num_false_negatives'].sum(),
                # Two-pass metrics
                'total_exact_label_matches': sub_df['exact_label_matches'].sum() if 'exact_label_matches' in sub_df.columns else 0,
                'total_label_mismatches': sub_df['label_mismatches'].sum() if 'label_mismatches' in sub_df.columns else 0,
                'total_missing_keypoints': sub_df['missing_keypoints'].sum() if 'missing_keypoints' in sub_df.columns else 0,
                'total_extra_keypoints': sub_df['extra_keypoints'].sum() if 'extra_keypoints' in sub_df.columns else 0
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
        for col in ['avg_precision', 'avg_recall', 'avg_f1_score', 'avg_oks', 'avg_pck', 'contamination_rate']:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)

        agg_df.to_csv(output_path, index=False, encoding='utf-8')


class KeypointBenchmarkGUI:
    """GUI application for keypoint benchmark evaluation."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Keypoint Benchmark Tool")
        self.root.geometry("900x750")

        # Variables
        self.benchmark_xml = tk.StringVar()
        self.submissions_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.oks_threshold = tk.DoubleVar(value=0.5)

        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title
        title = ttk.Label(main_frame, text="CVAT Keypoint Benchmark",
                         font=("Arial", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        subtitle = ttk.Label(main_frame,
                            text="Compare annotator keypoint submissions against benchmark ground truth",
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
        ttk.Label(main_frame, text="(Path to benchmark annotations.xml file with keypoints/skeletons)",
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

        # OKS Threshold
        row += 1
        ttk.Label(main_frame, text="OKS Threshold:").grid(row=row, column=0, sticky=tk.W, pady=5)
        threshold_frame = ttk.Frame(main_frame)
        threshold_frame.grid(row=row, column=1, sticky=tk.W, pady=5)

        ttk.Scale(threshold_frame, from_=0.1, to=0.9, variable=self.oks_threshold,
                 orient=tk.HORIZONTAL, length=200).pack(side=tk.LEFT)
        threshold_label = ttk.Label(threshold_frame, text="0.5")
        threshold_label.pack(side=tk.LEFT, padx=10)

        # Update label when threshold changes
        def update_threshold_label(*args):
            threshold_label.config(text=f"{self.oks_threshold.get():.2f}")
        self.oks_threshold.trace('w', update_threshold_label)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Minimum OKS for matching instances, typically 0.5)",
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
            self.log("CVAT KEYPOINT BENCHMARK STARTED")
            self.log("=" * 60)

            # Initialize evaluator
            evaluator = KeypointBenchmarkEvaluator(
                self.benchmark_xml.get(),
                self.submissions_folder.get()
            )

            self.log(f"\nBenchmark XML: {self.benchmark_xml.get()}")
            self.log(f"Submissions folder: {self.submissions_folder.get()}")
            self.log(f"OKS threshold: {self.oks_threshold.get():.2f}")
            self.log(f"\nBenchmark images: {len(evaluator.benchmark_instances)}")

            total_bench_instances = sum(len(insts) for insts in evaluator.benchmark_instances.values())
            self.log(f"Total benchmark instances: {total_bench_instances}")

            # Run evaluation
            self.log("\n" + "=" * 60)
            self.log("EVALUATING SUBMISSIONS")
            self.log("=" * 60)

            results = evaluator.evaluate_all_submissions(
                self.oks_threshold.get(),
                progress_callback=self.update_progress
            )

            self.log(f"\nTotal evaluations: {len(results)}")

            # Generate reports
            output_path = Path(self.output_folder.get())

            # Summary report
            summary_csv = output_path / "keypoint_benchmark_summary.csv"
            ReportGenerator.generate_summary_report(results, str(summary_csv))
            self.log(f"\nGenerated summary report: {summary_csv}")

            # Aggregate report
            aggregate_csv = output_path / "keypoint_benchmark_aggregate.csv"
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
                tab_name = get_tab_name("Keypoint", "summary")
                uploader.upload_results("Keypoint", summary_df, "summary", tab_name)
                self.log(f"Uploaded summary to Google Sheets: {tab_name}")

                # Upload aggregate
                aggregate_df = pd.read_csv(aggregate_csv)
                tab_name = get_tab_name("Keypoint", "aggregate")
                uploader.upload_results("Keypoint", aggregate_df, "aggregate", tab_name)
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
                    avg_oks = sub_df['avg_oks'].mean()
                    avg_pck = sub_df['avg_pck'].mean()

                    self.log(f"\n{sub_folder}:")
                    self.log(f"  Precision: {avg_precision:.2%}")
                    self.log(f"  Recall: {avg_recall:.2%}")
                    self.log(f"  F1 Score: {avg_f1:.2%}")
                    self.log(f"  Avg OKS: {avg_oks:.2%}")
                    self.log(f"  Avg PCK: {avg_pck:.2%}")
                    self.log(f"  Images evaluated: {len(sub_df)}")

            self.log("\n" + "=" * 60)
            self.log("BENCHMARK EVALUATION COMPLETED")
            self.log("=" * 60)

            self.root.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Benchmark evaluation completed!\n\n"
                f"Results saved to:\n{output_path}\n\n"
                f"Files:\n- keypoint_benchmark_summary.csv\n- keypoint_benchmark_aggregate.csv"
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
    app = KeypointBenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
