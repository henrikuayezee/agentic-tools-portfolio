"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import threading
import time
from datetime import datetime
import logging
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseDownload
import io

# Configuration
SCOPES = ['https://www.googleapis.com/auth/drive']

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('simple_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class GoogleDriveManager:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Google Drive API."""
        creds = None

        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(f"Please download credentials.json from Google Cloud Console")

                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)

            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())

        self.service = build('drive', 'v3', credentials=creds)
        logging.info("Google Drive authentication successful")

    def find_folder_by_name(self, folder_name, parent_id=None):
        """Find folder by name."""
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
        if parent_id:
            query += f" and '{parent_id}' in parents"

        results = self.service.files().list(q=query).execute()
        items = results.get('files', [])
        return items[0]['id'] if items else None

    def search_files_by_names(self, folder_id, filenames):
        """Search for specific files by name in a folder."""
        found_files = {}

        for filename in filenames:
            # Escape single quotes in filename for query
            escaped_filename = filename.replace("'", "\\'")
            query = f"name='{escaped_filename}' and '{folder_id}' in parents and trashed=false"

            try:
                results = self.service.files().list(
                    q=query,
                    fields='files(id, name, size, mimeType, modifiedTime)'
                ).execute()

                files = results.get('files', [])
                if files:
                    # Take the first match
                    found_files[filename] = files[0]
                    logging.info(f"Found file: {filename}")
                else:
                    logging.warning(f"File not found: {filename}")

            except Exception as e:
                logging.error(f"Error searching for file {filename}: {e}")

        return found_files

    def get_file_size(self, file_id):
        """Get file size from Google Drive."""
        try:
            file_metadata = self.service.files().get(fileId=file_id, fields='size').execute()
            return int(file_metadata.get('size', 0))
        except:
            return 0

    def download_file(self, file_id, local_path, progress_callback=None):
        """Download file from Google Drive with progress callback."""
        file_size = self.get_file_size(file_id)

        request = self.service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)

        done = False
        downloaded_bytes = 0

        while done is False:
            status, done = downloader.next_chunk()
            if status and progress_callback:
                if file_size > 0:
                    downloaded_bytes = int(status.progress() * file_size)
                    progress_percent = int(status.progress() * 100)
                else:
                    progress_percent = int(status.progress() * 100) if status.progress() else 0

                progress_callback(progress_percent, downloaded_bytes, file_size)

        # Ensure parent directory exists
        local_path.parent.mkdir(parents=True, exist_ok=True)

        with open(local_path, 'wb') as f:
            f.write(fh.getvalue())

        logging.info(f"Downloaded: {local_path}")

class SimpleFileDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Drive File Downloader")
        self.root.geometry("900x700")
        self.root.resizable(True, True)

        # Variables
        self.drive_folder_name = tk.StringVar()
        self.destination_folder_path = tk.StringVar()
        self.txt_file_path = tk.StringVar()

        # Google Drive
        self.drive_manager = None
        self.main_folder_id = None
        self.db_files_folder_id = None

        # Progress tracking
        self.current_file_progress = 0
        self.overall_progress = 0
        self.total_files = 0
        self.completed_files = 0
        self.downloading = False

        # Config file
        self.config_file = 'simple_downloader_config.json'

        # Initialize GUI
        self.setup_gui()
        self.load_config()

        # Try to authenticate on startup
        try:
            self.drive_manager = GoogleDriveManager()
            self.log_message("Google Drive authentication successful")
        except Exception as e:
            self.log_message(f"Authentication failed: {e}", "ERROR")

    def setup_gui(self):
        """Setup the GUI components."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="Google Drive File Downloader",
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))

        # Google Drive Folder Selection
        ttk.Label(main_frame, text="Google Drive Folder:").grid(row=1, column=0, sticky=tk.W, pady=5)
        drive_frame = ttk.Frame(main_frame)
        drive_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        drive_frame.columnconfigure(0, weight=1)

        self.drive_entry = ttk.Entry(drive_frame, textvariable=self.drive_folder_name, width=50)
        self.drive_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))

        self.setup_button = ttk.Button(drive_frame, text="Setup", command=self.setup_drive_folder)
        self.setup_button.grid(row=0, column=1)

        # Destination Folder Selection
        ttk.Label(main_frame, text="Destination Folder:").grid(row=2, column=0, sticky=tk.W, pady=5)
        dest_frame = ttk.Frame(main_frame)
        dest_frame.grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        dest_frame.columnconfigure(0, weight=1)

        self.dest_entry = ttk.Entry(dest_frame, textvariable=self.destination_folder_path, width=50)
        self.dest_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))

        self.browse_dest_button = ttk.Button(dest_frame, text="Browse", command=self.browse_destination_folder)
        self.browse_dest_button.grid(row=0, column=1)

        # TXT File Selection
        ttk.Label(main_frame, text="File List (TXT):").grid(row=3, column=0, sticky=tk.W, pady=5)
        txt_frame = ttk.Frame(main_frame)
        txt_frame.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        txt_frame.columnconfigure(0, weight=1)

        self.txt_entry = ttk.Entry(txt_frame, textvariable=self.txt_file_path, width=50)
        self.txt_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))

        self.browse_txt_button = ttk.Button(txt_frame, text="Browse", command=self.browse_txt_file)
        self.browse_txt_button.grid(row=0, column=1)

        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=20)

        self.scan_button = ttk.Button(button_frame, text="Scan Files", command=self.scan_files)
        self.scan_button.grid(row=0, column=0, padx=5)

        self.download_button = ttk.Button(button_frame, text="Start Download",
                                        command=self.start_download, state=tk.DISABLED)
        self.download_button.grid(row=0, column=1, padx=5)

        self.stop_button = ttk.Button(button_frame, text="Stop",
                                    command=self.stop_download, state=tk.DISABLED)
        self.stop_button.grid(row=0, column=2, padx=5)

        # Progress bars
        progress_frame = ttk.LabelFrame(main_frame, text="Download Progress", padding="5")
        progress_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        progress_frame.columnconfigure(1, weight=1)

        # Current file progress
        ttk.Label(progress_frame, text="Current File:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.current_progress_var = tk.DoubleVar()
        self.current_progress_bar = ttk.Progressbar(progress_frame, variable=self.current_progress_var, maximum=100)
        self.current_progress_bar.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)

        self.current_file_label = ttk.Label(progress_frame, text="")
        self.current_file_label.grid(row=0, column=2, sticky=tk.W, padx=(5, 0), pady=2)

        # Overall progress
        ttk.Label(progress_frame, text="Overall:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.overall_progress_var = tk.DoubleVar()
        self.overall_progress_bar = ttk.Progressbar(progress_frame, variable=self.overall_progress_var, maximum=100)
        self.overall_progress_bar.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)

        self.overall_progress_label = ttk.Label(progress_frame, text="")
        self.overall_progress_label.grid(row=1, column=2, sticky=tk.W, padx=(5, 0), pady=2)

        # Status label
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var)
        self.status_label.grid(row=6, column=0, columnspan=3, pady=5)

        # File list display
        ttk.Label(main_frame, text="Files to Download:").grid(row=7, column=0, sticky=tk.W, pady=(10, 5))

        # Create frame for treeview and scrollbar
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(8, weight=1)

        # Create treeview for file list
        self.file_tree = ttk.Treeview(tree_frame, columns=('Status', 'Size'), show='tree headings', height=8)
        self.file_tree.heading('#0', text='Filename')
        self.file_tree.heading('Status', text='Status')
        self.file_tree.heading('Size', text='Size')

        self.file_tree.column('#0', width=400)
        self.file_tree.column('Status', width=100)
        self.file_tree.column('Size', width=100)

        # Scrollbar for treeview
        tree_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=tree_scrollbar.set)

        self.file_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        tree_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # Log area
        ttk.Label(main_frame, text="Log:").grid(row=9, column=0, sticky=tk.W, pady=(10, 5))

        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=10, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(10, weight=1)

        self.log_text = tk.Text(log_frame, height=6, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)

        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

    def log_message(self, message, level="INFO"):
        """Add message to log area."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {level}: {message}\n"

        self.log_text.insert(tk.END, formatted_message)
        self.log_text.see(tk.END)

        # Also log to file
        if level == "ERROR":
            logging.error(message)
        else:
            logging.info(message)

    def load_config(self):
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.drive_folder_name.set(config.get('drive_folder_name', ''))
                    self.destination_folder_path.set(config.get('destination_folder_path', ''))
                    self.txt_file_path.set(config.get('txt_file_path', ''))
                    self.main_folder_id = config.get('main_folder_id')
                    self.db_files_folder_id = config.get('db_files_folder_id')
        except Exception as e:
            self.log_message(f"Error loading config: {e}", "ERROR")

    def save_config(self):
        """Save configuration to file."""
        try:
            config = {
                'drive_folder_name': self.drive_folder_name.get(),
                'destination_folder_path': self.destination_folder_path.get(),
                'txt_file_path': self.txt_file_path.get(),
                'main_folder_id': self.main_folder_id,
                'db_files_folder_id': self.db_files_folder_id
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            self.log_message(f"Error saving config: {e}", "ERROR")

    def setup_drive_folder(self):
        """Setup Google Drive folder."""
        if not self.drive_manager:
            messagebox.showerror("Error", "Google Drive authentication failed. Please check credentials.json")
            return

        folder_name = self.drive_folder_name.get().strip()
        if not folder_name:
            messagebox.showerror("Error", "Please enter a folder name")
            return

        try:
            self.status_var.set("Setting up Google Drive folders...")
            self.log_message(f"Looking for main folder: {folder_name}")

            # Find main folder
            self.main_folder_id = self.drive_manager.find_folder_by_name(folder_name)
            if not self.main_folder_id:
                messagebox.showerror("Error", f"Main folder '{folder_name}' not found on Google Drive!")
                return

            self.log_message(f"Found main folder: {folder_name}")

            # Find "db files" subfolder
            self.log_message("Looking for 'db files' subfolder...")
            self.db_files_folder_id = self.drive_manager.find_folder_by_name("db files", self.main_folder_id)
            if not self.db_files_folder_id:
                messagebox.showerror("Error", f"'db files' subfolder not found in '{folder_name}'!")
                return

            self.log_message("Found 'db files' subfolder")
            self.log_message("Google Drive folders setup successfully")
            self.status_var.set("Google Drive folders setup complete")
            self.save_config()

        except Exception as e:
            self.log_message(f"Error setting up folders: {e}", "ERROR")
            self.status_var.set("Setup failed")

    def browse_destination_folder(self):
        """Browse for destination folder."""
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.destination_folder_path.set(folder)
            self.save_config()

    def browse_txt_file(self):
        """Browse for txt file containing filenames."""
        file_path = filedialog.askopenfilename(
            title="Select File List",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            self.txt_file_path.set(file_path)
            self.save_config()

    def read_file_list(self):
        """Read filenames from txt file."""
        try:
            txt_path = self.txt_file_path.get().strip()
            if not txt_path or not os.path.exists(txt_path):
                raise FileNotFoundError("TXT file not found")

            with open(txt_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # Clean up filenames (remove whitespace and empty lines)
            filenames = []
            for line in lines:
                filename = line.strip()
                if filename:  # Skip empty lines
                    filenames.append(filename)

            self.log_message(f"Read {len(filenames)} filenames from TXT file")
            return filenames

        except Exception as e:
            self.log_message(f"Error reading file list: {e}", "ERROR")
            return []

    def scan_files(self):
        """Scan for files to download based on TXT file."""
        # Clear previous results
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        if not self.validate_inputs():
            return

        try:
            self.status_var.set("Scanning files on Google Drive...")

            # Read filenames from TXT file
            filenames = self.read_file_list()
            if not filenames:
                messagebox.showerror("Error", "No valid filenames found in TXT file")
                return

            dest_path = Path(self.destination_folder_path.get())

            # Search for files on Google Drive in the "db files" folder
            self.log_message(f"Searching for {len(filenames)} files in 'db files' folder...")
            found_files = self.drive_manager.search_files_by_names(self.db_files_folder_id, filenames)

            self.files_to_download = []
            found_count = 0

            for filename in filenames:
                dest_file = dest_path / filename

                if filename in found_files:
                    drive_file = found_files[filename]

                    if dest_file.exists():
                        status = "Already exists locally"
                        file_size = self.format_file_size(dest_file.stat().st_size)
                    else:
                        status = "Ready to download"
                        file_size = self.format_file_size(int(drive_file.get('size', 0)))
                        self.files_to_download.append({
                            'filename': filename,
                            'drive_file': drive_file,
                            'dest_path': dest_file,
                            'size': int(drive_file.get('size', 0))
                        })
                        found_count += 1
                else:
                    status = "Not found on Google Drive"
                    file_size = "N/A"

                # Add to treeview
                self.file_tree.insert('', 'end', text=filename, values=(status, file_size))

            self.log_message(f"Scan complete: {found_count} files ready to download out of {len(filenames)} requested")
            self.status_var.set(f"Scan complete: {found_count} files ready")

            # Enable download button if files found
            if self.files_to_download:
                self.download_button.config(state=tk.NORMAL)
            else:
                self.download_button.config(state=tk.DISABLED)

        except Exception as e:
            self.log_message(f"Error during scan: {e}", "ERROR")
            self.status_var.set("Scan failed")

    def format_file_size(self, size_bytes):
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"

    def validate_inputs(self):
        """Validate user inputs."""
        if not self.drive_manager:
            messagebox.showerror("Error", "Google Drive not authenticated")
            return False

        if not self.db_files_folder_id:
            messagebox.showerror("Error", "Please setup Google Drive folders first")
            return False

        if not self.destination_folder_path.get().strip():
            messagebox.showerror("Error", "Please select a destination folder")
            return False

        if not self.txt_file_path.get().strip():
            messagebox.showerror("Error", "Please select a TXT file with filenames")
            return False

        txt_path = Path(self.txt_file_path.get())
        if not txt_path.exists():
            messagebox.showerror("Error", "TXT file does not exist")
            return False

        return True

    def start_download(self):
        """Start downloading files."""
        if not hasattr(self, 'files_to_download') or not self.files_to_download:
            messagebox.showwarning("Warning", "No files to download. Please scan first.")
            return

        self.downloading = True
        self.download_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.scan_button.config(state=tk.DISABLED)

        # Run download in separate thread
        thread = threading.Thread(target=self._download_thread)
        thread.daemon = True
        thread.start()

    def stop_download(self):
        """Stop the download process."""
        self.downloading = False
        self.download_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.scan_button.config(state=tk.NORMAL)
        self.log_message("Download stopped by user")
        self.status_var.set("Download stopped")

    def _download_thread(self):
        """Thread function for downloading files."""
        try:
            self.total_files = len(self.files_to_download)
            self.completed_files = 0

            self.root.after(0, lambda: self.status_var.set("Starting download..."))
            self.root.after(0, lambda: self.log_message(f"Starting download of {self.total_files} files"))

            # Create destination folder if it doesn't exist
            dest_path = Path(self.destination_folder_path.get())
            dest_path.mkdir(parents=True, exist_ok=True)

            for i, file_info in enumerate(self.files_to_download):
                if not self.downloading:
                    break

                filename = file_info['filename']
                drive_file = file_info['drive_file']
                dest_path = file_info['dest_path']
                file_size = file_info['size']

                self.root.after(0, lambda name=filename: self.status_var.set(f"Downloading: {name}"))
                self.root.after(0, lambda name=filename: self.current_file_label.config(text=name))
                self.root.after(0, lambda: self.current_progress_var.set(0))

                # Update file status in treeview
                for item in self.file_tree.get_children():
                    if self.file_tree.item(item, 'text') == filename:
                        self.root.after(0, lambda item=item: self.file_tree.set(item, 'Status', 'Downloading...'))
                        break

                try:
                    # Download file from Google Drive with progress tracking
                    def progress_callback(progress, downloaded_bytes, total_bytes):
                        self.root.after(0, lambda p=progress: self.current_progress_var.set(p))
                        if total_bytes > 0:
                            size_mb = total_bytes / (1024 * 1024)
                            downloaded_mb = downloaded_bytes / (1024 * 1024)
                            self.root.after(0, lambda: self.current_file_label.config(
                                text=f"{filename} ({downloaded_mb:.1f}/{size_mb:.1f} MB)"))

                    self.drive_manager.download_file(drive_file['id'], dest_path, progress_callback)

                    self.completed_files += 1
                    overall_progress = (self.completed_files / self.total_files) * 100

                    self.root.after(0, lambda name=filename: self.log_message(f"Downloaded: {name}"))
                    self.root.after(0, lambda p=overall_progress: self.overall_progress_var.set(p))
                    self.root.after(0, lambda: self.overall_progress_label.config(
                        text=f"{self.completed_files}/{self.total_files} files"))

                    # Update file status in treeview
                    for item in self.file_tree.get_children():
                        if self.file_tree.item(item, 'text') == filename:
                            self.root.after(0, lambda item=item: self.file_tree.set(item, 'Status', 'Downloaded'))
                            break

                except Exception as e:
                    self.root.after(0, lambda name=filename, error=str(e):
                                  self.log_message(f"Failed to download {name}: {error}", "ERROR"))

                    # Update file status in treeview
                    for item in self.file_tree.get_children():
                        if self.file_tree.item(item, 'text') == filename:
                            self.root.after(0, lambda item=item: self.file_tree.set(item, 'Status', 'Failed'))
                            break

            if self.downloading:
                self.root.after(0, lambda: self.status_var.set("Download complete"))
                self.root.after(0, lambda: self.log_message(f"Download complete: {self.completed_files}/{self.total_files} files"))
                self.root.after(0, lambda: self.current_file_label.config(text="Complete"))

        except Exception as e:
            self.root.after(0, lambda: self.log_message(f"Download error: {e}", "ERROR"))
            self.root.after(0, lambda: self.status_var.set("Download failed"))

        finally:
            self.downloading = False
            self.root.after(0, lambda: self.download_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.scan_button.config(state=tk.NORMAL))


def main():
    """Main function to start the GUI."""
    root = tk.Tk()
    app = SimpleFileDownloaderGUI(root)

    # Handle window closing
    def on_closing():
        if hasattr(app, 'downloading') and app.downloading:
            app.stop_download()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()