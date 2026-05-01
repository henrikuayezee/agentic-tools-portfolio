"""
CVAT Benchmark Tool - Unified Application
Main entry point for the unified benchmark evaluation tool.

Supports all CVAT annotation types:
- Segmentation (Pixel Masks)
- Bounding Box (Rectangles)
- Polygon (Shapes)
- Keypoint (Pose/Skeleton)
- Polyline (Lines/Paths)
"""

import sys
import tkinter as tk
from tkinter import messagebox


def main():
    """Main entry point for the application."""

    print("=" * 60)
    print("CVAT Benchmark Tool - Unified Application")
    print("=" * 60)
    print()

    # TODO: Import GUI when ready
    # from gui.main_window import UnifiedBenchmarkGUI

    # For now, show development status
    root = tk.Tk()
    root.withdraw()  # Hide main window

    messagebox.showinfo(
        "Development Status",
        "CVAT Benchmark Tool - Unified Application\n\n"
        "Phase 1: Complete ✅\n"
        "- Core architecture\n"
        "- Base evaluator class\n"
        "- Annotation type registry\n"
        "- Report generator\n"
        "- Utility functions\n\n"
        "Phase 2: In Progress 🔨\n"
        "- Migrating evaluators\n\n"
        "Phase 3: Pending 📋\n"
        "- GUI implementation\n\n"
        "For now, please use individual tools in their respective folders:\n"
        "- Segmentation/cvat_segmentation_benchmark.py\n"
        "- Bounding Box/cvat_bbox_benchmark.py\n"
        "- Polygon/cvat_polygon_benchmark.py\n"
        "- Keypoint/cvat_keypoint_benchmark.py\n"
        "- Polyline/cvat_polyline_benchmark.py"
    )

    root.destroy()

    # When GUI is ready:
    # root = tk.Tk()
    # app = UnifiedBenchmarkGUI(root)
    # root.mainloop()


if __name__ == "__main__":
    main()
