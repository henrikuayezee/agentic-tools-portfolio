"""
Unified CVAT Benchmark Tool
All 5 tools in one window with tab selection.
"""

import tkinter as tk
from tkinter import ttk
from pathlib import Path
import sys

# Add all tool directories to path so we can import them
base_dir = Path(__file__).parent
sys.path.insert(0, str(base_dir / "Segmentation"))
sys.path.insert(0, str(base_dir / "Bounding Box"))
sys.path.insert(0, str(base_dir / "Polygon"))
sys.path.insert(0, str(base_dir / "Keypoint"))
sys.path.insert(0, str(base_dir / "Polyline"))

# Import the GUI classes from each tool
try:
    from cvat_segmentation_benchmark import BenchmarkGUI as SegmentationGUI
except ImportError:
    SegmentationGUI = None

try:
    from cvat_bbox_benchmark import BBoxBenchmarkGUI
except ImportError:
    BBoxBenchmarkGUI = None

try:
    from cvat_polygon_benchmark import PolygonBenchmarkGUI
except ImportError:
    PolygonBenchmarkGUI = None

try:
    from cvat_keypoint_benchmark import KeypointBenchmarkGUI
except ImportError:
    KeypointBenchmarkGUI = None

try:
    from cvat_polyline_benchmark import PolylineBenchmarkGUI
except ImportError:
    PolylineBenchmarkGUI = None


class UnifiedBenchmarkTool:
    """Unified tool with tabs for each annotation type."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Benchmark Tool - Unified")
        self.root.geometry("1000x850")

        # Create main frame
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Create title
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, padx=10, pady=10)

        title_label = ttk.Label(
            title_frame,
            text="CVAT Benchmark Tool - Unified",
            font=("Arial", 16, "bold")
        )
        title_label.pack()

        # Create notebook (tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Add each tool as a tab
        self.add_tabs()

    def add_tabs(self):
        """Add a tab for each tool."""

        # Segmentation Tab
        if SegmentationGUI:
            seg_frame = ttk.Frame(self.notebook)
            self.notebook.add(seg_frame, text="🎨 Segmentation")
            try:
                # Monkey-patch the frame to ignore title/geometry calls
                seg_frame.title = lambda x: None
                seg_frame.geometry = lambda x: None
                SegmentationGUI(seg_frame)
            except Exception as e:
                self.show_error_in_tab(seg_frame, "Segmentation", str(e))
        else:
            self.show_missing_tab("Segmentation")

        # Bounding Box Tab
        if BBoxBenchmarkGUI:
            bbox_frame = ttk.Frame(self.notebook)
            self.notebook.add(bbox_frame, text="📦 Bounding Box")
            try:
                bbox_frame.title = lambda x: None
                bbox_frame.geometry = lambda x: None
                BBoxBenchmarkGUI(bbox_frame)
            except Exception as e:
                self.show_error_in_tab(bbox_frame, "Bounding Box", str(e))
        else:
            self.show_missing_tab("Bounding Box")

        # Polygon Tab
        if PolygonBenchmarkGUI:
            polygon_frame = ttk.Frame(self.notebook)
            self.notebook.add(polygon_frame, text="🔷 Polygon")
            try:
                polygon_frame.title = lambda x: None
                polygon_frame.geometry = lambda x: None
                PolygonBenchmarkGUI(polygon_frame)
            except Exception as e:
                self.show_error_in_tab(polygon_frame, "Polygon", str(e))
        else:
            self.show_missing_tab("Polygon")

        # Keypoint Tab
        if KeypointBenchmarkGUI:
            keypoint_frame = ttk.Frame(self.notebook)
            self.notebook.add(keypoint_frame, text="🎯 Keypoint")
            try:
                keypoint_frame.title = lambda x: None
                keypoint_frame.geometry = lambda x: None
                KeypointBenchmarkGUI(keypoint_frame)
            except Exception as e:
                self.show_error_in_tab(keypoint_frame, "Keypoint", str(e))
        else:
            self.show_missing_tab("Keypoint")

        # Polyline Tab
        if PolylineBenchmarkGUI:
            polyline_frame = ttk.Frame(self.notebook)
            self.notebook.add(polyline_frame, text="📈 Polyline")
            try:
                polyline_frame.title = lambda x: None
                polyline_frame.geometry = lambda x: None
                PolylineBenchmarkGUI(polyline_frame)
            except Exception as e:
                self.show_error_in_tab(polyline_frame, "Polyline", str(e))
        else:
            self.show_missing_tab("Polyline")

    def show_missing_tab(self, tool_name):
        """Show a tab for a missing tool."""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text=f"❌ {tool_name}")

        label = ttk.Label(
            frame,
            text=f"{tool_name} tool not found.\n\nPlease ensure the {tool_name} folder and script exist.",
            font=("Arial", 12),
            foreground="red"
        )
        label.pack(expand=True)

    def show_error_in_tab(self, frame, tool_name, error_msg):
        """Show error message in a tab."""
        label = ttk.Label(
            frame,
            text=f"Error loading {tool_name}:\n\n{error_msg}",
            font=("Arial", 10),
            foreground="red",
            wraplength=800
        )
        label.pack(expand=True, padx=20, pady=20)


def main():
    """Main entry point."""
    root = tk.Tk()
    app = UnifiedBenchmarkTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
