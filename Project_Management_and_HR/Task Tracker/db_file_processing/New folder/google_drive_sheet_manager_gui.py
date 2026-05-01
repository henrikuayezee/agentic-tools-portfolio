"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import time
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from datetime import datetime
import logging
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import gspread
import io

# Configuration
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Google Sheet URL (replace with your actual sheet URL)
GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1WrcguGyeSdecRY5NnxJ3omKZUKxOXsTfhtWjc2l1BHk/edit"
GOOGLE_SHEET_ID = "1WrcguGyeSdecRY5NnxJ3omKZUKxOXsTfhtWjc2l1BHk"

# Root folder ID (embedded like other scripts)
ROOT_FOLDER_ID = "14KLX6y_EuAxnmOulBC_GMMl8MuHCf8Ei"

# Setup logging for GUI
class GUILogHandler(logging.Handler):
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget
    
    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, msg + '\n')
            self.text_widget.configure(state='disabled')
            self.text_widget.see(tk.END)
        self.text_widget.after(0, append)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# File handler - logs all messages to file
file_handler = logging.FileHandler('google_drive_sheet_manager_gui.log', encoding='utf-8')
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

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
            try:
                creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
            except Exception as e:
                logger.warning(f"Error loading existing token, will re-authenticate: {e}")
                os.remove(self.token_file)
                creds = None
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"Error refreshing token, will re-authenticate: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(f"Please download credentials.json from Google Cloud Console")
                
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('drive', 'v3', credentials=creds)
        logger.info("Google Drive authentication successful")
    
    def find_folder_by_name(self, folder_name, parent_id=None):
        """Find folder by name."""
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
        if parent_id:
            query += f" and '{parent_id}' in parents"
        
        results = self.service.files().list(q=query).execute()
        items = results.get('files', [])
        return items[0]['id'] if items else None
    
    def create_folder(self, folder_name, parent_id=None):
        """Create a new folder in Google Drive."""
        file_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        
        if parent_id:
            file_metadata['parents'] = [parent_id]
        
        folder = self.service.files().create(body=file_metadata, fields='id').execute()
        return folder.get('id')
    
    def find_or_create_folder(self, folder_name, parent_id=None):
        """Find existing folder or create new one."""
        folder_id = self.find_folder_by_name(folder_name, parent_id)
        if not folder_id:
            folder_id = self.create_folder(folder_name, parent_id)
        return folder_id
    
    def list_files_in_folder(self, folder_id, file_extension=None):
        """List all files in a folder."""
        query = f"'{folder_id}' in parents and trashed=false"
        if file_extension:
            query += f" and name contains '.{file_extension}'"
        
        results = self.service.files().list(q=query).execute()
        return results.get('files', [])
    
    def copy_file(self, file_id, dest_folder_id, new_name=None):
        """Copy a file to another folder."""
        body = {'parents': [dest_folder_id]}
        if new_name:
            body['name'] = new_name
        
        copied_file = self.service.files().copy(fileId=file_id, body=body).execute()
        return copied_file.get('id')
    
    def download_file(self, file_id, local_path):
        """Download file from Google Drive."""
        request = self.service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        while done is False:
            status, done = downloader.next_chunk()
        
        with open(local_path, 'wb') as f:
            f.write(fh.getvalue())
    
    def delete_file(self, file_id):
        """Delete a file from Google Drive."""
        self.service.files().delete(fileId=file_id).execute()
    
    def find_file_by_name(self, filename, folder_id):
        """Find a file by name in a specific folder."""
        files = self.list_files_in_folder(folder_id)
        for file in files:
            if file['name'] == filename:
                return file
        return None

class GoogleSheetManager:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.sheet_service = None
        self.gc = None
        self.authenticate()
    
    def authenticate(self):
        """Authenticate with Google Sheets API."""
        creds = None
        
        if os.path.exists(self.token_file):
            try:
                creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
            except Exception as e:
                logger.warning(f"Error loading existing token, will re-authenticate: {e}")
                os.remove(self.token_file)
                creds = None
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"Error refreshing token, will re-authenticate: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(f"Please download credentials.json from Google Cloud Console")
                
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.sheet_service = build('sheets', 'v4', credentials=creds)
        self.gc = gspread.authorize(creds)
        logger.info("Google Sheets authentication successful")
        return True
    
    def get_available_tabs(self):
        """Get list of available tabs in the Google Sheet."""
        try:
            sheet_metadata = self.sheet_service.spreadsheets().get(
                spreadsheetId=GOOGLE_SHEET_ID
            ).execute()
            
            sheets = sheet_metadata.get('sheets', [])
            tab_names = [sheet['properties']['title'] for sheet in sheets]
            return tab_names
            
        except Exception as e:
            logger.error(f"Error getting sheet tabs: {e}")
            return []
    
    def read_sheet_data(self, tab_name):
        """Read data from specified tab and return filename -> status mapping."""
        try:
            range_name = f"{tab_name}!A:Z"
            result = self.sheet_service.spreadsheets().values().get(
                spreadsheetId=GOOGLE_SHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            if not values:
                logger.warning(f"No data found in tab: {tab_name}")
                return {}
            
            headers = values[0] if values else []
            data_rows = values[1:] if len(values) > 1 else []
            
            # Find filename and status column indices
            filename_col = None
            status_col = None
            
            for i, header in enumerate(headers):
                header_lower = header.lower().strip()
                if 'filename' in header_lower or 'file' in header_lower:
                    filename_col = i
                elif 'status' in header_lower:
                    status_col = i
            
            if filename_col is None or status_col is None:
                logger.error(f"Could not find required columns in tab {tab_name}")
                logger.error(f"Headers found: {headers}")
                logger.error("Please ensure you have 'filename' and 'status' columns")
                return {}
            
            # Build data dictionary: filename -> status
            sheet_data = {}
            logger.info(f"Debug - Found {len(data_rows)} data rows in sheet")
            logger.info(f"Debug - Filename column index: {filename_col}, Status column index: {status_col}")
            
            for i, row in enumerate(data_rows):
                logger.info(f"Debug - Row {i+2}: {row}")  # +2 because headers are row 1
                
                if len(row) > max(filename_col, status_col):
                    filename = row[filename_col].strip() if row[filename_col] else ""
                    status = row[status_col].strip().lower() if len(row) > status_col and row[status_col] else ""
                    
                    logger.info(f"Debug - Extracted: filename='{filename}', status='{status}'")
                    
                    if filename:  # Only process rows with filenames
                        sheet_data[filename] = status
                    else:
                        logger.warning(f"Debug - Skipping row {i+2} due to empty filename")
                else:
                    logger.warning(f"Debug - Row {i+2} has insufficient columns: {len(row)} columns, need {max(filename_col, status_col)+1}")
            
            logger.info(f"Read {len(sheet_data)} entries from sheet tab: {tab_name}")
            return sheet_data
            
        except Exception as e:
            logger.error(f"Error reading sheet data from tab {tab_name}: {e}")
            return {}

class DriveSheetManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Drive Sheet Manager")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')
        
        # Manager instances
        self.drive_manager = None
        self.sheet_manager = None
        self.root_folder_id = None
        self.db_files_folder_id = None
        self.videos_folder_id = None
        self.valid_folder_id = None
        self.local_valid_path = None
        self.tab_name = None
        self.previous_sheet_data = {}
        self.check_interval = 10
        self.monitoring = False
        self.monitor_thread = None
        
        self.setup_gui()
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging to display in GUI."""
        gui_handler = GUILogHandler(self.log_text)
        gui_handler.setLevel(logging.INFO)
        gui_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        gui_handler.setFormatter(gui_formatter)
        logger.addHandler(gui_handler)
    
    def setup_gui(self):
        """Setup the GUI layout."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(7, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Google Drive Sheet Manager", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Configuration section
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # Folder name input
        ttk.Label(config_frame, text="Working Folder:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.folder_var = tk.StringVar()
        self.folder_entry = ttk.Entry(config_frame, textvariable=self.folder_var, width=30)
        self.folder_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        # Local directory input
        ttk.Label(config_frame, text="Local Directory:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        self.local_var = tk.StringVar()
        self.local_entry = ttk.Entry(config_frame, textvariable=self.local_var, width=30)
        self.local_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 10), pady=(10, 0))
        browse_btn = ttk.Button(config_frame, text="Browse", command=self.browse_directory)
        browse_btn.grid(row=1, column=2, pady=(10, 0))
        
        # Sheet tab selection
        ttk.Label(config_frame, text="Sheet Tab:").grid(row=2, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        self.tab_var = tk.StringVar()
        self.tab_combo = ttk.Combobox(config_frame, textvariable=self.tab_var, width=27, state="readonly")
        self.tab_combo.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(0, 10), pady=(10, 0))
        refresh_btn = ttk.Button(config_frame, text="Refresh", command=self.refresh_tabs)
        refresh_btn.grid(row=2, column=2, pady=(10, 0))
        
        # Status section
        status_frame = ttk.LabelFrame(main_frame, text="Status", padding="10")
        status_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        status_frame.columnconfigure(1, weight=1)
        
        self.status_var = tk.StringVar(value="Ready to connect...")
        ttk.Label(status_frame, text="Status:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var, foreground="blue")
        self.status_label.grid(row=0, column=1, sticky=tk.W)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, pady=(0, 10))
        
        self.setup_btn = ttk.Button(button_frame, text="Setup & Connect", command=self.setup_connection)
        self.setup_btn.grid(row=0, column=0, padx=(0, 10))
        
        self.start_btn = ttk.Button(button_frame, text="Start Monitoring", command=self.start_monitoring, state="disabled")
        self.start_btn.grid(row=0, column=1, padx=(0, 10))
        
        self.stop_btn = ttk.Button(button_frame, text="Stop Monitoring", command=self.stop_monitoring, state="disabled")
        self.stop_btn.grid(row=0, column=2)
        
        # Log display
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="10")
        log_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state='disabled')
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    def browse_directory(self):
        """Browse for local directory."""
        directory = filedialog.askdirectory(title="Select Local Download Directory")
        if directory:
            self.local_var.set(directory)
    
    def refresh_tabs(self):
        """Refresh available sheet tabs."""
        if not self.sheet_manager:
            messagebox.showwarning("Warning", "Please setup connection first!")
            return
        
        try:
            tabs = self.sheet_manager.get_available_tabs()
            self.tab_combo['values'] = tabs
            if tabs:
                self.tab_combo.set(tabs[0])
            logger.info(f"Found {len(tabs)} sheet tabs")
        except Exception as e:
            logger.error(f"Error refreshing tabs: {e}")
            messagebox.showerror("Error", f"Failed to refresh tabs: {e}")
    
    def setup_connection(self):
        """Setup connection to Google Drive and Sheets."""
        if not self.folder_var.get().strip():
            messagebox.showwarning("Warning", "Please enter a working folder name!")
            return
        
        if not self.local_var.get().strip():
            messagebox.showwarning("Warning", "Please select a local directory!")
            return
        
        try:
            self.status_var.set("Connecting to Google APIs...")
            self.root.update()
            
            # Initialize managers
            self.sheet_manager = GoogleSheetManager()
            self.drive_manager = GoogleDriveManager()
            
            # Setup folder structure
            folder_name = self.folder_var.get().strip()
            self.root_folder_id = self.drive_manager.find_or_create_folder(folder_name, ROOT_FOLDER_ID)
            self.db_files_folder_id = self.drive_manager.find_or_create_folder("db files", self.root_folder_id)
            self.videos_folder_id = self.drive_manager.find_or_create_folder("videos", self.root_folder_id)
            self.valid_folder_id = self.drive_manager.find_or_create_folder("valid", self.root_folder_id)
            
            # Setup local directory
            local_path_obj = Path(self.local_var.get().strip())
            local_path_obj.mkdir(parents=True, exist_ok=True)
            self.local_valid_path = local_path_obj / "valid"
            self.local_valid_path.mkdir(exist_ok=True)
            
            # Refresh tabs
            self.refresh_tabs()
            
            self.status_var.set("Connected successfully!")
            self.start_btn.config(state="normal")
            logger.info("Setup completed successfully")
            
        except Exception as e:
            self.status_var.set("Connection failed!")
            logger.error(f"Setup error: {e}")
            messagebox.showerror("Error", f"Setup failed: {e}")
    
    def start_monitoring(self):
        """Start monitoring the Google Sheet."""
        if not self.tab_var.get():
            messagebox.showwarning("Warning", "Please select a sheet tab!")
            return
        
        self.tab_name = self.tab_var.get()
        self.monitoring = True
        
        # Update UI
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.setup_btn.config(state="disabled")
        self.status_var.set(f"Monitoring '{self.tab_name}' (every {self.check_interval}s)")
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info(f"Started monitoring sheet tab: {self.tab_name}")
    
    def stop_monitoring(self):
        """Stop monitoring the Google Sheet."""
        self.monitoring = False
        
        # Update UI
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.setup_btn.config(state="normal")
        self.status_var.set("Monitoring stopped")
        
        logger.info("Monitoring stopped by user")
    
    def monitor_loop(self):
        """Main monitoring loop running in separate thread."""
        # Initial load
        initial_data = self.sheet_manager.read_sheet_data(self.tab_name)
        logger.info(f"Initial load: {len(initial_data)} files in sheet")
        
        # Process any files already marked as 'valid' on startup
        valid_count = 0
        for filename, status in initial_data.items():
            if status == 'valid':
                logger.info(f"Processing existing valid file on startup: {filename}")
                self.process_file_status(filename, 'valid', '')
                valid_count += 1
        
        if valid_count > 0:
            logger.info(f"Processed {valid_count} files already marked as 'valid' on startup")
        else:
            logger.info("No files marked as 'valid' found on startup")
        
        # Set initial data as previous state for change detection
        self.previous_sheet_data = initial_data
        
        while self.monitoring:
            try:
                time.sleep(self.check_interval)
                if not self.monitoring:
                    break
                
                current_data = self.sheet_manager.read_sheet_data(self.tab_name)
                
                if not current_data:
                    logger.warning("No data received from sheet, skipping this check")
                    continue
                
                # Check for changes
                for filename, current_status in current_data.items():
                    old_status = self.previous_sheet_data.get(filename, '')
                    
                    if current_status != old_status:
                        self.process_file_status(filename, current_status, old_status)
                
                # Update previous state
                self.previous_sheet_data = current_data
                
            except Exception as e:
                logger.error(f"Error monitoring sheet changes: {e}")
    
    def process_file_status(self, filename, status, old_status):
        """Process a file based on its status."""
        try:
            logger.info(f"Processing {filename}: '{old_status}' -> '{status}'")
            
            # Debug: Show folder IDs
            logger.info(f"Debug - db_files_folder_id: {self.db_files_folder_id}")
            logger.info(f"Debug - valid_folder_id: {self.valid_folder_id}")
            
            # Find the source file in db files folder
            logger.info(f"Searching for {filename} in db files folder...")
            source_file = self.drive_manager.find_file_by_name(filename, self.db_files_folder_id)
            
            if not source_file:
                logger.error(f"Source file not found in db files folder: {filename}")
                # Debug: List all files in db files folder
                try:
                    all_files = self.drive_manager.list_files_in_folder(self.db_files_folder_id)
                    logger.info(f"Files in db files folder: {[f['name'] for f in all_files]}")
                except Exception as e:
                    logger.error(f"Error listing db files folder: {e}")
                return
            
            logger.info(f"Found source file: {source_file['name']} (ID: {source_file['id']})")
            
            local_file_path = self.local_valid_path / filename
            
            if status == 'valid':
                try:
                    # Copy to valid folder on Drive
                    logger.info(f"Checking if {filename} already exists in valid folder...")
                    valid_file = self.drive_manager.find_file_by_name(filename, self.valid_folder_id)
                    if not valid_file:
                        logger.info(f"Copying {filename} to valid folder...")
                        copied_file_id = self.drive_manager.copy_file(source_file['id'], self.valid_folder_id)
                        logger.info(f"[OK] Copied {filename} to valid folder on Drive (New ID: {copied_file_id})")
                    else:
                        logger.info(f"[SKIP] {filename} already exists in valid folder on Drive (ID: {valid_file['id']})")
                    
                    # Download to local valid folder
                    logger.info(f"Checking local path: {local_file_path}")
                    if not local_file_path.exists():
                        logger.info(f"Downloading {filename} to local folder...")
                        self.drive_manager.download_file(source_file['id'], local_file_path)
                        logger.info(f"[DOWNLOAD] Downloaded {filename} to local valid folder")
                    else:
                        logger.info(f"[SKIP] {filename} already exists in local valid folder")
                        
                except Exception as copy_error:
                    logger.error(f"[ERROR] Failed to process {filename} as valid: {copy_error}")
                    import traceback
                    logger.error(f"Full traceback: {traceback.format_exc()}")
            
            elif old_status == 'valid' and status != 'valid':
                try:
                    # Remove from valid folder on Drive
                    valid_file = self.drive_manager.find_file_by_name(filename, self.valid_folder_id)
                    if valid_file:
                        self.drive_manager.delete_file(valid_file['id'])
                        logger.info(f"[DELETE] Removed {filename} from valid folder on Drive")
                    else:
                        logger.info(f"[SKIP] {filename} not found in valid folder on Drive")
                    
                    # Remove from local valid folder
                    if local_file_path.exists():
                        local_file_path.unlink()
                        logger.info(f"[DELETE] Removed {filename} from local valid folder")
                    else:
                        logger.info(f"[SKIP] {filename} not found in local valid folder")
                        
                except Exception as delete_error:
                    logger.error(f"[ERROR] Failed to remove {filename}: {delete_error}")
            
        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")

def main():
    """Main function to run the GUI application."""
    root = tk.Tk()
    app = DriveSheetManagerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()