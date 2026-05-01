"""
Annotation Contamination Detector

Detects when submissions contain multiple annotation types when only one should be used.
Works with CVAT annotations.xml format.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Set, Optional
from collections import defaultdict


class ContaminationDetector:
    """Detects contamination (multiple annotation types) in CVAT submissions."""

    # Mapping of annotation types to XML tags
    ANNOTATION_TYPES = {
        'box': 'box',           # Bounding boxes
        'polygon': 'polygon',   # Polygons
        'polyline': 'polyline', # Polylines
        'points': 'points'      # Keypoints
    }

    def __init__(self, expected_type: str):
        """
        Initialize contamination detector.

        Args:
            expected_type: The annotation type expected ('box', 'polygon', 'polyline', 'points')
        """
        if expected_type not in self.ANNOTATION_TYPES:
            raise ValueError(f"Invalid expected_type: {expected_type}. Must be one of {list(self.ANNOTATION_TYPES.keys())}")

        self.expected_type = expected_type

    def detect_from_xml(self, xml_path: str) -> Dict[str, Dict]:
        """
        Detect contamination by parsing annotations.xml.

        Args:
            xml_path: Path to annotations.xml file

        Returns:
            Dict mapping image_name -> contamination info:
            {
                'image_name': {
                    'contaminated': True/False,
                    'extra_types': ['polygon', 'points'],
                    'found_types': ['box', 'polygon', 'points'],
                    'expected_type': 'box'
                }
            }
        """
        xml_path = Path(xml_path)

        if not xml_path.exists():
            # No XML found, return empty results
            return {}

        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # Track annotation types per image
            image_annotations = defaultdict(set)

            # Parse all images and their annotations
            for image in root.findall('.//image'):
                image_name = image.get('name', '')

                # Extract just filename without path
                if '/' in image_name:
                    image_name = image_name.split('/')[-1]

                # Remove extensions to match with benchmark
                image_name_base = image_name.replace('.jpg', '').replace('.png', '')

                # Check for each annotation type
                for ann_type, tag_name in self.ANNOTATION_TYPES.items():
                    annotations = image.findall(f'.//{tag_name}')
                    if annotations:
                        image_annotations[image_name_base].add(ann_type)

            # Build contamination results
            results = {}
            for image_name, found_types in image_annotations.items():
                found_types_list = sorted(list(found_types))

                # Determine if contaminated
                contaminated = len(found_types) > 1 or (
                    len(found_types) == 1 and self.expected_type not in found_types
                )

                # Find extra types
                extra_types = [t for t in found_types_list if t != self.expected_type]

                results[image_name] = {
                    'contaminated': contaminated,
                    'extra_types': extra_types,
                    'found_types': found_types_list,
                    'expected_type': self.expected_type
                }

            return results

        except Exception as e:
            print(f"Warning: Failed to parse XML for contamination detection: {e}")
            return {}

    def get_contamination_for_image(self, image_name: str, contamination_results: Dict) -> Dict:
        """
        Get contamination info for a specific image.

        Args:
            image_name: Image name (without extension)
            contamination_results: Results from detect_from_xml()

        Returns:
            Dict with contamination info, or default clean result if not found
        """
        # Remove extension if present
        image_name_base = image_name.replace('.jpg', '').replace('.png', '')

        if image_name_base in contamination_results:
            return contamination_results[image_name_base]
        else:
            # Image not found in XML, assume clean
            return {
                'contaminated': False,
                'extra_types': [],
                'found_types': [],
                'expected_type': self.expected_type
            }

    @staticmethod
    def format_extra_types(extra_types: List[str]) -> str:
        """
        Format extra types list as comma-separated string.

        Args:
            extra_types: List of extra annotation types

        Returns:
            Comma-separated string, or empty string if no extra types
        """
        return ','.join(extra_types) if extra_types else ''

    @staticmethod
    def format_found_types(found_types: List[str]) -> str:
        """
        Format found types list as comma-separated string.

        Args:
            found_types: List of all found annotation types

        Returns:
            Comma-separated string, or empty string if no types found
        """
        return ','.join(found_types) if found_types else ''

    def detect_from_folder(self, folder_path: str) -> Dict[str, Dict]:
        """
        Detect contamination from a benchmark or submission folder.
        Looks for annotations.xml in the folder.

        Args:
            folder_path: Path to folder containing annotations.xml

        Returns:
            Contamination results (same format as detect_from_xml)
        """
        folder_path = Path(folder_path)

        # Look for annotations.xml
        xml_path = folder_path / 'annotations.xml'

        if xml_path.exists():
            return self.detect_from_xml(str(xml_path))
        else:
            # Try to find it in subdirectories
            for xml_file in folder_path.rglob('annotations.xml'):
                return self.detect_from_xml(str(xml_file))

            # No XML found
            return {}


def detect_benchmark_type(xml_path: str) -> Optional[str]:
    """
    Auto-detect the primary annotation type used in a benchmark.

    Args:
        xml_path: Path to benchmark annotations.xml

    Returns:
        Primary annotation type ('box', 'polygon', 'polyline', 'points') or None
    """
    xml_path = Path(xml_path)

    if not xml_path.exists():
        return None

    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # Count each annotation type
        type_counts = {
            'box': len(root.findall('.//box')),
            'polygon': len(root.findall('.//polygon')),
            'polyline': len(root.findall('.//polyline')),
            'points': len(root.findall('.//points'))
        }

        # Return type with highest count
        if max(type_counts.values()) == 0:
            return None

        return max(type_counts, key=type_counts.get)

    except Exception as e:
        print(f"Warning: Failed to detect benchmark type: {e}")
        return None


# Convenience functions for each tool type

def detect_bbox_contamination(submission_xml: str) -> Dict[str, Dict]:
    """Detect contamination for bounding box submissions."""
    detector = ContaminationDetector('box')
    return detector.detect_from_xml(submission_xml)


def detect_polygon_contamination(submission_xml: str) -> Dict[str, Dict]:
    """Detect contamination for polygon submissions."""
    detector = ContaminationDetector('polygon')
    return detector.detect_from_xml(submission_xml)


def detect_polyline_contamination(submission_xml: str) -> Dict[str, Dict]:
    """Detect contamination for polyline submissions."""
    detector = ContaminationDetector('polyline')
    return detector.detect_from_xml(submission_xml)


def detect_keypoint_contamination(submission_xml: str) -> Dict[str, Dict]:
    """Detect contamination for keypoint submissions."""
    detector = ContaminationDetector('points')
    return detector.detect_from_xml(submission_xml)
