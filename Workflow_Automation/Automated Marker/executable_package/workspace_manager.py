"""
Workspace Manager - Handles first-run setup and folder structure management
"""

import json
import os
from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk


class WorkspaceManager:
    """Manages workspace configuration and folder structure."""

    CONFIG_FILE = "workspace_config.json"

    REQUIRED_FOLDERS = [
        "Segmentation/Benchmark",
        "Segmentation/Submissions",
        "Segmentation/output",
        "Bounding Box/Benchmark",
        "Bounding Box/Submissions",
        "Bounding Box/output",
        "Polygon/Benchmark",
        "Polygon/Submissions",
        "Polygon/output",
        "Keypoint/Benchmark",
        "Keypoint/Submissions",
        "Keypoint/output",
        "Polyline/Benchmark",
        "Polyline/Submissions",
        "Polyline/output"
    ]

    def __init__(self):
        """Initialize workspace manager."""
        self.config_path = Path(__file__).parent / self.CONFIG_FILE
        self.workspace_root = None

    def load_config(self):
        """Load existing workspace configuration."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    self.workspace_root = Path(config.get('workspace_root', ''))

                    # Validate workspace still exists
                    if self.workspace_root.exists():
                        return True
                    else:
                        messagebox.showwarning(
                            "Workspace Not Found",
                            f"Previous workspace not found:\n{self.workspace_root}\n\n"
                            "Please select a new workspace folder."
                        )
                        return False
            except Exception as e:
                messagebox.showerror(
                    "Config Error",
                    f"Error loading config: {e}\n\nWill prompt for new workspace."
                )
                return False
        return False

    def save_config(self):
        """Save workspace configuration."""
        config = {
            'workspace_root': str(self.workspace_root),
            'created_folders': self.REQUIRED_FOLDERS
        }

        try:
            with open(self.config_path, 'w') as f:
                json.dump(config, indent=2, fp=f)
            return True
        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save config: {e}")
            return False

    def first_run_setup(self, parent=None):
        """Run first-time setup wizard."""

        # Create a temporary root if parent not provided
        if parent is None:
            temp_root = tk.Tk()
            temp_root.withdraw()
            parent = temp_root
        else:
            temp_root = None

        # Show welcome message
        result = messagebox.askyesno(
            "Welcome to CVAT Benchmark Tool!",
            "This appears to be your first time running this tool.\n\n"
            "To get started, please select a folder where all benchmark data will be stored.\n\n"
            "The tool will automatically create the following structure:\n"
            "  - Segmentation/\n"
            "  - Bounding Box/\n"
            "  - Polygon/\n"
            "  - Keypoint/\n"
            "  - Polyline/\n\n"
            "Each with Benchmark, Submissions, and output subfolders.\n\n"
            "Would you like to continue?",
            parent=parent
        )

        if not result:
            if temp_root:
                temp_root.destroy()
            return False

        # Ask user to select workspace root folder
        workspace_path = filedialog.askdirectory(
            title="Select Workspace Folder (where all benchmark data will be stored)",
            parent=parent
        )

        if not workspace_path:
            messagebox.showinfo("Setup Cancelled", "Setup cancelled. Exiting application.", parent=parent)
            if temp_root:
                temp_root.destroy()
            return False

        self.workspace_root = Path(workspace_path)

        # Create folder structure
        try:
            created_folders = []
            for folder in self.REQUIRED_FOLDERS:
                folder_path = self.workspace_root / folder
                folder_path.mkdir(parents=True, exist_ok=True)
                created_folders.append(str(folder_path))

            # Save configuration
            if not self.save_config():
                if temp_root:
                    temp_root.destroy()
                return False

            # Show success message
            messagebox.showinfo(
                "Setup Complete!",
                f"Workspace created successfully at:\n{self.workspace_root}\n\n"
                f"Created {len(created_folders)} folders.\n\n"
                "You can now start using the benchmark tool!",
                parent=parent
            )

            if temp_root:
                temp_root.destroy()
            return True

        except Exception as e:
            messagebox.showerror(
                "Setup Failed",
                f"Failed to create workspace structure:\n{e}",
                parent=parent
            )
            if temp_root:
                temp_root.destroy()
            return False

    def get_tool_paths(self, tool_name):
        """
        Get folder paths for a specific tool.

        Args:
            tool_name: One of 'Segmentation', 'Bounding Box', 'Polygon', 'Keypoint', 'Polyline'

        Returns:
            dict with 'benchmark', 'submissions', 'output' paths
        """
        if not self.workspace_root:
            raise ValueError("Workspace not initialized")

        tool_root = self.workspace_root / tool_name

        return {
            'benchmark': str(tool_root / 'Benchmark'),
            'submissions': str(tool_root / 'Submissions'),
            'output': str(tool_root / 'output'),
            'tool_root': str(tool_root)
        }

    def reset_workspace(self, parent=None):
        """Reset workspace configuration (for settings/preferences)."""

        result = messagebox.askyesno(
            "Reset Workspace?",
            "This will reset the workspace configuration.\n\n"
            "Your data will NOT be deleted, but you'll need to\n"
            "select a workspace folder again on next launch.\n\n"
            "Continue?",
            parent=parent
        )

        if result:
            try:
                if self.config_path.exists():
                    self.config_path.unlink()
                self.workspace_root = None
                messagebox.showinfo(
                    "Reset Complete",
                    "Workspace configuration has been reset.\n\n"
                    "Please restart the application.",
                    parent=parent
                )
                return True
            except Exception as e:
                messagebox.showerror("Reset Failed", f"Failed to reset config: {e}", parent=parent)
                return False
        return False

    def ensure_workspace(self, parent=None):
        """
        Ensure workspace is configured and ready to use.

        Returns:
            bool: True if workspace is ready, False otherwise
        """
        # Try to load existing config
        if self.load_config():
            return True

        # If no config, run first-time setup
        return self.first_run_setup(parent)
