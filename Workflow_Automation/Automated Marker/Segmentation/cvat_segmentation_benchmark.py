"""
CVAT Segmentation Benchmark Tool
Compares annotator submissions against benchmark ground truth.
Works with CVAT "Segmentation mask 1.1" export format.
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


class CVATMetadataParser:
    """Parse CVAT annotations.xml for job and annotator metadata."""

    @staticmethod
    def parse(xml_path: str) -> Dict:
        """
        Parse CVAT XML to extract metadata.

        Args:
            xml_path: Path to annotations.xml

        Returns:
            Dict with task info and image-to-job mapping
        """
        if not os.path.exists(xml_path):
            return {'task_id': None, 'task_name': None, 'image_to_job': {}}

        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # Extract task info
            task = root.find('.//task')
            task_id = task.find('id').text if task is not None and task.find('id') is not None else None
            task_name = task.find('name').text if task is not None and task.find('name') is not None else None

            # Build frame to job_id mapping
            frame_to_job = {}
            for segment in root.findall('.//segment'):
                job_id = segment.find('id').text if segment.find('id') is not None else None
                start = int(segment.find('start').text) if segment.find('start') is not None else None
                stop = int(segment.find('stop').text) if segment.find('stop') is not None else None

                if job_id and start is not None and stop is not None:
                    for frame_id in range(start, stop + 1):
                        frame_to_job[frame_id] = job_id

            # Build image name to job_id mapping
            image_to_job = {}
            for image in root.findall('.//image'):
                frame_id = int(image.get('id')) if image.get('id') else None
                image_name = image.get('name', '')

                if frame_id is not None and frame_id in frame_to_job:
                    # Extract just filename without CVAT/ prefix
                    if '/' in image_name:
                        image_name = image_name.split('/')[-1]

                    # Remove .jpg extension
                    image_name = image_name.replace('.jpg', '').replace('.png', '')

                    image_to_job[image_name] = {
                        'job_id': frame_to_job[frame_id],
                        'frame_id': frame_id,
                        'task_id': task_id,
                        'task_name': task_name
                    }

            return {
                'task_id': task_id,
                'task_name': task_name,
                'image_to_job': image_to_job
            }

        except Exception as e:
            print(f"Warning: Failed to parse XML metadata: {e}")
            return {'task_id': None, 'task_name': None, 'image_to_job': {}}


class LabelMapParser:
    """Parse CVAT labelmap.txt file."""

    @staticmethod
    def parse(labelmap_path: str) -> Dict[str, Tuple[int, int, int]]:
        """
        Parse labelmap.txt to get class name -> RGB color mapping.

        Args:
            labelmap_path: Path to labelmap.txt

        Returns:
            Dict mapping class_name -> (R, G, B) tuple
        """
        label_map = {}

        if not os.path.exists(labelmap_path):
            return label_map

        with open(labelmap_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                parts = line.split(':')
                if len(parts) >= 2:
                    class_name = parts[0].strip()
                    color_str = parts[1].strip()

                    if color_str:
                        try:
                            rgb = tuple(map(int, color_str.split(',')))
                            if len(rgb) == 3:
                                label_map[class_name] = rgb
                        except ValueError:
                            continue

        return label_map


class SegmentationMaskLoader:
    """Load CVAT segmentation masks."""

    @staticmethod
    def load_mask(mask_path: str) -> np.ndarray:
        """
        Load segmentation mask as RGB.
        Uses np.fromfile + cv2.imdecode to handle Unicode filenames on Windows.

        Args:
            mask_path: Path to mask PNG file

        Returns:
            RGB mask array (H, W, 3)
        """
        # Use Path for proper UTF-8 filename handling on Windows
        mask_path_obj = Path(mask_path)
        if not mask_path_obj.exists():
            raise FileNotFoundError(f"Mask not found: {mask_path}")

        # Use np.fromfile + cv2.imdecode to handle Unicode paths
        # cv2.imread doesn't support Unicode paths on Windows
        img_array = np.fromfile(str(mask_path_obj), dtype=np.uint8)
        mask = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        if mask is None:
            raise ValueError(f"Failed to load mask: {mask_path}")

        # Convert BGR to RGB
        mask = cv2.cvtColor(mask, cv2.COLOR_BGR2RGB)
        return mask

    @staticmethod
    def get_class_mask(full_mask: np.ndarray, color: Tuple[int, int, int]) -> np.ndarray:
        """
        Extract binary mask for specific class color.

        Args:
            full_mask: RGB mask array
            color: (R, G, B) tuple for the class

        Returns:
            Binary mask (H, W) where 1 = class pixels
        """
        # Create boolean mask where all channels match
        r, g, b = color
        class_mask = (full_mask[:, :, 0] == r) & \
                     (full_mask[:, :, 1] == g) & \
                     (full_mask[:, :, 2] == b)

        return class_mask.astype(np.uint8)


class IoUCalculator:
    """Calculate IoU metrics for segmentation."""

    @staticmethod
    def calculate_iou(mask1: np.ndarray, mask2: np.ndarray) -> float:
        """
        Calculate Intersection over Union for binary masks.

        Args:
            mask1: Binary mask 1 (H, W)
            mask2: Binary mask 2 (H, W)

        Returns:
            IoU score [0, 1]
        """
        intersection = np.logical_and(mask1, mask2).sum()
        union = np.logical_or(mask1, mask2).sum()

        if union == 0:
            # Both masks are empty - perfect match
            return 1.0

        return float(intersection / union)

    @staticmethod
    def calculate_dice(mask1: np.ndarray, mask2: np.ndarray) -> float:
        """
        Calculate Dice coefficient for binary masks.

        Args:
            mask1: Binary mask 1
            mask2: Binary mask 2

        Returns:
            Dice score [0, 1]
        """
        intersection = np.logical_and(mask1, mask2).sum()
        total = mask1.sum() + mask2.sum()

        if total == 0:
            return 1.0

        return float(2 * intersection / total)


class BenchmarkEvaluator:
    """Main benchmark evaluation engine."""

    def __init__(self, benchmark_folder: str, submissions_folder: str):
        """
        Initialize evaluator.

        Args:
            benchmark_folder: Path to benchmark folder (e.g., "1/")
            submissions_folder: Path to folder containing submission folders
        """
        self.benchmark_folder = Path(benchmark_folder)
        self.submissions_folder = Path(submissions_folder)

        # Load benchmark labelmap
        labelmap_path = self.benchmark_folder / "labelmap.txt"
        self.label_map = LabelMapParser.parse(str(labelmap_path))

        if not self.label_map:
            raise ValueError(f"No valid labelmap found at {labelmap_path}")

        # Remove background from classes to evaluate
        self.classes_to_evaluate = {k: v for k, v in self.label_map.items()
                                    if k.lower() != 'background'}

        self.mask_loader = SegmentationMaskLoader()
        self.iou_calc = IoUCalculator()

        # Build benchmark mapping by suffix (_1, _2, etc.)
        self.benchmark_masks = self._build_benchmark_mapping()

        # Load CVAT metadata if annotations.xml exists
        xml_path = Path.cwd() / "annotations.xml"
        self.metadata = CVATMetadataParser.parse(str(xml_path))

    def _build_benchmark_mapping(self) -> Dict[str, Path]:
        """
        Build mapping of suffixes to benchmark mask paths.
        E.g., {_1: Path(84_1.png), _2: Path(84_2.png)}
        Returns Path objects to preserve proper encoding.
        """
        mapping = {}
        # Try CVAT subfolder first, then fall back to SegmentationClass directly
        benchmark_masks_path = self.benchmark_folder / "SegmentationClass" / "CVAT"

        if not benchmark_masks_path.exists():
            benchmark_masks_path = self.benchmark_folder / "SegmentationClass"

        if not benchmark_masks_path.exists():
            return mapping

        for mask_file in benchmark_masks_path.glob("*.png"):
            # Extract suffix (e.g., "84_1.png" -> "_1")
            stem = mask_file.stem
            if '_' in stem:
                suffix = '_' + stem.split('_')[-1]
                mapping[suffix] = mask_file  # Store Path object, not string

        return mapping

    def get_benchmark_mask_path(self, image_name: str) -> str:
        """
        Get path to benchmark mask for image using suffix matching.

        E.g., submission "30_1.jpg" matches benchmark "*_1.png"
        """
        # Extract suffix from submission image name
        stem = Path(image_name).stem
        if '_' in stem:
            suffix = '_' + stem.split('_')[-1]

            # Look up benchmark mask by suffix
            if suffix in self.benchmark_masks:
                # Return Path object as string to preserve encoding
                return str(self.benchmark_masks[suffix])

        # Fallback to exact filename matching (for backward compatibility)
        base_name = Path(image_name).stem + '.png'
        # Try CVAT subfolder first, then fall back to SegmentationClass directly
        cvat_path = self.benchmark_folder / "SegmentationClass" / "CVAT" / base_name
        if cvat_path.exists():
            return str(cvat_path)
        return str(self.benchmark_folder / "SegmentationClass" / base_name)

    def get_submission_mask_path(self, submission_folder: str, image_name: str) -> str:
        """Get path to submission mask for image."""
        base_name = Path(image_name).stem + '.png'
        # Try CVAT subfolder first, then fall back to SegmentationClass directly
        cvat_path = self.submissions_folder / submission_folder / "SegmentationClass" / "CVAT" / base_name
        if cvat_path.exists():
            return str(cvat_path)
        return str(self.submissions_folder / submission_folder / "SegmentationClass" / base_name)

    def evaluate_image(self, benchmark_mask_path: str, submission_mask_path: str,
                      image_name: str) -> Dict:
        """
        Evaluate single image.

        Args:
            benchmark_mask_path: Path to benchmark mask
            submission_mask_path: Path to submission mask
            image_name: Image filename

        Returns:
            Dict with per-class IoU scores
        """
        try:
            # Load masks
            bench_mask = self.mask_loader.load_mask(benchmark_mask_path)
            sub_mask = self.mask_loader.load_mask(submission_mask_path)

            # Ensure same size
            if bench_mask.shape != sub_mask.shape:
                sub_mask = cv2.resize(sub_mask, (bench_mask.shape[1], bench_mask.shape[0]),
                                     interpolation=cv2.INTER_NEAREST)

            results = {
                'image_name': image_name,
                'status': 'success'
            }

            class_ious = []

            # Calculate IoU per class (excluding background)
            for class_name, color in self.classes_to_evaluate.items():
                bench_class_mask = self.mask_loader.get_class_mask(bench_mask, color)
                sub_class_mask = self.mask_loader.get_class_mask(sub_mask, color)

                iou = self.iou_calc.calculate_iou(bench_class_mask, sub_class_mask)
                dice = self.iou_calc.calculate_dice(bench_class_mask, sub_class_mask)

                results[f'{class_name}_iou'] = iou
                results[f'{class_name}_dice'] = dice

                # Only include in overall if class exists in benchmark
                if bench_class_mask.sum() > 0:
                    class_ious.append(iou)

            # Calculate overall IoU (average of classes present in benchmark)
            results['overall_iou'] = np.mean(class_ious) if class_ious else 0.0
            results['num_classes_evaluated'] = len(class_ious)

            return results

        except Exception as e:
            return {
                'image_name': image_name,
                'status': 'error',
                'error': str(e),
                'overall_iou': 0.0
            }

    def evaluate_submission(self, submission_folder: str) -> List[Dict]:
        """
        Evaluate all images in a submission folder.

        Args:
            submission_folder: Name of submission folder (e.g., "2", "3")

        Returns:
            List of result dicts, one per image
        """
        results = []

        # Get list of images in submission - try CVAT subfolder first
        submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass" / "CVAT"

        if not submission_masks_path.exists():
            submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass"

        if not submission_masks_path.exists():
            raise ValueError(f"Submission masks not found: {submission_masks_path}")

        # Iterate through submission masks
        for mask_file in submission_masks_path.glob("*.png"):
            image_name = mask_file.stem + ".jpg"  # Assume original was JPG

            benchmark_mask_path = self.get_benchmark_mask_path(image_name)
            submission_mask_path = str(mask_file)

            # Check if benchmark exists
            if not os.path.exists(benchmark_mask_path):
                results.append({
                    'image_name': image_name,
                    'status': 'missing_benchmark',
                    'error': 'No matching benchmark image',
                    'overall_iou': 0.0
                })
                continue

            result = self.evaluate_image(benchmark_mask_path, submission_mask_path, image_name)
            result['submission_folder'] = submission_folder
            results.append(result)

        return results

    def evaluate_all_submissions(self, progress_callback=None) -> List[Dict]:
        """
        Evaluate all submission folders.

        Args:
            progress_callback: Optional callback function(current, total, message)

        Returns:
            List of all results from all submissions
        """
        all_results = []

        # Find all submission folders
        submission_folders = [f.name for f in self.submissions_folder.iterdir()
                            if f.is_dir() and f.name != self.benchmark_folder.name]

        # Count total images to process
        total_images = 0
        submission_image_counts = {}
        for submission_folder in submission_folders:
            submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass" / "CVAT"
            if not submission_masks_path.exists():
                submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass"

            if submission_masks_path.exists():
                image_count = len(list(submission_masks_path.glob("*.png")))
                submission_image_counts[submission_folder] = image_count
                total_images += image_count

        current_image = 0

        for submission_folder in submission_folders:
            try:
                # Get list of images in submission
                submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass" / "CVAT"
                if not submission_masks_path.exists():
                    submission_masks_path = self.submissions_folder / submission_folder / "SegmentationClass"

                if not submission_masks_path.exists():
                    raise ValueError(f"Submission masks not found: {submission_masks_path}")

                # Iterate through submission masks
                results = []
                for mask_file in submission_masks_path.glob("*.png"):
                    image_name = mask_file.stem + ".jpg"  # Assume original was JPG

                    if progress_callback:
                        progress_callback(current_image, total_images,
                                        f"Processing {submission_folder}/{image_name}")

                    benchmark_mask_path = self.get_benchmark_mask_path(image_name)
                    submission_mask_path = str(mask_file)

                    # Check if benchmark exists using Path for proper UTF-8 handling
                    benchmark_path_obj = Path(benchmark_mask_path)
                    if not benchmark_path_obj.exists():
                        results.append({
                            'image_name': image_name,
                            'status': 'missing_benchmark',
                            'error': 'No matching benchmark image',
                            'overall_iou': 0.0
                        })
                    else:
                        result = self.evaluate_image(benchmark_mask_path, submission_mask_path, image_name)
                        result['submission_folder'] = submission_folder
                        results.append(result)

                    current_image += 1

                all_results.extend(results)

            except Exception as e:
                print(f"Error evaluating {submission_folder}: {e}")
                continue

        return all_results


class ReportGenerator:
    """Generate CSV reports."""

    @staticmethod
    def generate_wide_format(results: List[Dict], output_path: str):
        """
        Generate wide format CSV: one row per image, all classes as columns.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
        """
        if not results:
            # Create empty CSV with headers
            df = pd.DataFrame(columns=['submission_folder', 'image_name', 'overall_iou', 'status'])
            df.to_csv(output_path, index=False)
            return

        df = pd.DataFrame(results)

        # Reorder columns: submission_folder, image_name, overall_iou, then class columns
        base_cols = ['submission_folder', 'image_name', 'overall_iou', 'num_classes_evaluated', 'status', 'error']
        class_cols = [col for col in df.columns if '_iou' in col and col != 'overall_iou']

        ordered_cols = base_cols + sorted(class_cols)
        ordered_cols = [col for col in ordered_cols if col in df.columns]

        df = df[ordered_cols]

        # Format percentages
        for col in df.columns:
            if '_iou' in col or '_dice' in col:
                df[col] = df[col].apply(lambda x: f"{x:.4f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)

        df.to_csv(output_path, index=False)

    @staticmethod
    def generate_long_format(results: List[Dict], output_path: str):
        """
        Generate long format CSV: one row per class per image.

        Args:
            results: List of evaluation results
            output_path: Output CSV path
        """
        long_rows = []

        for result in results:
            submission_folder = result.get('submission_folder', '')
            image_name = result.get('image_name', '')
            overall_iou = result.get('overall_iou', 0.0)
            status = result.get('status', '')

            # Extract class-specific metrics
            for key, value in result.items():
                if '_iou' in key and key != 'overall_iou':
                    class_name = key.replace('_iou', '')
                    dice_key = f'{class_name}_dice'
                    dice_value = result.get(dice_key, 0.0)

                    long_rows.append({
                        'submission_folder': submission_folder,
                        'image_name': image_name,
                        'class_name': class_name,
                        'iou': value,
                        'dice': dice_value,
                        'overall_iou': overall_iou,
                        'status': status
                    })

        if not long_rows:
            # Create empty CSV with headers
            df = pd.DataFrame(columns=['submission_folder', 'image_name', 'class_name',
                                      'iou', 'dice', 'overall_iou', 'status'])
            df.to_csv(output_path, index=False)
            return

        df = pd.DataFrame(long_rows)

        # Format percentages
        if 'iou' in df.columns:
            df['iou'] = df['iou'].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)
        if 'dice' in df.columns:
            df['dice'] = df['dice'].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)
        if 'overall_iou' in df.columns:
            df['overall_iou'] = df['overall_iou'].apply(lambda x: f"{x:.4f}" if pd.notnull(x) else x)

        df.to_csv(output_path, index=False)


class BenchmarkGUI:
    """GUI application for benchmark evaluation."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Segmentation Benchmark Tool")
        self.root.geometry("900x700")

        # Variables
        self.benchmark_folder = tk.StringVar()
        self.submissions_folder = tk.StringVar()
        self.output_folder = tk.StringVar()

        self.setup_ui()

    def setup_ui(self):
        """Set up the user interface."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title
        title = ttk.Label(main_frame, text="CVAT Segmentation Benchmark",
                         font=("Arial", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, pady=10)

        subtitle = ttk.Label(main_frame,
                            text="Compare annotator submissions against benchmark ground truth",
                            font=("Arial", 10))
        subtitle.grid(row=1, column=0, columnspan=3, pady=(0, 20))

        # Benchmark Folder
        row = 2
        ttk.Label(main_frame, text="Benchmark Folder:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.benchmark_folder, width=60).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.browse_benchmark).grid(
            row=row, column=2, padx=5, pady=5)

        # Info label
        row += 1
        ttk.Label(main_frame, text="(Folder with labelmap.txt and SegmentationClass/ or SegmentationClass/CVAT/)",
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
        ttk.Label(main_frame, text="(Parent folder containing submission folders 2/, 3/, 4/, etc.)",
                 font=("Arial", 8), foreground="gray").grid(
            row=row, column=1, sticky=tk.W)

        # Output Folder
        row += 1
        ttk.Label(main_frame, text="Output Folder:").grid(row=row, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.output_folder, width=60).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Button(main_frame, text="Browse...", command=self.browse_output).grid(
            row=row, column=2, padx=5, pady=5)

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
        folder = filedialog.askdirectory(title="Select Benchmark Folder (e.g., 1/)")
        if folder:
            self.benchmark_folder.set(folder)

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
        if not self.benchmark_folder.get():
            messagebox.showerror("Error", "Please select benchmark folder")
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
            self.log("CVAT SEGMENTATION BENCHMARK STARTED")
            self.log("=" * 60)

            # Initialize evaluator
            evaluator = BenchmarkEvaluator(
                self.benchmark_folder.get(),
                self.submissions_folder.get()
            )

            self.log(f"\nBenchmark folder: {self.benchmark_folder.get()}")
            self.log(f"Submissions folder: {self.submissions_folder.get()}")
            self.log(f"\nClasses to evaluate (excluding background):")
            for class_name in evaluator.classes_to_evaluate.keys():
                self.log(f"  - {class_name}")

            # Run evaluation
            self.log("\n" + "=" * 60)
            self.log("EVALUATING SUBMISSIONS")
            self.log("=" * 60)

            results = evaluator.evaluate_all_submissions(progress_callback=self.update_progress)

            self.log(f"\nTotal evaluations: {len(results)}")

            # Generate reports
            output_path = Path(self.output_folder.get())

            # Wide format
            wide_csv = output_path / "benchmark_results_wide.csv"
            ReportGenerator.generate_wide_format(results, str(wide_csv))
            self.log(f"\nGenerated wide format: {wide_csv}")

            # Long format
            long_csv = output_path / "benchmark_results_long.csv"
            ReportGenerator.generate_long_format(results, str(long_csv))
            self.log(f"Generated long format: {long_csv}")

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

                # Upload summary (wide format)
                summary_df = pd.read_csv(wide_csv)
                tab_name = get_tab_name("Segmentation", "summary")
                uploader.upload_results("Segmentation", summary_df, "summary", tab_name)
                self.log(f"Uploaded summary to Google Sheets: {tab_name}")

                # Upload aggregate (long format)
                aggregate_df = pd.read_csv(long_csv)
                tab_name = get_tab_name("Segmentation", "aggregate")
                uploader.upload_results("Segmentation", aggregate_df, "aggregate", tab_name)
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
                for sub_folder in df['submission_folder'].unique():
                    sub_df = df[df['submission_folder'] == sub_folder]
                    avg_iou = sub_df['overall_iou'].mean()
                    self.log(f"\n{sub_folder}:")
                    self.log(f"  Average IoU: {avg_iou:.2%}")
                    self.log(f"  Images evaluated: {len(sub_df)}")

            self.log("\n" + "=" * 60)
            self.log("BENCHMARK EVALUATION COMPLETED")
            self.log("=" * 60)

            self.root.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Benchmark evaluation completed!\n\n"
                f"Results saved to:\n{output_path}\n\n"
                f"Files:\n- benchmark_results_wide.csv\n- benchmark_results_long.csv"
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
    app = BenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()