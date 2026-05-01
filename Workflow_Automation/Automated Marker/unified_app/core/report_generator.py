"""
Unified Report Generator
Generates consistent CSV reports for all annotation types.
"""

import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
import numpy as np


class UnifiedReportGenerator:
    """
    Generate consistent CSV reports across all annotation types.

    Handles:
    - Per-image summary reports (detailed metrics for each image)
    - Aggregate reports (per-submission summary statistics)
    - Consistent formatting across all types
    """

    @staticmethod
    def generate_summary_report(results: List[Dict[str, Any]],
                                output_path: str,
                                annotation_type: str):
        """
        Generate summary report with per-image metrics.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
            annotation_type: Type of annotation (for column ordering)
        """
        if not results:
            # Create empty dataframe with basic columns
            df = pd.DataFrame(columns=['submission_folder', 'image_name',
                                      'benchmark_image_name', 'status'])
            df.to_csv(output_path, index=False, encoding='utf-8')
            return

        df = pd.DataFrame(results)

        # Define column ordering based on annotation type
        base_cols = ['submission_folder', 'image_name', 'benchmark_image_name']

        # Add type-specific columns
        if annotation_type == 'Segmentation':
            type_cols = ['overall_iou', 'num_classes_evaluated', 'status', 'error']
        elif annotation_type == 'BoundingBox':
            type_cols = ['num_gt_boxes', 'num_pred_boxes', 'num_matches',
                        'precision', 'recall', 'f1_score', 'avg_iou',
                        'num_false_positives', 'num_false_negatives', 'status']
        elif annotation_type == 'Polygon':
            type_cols = ['num_gt_polygons', 'num_pred_polygons', 'num_matches',
                        'precision', 'recall', 'f1_score', 'avg_iou',
                        'avg_boundary_f1', 'num_false_positives',
                        'num_false_negatives', 'status']
        elif annotation_type == 'Keypoint':
            type_cols = ['num_gt_instances', 'num_pred_instances', 'num_matches',
                        'precision', 'recall', 'f1_score', 'avg_oks', 'avg_pck',
                        'num_false_positives', 'num_false_negatives',
                        'exact_label_matches', 'label_mismatches',
                        'missing_keypoints', 'extra_keypoints', 'status']
        elif annotation_type == 'Polyline':
            type_cols = ['num_gt_polylines', 'num_pred_polylines', 'num_matches',
                        'precision', 'recall', 'f1_score', 'avg_distance',
                        'avg_hausdorff', 'avg_length_similarity',
                        'num_false_positives', 'num_false_negatives', 'status']
        else:
            # Generic columns
            type_cols = [col for col in df.columns if col not in base_cols]

        # Get all class-specific columns (anything with special patterns)
        class_cols = [col for col in df.columns
                     if any(pattern in col for pattern in
                           ['_iou', '_avg_error', '_avg_distance', '_avg_hausdorff',
                            '_length_similarity', '_count', '_dice'])]

        # Build ordered column list
        ordered_cols = base_cols + type_cols + sorted(class_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format numeric columns
        UnifiedReportGenerator._format_dataframe(df, annotation_type)

        # Save to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')

    @staticmethod
    def generate_aggregate_report(results: List[Dict[str, Any]],
                                  output_path: str,
                                  annotation_type: str):
        """
        Generate aggregate report with per-submission summary.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
            annotation_type: Type of annotation
        """
        if not results:
            df = pd.DataFrame(columns=['submission_folder', 'num_images'])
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
                'num_images': len(sub_df)
            }

            # Add type-specific aggregations
            if annotation_type == 'Segmentation':
                agg_row.update({
                    'avg_iou': sub_df['overall_iou'].mean() if 'overall_iou' in sub_df.columns else 0,
                    'std_iou': sub_df['overall_iou'].std() if 'overall_iou' in sub_df.columns else 0,
                    'min_iou': sub_df['overall_iou'].min() if 'overall_iou' in sub_df.columns else 0,
                    'max_iou': sub_df['overall_iou'].max() if 'overall_iou' in sub_df.columns else 0
                })

            elif annotation_type in ['BoundingBox', 'Polygon', 'Keypoint', 'Polyline']:
                # Common detection metrics
                if all(col in sub_df.columns for col in ['precision', 'recall', 'f1_score']):
                    agg_row.update({
                        'avg_precision': sub_df['precision'].mean(),
                        'avg_recall': sub_df['recall'].mean(),
                        'avg_f1_score': sub_df['f1_score'].mean()
                    })

                # Type-specific metrics
                if annotation_type == 'BoundingBox':
                    if 'avg_iou' in sub_df.columns:
                        agg_row['avg_iou'] = sub_df['avg_iou'].mean()
                    if all(col in sub_df.columns for col in ['num_gt_boxes', 'num_pred_boxes', 'num_matches']):
                        agg_row.update({
                            'total_gt_boxes': sub_df['num_gt_boxes'].sum(),
                            'total_pred_boxes': sub_df['num_pred_boxes'].sum(),
                            'total_matches': sub_df['num_matches'].sum()
                        })

                elif annotation_type == 'Polygon':
                    if 'avg_iou' in sub_df.columns:
                        agg_row['avg_iou'] = sub_df['avg_iou'].mean()
                    if 'avg_boundary_f1' in sub_df.columns:
                        agg_row['avg_boundary_f1'] = sub_df['avg_boundary_f1'].mean()
                    if all(col in sub_df.columns for col in ['num_gt_polygons', 'num_pred_polygons']):
                        agg_row.update({
                            'total_gt_polygons': sub_df['num_gt_polygons'].sum(),
                            'total_pred_polygons': sub_df['num_pred_polygons'].sum(),
                            'total_matches': sub_df['num_matches'].sum()
                        })

                elif annotation_type == 'Keypoint':
                    if 'avg_oks' in sub_df.columns:
                        agg_row['avg_oks'] = sub_df['avg_oks'].mean()
                    if 'avg_pck' in sub_df.columns:
                        agg_row['avg_pck'] = sub_df['avg_pck'].mean()
                    if all(col in sub_df.columns for col in ['exact_label_matches', 'label_mismatches']):
                        agg_row.update({
                            'total_exact_label_matches': sub_df['exact_label_matches'].sum(),
                            'total_label_mismatches': sub_df['label_mismatches'].sum(),
                            'total_missing_keypoints': sub_df['missing_keypoints'].sum(),
                            'total_extra_keypoints': sub_df['extra_keypoints'].sum()
                        })

                elif annotation_type == 'Polyline':
                    if all(col in sub_df.columns for col in ['avg_distance', 'avg_hausdorff', 'avg_length_similarity']):
                        agg_row.update({
                            'avg_distance': sub_df['avg_distance'].mean(),
                            'avg_hausdorff': sub_df['avg_hausdorff'].mean(),
                            'avg_length_similarity': sub_df['avg_length_similarity'].mean()
                        })
                    if all(col in sub_df.columns for col in ['num_gt_polylines', 'num_pred_polylines']):
                        agg_row.update({
                            'total_gt_polylines': sub_df['num_gt_polylines'].sum(),
                            'total_pred_polylines': sub_df['num_pred_polylines'].sum(),
                            'total_matches': sub_df['num_matches'].sum()
                        })

                # Common totals
                if all(col in sub_df.columns for col in ['num_false_positives', 'num_false_negatives']):
                    agg_row.update({
                        'total_false_positives': sub_df['num_false_positives'].sum(),
                        'total_false_negatives': sub_df['num_false_negatives'].sum()
                    })

            agg_data.append(agg_row)

        agg_df = pd.DataFrame(agg_data)

        # Format metrics
        UnifiedReportGenerator._format_dataframe(agg_df, annotation_type)

        agg_df.to_csv(output_path, index=False, encoding='utf-8')

    @staticmethod
    def _format_dataframe(df: pd.DataFrame, annotation_type: str):
        """
        Format numeric columns in dataframe for better readability.

        Args:
            df: DataFrame to format (modified in place)
            annotation_type: Type of annotation
        """
        # Percentage/ratio columns (format to 4 decimals)
        percentage_cols = ['precision', 'recall', 'f1_score', 'avg_precision',
                          'avg_recall', 'avg_f1_score', 'avg_iou', 'overall_iou',
                          'avg_oks', 'avg_pck', 'avg_boundary_f1',
                          'avg_length_similarity', 'length_similarity']

        for col in percentage_cols:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float, np.number)) else x
                )

        # Distance/pixel columns (format to 2 decimals)
        distance_cols = [col for col in df.columns
                        if 'distance' in col or 'hausdorff' in col or
                        'error' in col]

        for col in distance_cols:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: f"{x:.2f}" if pd.notnull(x) and isinstance(x, (int, float, np.number)) else x
                )

        # Standard deviation columns
        std_cols = [col for col in df.columns if col.startswith('std_')]
        for col in std_cols:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float, np.number)) else x
                )
