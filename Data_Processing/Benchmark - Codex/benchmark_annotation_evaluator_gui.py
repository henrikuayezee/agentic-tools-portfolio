"""
Tool: Benchmark - Codex
Category: Data Processing
Description: A component of the Benchmark - Codex tool.
"""

dir_path = r"C:\Users\henry\Desktop\DPW Assets\v4"

import json
import math
import os
from dataclasses import dataclass
from threading import Thread
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from shapely.geometry import Polygon

    SHAPELY_AVAILABLE = True
except ImportError:  # pragma: no cover - shapely may not be installed
    Polygon = None
    SHAPELY_AVAILABLE = False


DEFAULT_WEIGHTS = {
    "segmentation": 0.4,
    "bbox": 0.3,
    "polygon": 0.2,
    "keypoint": 0.1,
}

DEFAULT_THRESHOLDS = {
    "overall": 0.6,
    "bbox_iou_thresh": 0.5,
    "polygon_iou_thresh": 0.5,
    "keypoint_tolerance_px": 5,
}


def _looks_like_darwin_record(obj: Any) -> bool:
    if not isinstance(obj, dict):
        return False
    return any(key in obj for key in ("item", "slots", "image", "dataset"))


def extract_darwin_records(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, list):
        records = [obj for obj in raw if _looks_like_darwin_record(obj)]
        if records:
            return records
    elif isinstance(raw, dict):
        for key in ("items", "data", "images", "frames", "annotations"):
            value = raw.get(key)
            if isinstance(value, list):
                records = [obj for obj in value if _looks_like_darwin_record(obj)]
                if records:
                    return records
        if _looks_like_darwin_record(raw):
            return [raw]
    return []


def detect_annotation_flags(annotations: Optional[Sequence[Any]]) -> Dict[str, bool]:
    flags = {
        "has_segmentation": False,
        "has_bbox": False,
        "has_polygon": False,
        "has_keypoint": False,
    }
    if not annotations:
        return flags
    for ann in annotations:
        if not isinstance(ann, dict):
            continue
        ann_type = ann.get("type") or ann.get("annotation_type") or ann.get("kind") or ann.get("name")
        ann_type_lower = str(ann_type).lower() if ann_type else ""
        if "bounding" in ann_type_lower or "bbox" in ann_type_lower or ann_type_lower == "box":
            flags["has_bbox"] = True
        if "polygon" in ann_type_lower:
            flags["has_polygon"] = True
        if "keypoint" in ann_type_lower or "skeleton" in ann_type_lower or "pose" in ann_type_lower:
            flags["has_keypoint"] = True
        if "bitmap" in ann_type_lower or "mask" in ann_type_lower or "segment" in ann_type_lower or "raster" in ann_type_lower:
            flags["has_segmentation"] = True
        if "bounding_box" in ann or "bbox" in ann:
            flags["has_bbox"] = True
        if "polygon" in ann or "polygons" in ann:
            flags["has_polygon"] = True
        if "keypoint" in ann or "skeleton" in ann or ("points" in ann and isinstance(ann["points"], list)):
            flags["has_keypoint"] = True
        if "bitmap" in ann or "mask" in ann or "raster_layer" in ann:
            flags["has_segmentation"] = True
    return flags


def parse_darwin_benchmark(benchmark_json_path: str, benchmarks_folder: str) -> pd.DataFrame:
    data = load_json_file(benchmark_json_path)
    if data is None:
        raise ValueError("Benchmark Darwin JSON could not be loaded.")
    records = extract_darwin_records(data)
    if not records:
        raise ValueError("No valid annotation records found in Darwin JSON.")
    rows: List[Dict[str, Any]] = []
    for record in records:
        item = record.get("item") or {}
        image_info = record.get("image") or {}
        slots = record.get("slots")
        if isinstance(slots, dict):
            slots = [slots]
        if not isinstance(slots, list):
            slots = []
        file_name = (
            item.get("name")
            or item.get("filename")
            or image_info.get("file_name")
            or image_info.get("filename")
        )
        if not file_name:
            for slot in slots:
                file_name = slot.get("file_name") or slot.get("name")
                if file_name:
                    break
        if not file_name:
            file_name = record.get("file_name") or record.get("name")
        raw_asset_id = (
            item.get("id")
            or record.get("id")
            or (slots[0].get("id") if slots else None)
        )
        if raw_asset_id is None and file_name:
            raw_asset_id = os.path.splitext(os.path.basename(str(file_name)))[0]
        asset_id = str(raw_asset_id) if raw_asset_id is not None else None
        width = item.get("width") or item.get("w") or image_info.get("width")
        height = item.get("height") or item.get("h") or image_info.get("height")
        for slot in slots:
            width = width or slot.get("width")
            height = height or slot.get("height")
        width = float(width) if width not in (None, "") else float("nan")
        height = float(height) if height not in (None, "") else float("nan")
        annotations = record.get("annotations") or record.get("labels") or []
        flags = detect_annotation_flags(annotations)
        if not file_name and not asset_id:
            continue
        rows.append(
            {
                "asset_id": asset_id,
                "file_name": file_name or (asset_id if asset_id is not None else ""),
                "has_segmentation": flags["has_segmentation"],
                "has_bbox": flags["has_bbox"],
                "has_polygon": flags["has_polygon"],
                "has_keypoint": flags["has_keypoint"],
                "image_width": width,
                "image_height": height,
            }
        )
    if not rows:
        raise ValueError("Darwin JSON does not contain parsable assets.")
    segmentation_folder = os.path.join(benchmarks_folder, "segmentation")
    for row in rows:
        seg_path = infer_segmentation_path(benchmarks_folder, row["file_name"], row["asset_id"])
        if seg_path and os.path.exists(seg_path):
            row["has_segmentation"] = True
    return pd.DataFrame(rows)


def safe_log(callback: Optional[Callable[[str], None]], message: str) -> None:
    if callback:
        callback(message)


def load_json_file(path: str) -> Any:
    if not path or not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_weights(weights: Dict[str, float], active_tasks: Sequence[str]) -> Dict[str, float]:
    active_weights = {task: max(weights.get(task, 0.0), 0.0) for task in active_tasks}
    total = sum(active_weights.values())
    if total == 0:
        if not active_tasks:
            return {}
        equal = 1.0 / len(active_tasks)
        return {task: equal for task in active_tasks}
    return {task: w / total for task, w in active_weights.items()}


def load_image(path: str) -> Optional[np.ndarray]:
    if not path or not os.path.exists(path):
        return None
    image = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if image is None:
        return None
    if image.ndim > 2:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image


def infer_segmentation_path(base_folder: str, file_name: str, asset_id: Any) -> Optional[str]:
    candidates = []
    if file_name:
        candidates.append(os.path.join(base_folder, "segmentation", file_name))
    if asset_id is not None:
        candidates.append(os.path.join(base_folder, "segmentation", f"{asset_id}.png"))
        candidates.append(os.path.join(base_folder, "segmentation", f"{asset_id}.jpg"))
        candidates.append(os.path.join(base_folder, "segmentation", f"{asset_id}.jpeg"))
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    return candidates[0] if candidates else None


def compute_class_metrics(gt_mask: np.ndarray, pred_mask: np.ndarray) -> Tuple[float, float, Dict[int, Dict[str, float]]]:
    classes = sorted(set(np.unique(gt_mask)) | set(np.unique(pred_mask)))
    classes = [cls for cls in classes if cls != 0]
    if not classes:
        return 1.0, 1.0, {}
    per_class_metrics: Dict[int, Dict[str, float]] = {}
    iou_sum = 0.0
    dice_sum = 0.0
    for cls in classes:
        gt_cls = gt_mask == cls
        pred_cls = pred_mask == cls
        intersection = np.logical_and(gt_cls, pred_cls).sum()
        gt_sum = gt_cls.sum()
        pred_sum = pred_cls.sum()
        union = gt_sum + pred_sum - intersection
        if union == 0:
            iou = 1.0
        else:
            iou = intersection / union
        denom = gt_sum + pred_sum
        if denom == 0:
            dice = 1.0
        else:
            dice = (2 * intersection) / denom
        per_class_metrics[int(cls)] = {"iou": float(iou), "dice": float(dice)}
        iou_sum += iou
        dice_sum += dice
    mean_iou = iou_sum / len(classes)
    mean_dice = dice_sum / len(classes)
    return float(mean_iou), float(mean_dice), per_class_metrics


def evaluate_segmentation(benchmark_path: str, submission_path: str) -> Tuple[Optional[float], str, Optional[np.ndarray]]:
    gt_mask = load_image(benchmark_path)
    pred_mask = load_image(submission_path)
    if gt_mask is None:
        return None, "Missing benchmark mask", None
    if pred_mask is None:
        return None, "Missing submission mask", gt_mask
    if gt_mask.shape != pred_mask.shape:
        pred_mask = cv2.resize(pred_mask, (gt_mask.shape[1], gt_mask.shape[0]), interpolation=cv2.INTER_NEAREST)
    mean_iou, mean_dice, class_metrics = compute_class_metrics(gt_mask, pred_mask)
    detail_parts = [f"mean_iou={mean_iou:.4f}", f"mean_dice={mean_dice:.4f}", f"classes={len(class_metrics)}"]
    return mean_iou, "; ".join(detail_parts), gt_mask


def convert_bbox(item: Any) -> Optional[Tuple[float, float, float, float]]:
    if item is None:
        return None
    if isinstance(item, dict):
        if "bbox" in item and isinstance(item["bbox"], (list, tuple)) and len(item["bbox"]) == 4:
            x, y, w, h = item["bbox"]
            return float(x), float(y), float(x + w), float(y + h)
        if {"x", "y", "width", "height"} <= item.keys():
            x = item["x"]
            y = item["y"]
            w = item["width"]
            h = item["height"]
            return float(x), float(y), float(x + w), float(y + h)
        if {"x_min", "y_min", "x_max", "y_max"} <= item.keys():
            return float(item["x_min"]), float(item["y_min"]), float(item["x_max"]), float(item["y_max"])
        if {"left", "top", "right", "bottom"} <= item.keys():
            return float(item["left"]), float(item["top"]), float(item["right"]), float(item["bottom"])
    if isinstance(item, (list, tuple)) and len(item) == 4:
        x, y, w, h = item
        return float(x), float(y), float(x + w), float(y + h)
    return None


def bbox_iou(box_a: Tuple[float, float, float, float], box_b: Tuple[float, float, float, float]) -> float:
    ax_min, ay_min, ax_max, ay_max = box_a
    bx_min, by_min, bx_max, by_max = box_b
    inter_x_min = max(ax_min, bx_min)
    inter_y_min = max(ay_min, by_min)
    inter_x_max = min(ax_max, bx_max)
    inter_y_max = min(ay_max, by_max)
    inter_area = max(0.0, inter_x_max - inter_x_min) * max(0.0, inter_y_max - inter_y_min)
    if inter_area <= 0.0:
        return 0.0
    area_a = max(0.0, ax_max - ax_min) * max(0.0, ay_max - ay_min)
    area_b = max(0.0, bx_max - bx_min) * max(0.0, by_max - by_min)
    union = area_a + area_b - inter_area
    if union <= 0.0:
        return 0.0
    return inter_area / union


def greedy_match(gt_items: List[Any], pred_items: List[Any], score_fn: Callable[[Any, Any], float]) -> Tuple[List[Tuple[int, int, float]], List[int], List[int]]:
    if not gt_items and not pred_items:
        return [], [], []
    scores: List[Tuple[int, int, float]] = []
    for i, gt in enumerate(gt_items):
        for j, pred in enumerate(pred_items):
            scores.append((i, j, score_fn(gt, pred)))
    scores.sort(key=lambda item: item[2], reverse=True)
    matched_gt = set()
    matched_pred = set()
    matches: List[Tuple[int, int, float]] = []
    for i, j, score in scores:
        if i in matched_gt or j in matched_pred:
            continue
        matches.append((i, j, score))
        matched_gt.add(i)
        matched_pred.add(j)
    unmatched_gt = [idx for idx in range(len(gt_items)) if idx not in matched_gt]
    unmatched_pred = [idx for idx in range(len(pred_items)) if idx not in matched_pred]
    return matches, unmatched_gt, unmatched_pred


def evaluate_bboxes(benchmark_items: List[Any], submission_items: List[Any]) -> Tuple[Optional[float], str]:
    gt_boxes = [box for box in (convert_bbox(item) for item in benchmark_items) if box is not None]
    pred_boxes = [box for box in (convert_bbox(item) for item in submission_items) if box is not None]
    if not gt_boxes and not pred_boxes:
        return 1.0, "No boxes in benchmark or submission"
    matches, unmatched_gt, unmatched_pred = greedy_match(gt_boxes, pred_boxes, bbox_iou)
    total_pairs = max(len(gt_boxes), len(pred_boxes), 1)
    total_iou = sum(score for _, _, score in matches)
    total_iou += 0.0 * len(unmatched_gt)
    total_iou += 0.0 * len(unmatched_pred)
    agreement = total_iou / total_pairs
    detail = (
        f"matches={len(matches)}; unmatched_gt={len(unmatched_gt)}; "
        f"unmatched_submission={len(unmatched_pred)}; mean_iou={agreement:.4f}"
    )
    return agreement, detail


def to_polygon(item: Any) -> Optional[List[Tuple[float, float]]]:
    if item is None:
        return None
    if isinstance(item, dict):
        if "points" in item and isinstance(item["points"], (list, tuple)):
            return [tuple(map(float, point[:2])) for point in item["points"] if len(point) >= 2]
        if "polygon" in item and isinstance(item["polygon"], (list, tuple)):
            return [tuple(map(float, point[:2])) for point in item["polygon"] if len(point) >= 2]
        if {"x", "y"} <= item.keys():
            return None
    if isinstance(item, (list, tuple)):
        if item and isinstance(item[0], (list, tuple)):
            return [tuple(map(float, point[:2])) for point in item if len(point) >= 2]
    return None


def polygon_iou(poly_a: List[Tuple[float, float]], poly_b: List[Tuple[float, float]]) -> float:
    if not poly_a and not poly_b:
        return 1.0
    if not poly_a or not poly_b:
        return 0.0
    if SHAPELY_AVAILABLE and Polygon is not None:
        try:
            poly_obj_a = Polygon(poly_a).buffer(0)
            poly_obj_b = Polygon(poly_b).buffer(0)
            if not poly_obj_a.is_valid or not poly_obj_b.is_valid:
                return 0.0
            intersection = poly_obj_a.intersection(poly_obj_b).area
            union = poly_obj_a.union(poly_obj_b).area
            if union == 0:
                return 0.0
            return intersection / union
        except Exception:
            pass
    points = np.array(poly_a + poly_b, dtype=np.float32)
    if points.size == 0:
        return 0.0
    min_x, min_y = points.min(axis=0)
    max_x, max_y = points.max(axis=0)
    width = max(int(math.ceil(max_x - min_x)) + 2, 2)
    height = max(int(math.ceil(max_y - min_y)) + 2, 2)
    if width <= 0 or height <= 0:
        return 0.0
    offset = np.array([[min_x, min_y]])
    shifted_a = (np.array(poly_a, dtype=np.float32) - offset).astype(np.int32)
    shifted_b = (np.array(poly_b, dtype=np.float32) - offset).astype(np.int32)
    canvas_a = np.zeros((height, width), dtype=np.uint8)
    canvas_b = np.zeros((height, width), dtype=np.uint8)
    cv2.fillPoly(canvas_a, [shifted_a], 1)
    cv2.fillPoly(canvas_b, [shifted_b], 1)
    intersection = np.logical_and(canvas_a, canvas_b).sum()
    union = np.logical_or(canvas_a, canvas_b).sum()
    if union == 0:
        return 0.0
    return float(intersection) / float(union)


def evaluate_polygons(benchmark_items: List[Any], submission_items: List[Any]) -> Tuple[Optional[float], str]:
    gt_polygons = [poly for poly in (to_polygon(item) for item in benchmark_items) if poly]
    pred_polygons = [poly for poly in (to_polygon(item) for item in submission_items) if poly]
    if not gt_polygons and not pred_polygons:
        return 1.0, "No polygons in benchmark or submission"
    matches, unmatched_gt, unmatched_pred = greedy_match(gt_polygons, pred_polygons, polygon_iou)
    total_pairs = max(len(gt_polygons), len(pred_polygons), 1)
    total_iou = sum(score for _, _, score in matches)
    total_iou += 0.0 * len(unmatched_gt)
    total_iou += 0.0 * len(unmatched_pred)
    agreement = total_iou / total_pairs
    detail = (
        f"matches={len(matches)}; unmatched_gt={len(unmatched_gt)}; "
        f"unmatched_submission={len(unmatched_pred)}; mean_iou={agreement:.4f}"
    )
    return agreement, detail


def convert_keypoints(item: Any) -> List[Tuple[float, float]]:
    if item is None:
        return []
    if isinstance(item, dict):
        if "points" in item and isinstance(item["points"], (list, tuple)):
            return [tuple(map(float, pt[:2])) for pt in item["points"] if len(pt) >= 2]
        if {"x", "y"} <= item.keys():
            return [(float(item["x"]), float(item["y"]))]
    if isinstance(item, (list, tuple)):
        if item and isinstance(item[0], (list, tuple)):
            return [tuple(map(float, pt[:2])) for pt in item if len(pt) >= 2]
        if len(item) % 3 == 0:
            points = []
            coords = list(item)
            for i in range(0, len(coords), 3):
                x, y, v = coords[i : i + 3]
                if v > 0:
                    points.append((float(x), float(y)))
            return points
        if len(item) % 2 == 0:
            coords = list(item)
            return [(float(coords[i]), float(coords[i + 1])) for i in range(0, len(coords), 2)]
    return []


def estimate_image_diagonal(
    asset_row: pd.Series,
    segmentation_mask: Optional[np.ndarray],
    gt_boxes: List[Tuple[float, float, float, float]],
    gt_keypoints: List[Tuple[float, float]],
) -> float:
    if segmentation_mask is not None:
        height, width = segmentation_mask.shape[:2]
        return float(math.hypot(width, height))
    width_value = asset_row.get("image_width", 0)
    height_value = asset_row.get("image_height", 0)
    width = float(width_value) if pd.notna(width_value) and width_value else 0.0
    height = float(height_value) if pd.notna(height_value) and height_value else 0.0
    if width > 0 and height > 0:
        return float(math.hypot(width, height))
    combined = []
    for box in gt_boxes:
        combined.extend([(box[0], box[1]), (box[2], box[3])])
    combined.extend(gt_keypoints)
    if combined:
        points = np.array(combined, dtype=np.float32)
        min_x, min_y = points.min(axis=0)
        max_x, max_y = points.max(axis=0)
        width = float(max_x - min_x)
        height = float(max_y - min_y)
        if width > 0 or height > 0:
            return float(math.hypot(max(width, 1.0), max(height, 1.0)))
    return 1.0


def evaluate_keypoints(
    benchmark_items: List[Any],
    submission_items: List[Any],
    asset_row: pd.Series,
    segmentation_mask: Optional[np.ndarray],
    gt_boxes: List[Tuple[float, float, float, float]],
    thresholds: Dict[str, float],
) -> Tuple[Optional[float], str]:
    gt_points = []
    for item in benchmark_items:
        gt_points.extend(convert_keypoints(item))
    pred_points = []
    for item in submission_items:
        pred_points.extend(convert_keypoints(item))
    if not gt_points and not pred_points:
        return 1.0, "No keypoints in benchmark or submission"
    if not gt_points:
        return 0.0, "Missing benchmark keypoints"
    image_diag = estimate_image_diagonal(asset_row, segmentation_mask, gt_boxes, gt_points)
    keypoint_tolerance = thresholds.get("keypoint_tolerance_px", DEFAULT_THRESHOLDS["keypoint_tolerance_px"])
    total = len(gt_points)
    matches = min(len(gt_points), len(pred_points))
    within_threshold = 0
    distances = []
    for idx in range(matches):
        gx, gy = gt_points[idx]
        px, py = pred_points[idx]
        dist = math.hypot(px - gx, py - gy)
        distances.append(dist)
        if dist <= keypoint_tolerance:
            within_threshold += 1
    agreement = within_threshold / total if total > 0 else 0.0
    mean_distance = sum(distances) / len(distances) if distances else float("nan")
    normalized_distance = mean_distance / image_diag if image_diag else float("nan")
    detail = (
        f"within_thresh={within_threshold}/{total}; "
        f"mean_distance_px={mean_distance:.4f}; normalized_mean={normalized_distance:.6f}"
    )
    return agreement, detail


def build_lookup(data: Any) -> Dict[str, List[Any]]:
    lookup: Dict[str, List[Any]] = {}
    if not data:
        return lookup
    if isinstance(data, dict) and {"images", "annotations"} <= data.keys():
        images_index: Dict[str, Dict[str, Any]] = {}
        for image in data["images"]:
            image_id = str(image.get("id"))
            images_index[image_id] = image
            file_name = image.get("file_name")
            asset_id = image.get("asset_id") or image.get("data_row_id")
            if file_name:
                lookup.setdefault(file_name, [])
            if asset_id:
                lookup.setdefault(str(asset_id), [])
        for ann in data["annotations"]:
            image_id = str(ann.get("image_id"))
            targets = []
            if image_id in images_index:
                image = images_index[image_id]
                asset_id = image.get("asset_id") or image.get("data_row_id")
                file_name = image.get("file_name")
                targets.extend(filter(None, [file_name, asset_id, image_id]))
            else:
                targets.append(image_id)
            for key in targets:
                lookup.setdefault(str(key), []).append(ann)
        return lookup
    if isinstance(data, dict):
        for key, value in data.items():
            lookup[str(key)] = value if isinstance(value, list) else [value]
        return lookup
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                candidates = [
                    item.get("asset_id"),
                    item.get("data_row_id"),
                    item.get("uuid"),
                    item.get("image_id"),
                    item.get("file_name"),
                    item.get("id"),
                ]
                keys = [str(candidate) for candidate in candidates if candidate is not None]
                if not keys and "bbox" in item:
                    keys = ["default"]
                for key in keys:
                    lookup.setdefault(key, []).append(item)
            else:
                lookup.setdefault("default", []).append(item)
    return lookup


def resolve_items(lookup: Dict[str, List[Any]], asset_id: Any, file_name: str) -> List[Any]:
    candidates = []
    if asset_id is not None:
        candidates.append(str(asset_id))
    if file_name:
        candidates.append(file_name)
    candidates.append("default")
    for key in candidates:
        if key in lookup:
            return lookup[key]
    return []


def compute_benchmark_scores(
    benchmarks_folder: str,
    submissions_folder: str,
    benchmark_json_path: str,
    config_path: Optional[str],
    progress_callback: Optional[Callable[[int, int], None]] = None,
    log_callback: Optional[Callable[[str], None]] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    safe_log(log_callback, "Parsing Darwin benchmark JSON...")
    assets_df = parse_darwin_benchmark(benchmark_json_path, benchmarks_folder)
    if assets_df.empty:
        raise ValueError("No assets found in benchmark JSON.")
    config = load_json_file(config_path) if config_path else {}
    weights = DEFAULT_WEIGHTS.copy()
    thresholds = DEFAULT_THRESHOLDS.copy()
    if isinstance(config, dict):
        weights.update(config.get("weights", {}))
        thresholds.update(config.get("thresholds", {}))
    safe_log(log_callback, f"Using weights: {weights}")
    safe_log(log_callback, f"Using thresholds: {thresholds}")
    bbox_lookup = build_lookup(load_json_file(os.path.join(benchmarks_folder, "bboxes.json")))
    polygon_lookup = build_lookup(load_json_file(os.path.join(benchmarks_folder, "polygons.json")))
    keypoint_lookup = build_lookup(load_json_file(os.path.join(benchmarks_folder, "keypoints.json")))
    annotator_dirs = sorted(
        [
            name
            for name in os.listdir(submissions_folder)
            if os.path.isdir(os.path.join(submissions_folder, name))
        ]
    )
    if not annotator_dirs:
        raise ValueError("No annotator submissions found.")
    detailed_rows: List[Dict[str, Any]] = []
    annotator_asset_scores: Dict[str, List[float]] = {}
    annotator_task_scores: Dict[str, Dict[str, List[float]]] = {}
    total_annotators = len(annotator_dirs)
    for idx, annotator in enumerate(annotator_dirs, start=1):
        safe_log(log_callback, f"Processing annotator '{annotator}' ({idx}/{total_annotators})...")
        annotator_asset_scores.setdefault(annotator, [])
        annotator_task_scores.setdefault(
            annotator, {"segmentation": [], "bbox": [], "polygon": [], "keypoint": []}
        )
        annotator_folder = os.path.join(submissions_folder, annotator)
        submission_bbox_lookup = build_lookup(load_json_file(os.path.join(annotator_folder, "bboxes.json")))
        submission_polygon_lookup = build_lookup(load_json_file(os.path.join(annotator_folder, "polygons.json")))
        submission_keypoint_lookup = build_lookup(load_json_file(os.path.join(annotator_folder, "keypoints.json")))
        for _, asset_row in assets_df.iterrows():
            asset_id_value = asset_row.get("asset_id")
            asset_id = str(asset_id_value) if pd.notna(asset_id_value) and asset_id_value not in (None, "") else None
            file_name_value = asset_row.get("file_name")
            file_name = str(file_name_value) if pd.notna(file_name_value) and file_name_value not in (None, "") else ""
            segmentation_mask: Optional[np.ndarray] = None
            task_scores: Dict[str, float] = {}
            # Segmentation
            if bool(asset_row.get("has_segmentation", False)):
                benchmark_seg_path = infer_segmentation_path(benchmarks_folder, file_name, asset_id)
                submission_seg_path = infer_segmentation_path(annotator_folder, file_name, asset_id)
                seg_score, seg_detail, segmentation_mask = evaluate_segmentation(benchmark_seg_path, submission_seg_path)
                if seg_score is not None:
                    task_scores["segmentation"] = seg_score
                    annotator_task_scores[annotator]["segmentation"].append(seg_score)
                detailed_rows.append(
                    {
                        "annotator": annotator,
                        "asset_id": asset_id,
                        "file_name": file_name,
                        "task_type": "segmentation",
                        "score": seg_score,
                        "details": seg_detail,
                    }
                )
            # Bounding boxes
            if bool(asset_row.get("has_bbox", False)):
                benchmark_items = resolve_items(bbox_lookup, asset_id, file_name)
                submission_items = resolve_items(submission_bbox_lookup, asset_id, file_name)
                bbox_score, bbox_detail = evaluate_bboxes(benchmark_items, submission_items)
                if bbox_score is not None:
                    task_scores["bbox"] = bbox_score
                    annotator_task_scores[annotator]["bbox"].append(bbox_score)
                detailed_rows.append(
                    {
                        "annotator": annotator,
                        "asset_id": asset_id,
                        "file_name": file_name,
                        "task_type": "bbox",
                        "score": bbox_score,
                        "details": bbox_detail,
                    }
                )
            # Polygons
            if bool(asset_row.get("has_polygon", False)):
                benchmark_items = resolve_items(polygon_lookup, asset_id, file_name)
                submission_items = resolve_items(submission_polygon_lookup, asset_id, file_name)
                polygon_score, polygon_detail = evaluate_polygons(benchmark_items, submission_items)
                if polygon_score is not None:
                    task_scores["polygon"] = polygon_score
                    annotator_task_scores[annotator]["polygon"].append(polygon_score)
                detailed_rows.append(
                    {
                        "annotator": annotator,
                        "asset_id": asset_id,
                        "file_name": file_name,
                        "task_type": "polygon",
                        "score": polygon_score,
                        "details": polygon_detail,
                    }
                )
            # Keypoints
            if bool(asset_row.get("has_keypoint", False)):
                benchmark_items = resolve_items(keypoint_lookup, asset_id, file_name)
                submission_items = resolve_items(submission_keypoint_lookup, asset_id, file_name)
                gt_boxes = [
                    box for box in (convert_bbox(item) for item in resolve_items(bbox_lookup, asset_id, file_name)) if box
                ]
                keypoint_score, keypoint_detail = evaluate_keypoints(
                    benchmark_items,
                    submission_items,
                    asset_row,
                    segmentation_mask,
                    gt_boxes,
                    thresholds,
                )
                if keypoint_score is not None:
                    task_scores["keypoint"] = keypoint_score
                    annotator_task_scores[annotator]["keypoint"].append(keypoint_score)
                detailed_rows.append(
                    {
                        "annotator": annotator,
                        "asset_id": asset_id,
                        "file_name": file_name,
                        "task_type": "keypoint",
                        "score": keypoint_score,
                        "details": keypoint_detail,
                    }
                )
            if task_scores:
                available_tasks = list(task_scores.keys())
                normalized = normalize_weights(weights, available_tasks)
                weighted_sum = sum(normalized[task] * task_scores[task] for task in available_tasks)
                annotator_asset_scores.setdefault(annotator, []).append(weighted_sum)
                safe_log(
                    log_callback,
                    f"Annotator '{annotator}' asset '{asset_id}': "
                    + ", ".join(f"{task}={task_scores[task]:.3f}" for task in available_tasks)
                    + f" => weighted {weighted_sum:.3f}",
                )
            else:
                safe_log(
                    log_callback,
                    f"Annotator '{annotator}' asset '{asset_id}': No tasks to score.",
                )
        if progress_callback:
            progress_callback(idx, total_annotators)
    detailed_df = pd.DataFrame(detailed_rows)
    summary_rows: List[Dict[str, Any]] = []
    for annotator in annotator_dirs:
        asset_scores = annotator_asset_scores.get(annotator, [])
        overall_score = float(np.nanmean(asset_scores)) if asset_scores else float("nan")
        summary_row = {
            "annotator": annotator,
            "overall_score": overall_score,
            "segmentation_score": float(np.nanmean(annotator_task_scores[annotator]["segmentation"]))
            if annotator_task_scores[annotator]["segmentation"]
            else float("nan"),
            "bbox_score": float(np.nanmean(annotator_task_scores[annotator]["bbox"]))
            if annotator_task_scores[annotator]["bbox"]
            else float("nan"),
            "polygon_score": float(np.nanmean(annotator_task_scores[annotator]["polygon"]))
            if annotator_task_scores[annotator]["polygon"]
            else float("nan"),
            "keypoint_score": float(np.nanmean(annotator_task_scores[annotator]["keypoint"]))
            if annotator_task_scores[annotator]["keypoint"]
            else float("nan"),
        }
        overall_threshold = thresholds.get("overall", DEFAULT_THRESHOLDS["overall"])
        if math.isnan(overall_score):
            status = "NO DATA"
        else:
            status = "PASS" if overall_score >= overall_threshold else "FAIL"
        summary_row["status"] = status
        summary_rows.append(summary_row)
    summary_df = pd.DataFrame(summary_rows)
    return detailed_df, summary_df


def save_results(output_folder: str, detailed_df: pd.DataFrame, summary_df: pd.DataFrame) -> Tuple[str, str]:
    detailed_path = os.path.join(output_folder, "benchmark_results_detailed.csv")
    summary_path = os.path.join(output_folder, "benchmark_results_summary.csv")
    detailed_df.to_csv(detailed_path, index=False)
    summary_df.to_csv(summary_path, index=False)
    return detailed_path, summary_path


@dataclass
class AppState:
    benchmarks_folder: str = ""
    submissions_folder: str = ""
    benchmark_json_path: str = ""
    config_path: str = ""
    output_folder: str = ""


class BenchmarkApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Benchmark Annotation Evaluator")
        self.state = AppState()
        self._build_ui()

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        entries = [
            ("Benchmarks Folder", self._choose_benchmarks, "benchmarks_folder"),
            ("Submissions Folder", self._choose_submissions, "submissions_folder"),
            ("Darwin benchmark JSON", self._choose_benchmark_json, "benchmark_json_path"),
            ("benchmark_config.json (optional)", self._choose_config_json, "config_path"),
            ("Output Folder", self._choose_output_folder, "output_folder"),
        ]

        self.entry_vars: Dict[str, tk.StringVar] = {}
        for row_index, (label_text, callback, state_key) in enumerate(entries):
            label = ttk.Label(main_frame, text=label_text)
            label.grid(row=row_index, column=0, sticky="w", pady=4)
            var = tk.StringVar()
            self.entry_vars[state_key] = var
            entry = ttk.Entry(main_frame, textvariable=var, width=60)
            entry.grid(row=row_index, column=1, sticky="ew", padx=6, pady=4)
            button = ttk.Button(main_frame, text="Browse", command=callback)
            button.grid(row=row_index, column=2, padx=6, pady=4)
        main_frame.columnconfigure(1, weight=1)

        self.run_button = ttk.Button(main_frame, text="Run Benchmark", command=self._on_run_clicked)
        self.run_button.grid(row=len(entries), column=0, columnspan=3, pady=(10, 4))

        self.progress = ttk.Progressbar(main_frame, mode="determinate")
        self.progress.grid(row=len(entries) + 1, column=0, columnspan=3, sticky="ew", pady=4)

        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=len(entries) + 2, column=0, columnspan=3, sticky="nsew", pady=(10, 0))
        main_frame.rowconfigure(len(entries) + 2, weight=1)

        self.log_text = tk.Text(log_frame, wrap="word", height=12, state="disabled")
        self.log_text.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scrollbar.set)

        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)

    def _choose_benchmarks(self) -> None:
        path = filedialog.askdirectory(title="Select Benchmarks Folder")
        if path:
            self.entry_vars["benchmarks_folder"].set(path)

    def _choose_submissions(self) -> None:
        path = filedialog.askdirectory(title="Select Submissions Folder")
        if path:
            self.entry_vars["submissions_folder"].set(path)

    def _choose_benchmark_json(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Darwin benchmark JSON",
            filetypes=[("JSON files", "*.json")],
        )
        if path:
            self.entry_vars["benchmark_json_path"].set(path)

    def _choose_config_json(self) -> None:
        path = filedialog.askopenfilename(
            title="Select benchmark_config.json",
            filetypes=[("JSON files", "*.json")],
        )
        if path:
            self.entry_vars["config_path"].set(path)

    def _choose_output_folder(self) -> None:
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.entry_vars["output_folder"].set(path)

    def _on_run_clicked(self) -> None:
        self.state = AppState(
            benchmarks_folder=self.entry_vars["benchmarks_folder"].get(),
            submissions_folder=self.entry_vars["submissions_folder"].get(),
            benchmark_json_path=self.entry_vars["benchmark_json_path"].get(),
            config_path=self.entry_vars["config_path"].get(),
            output_folder=self.entry_vars["output_folder"].get(),
        )
        error = self._validate_paths()
        if error:
            messagebox.showerror("Validation Error", error)
            return
        self._reset_progress()
        self._set_running(True)
        Thread(target=self._run_benchmark_thread, daemon=True).start()

    def _validate_paths(self) -> Optional[str]:
        if not os.path.isdir(self.state.benchmarks_folder):
            return "Benchmarks folder is required."
        if not os.path.isdir(self.state.submissions_folder):
            return "Submissions folder is required."
        if not os.path.isfile(self.state.benchmark_json_path):
            return "Darwin benchmark JSON path is required."
        if self.state.config_path and not os.path.isfile(self.state.config_path):
            return "benchmark_config.json path is invalid."
        if not os.path.isdir(self.state.output_folder):
            return "Output folder is required."
        return None

    def _reset_progress(self) -> None:
        self.progress["value"] = 0
        self.progress["maximum"] = 1
        self._clear_log()

    def _set_running(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        self.run_button.configure(state=state)

    def _run_benchmark_thread(self) -> None:
        try:
            detailed_df, summary_df = compute_benchmark_scores(
                benchmarks_folder=self.state.benchmarks_folder,
                submissions_folder=self.state.submissions_folder,
                benchmark_json_path=self.state.benchmark_json_path,
                config_path=self.state.config_path,
                progress_callback=self._update_progress_threadsafe,
                log_callback=self._log_threadsafe,
            )
            detailed_path, summary_path = save_results(self.state.output_folder, detailed_df, summary_df)
            self._notify_success(detailed_path, summary_path)
        except Exception as exc:  # pragma: no cover - GUI error path
            self._notify_failure(str(exc))
        finally:
            self.root.after(0, lambda: self._set_running(False))

    def _update_progress_threadsafe(self, value: int, total: int) -> None:
        self.root.after(
            0,
            lambda: (
                self.progress.configure(maximum=total),
                self.progress.configure(value=value),
            ),
        )

    def _log_threadsafe(self, message: str) -> None:
        self.root.after(0, lambda: self._append_log(message))

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _notify_success(self, detailed_path: str, summary_path: str) -> None:
        def show_message() -> None:
            messagebox.showinfo(
                "Benchmark Complete",
                f"Detailed results saved to:\n{detailed_path}\n\nSummary results saved to:\n{summary_path}",
            )

        self.root.after(0, show_message)

    def _notify_failure(self, error_message: str) -> None:
        def show_message() -> None:
            messagebox.showerror("Benchmark Failed", error_message)

        self.root.after(0, show_message)


def main() -> None:
    root = tk.Tk()
    app = BenchmarkApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
