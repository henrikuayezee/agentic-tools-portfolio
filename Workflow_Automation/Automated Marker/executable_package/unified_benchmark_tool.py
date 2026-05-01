"""
Unified CVAT Benchmark Tool
All 5 tools in one window with tab selection and automatic workspace management.
"""

import tkinter as tk
from tkinter import ttk, messagebox, Menu
from pathlib import Path
import sys

# Import workspace manager
from workspace_manager import WorkspaceManager

# Add all tool directories to path so we can import them
# When running as executable, these will be bundled
base_dir = Path(__file__).parent


class UnifiedBenchmarkTool:
    """Unified tool with tabs for each annotation type and auto-managed workspace."""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Benchmark Tool - Unified")
        self.root.geometry("1000x850")

        # Initialize workspace manager
        self.workspace_manager = WorkspaceManager()

        # Ensure workspace is configured
        if not self.workspace_manager.ensure_workspace(parent=self.root):
            # User cancelled setup, exit application
            self.root.quit()
            return

        # Create menu bar
        self.create_menu()

        # Create main frame
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Create title with workspace info
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, padx=10, pady=10)

        title_label = ttk.Label(
            title_frame,
            text="CVAT Benchmark Tool - Unified",
            font=("Arial", 16, "bold")
        )
        title_label.pack()

        # Show workspace location
        workspace_label = ttk.Label(
            title_frame,
            text=f"Workspace: {self.workspace_manager.workspace_root}",
            font=("Arial", 9),
            foreground="gray"
        )
        workspace_label.pack()

        # Create notebook (tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Add each tool as a tab
        self.add_tabs()

    def create_menu(self):
        """Create menu bar."""
        menubar = Menu(self.root)
        self.root.config(menu=menubar)

        # File menu
        file_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Workspace Folder", command=self.open_workspace_folder)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)

        # Settings menu
        settings_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=settings_menu)
        settings_menu.add_command(label="Change Workspace...", command=self.change_workspace)
        settings_menu.add_command(label="Reset Workspace Configuration", command=self.reset_workspace)

        # Help menu
        help_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_command(label="Workspace Structure", command=self.show_workspace_help)

    def open_workspace_folder(self):
        """Open workspace folder in file explorer."""
        import os
        import platform
        import subprocess

        workspace_path = str(self.workspace_manager.workspace_root)

        try:
            if platform.system() == "Windows":
                os.startfile(workspace_path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", workspace_path])
            else:  # Linux
                subprocess.Popen(["xdg-open", workspace_path])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open folder:\n{e}")

    def change_workspace(self):
        """Allow user to change workspace location."""
        result = messagebox.askyesno(
            "Change Workspace",
            "This will change your workspace location.\n\n"
            "Your current data will NOT be moved.\n"
            "You'll need to select a new or existing workspace folder.\n\n"
            "Continue?"
        )

        if result:
            # Clear current config
            self.workspace_manager.workspace_root = None

            # Run setup again
            if self.workspace_manager.first_run_setup(parent=self.root):
                messagebox.showinfo(
                    "Restart Required",
                    "Workspace changed successfully.\n\n"
                    "Please restart the application to use the new workspace."
                )
                self.root.quit()

    def reset_workspace(self):
        """Reset workspace configuration."""
        if self.workspace_manager.reset_workspace(parent=self.root):
            self.root.quit()

    def show_about(self):
        """Show about dialog."""
        messagebox.showinfo(
            "About CVAT Benchmark Tool",
            "CVAT Benchmark Tool - Unified\n"
            "Version 2.0\n\n"
            "A comprehensive tool for evaluating CVAT annotation quality\n"
            "across all annotation types:\n\n"
            "  • Segmentation (Pixel Masks)\n"
            "  • Bounding Box (Object Detection)\n"
            "  • Polygon (Shape Boundaries)\n"
            "  • Keypoint (Pose/Skeleton)\n"
            "  • Polyline (Lines/Paths)\n\n"
            "Built with Python and Tkinter"
        )

    def show_workspace_help(self):
        """Show workspace structure help."""
        help_text = f"""
Workspace Structure:

Your workspace is located at:
{self.workspace_manager.workspace_root}

Each annotation type has three folders:

• Benchmark/
  Place your ground truth data here
  (exported from CVAT as benchmark reference)

• Submissions/
  Place annotator submissions here
  (create subfolders for each annotator: 2/, 3/, 4/, etc.)

• output/
  Results are automatically saved here
  (CSV files with evaluation metrics)

Example structure:
{self.workspace_manager.workspace_root}/
├── Segmentation/
│   ├── Benchmark/
│   ├── Submissions/
│   │   ├── 2/
│   │   ├── 3/
│   │   └── 4/
│   └── output/
├── Bounding Box/
│   └── ...
└── [other types...]

Tip: Use File > Open Workspace Folder to browse your workspace.
        """

        messagebox.showinfo("Workspace Structure", help_text.strip())

    def add_tabs(self):
        """Add a tab for each tool with auto-configured paths."""

        tools = [
            ("Segmentation", "🎨 Segmentation", "cvat_segmentation_benchmark", "BenchmarkGUI"),
            ("Bounding Box", "📦 Bounding Box", "cvat_bbox_benchmark", "BBoxBenchmarkGUI"),
            ("Polygon", "🔷 Polygon", "cvat_polygon_benchmark", "PolygonBenchmarkGUI"),
            ("Keypoint", "🎯 Keypoint", "cvat_keypoint_benchmark", "KeypointBenchmarkGUI"),
            ("Polyline", "📈 Polyline", "cvat_polyline_benchmark", "PolylineBenchmarkGUI"),
        ]

        for tool_name, tab_label, module_name, class_name in tools:
            self.add_tool_tab(tool_name, tab_label, module_name, class_name)

    def add_tool_tab(self, tool_name, tab_label, module_name, class_name):
        """Add a single tool tab with auto-configured paths."""

        # Get paths for this tool
        try:
            paths = self.workspace_manager.get_tool_paths(tool_name)
        except Exception as e:
            self.show_error_tab(tab_label, f"Failed to get paths: {e}")
            return

        # Create frame for this tab
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text=tab_label)

        # Try to import and initialize the tool
        try:
            # Add tool directory to path
            tool_dir = base_dir.parent / tool_name
            if tool_dir.exists():
                sys.path.insert(0, str(tool_dir))

            # Import the GUI class
            module = __import__(module_name)
            gui_class = getattr(module, class_name)

            # Monkey-patch the frame to ignore title/geometry calls
            frame.title = lambda x: None
            frame.geometry = lambda x: None

            # Create GUI instance
            gui_instance = gui_class(frame)

            # Auto-configure paths if the GUI has those StringVar attributes
            if hasattr(gui_instance, 'benchmark_folder'):
                gui_instance.benchmark_folder.set(paths['benchmark'])
            if hasattr(gui_instance, 'submissions_folder'):
                gui_instance.submissions_folder.set(paths['submissions'])
            if hasattr(gui_instance, 'output_folder'):
                gui_instance.output_folder.set(paths['output'])

        except ImportError as e:
            self.show_error_tab_in_frame(frame, tool_name, f"Module not found: {e}\n\nMake sure {tool_name} folder exists with {module_name}.py")
        except Exception as e:
            self.show_error_tab_in_frame(frame, tool_name, f"Error loading: {e}")

    def show_error_tab(self, tab_label, error_msg):
        """Show a tab with an error message."""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text=tab_label)
        self.show_error_tab_in_frame(frame, tab_label, error_msg)

    def show_error_tab_in_frame(self, frame, tool_name, error_msg):
        """Show error message in a tab frame."""
        # Create container frame for centering
        container = ttk.Frame(frame)
        container.pack(expand=True)

        label = ttk.Label(
            container,
            text=f"Error loading {tool_name}:\n\n{error_msg}",
            font=("Arial", 10),
            foreground="red",
            wraplength=800,
            justify=tk.CENTER
        )
        label.pack(expand=True, padx=20, pady=20)


def main():
    """Main entry point."""
    root = tk.Tk()
    app = UnifiedBenchmarkTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
