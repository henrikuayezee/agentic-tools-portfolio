"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

#!/usr/bin/env python3
"""
CVAT Email Automation Tool - GUI Version

Graphical interface for adding email addresses from Google Sheets to CVAT workspace.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import sys
import os
from datetime import datetime

from config import Config
from sheets_reader import SheetsReader
from cvat_client import CVATClient
from email_tracker import EmailTracker


class CVATAutomationGUI:
    """GUI Application for CVAT Email Automation"""

    def __init__(self, root):
        self.root = root
        self.root.title("CVAT Email Automation Tool")
        self.root.geometry("900x700")
        self.root.resizable(True, True)

        # Variables
        self.is_running = False
        self.sheets_reader = None
        self.cvat_client = None
        self.tracker = None

        # Setup UI
        self.setup_ui()

        # Load initial configuration
        self.load_configuration()

    def setup_ui(self):
        """Setup the user interface"""

        # Title
        title_frame = ttk.Frame(self.root, padding="10")
        title_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))

        title_label = ttk.Label(
            title_frame,
            text="CVAT Email Automation Tool",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack()

        subtitle_label = ttk.Label(
            title_frame,
            text="Add email addresses from Google Sheets to CVAT workspace",
            font=("Segoe UI", 9)
        )
        subtitle_label.pack()

        # Configuration Frame
        config_frame = ttk.LabelFrame(self.root, text="Configuration", padding="10")
        config_frame.grid(row=1, column=0, padx=10, pady=5, sticky=(tk.W, tk.E))

        # CVAT URL
        ttk.Label(config_frame, text="CVAT URL:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.cvat_url_var = tk.StringVar()
        cvat_url_entry = ttk.Entry(config_frame, textvariable=self.cvat_url_var, width=50)
        cvat_url_entry.grid(row=0, column=1, padx=5, pady=2, sticky=(tk.W, tk.E))

        # Google Sheet ID
        ttk.Label(config_frame, text="Google Sheet ID:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.sheet_id_var = tk.StringVar()
        sheet_id_entry = ttk.Entry(config_frame, textvariable=self.sheet_id_var, width=50)
        sheet_id_entry.grid(row=1, column=1, padx=5, pady=2, sticky=(tk.W, tk.E))

        # Email Column
        ttk.Label(config_frame, text="Email Column:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.email_column_var = tk.StringVar()
        email_column_entry = ttk.Entry(config_frame, textvariable=self.email_column_var, width=50)
        email_column_entry.grid(row=2, column=1, padx=5, pady=2, sticky=(tk.W, tk.E))
        ttk.Label(config_frame, text="(e.g., 'Email' or 'A')", font=("Segoe UI", 8)).grid(
            row=2, column=2, sticky=tk.W, pady=2
        )

        # Worksheet Name
        ttk.Label(config_frame, text="Worksheet:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.worksheet_var = tk.StringVar()
        worksheet_entry = ttk.Entry(config_frame, textvariable=self.worksheet_var, width=50)
        worksheet_entry.grid(row=3, column=1, padx=5, pady=2, sticky=(tk.W, tk.E))
        ttk.Label(config_frame, text="(leave empty for first sheet)", font=("Segoe UI", 8)).grid(
            row=3, column=2, sticky=tk.W, pady=2
        )

        config_frame.columnconfigure(1, weight=1)

        # Options Frame
        options_frame = ttk.LabelFrame(self.root, text="Options", padding="10")
        options_frame.grid(row=2, column=0, padx=10, pady=5, sticky=(tk.W, tk.E))

        self.force_all_var = tk.BooleanVar()
        force_all_check = ttk.Checkbutton(
            options_frame,
            text="Process all emails (ignore tracking)",
            variable=self.force_all_var
        )
        force_all_check.grid(row=0, column=0, sticky=tk.W, pady=2)

        self.dry_run_var = tk.BooleanVar()
        dry_run_check = ttk.Checkbutton(
            options_frame,
            text="Dry run (preview only, no changes)",
            variable=self.dry_run_var
        )
        dry_run_check.grid(row=1, column=0, sticky=tk.W, pady=2)

        # Statistics Frame
        stats_frame = ttk.LabelFrame(self.root, text="Statistics", padding="10")
        stats_frame.grid(row=3, column=0, padx=10, pady=5, sticky=(tk.W, tk.E))

        self.stats_label = ttk.Label(
            stats_frame,
            text="No statistics available yet",
            font=("Segoe UI", 9)
        )
        self.stats_label.pack(anchor=tk.W)

        # Buttons Frame
        buttons_frame = ttk.Frame(self.root, padding="10")
        buttons_frame.grid(row=4, column=0, sticky=(tk.W, tk.E))

        self.run_button = ttk.Button(
            buttons_frame,
            text="▶ Run Automation",
            command=self.run_automation,
            style="Accent.TButton"
        )
        self.run_button.pack(side=tk.LEFT, padx=5)

        self.list_worksheets_button = ttk.Button(
            buttons_frame,
            text="📋 List Worksheets",
            command=self.list_worksheets
        )
        self.list_worksheets_button.pack(side=tk.LEFT, padx=5)

        self.refresh_stats_button = ttk.Button(
            buttons_frame,
            text="📊 Refresh Statistics",
            command=self.refresh_statistics
        )
        self.refresh_stats_button.pack(side=tk.LEFT, padx=5)

        self.clear_log_button = ttk.Button(
            buttons_frame,
            text="🗑 Clear Log",
            command=self.clear_log
        )
        self.clear_log_button.pack(side=tk.LEFT, padx=5)

        self.setup_help_button = ttk.Button(
            buttons_frame,
            text="❓ Setup Help",
            command=self.open_setup_guide
        )
        self.setup_help_button.pack(side=tk.LEFT, padx=5)

        # Log Frame
        log_frame = ttk.LabelFrame(self.root, text="Log", padding="10")
        log_frame.grid(row=5, column=0, padx=10, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=15,
            width=80,
            wrap=tk.WORD,
            font=("Consolas", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(5, weight=1)

        # Status Bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(
            self.root,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            font=("Segoe UI", 9)
        )
        status_bar.grid(row=6, column=0, sticky=(tk.W, tk.E))

    def load_configuration(self):
        """Load configuration from .env file"""
        try:
            self.cvat_url_var.set(Config.CVAT_URL)
            self.sheet_id_var.set(Config.GOOGLE_SHEET_ID or "")
            self.email_column_var.set(Config.EMAIL_COLUMN_NAME or "Email")
            self.log("Configuration loaded from .env file")
            self.refresh_statistics()
        except Exception as e:
            self.log(f"Warning: Could not load full configuration: {str(e)}", "warning")

    def log(self, message, level="info"):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"

        # Color coding
        if level == "error":
            tag = "error"
        elif level == "warning":
            tag = "warning"
        elif level == "success":
            tag = "success"
        else:
            tag = "info"

        self.log_text.insert(tk.END, formatted_message, tag)
        self.log_text.see(tk.END)

        # Configure tags
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("success", foreground="green")

        # Force update
        self.root.update_idletasks()

    def clear_log(self):
        """Clear the log text"""
        self.log_text.delete(1.0, tk.END)

    def update_status(self, message):
        """Update status bar"""
        self.status_var.set(message)
        self.root.update_idletasks()

    def disable_controls(self):
        """Disable controls during operation"""
        self.run_button.config(state=tk.DISABLED)
        self.list_worksheets_button.config(state=tk.DISABLED)
        self.refresh_stats_button.config(state=tk.DISABLED)

    def enable_controls(self):
        """Enable controls after operation"""
        self.run_button.config(state=tk.NORMAL)
        self.list_worksheets_button.config(state=tk.NORMAL)
        self.refresh_stats_button.config(state=tk.NORMAL)

    def refresh_statistics(self):
        """Refresh tracking statistics"""
        try:
            tracker = EmailTracker()
            stats = tracker.get_stats()

            stats_text = f"Total processed: {stats['total_processed']} emails"
            if stats['last_updated']:
                last_updated = datetime.fromisoformat(stats['last_updated']).strftime("%Y-%m-%d %H:%M:%S")
                stats_text += f" | Last updated: {last_updated}"
            else:
                stats_text += " | Never updated"

            self.stats_label.config(text=stats_text)
            self.log("Statistics refreshed", "success")
        except Exception as e:
            self.log(f"Error refreshing statistics: {str(e)}", "error")

    def list_worksheets(self):
        """List all worksheets in the spreadsheet"""
        def task():
            try:
                self.disable_controls()
                self.update_status("Fetching worksheets...")
                self.log("Connecting to Google Sheets...")

                sheets_reader = SheetsReader()
                worksheets = sheets_reader.list_worksheets()

                self.log(f"Found {len(worksheets)} worksheet(s):", "success")
                for idx, ws in enumerate(worksheets, 1):
                    self.log(f"  {idx}. {ws}")

                self.update_status("Ready")
            except Exception as e:
                self.log(f"Error: {str(e)}", "error")
                self.update_status("Error")
                self._show_error_with_help(str(e))
            finally:
                self.enable_controls()

        thread = threading.Thread(target=task, daemon=True)
        thread.start()

    def run_automation(self):
        """Run the automation process"""
        if self.is_running:
            messagebox.showwarning("Already Running", "Automation is already in progress")
            return

        # Validate inputs
        if not self.sheet_id_var.get():
            messagebox.showerror("Configuration Error", "Please enter Google Sheet ID")
            return

        if not self.email_column_var.get():
            messagebox.showerror("Configuration Error", "Please enter Email Column name or letter")
            return

        # Update config
        os.environ['GOOGLE_SHEET_ID'] = self.sheet_id_var.get()
        os.environ['EMAIL_COLUMN_NAME'] = self.email_column_var.get()

        def task():
            try:
                self.is_running = True
                self.disable_controls()
                self.update_status("Running automation...")

                # Clear previous log
                self.clear_log()
                self.log("=" * 60)
                self.log("  CVAT Email Automation")
                self.log("=" * 60)

                # Validate configuration
                self.log("Validating configuration...")
                Config.validate()
                self.log("Configuration validated", "success")

                # Initialize components
                self.log("Initializing components...")
                sheets_reader = SheetsReader()
                cvat_client = CVATClient()
                from audit_logger import AuditLogger
                audit_logger = AuditLogger()

                # Get emails from spreadsheet
                self.log("Reading emails from Google Sheets...")
                worksheet = self.worksheet_var.get() if self.worksheet_var.get() else None
                all_emails = sheets_reader.get_emails(worksheet_name=worksheet)

                if not all_emails:
                    self.log("No emails found in spreadsheet", "warning")
                    self.update_status("No emails found")
                    messagebox.showinfo("No Emails", "No valid emails found in spreadsheet")
                    return

                # Filter new emails
                if self.force_all_var.get():
                    self.log("Force mode: Processing ALL emails from spreadsheet", "warning")
                    emails_to_process = all_emails
                else:
                    self.log("Filtering for new emails only...")
                    emails_to_process = audit_logger.filter_new_emails(all_emails)

                if not emails_to_process:
                    self.log("All emails have already been processed!", "success")
                    stats = audit_logger.get_statistics()
                    self.log(f"Total successfully invited: {stats['successful']}")
                    self.update_status("All emails already processed")
                    messagebox.showinfo("Up to Date", "All emails have already been processed!")
                    return

                # Show what will be processed
                self.log(f"\nEmails to process ({len(emails_to_process)}):")
                for email in emails_to_process:
                    self.log(f"  • {email}")

                # Dry run mode
                if self.dry_run_var.get():
                    self.log("\n" + "=" * 60)
                    self.log("  DRY RUN MODE - No changes will be made")
                    self.log("=" * 60)
                    self.log(f"\nWould process {len(emails_to_process)} email(s)")
                    self.update_status("Dry run completed")
                    messagebox.showinfo("Dry Run Complete", f"Would process {len(emails_to_process)} email(s)")
                    return

                # Confirm before proceeding
                if len(emails_to_process) > 5 and not self.force_all_var.get():
                    response = messagebox.askyesno(
                        "Confirm",
                        f"Proceed with adding {len(emails_to_process)} email(s) to CVAT?"
                    )
                    if not response:
                        self.log("Cancelled by user", "warning")
                        self.update_status("Cancelled")
                        return

                # Process emails
                self.log("\nInviting users to CVAT...")
                results = cvat_client.bulk_invite_users(emails_to_process, role=Config.DEFAULT_ROLE)

                # Note: Tracking is now handled automatically by audit_logger in cvat_client

                # Print summary
                self.log("\n" + "=" * 60)
                self.log("  SUMMARY")
                self.log("=" * 60)
                self.log(f"Successfully added: {len(results['success'])}", "success")
                self.log(f"Skipped (already exists): {len(results['skipped'])}", "warning")
                self.log(f"Failed: {len(results['failed'])}", "error" if results['failed'] else "info")

                if results['success']:
                    self.log("\nSuccessfully added:")
                    for email in results['success']:
                        self.log(f"  • {email}", "success")

                if results['skipped']:
                    self.log("\nSkipped (already exists):")
                    for email in results['skipped']:
                        self.log(f"  • {email}", "warning")

                if results['failed']:
                    self.log("\nFailed:")
                    for item in results['failed']:
                        self.log(f"  • {item['email']}: {item['error']}", "error")

                self.log("=" * 60)

                # Refresh statistics
                self.refresh_statistics()

                # Show completion message
                success_count = len(results['success'])
                if success_count > 0:
                    messagebox.showinfo(
                        "Automation Complete",
                        f"Successfully added {success_count} email(s) to CVAT!"
                    )
                    self.update_status(f"Complete: {success_count} added")
                else:
                    messagebox.showinfo("Automation Complete", "No new emails were added")
                    self.update_status("Complete: no changes")

            except Exception as e:
                self.log(f"\nError: {str(e)}", "error")
                self.update_status("Error")
                self._show_error_with_help(str(e))

            finally:
                self.is_running = False
                self.enable_controls()

        thread = threading.Thread(target=task, daemon=True)
        thread.start()

    def _show_error_with_help(self, error_message):
        """Show error message with option to open setup guide"""
        # Check if it's a Google Sheets authentication error
        if "credentials" in error_message.lower() or "authenticate" in error_message.lower():
            response = messagebox.askyesno(
                "Google Sheets Setup Required",
                f"Error: {error_message}\n\n"
                "It looks like you need to set up Google Sheets API credentials.\n\n"
                "Would you like to open the setup guide?",
                icon='error'
            )
            if response:
                self.open_setup_guide()
        else:
            messagebox.showerror("Error", error_message)

    def open_setup_guide(self):
        """Open the setup guide file"""
        import subprocess
        import platform

        setup_guide_path = os.path.join(os.path.dirname(__file__), "SETUP_GUIDE.md")

        if not os.path.exists(setup_guide_path):
            messagebox.showwarning(
                "Setup Guide Not Found",
                "The setup guide file (SETUP_GUIDE.md) was not found in the project folder."
            )
            return

        try:
            # Open with default application
            if platform.system() == 'Windows':
                os.startfile(setup_guide_path)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', setup_guide_path])
            else:  # Linux
                subprocess.run(['xdg-open', setup_guide_path])

            self.log("Opened setup guide", "success")
        except Exception as e:
            messagebox.showerror("Error", f"Could not open setup guide: {str(e)}")


def main():
    """Main entry point for GUI"""
    root = tk.Tk()

    # Set theme
    style = ttk.Style()
    style.theme_use('vista' if sys.platform == 'win32' else 'clam')

    app = CVATAutomationGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
