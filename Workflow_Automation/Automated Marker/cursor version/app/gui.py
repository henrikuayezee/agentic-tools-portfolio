"""
Tool: Automated Marker
Category: Workflow Automation
Description: A component of the Automated Marker tool.
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from typing import Optional, Callable


def load_bbox_evaluator() -> Optional[object]:
    """Dynamically load the existing BBox evaluator and report generator.

    Returns a simple namespace-like object with:
      - BBoxBenchmarkEvaluator
      - ReportGenerator
    """
    try:
        import importlib.util

        bbox_script = Path(__file__).parent.parent.parent / "Bounding Box" / "cvat_bbox_benchmark.py"
        if not bbox_script.exists():
            return None

        spec = importlib.util.spec_from_file_location("cvat_bbox_benchmark", str(bbox_script))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if not hasattr(module, "BBoxBenchmarkEvaluator") or not hasattr(module, "ReportGenerator"):
            return None

        class Holder:
            pass

        holder = Holder()
        holder.BBoxBenchmarkEvaluator = module.BBoxBenchmarkEvaluator
        holder.ReportGenerator = module.ReportGenerator
        return holder
    except Exception:
        return None


def load_polygon_evaluator() -> Optional[object]:
    try:
        import importlib.util
        poly_script = Path(__file__).parent.parent.parent / "Polygon" / "cvat_polygon_benchmark.py"
        if not poly_script.exists():
            return None
        spec = importlib.util.spec_from_file_location("cvat_polygon_benchmark", str(poly_script))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not hasattr(module, "PolygonBenchmarkEvaluator") or not hasattr(module, "ReportGenerator"):
            return None
        class Holder: pass
        holder = Holder()
        holder.PolygonBenchmarkEvaluator = module.PolygonBenchmarkEvaluator
        holder.ReportGenerator = module.ReportGenerator
        return holder
    except Exception:
        return None


def load_polyline_evaluator() -> Optional[object]:
    try:
        import importlib.util
        pl_script = Path(__file__).parent.parent.parent / "Polyline" / "cvat_polyline_benchmark.py"
        if not pl_script.exists():
            return None
        spec = importlib.util.spec_from_file_location("cvat_polyline_benchmark", str(pl_script))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not hasattr(module, "PolylineBenchmarkEvaluator") or not hasattr(module, "ReportGenerator"):
            return None
        class Holder: pass
        holder = Holder()
        holder.PolylineBenchmarkEvaluator = module.PolylineBenchmarkEvaluator
        holder.ReportGenerator = module.ReportGenerator
        return holder
    except Exception:
        return None


def load_keypoint_evaluator() -> Optional[object]:
    try:
        import importlib.util
        kp_script = Path(__file__).parent.parent.parent / "Keypoint" / "cvat_keypoint_benchmark.py"
        if not kp_script.exists():
            return None
        spec = importlib.util.spec_from_file_location("cvat_keypoint_benchmark", str(kp_script))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not hasattr(module, "KeypointBenchmarkEvaluator") or not hasattr(module, "ReportGenerator"):
            return None
        class Holder: pass
        holder = Holder()
        holder.KeypointBenchmarkEvaluator = module.KeypointBenchmarkEvaluator
        holder.ReportGenerator = module.ReportGenerator
        return holder
    except Exception:
        return None


def load_segmentation_evaluator() -> Optional[object]:
    try:
        import importlib.util
        seg_script = Path(__file__).parent.parent.parent / "Segmentation" / "cvat_segmentation_benchmark.py"
        if not seg_script.exists():
            return None
        spec = importlib.util.spec_from_file_location("cvat_segmentation_benchmark", str(seg_script))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # Classes are named BenchmarkEvaluator and ReportGenerator
        if not hasattr(module, "BenchmarkEvaluator") or not hasattr(module, "ReportGenerator"):
            return None
        class Holder: pass
        holder = Holder()
        holder.BenchmarkEvaluator = module.BenchmarkEvaluator
        holder.ReportGenerator = module.ReportGenerator
        return holder
    except Exception:
        return None


class UnifiedBenchmarkGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Automated Marker - Unified Benchmark")
        self.root.geometry("1024x760")

        # Inputs
        self.task = tk.StringVar(value="Bounding Box")
        self.benchmark_xml = tk.StringVar()
        self.submissions_dir = tk.StringVar()
        self.output_dir = tk.StringVar()

        # Thresholds (per task)
        self.iou_threshold = tk.DoubleVar(value=0.5)  # for bbox/polygon/polyline
        self.oks_threshold = tk.DoubleVar(value=0.5)  # for keypoint

        # UI
        self._setup_style()
        self._build_ui()

        # Loaded modules
        self._bbox_api = load_bbox_evaluator()
        self._polygon_api = load_polygon_evaluator()
        self._polyline_api = load_polyline_evaluator()
        self._keypoint_api = load_keypoint_evaluator()
        self._seg_api = load_segmentation_evaluator()

    def _build_ui(self):
        container = ttk.Frame(self.root, padding=16)
        container.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Title
        title = ttk.Label(container, text="Unified CVAT Benchmark App", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 8))

        # Task selector
        row = 1
        ttk.Label(container, text="Task:").grid(row=row, column=0, sticky=tk.W, pady=4)
        task_combo = ttk.Combobox(container, textvariable=self.task, state="readonly",
                                  values=["Bounding Box", "Keypoint", "Polygon", "Polyline", "Segmentation"])
        task_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), padx=(0, 6))
        container.columnconfigure(1, weight=1)
        task_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_task_change())

        # Benchmark XML / Folder
        row += 1
        ttk.Label(container, text="Benchmark XML / Folder:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Entry(container, textvariable=self.benchmark_xml, width=70).grid(row=row, column=1, sticky=(tk.W, tk.E))
        ttk.Button(container, text="Browse...", command=self._pick_benchmark).grid(row=row, column=2, padx=(6, 0))

        # Submissions folder
        row += 1
        ttk.Label(container, text="Submissions Folder:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Entry(container, textvariable=self.submissions_dir, width=70).grid(row=row, column=1, sticky=(tk.W, tk.E))
        ttk.Button(container, text="Browse...", command=self._pick_submissions).grid(row=row, column=2, padx=(6, 0))

        # Output folder
        row += 1
        ttk.Label(container, text="Output Folder:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Entry(container, textvariable=self.output_dir, width=70).grid(row=row, column=1, sticky=(tk.W, tk.E))
        ttk.Button(container, text="Browse...", command=self._pick_output).grid(row=row, column=2, padx=(6, 0))

        # Parameters
        row += 1
        self.threshold_frame = ttk.Frame(container)
        self.threshold_frame.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(8, 0))
        self._render_threshold_controls()

        # Run button
        row += 1
        self.run_btn = ttk.Button(container, text="Run Benchmark", command=self._run_clicked)
        self.run_btn.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 6))

        # Progress
        row += 1
        self.progress = ttk.Progressbar(container, mode='determinate', maximum=100)
        self.progress.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E))

        # Progress label
        row += 1
        self.progress_label = ttk.Label(container, text="Ready")
        self.progress_label.grid(row=row, column=0, columnspan=3, sticky=tk.W)

        # Log
        row += 1
        ttk.Label(container, text="Log:").grid(row=row, column=0, sticky=tk.W, pady=(8, 4))
        row += 1
        self.log = scrolledtext.ScrolledText(container, height=18, width=100, font=("Consolas", 9))
        self.log.grid(row=row, column=0, columnspan=3, sticky=(tk.N, tk.S, tk.E, tk.W))
        container.rowconfigure(row, weight=1)

    def _setup_style(self):
        style = ttk.Style()
        # Prefer a modern Windows theme if available
        try:
            if sys.platform.startswith('win') and 'vista' in style.theme_names():
                style.theme_use('vista')
            else:
                style.theme_use('clam')
        except Exception:
            pass

        # Colors
        primary = '#2563eb'  # blue-600
        accent = '#22c55e'   # green-500
        bg = '#ffffff'
        fg = '#111827'
        subtle = '#6b7280'

        # Title/subtitle
        style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'), foreground=fg)
        style.configure('Subtitle.TLabel', font=('Segoe UI', 11), foreground=subtle)
        style.configure('Caption.TLabel', font=('Segoe UI', 9), foreground=subtle)

        # Sections
        style.configure('Section.TLabelframe', padding=12)
        style.configure('Section.TLabelframe.Label', font=('Segoe UI', 10, 'bold'))

        # Buttons
        style.configure('Primary.TButton', foreground='white', background=primary)
        style.map('Primary.TButton', background=[('active', '#1d4ed8')])

        # Progressbar
        style.configure('Accent.Horizontal.TProgressbar', troughcolor='#e5e7eb', background=accent)

    def _toggle_theme(self):
        # No-op in simplified UI; kept for compatibility
        return

    def _render_threshold_controls(self):
        # Clear
        for child in list(self.threshold_frame.winfo_children()):
            child.destroy()

        current_task = self.task.get()
        if current_task in ("Bounding Box", "Polygon"):
            ttk.Label(self.threshold_frame, text="IoU Threshold:").grid(row=0, column=0, sticky=tk.W, pady=4)
            scale = ttk.Scale(self.threshold_frame, from_=0.1, to=0.9, variable=self.iou_threshold,
                              orient=tk.HORIZONTAL, length=220)
            scale.grid(row=0, column=1, sticky=tk.W)
            self.iou_value_label = ttk.Label(self.threshold_frame, text=f"{self.iou_threshold.get():.2f}")
            self.iou_value_label.grid(row=0, column=2, padx=(8, 0))
            self.iou_threshold.trace_add('write', lambda *_: self.iou_value_label.config(text=f"{self.iou_threshold.get():.2f}"))
        elif current_task == "Keypoint":
            ttk.Label(self.threshold_frame, text="OKS Threshold:").grid(row=0, column=0, sticky=tk.W, pady=4)
            scale = ttk.Scale(self.threshold_frame, from_=0.1, to=0.9, variable=self.oks_threshold,
                              orient=tk.HORIZONTAL, length=220)
            scale.grid(row=0, column=1, sticky=tk.W)
            self.oks_value_label = ttk.Label(self.threshold_frame, text=f"{self.oks_threshold.get():.2f}")
            self.oks_value_label.grid(row=0, column=2, padx=(8, 0))
            self.oks_threshold.trace_add('write', lambda *_: self.oks_value_label.config(text=f"{self.oks_threshold.get():.2f}"))
        elif current_task == "Polyline":
            ttk.Label(self.threshold_frame, text="Distance Threshold (px):").grid(row=0, column=0, sticky=tk.W, pady=4)
            # Use 10-200 like original tool
            self.polyline_distance = getattr(self, 'polyline_distance', tk.DoubleVar(value=50.0))
            scale = ttk.Scale(self.threshold_frame, from_=10, to=200, variable=self.polyline_distance,
                              orient=tk.HORIZONTAL, length=220)
            scale.grid(row=0, column=1, sticky=tk.W)
            self.polyline_value_label = ttk.Label(self.threshold_frame, text=f"{self.polyline_distance.get():.0f}")
            self.polyline_value_label.grid(row=0, column=2, padx=(8, 0))
            self.polyline_distance.trace_add('write', lambda *_: self.polyline_value_label.config(text=f"{self.polyline_distance.get():.0f}"))
        else:
            ttk.Label(self.threshold_frame, text="No extra parameters for this task.").grid(row=0, column=0, sticky=tk.W, pady=4)

    def _on_task_change(self):
        self._render_threshold_controls()

    def _pick_benchmark(self):
        file = filedialog.askopenfilename(title="Select Benchmark annotations.xml",
                                          filetypes=[("XML files", "*.xml"), ("All files", "*.*")])
        if file:
            self.benchmark_xml.set(file)

    def _pick_submissions(self):
        folder = filedialog.askdirectory(title="Select Parent Folder of Submissions")
        if folder:
            self.submissions_dir.set(folder)

    def _pick_output(self):
        folder = filedialog.askdirectory(title="Select Output Folder for Results")
        if folder:
            self.output_dir.set(folder)

    def _log(self, text: str):
        self.log.insert(tk.END, text + "\n")
        self.log.see(tk.END)
        self.root.update_idletasks()

    def _set_progress(self, current: int, total: int, message: str):
        def update():
            pct = (current / total) * 100 if total > 0 else 0
            self.progress['value'] = pct
            self.progress_label.config(text=f"{message} ({current}/{total})")
        self.root.after(0, update)

    def _validate_common(self) -> bool:
        if not self.benchmark_xml.get():
            messagebox.showerror("Error", "Please select benchmark XML file")
            return False
        if not self.submissions_dir.get():
            messagebox.showerror("Error", "Please select submissions folder")
            return False
        if not self.output_dir.get():
            messagebox.showerror("Error", "Please select output folder")
            return False
        return True

    def _run_clicked(self):
        if not self._validate_common():
            return
        self.run_btn.config(state=tk.DISABLED)
        self.progress['value'] = 0
        self.progress_label.config(text="Starting...")
        self.log.delete(1.0, tk.END)

        t = threading.Thread(target=self._run_task)
        t.daemon = True
        t.start()

    def _run_task(self):
        try:
            task = self.task.get()
            self._log("=" * 60)
            self._log(f"Starting {task} evaluation")
            self._log("=" * 60)

            if task == "Bounding Box":
                if not self._bbox_api:
                    raise RuntimeError("Bounding Box evaluator not found.")

                evaluator = self._bbox_api.BBoxBenchmarkEvaluator(
                    self.benchmark_xml.get(),
                    self.submissions_dir.get()
                )

                self._log(f"Benchmark XML: {self.benchmark_xml.get()}")
                self._log(f"Submissions folder: {self.submissions_dir.get()}")
                self._log(f"IoU threshold: {self.iou_threshold.get():.2f}")
                self._log(f"Benchmark images: {len(evaluator.benchmark_boxes)}")

                results = evaluator.evaluate_all_submissions(
                    self.iou_threshold.get(),
                    progress_callback=self._set_progress
                )

                output_path = Path(self.output_dir.get())
                output_path.mkdir(parents=True, exist_ok=True)

                summary_csv = output_path / "bbox_benchmark_summary.csv"
                aggregate_csv = output_path / "bbox_benchmark_aggregate.csv"
                self._bbox_api.ReportGenerator.generate_summary_report(results, str(summary_csv))
                self._bbox_api.ReportGenerator.generate_aggregate_report(results, str(aggregate_csv))

                self._log(f"\nGenerated summary: {summary_csv}")
                self._log(f"Generated aggregate: {aggregate_csv}")
                messagebox.showinfo("Success", f"Completed. Files saved to:\n{output_path}")

            elif task == "Polygon":
                if not self._polygon_api:
                    raise RuntimeError("Polygon evaluator not found.")

                evaluator = self._polygon_api.PolygonBenchmarkEvaluator(
                    self.benchmark_xml.get(),
                    self.submissions_dir.get()
                )

                self._log(f"Benchmark XML: {self.benchmark_xml.get()}")
                self._log(f"Submissions folder: {self.submissions_dir.get()}")
                self._log(f"IoU threshold: {self.iou_threshold.get():.2f}")
                self._log(f"Benchmark images: {len(evaluator.benchmark_polygons)}")

                results = evaluator.evaluate_all_submissions(
                    self.iou_threshold.get(),
                    progress_callback=self._set_progress
                )

                output_path = Path(self.output_dir.get())
                output_path.mkdir(parents=True, exist_ok=True)

                summary_csv = output_path / "polygon_benchmark_summary.csv"
                aggregate_csv = output_path / "polygon_benchmark_aggregate.csv"
                self._polygon_api.ReportGenerator.generate_summary_report(results, str(summary_csv))
                self._polygon_api.ReportGenerator.generate_aggregate_report(results, str(aggregate_csv))

                self._log(f"\nGenerated summary: {summary_csv}")
                self._log(f"Generated aggregate: {aggregate_csv}")
                messagebox.showinfo("Success", f"Completed. Files saved to:\n{output_path}")

            elif task == "Polyline":
                if not self._polyline_api:
                    raise RuntimeError("Polyline evaluator not found.")

                evaluator = self._polyline_api.PolylineBenchmarkEvaluator(
                    self.benchmark_xml.get(),
                    self.submissions_dir.get()
                )

                self._log(f"Benchmark XML: {self.benchmark_xml.get()}")
                self._log(f"Submissions folder: {self.submissions_dir.get()}")
                dist = float(self.polyline_distance.get()) if hasattr(self, 'polyline_distance') else 50.0
                self._log(f"Distance threshold: {dist:.0f} px")
                self._log(f"Benchmark images: {len(evaluator.benchmark_polylines)}")

                results = evaluator.evaluate_all_submissions(
                    dist,
                    progress_callback=self._set_progress
                )

                output_path = Path(self.output_dir.get())
                output_path.mkdir(parents=True, exist_ok=True)

                summary_csv = output_path / "polyline_benchmark_summary.csv"
                aggregate_csv = output_path / "polyline_benchmark_aggregate.csv"
                self._polyline_api.ReportGenerator.generate_summary_report(results, str(summary_csv))
                self._polyline_api.ReportGenerator.generate_aggregate_report(results, str(aggregate_csv))

                self._log(f"\nGenerated summary: {summary_csv}")
                self._log(f"Generated aggregate: {aggregate_csv}")
                messagebox.showinfo("Success", f"Completed. Files saved to:\n{output_path}")

            elif task == "Keypoint":
                if not self._keypoint_api:
                    raise RuntimeError("Keypoint evaluator not found.")

                evaluator = self._keypoint_api.KeypointBenchmarkEvaluator(
                    self.benchmark_xml.get(),
                    self.submissions_dir.get()
                )

                self._log(f"Benchmark XML: {self.benchmark_xml.get()}")
                self._log(f"Submissions folder: {self.submissions_dir.get()}")
                self._log(f"OKS threshold: {self.oks_threshold.get():.2f}")
                self._log(f"Benchmark images: {len(evaluator.benchmark_instances)}")

                results = evaluator.evaluate_all_submissions(
                    self.oks_threshold.get(),
                    progress_callback=self._set_progress
                )

                output_path = Path(self.output_dir.get())
                output_path.mkdir(parents=True, exist_ok=True)

                summary_csv = output_path / "keypoint_benchmark_summary.csv"
                aggregate_csv = output_path / "keypoint_benchmark_aggregate.csv"
                self._keypoint_api.ReportGenerator.generate_summary_report(results, str(summary_csv))
                self._keypoint_api.ReportGenerator.generate_aggregate_report(results, str(aggregate_csv))

                self._log(f"\nGenerated summary: {summary_csv}")
                self._log(f"Generated aggregate: {aggregate_csv}")
                messagebox.showinfo("Success", f"Completed. Files saved to:\n{output_path}")

            elif task == "Segmentation":
                if not self._seg_api:
                    raise RuntimeError("Segmentation evaluator not found.")

                # Segmentation expects benchmark folder (not XML). Use the benchmark_xml field for folder selection.
                bench_path = self.benchmark_xml.get()
                if not bench_path or not os.path.isdir(bench_path):
                    raise RuntimeError("For Segmentation, please select the Benchmark Folder instead of XML (contains labelmap.txt).")

                evaluator = self._seg_api.BenchmarkEvaluator(
                    bench_path,
                    self.submissions_dir.get()
                )

                self._log(f"Benchmark folder: {bench_path}")
                self._log(f"Submissions folder: {self.submissions_dir.get()}")

                results = evaluator.evaluate_all_submissions(progress_callback=self._set_progress)

                output_path = Path(self.output_dir.get())
                output_path.mkdir(parents=True, exist_ok=True)

                wide_csv = output_path / "benchmark_results_wide.csv"
                long_csv = output_path / "benchmark_results_long.csv"
                self._seg_api.ReportGenerator.generate_wide_format(results, str(wide_csv))
                self._seg_api.ReportGenerator.generate_long_format(results, str(long_csv))

                self._log(f"\nGenerated wide: {wide_csv}")
                self._log(f"Generated long: {long_csv}")
                messagebox.showinfo("Success", f"Completed. Files saved to:\n{output_path}")

            else:
                messagebox.showinfo("Not yet wired", f"The '{task}' task will be added next.")

        except Exception as e:
            self._log(f"ERROR: {e}")
            import traceback
            self._log(traceback.format_exc())
            messagebox.showerror("Error", str(e))
        finally:
            self.root.after(0, lambda: self.run_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.progress_label.config(text="Complete!"))
            self.root.after(0, lambda: self.progress.config(value=100))


def main():
    root = tk.Tk()
    app = UnifiedBenchmarkGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()


