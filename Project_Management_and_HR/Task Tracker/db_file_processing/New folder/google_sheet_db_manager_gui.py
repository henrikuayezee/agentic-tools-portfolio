"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import shutil
import time
import json
from pathlib import Path
from datetime import datetime
import logging
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import gspread

# Configuration
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Google Sheet URL (replace with your actual sheet URL)
GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1WrcguGyeSdecRY5NnxJ3omKZUKxOXsTfhtWjc2l1BHk/edit"
GOOGLE_SHEET_ID = "1WrcguGyeSdecRY5NnxJ3omKZUKxOXsTfhtWjc2l1BHk"

class GoogleSheetManager:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.sheet_service = None
        self.gc = None
    
    def authenticate(self):
        """Authenticate with Google Sheets API."""
        creds = None
        
        # Remove old token file to force re-authentication with new scopes
        if os.path.exists(self.token_file):
            try:
                creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
            except Exception as e:
                logging.warning(f"Error loading existing token, will re-authenticate: {e}")
                os.remove(self.token_file)
                creds = None
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logging.warning(f"Error refreshing token, will re-authenticate: {e}")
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
        logging.info("Google Sheets authentication successful")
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
            logging.error(f"Error getting sheet tabs: {e}")
            return []
    
    def read_sheet_data(self, tab_name):
        """Read data from specified tab."""
        try:
            range_name = f"{tab_name}!A:Z"
            result = self.sheet_service.spreadsheets().values().get(
                spreadsheetId=GOOGLE_SHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            if not values:
                logging.warning(f"No data found in tab: {tab_name}")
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
                raise ValueError("Could not find required columns. Please ensure you have 'filename' and 'status' columns")
            
            # Build data dictionary: filename -> status
            sheet_data = {}
            for row in data_rows:
                if len(row) > max(filename_col, status_col):
                    filename = row[filename_col].strip() if row[filename_col] else ""
                    status = row[status_col].strip().lower() if len(row) > status_col and row[status_col] else ""
                    
                    if filename:
                        sheet_data[filename] = status
            
            logging.info(f"Read {len(sheet_data)} entries from sheet tab: {tab_name}")
            return sheet_data
            
        except Exception as e:
            logging.error(f"Error reading sheet data from tab {tab_name}: {e}")
            raise

class DBFileManager:
    def __init__(self, base_directory, local_download_path):
        self.base_directory = Path(base_directory).resolve()
        self.local_download_path = Path(local_download_path).resolve()
        self.db_files_folder = self.base_directory / "db files"
        self.valid_folder = self.base_directory / "valid"
        self.previous_state = {}
        
        # Create directories if they don't exist
        self.base_directory.mkdir(parents=True, exist_ok=True)
        self.db_files_folder.mkdir(parents=True, exist_ok=True)
        self.valid_folder.mkdir(parents=True, exist_ok=True)
        self.local_download_path.mkdir(parents=True, exist_ok=True)
        
        logging.info(f"DB File Manager initialized")
        logging.info(f"Base directory: {self.base_directory}")
        logging.info(f"DB files folder: {self.db_files_folder}")
        logging.info(f"Valid folder: {self.valid_folder}")
        logging.info(f"Local download path: {self.local_download_path}")
    
    def get_current_valid_files(self):
        """Get list of files currently in the valid folder."""
        try:
            valid_files = set()
            if self.valid_folder.exists():
                for file_path in self.valid_folder.glob("*.db"):
                    valid_files.add(file_path.name)
            return valid_files
        except Exception as e:
            logging.error(f"Error getting current valid files: {e}")
            return set()
    
    def copy_to_valid_folder(self, filename):
        """Copy DB file from db files folder to valid folder."""
        try:
            source_path = self.db_files_folder / filename
            dest_path = self.valid_folder / filename
            
            if not source_path.exists():
                logging.error(f"Source file not found: {source_path}")
                return False
            
            shutil.copy2(source_path, dest_path)
            logging.info(f"✅ Copied {filename} to valid folder")
            return True
            
        except Exception as e:
            logging.error(f"Error copying {filename} to valid folder: {e}")
            return False
    
    def download_to_local(self, filename):
        """Download file from valid folder to local folder."""
        try:
            source_path = self.valid_folder / filename
            dest_path = self.local_download_path / filename
            
            if not source_path.exists():
                logging.error(f"Valid file not found for download: {source_path}")
                return False
            
            shutil.copy2(source_path, dest_path)
            logging.info(f"📥 Downloaded {filename} to local folder")
            return True
            
        except Exception as e:
            logging.error(f"Error downloading {filename} to local folder: {e}")
            return False
    
    def remove_from_valid_folder(self, filename):
        """Remove file from valid folder."""
        try:
            file_path = self.valid_folder / filename
            if file_path.exists():
                file_path.unlink()
                logging.info(f"🗑️ Removed {filename} from valid folder")
                return True
            else:
                logging.warning(f"File not found in valid folder: {filename}")
                return False
                
        except Exception as e:
            logging.error(f"Error removing {filename} from valid folder: {e}")
            return False
    
    def remove_from_local_folder(self, filename):
        """Remove file from local folder."""
        try:
            file_path = self.local_download_path / filename
            if file_path.exists():
                file_path.unlink()
                logging.info(f"🗑️ Removed {filename} from local folder")
                return True
            else:
                logging.warning(f"File not found in local folder: {filename}")
                return False
                
        except Exception as e:
            logging.error(f"Error removing {filename} from local folder: {e}")
            return False
    
    def process_status_change(self, filename, new_status, old_status):
        """Process a status change for a file."""
        try:
            logging.info(f"Processing status change for {filename}: '{old_status}' -> '{new_status}'")
            
            if new_status == 'valid':
                if old_status != 'valid':
                    if self.copy_to_valid_folder(filename):
                        self.download_to_local(filename)
                        return "✅ File processed successfully"
                    else:
                        return "❌ Failed to copy file"
            
            elif old_status == 'valid' and new_status != 'valid':
                removed_valid = self.remove_from_valid_folder(filename)
                removed_local = self.remove_from_local_folder(filename)
                if removed_valid or removed_local:
                    return "🗑️ File removed successfully"
                else:
                    return "⚠️ File was already removed"
            
            return "ℹ️ No action needed"
            
        except Exception as e:
            logging.error(f"Error processing status change for {filename}: {e}")
            return f"❌ Error: {str(e)}"

class GoogleSheetDBManagerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Google Sheet DB Manager")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Set up logging
        self.setup_logging()
        
        # Variables
        self.sheet_manager = None
        self.file_manager = None
        self.selected_tab = None
        self.local_path = None
        self.monitoring = False
        self.monitor_thread = None
        self.previous_sheet_data = {}
        
        # Create GUI
        self.create_widgets()
        self.center_window()
        
        # Start with setup tab
        self.notebook.select(0)
    
    def setup_logging(self):
        """Setup logging to capture to GUI."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('google_sheet_db_manager_gui.log', encoding='utf-8'),
            ]
        )
    
    def center_window(self):
        """Center the window on screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Create the main GUI widgets."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Setup Tab
        self.setup_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.setup_frame, text="Setup")
        self.create_setup_tab()
        
        # Monitoring Tab
        self.monitor_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.monitor_frame, text="Monitoring")
        self.create_monitor_tab()
        
        # Logs Tab
        self.logs_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.logs_frame, text="Logs")
        self.create_logs_tab()
    
    def create_setup_tab(self):
        """Create the setup configuration tab."""
        # Title
        title_label = ttk.Label(self.setup_frame, text="Google Sheet DB Manager Setup", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # Connection Status
        self.connection_frame = ttk.LabelFrame(self.setup_frame, text="Connection Status", padding=15)
        self.connection_frame.pack(fill="x", padx=20, pady=10)
        
        self.connection_status = ttk.Label(self.connection_frame, text="Not Connected", foreground="red")
        self.connection_status.pack()
        
        self.connect_btn = ttk.Button(self.connection_frame, text="Connect to Google Sheets", command=self.connect_to_google)
        self.connect_btn.pack(pady=10)
        
        # Sheet Selection
        self.sheet_frame = ttk.LabelFrame(self.setup_frame, text="Sheet Configuration", padding=15)
        self.sheet_frame.pack(fill="x", padx=20, pady=10)
        
        ttk.Label(self.sheet_frame, text="Select Sheet Tab:").pack(anchor="w")
        self.tab_var = tk.StringVar()
        self.tab_combo = ttk.Combobox(self.sheet_frame, textvariable=self.tab_var, state="readonly", width=40)
        self.tab_combo.pack(pady=5, fill="x")
        self.tab_combo.bind("<<ComboboxSelected>>", self.on_tab_selected)
        
        # Local Path Selection
        self.path_frame = ttk.LabelFrame(self.setup_frame, text="Local Download Path", padding=15)
        self.path_frame.pack(fill="x", padx=20, pady=10)
        
        path_inner_frame = ttk.Frame(self.path_frame)
        path_inner_frame.pack(fill="x")
        
        self.path_var = tk.StringVar()
        self.path_entry = ttk.Entry(path_inner_frame, textvariable=self.path_var, width=50)
        self.path_entry.pack(side="left", fill="x", expand=True)
        
        self.browse_btn = ttk.Button(path_inner_frame, text="Browse", command=self.browse_folder)
        self.browse_btn.pack(side="right", padx=(10, 0))
        
        # Start Monitoring Button
        self.start_frame = ttk.Frame(self.setup_frame)
        self.start_frame.pack(pady=30)
        
        self.start_btn = ttk.Button(self.start_frame, text="Start Monitoring", command=self.start_monitoring, state="disabled")
        self.start_btn.pack()
        
        # Disable sheet and path frames initially
        self.set_frame_state(self.sheet_frame, "disabled")
        self.set_frame_state(self.path_frame, "disabled")
    
    def create_monitor_tab(self):
        """Create the monitoring tab."""
        # Title and Status
        monitor_title = ttk.Label(self.monitor_frame, text="Monitoring Dashboard", font=("Arial", 16, "bold"))
        monitor_title.pack(pady=20)
        
        # Status Frame
        self.status_frame = ttk.LabelFrame(self.monitor_frame, text="Status", padding=15)
        self.status_frame.pack(fill="x", padx=20, pady=10)
        
        status_grid = ttk.Frame(self.status_frame)
        status_grid.pack(fill="x")
        
        ttk.Label(status_grid, text="Monitoring Status:").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.monitor_status_label = ttk.Label(status_grid, text="Stopped", foreground="red")
        self.monitor_status_label.grid(row=0, column=1, sticky="w")
        
        ttk.Label(status_grid, text="Selected Tab:").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.selected_tab_label = ttk.Label(status_grid, text="None")
        self.selected_tab_label.grid(row=1, column=1, sticky="w", pady=5)
        
        ttk.Label(status_grid, text="Local Path:").grid(row=2, column=0, sticky="w", padx=(0, 10))
        self.local_path_label = ttk.Label(status_grid, text="None")
        self.local_path_label.grid(row=2, column=1, sticky="w")
        
        # Control Frame
        self.control_frame = ttk.LabelFrame(self.monitor_frame, text="Controls", padding=15)
        self.control_frame.pack(fill="x", padx=20, pady=10)
        
        control_buttons = ttk.Frame(self.control_frame)
        control_buttons.pack()
        
        self.stop_btn = ttk.Button(control_buttons, text="Stop Monitoring", command=self.stop_monitoring, state="disabled")
        self.stop_btn.pack(side="left", padx=5)
        
        self.refresh_btn = ttk.Button(control_buttons, text="Check Now", command=self.manual_check, state="disabled")
        self.refresh_btn.pack(side="left", padx=5)
        
        # Activity Frame
        self.activity_frame = ttk.LabelFrame(self.monitor_frame, text="Recent Activity", padding=15)
        self.activity_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Activity Text Widget with Scrollbar
        activity_container = ttk.Frame(self.activity_frame)
        activity_container.pack(fill="both", expand=True)
        
        self.activity_text = scrolledtext.ScrolledText(activity_container, height=15, wrap="word")
        self.activity_text.pack(fill="both", expand=True)
        
        # Add initial message
        self.add_activity("Welcome to Google Sheet DB Manager!\nUse the Setup tab to configure and start monitoring.")
    
    def create_logs_tab(self):
        """Create the logs tab."""
        logs_title = ttk.Label(self.logs_frame, text="Application Logs", font=("Arial", 16, "bold"))
        logs_title.pack(pady=20)
        
        # Logs Text Widget
        logs_container = ttk.Frame(self.logs_frame)
        logs_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.logs_text = scrolledtext.ScrolledText(logs_container, height=25, wrap="word")
        self.logs_text.pack(fill="both", expand=True)
        
        # Log Controls
        log_controls = ttk.Frame(self.logs_frame)
        log_controls.pack(pady=10)
        
        ttk.Button(log_controls, text="Refresh Logs", command=self.refresh_logs).pack(side="left", padx=5)
        ttk.Button(log_controls, text="Clear Logs", command=self.clear_logs).pack(side="left", padx=5)
        
        # Load initial logs
        self.refresh_logs()
    
    def set_frame_state(self, frame, state):
        """Enable or disable all widgets in a frame."""
        for child in frame.winfo_children():
            if hasattr(child, 'configure'):
                if isinstance(child, (ttk.Combobox, ttk.Entry, ttk.Button)):
                    child.configure(state=state)
            if hasattr(child, 'winfo_children'):
                self.set_frame_state(child, state)
    
    def connect_to_google(self):
        """Connect to Google Sheets."""
        try:
            self.add_activity("Connecting to Google Sheets...")
            self.connect_btn.configure(state="disabled", text="Connecting...")
            
            # Check if credentials file exists
            if not os.path.exists('credentials.json'):
                messagebox.showerror("Error", "credentials.json file not found!\n\nPlease download it from Google Cloud Console and place it in the same folder as this application.")
                self.connect_btn.configure(state="normal", text="Connect to Google Sheets")
                return
            
            # Initialize and authenticate
            self.sheet_manager = GoogleSheetManager()
            if self.sheet_manager.authenticate():
                self.connection_status.configure(text="Connected ✓", foreground="green")
                self.connect_btn.configure(text="Connected ✓", state="disabled")
                
                # Load available tabs
                tabs = self.sheet_manager.get_available_tabs()
                if tabs:
                    self.tab_combo['values'] = tabs
                    self.set_frame_state(self.sheet_frame, "normal")
                    self.set_frame_state(self.path_frame, "normal")
                    self.add_activity(f"Successfully connected! Found {len(tabs)} sheet tabs.")
                else:
                    self.add_activity("Connected, but no sheet tabs found.")
                    messagebox.showwarning("Warning", "Connected successfully, but no sheet tabs were found.")
            
        except Exception as e:
            error_msg = f"Connection failed: {str(e)}"
            self.add_activity(error_msg)
            messagebox.showerror("Connection Error", error_msg)
            self.connect_btn.configure(state="normal", text="Connect to Google Sheets")
    
    def on_tab_selected(self, event=None):
        """Handle tab selection."""
        self.selected_tab = self.tab_var.get()
        if self.selected_tab:
            self.add_activity(f"Selected sheet tab: {self.selected_tab}")
            self.check_ready_to_start()
    
    def browse_folder(self):
        """Browse for local download folder."""
        folder = filedialog.askdirectory(title="Select Local Download Folder")
        if folder:
            self.path_var.set(folder)
            self.local_path = folder
            self.add_activity(f"Set local download path: {folder}")
            self.check_ready_to_start()
    
    def check_ready_to_start(self):
        """Check if all requirements are met to start monitoring."""
        if self.sheet_manager and self.selected_tab and self.local_path:
            self.start_btn.configure(state="normal")
        else:
            self.start_btn.configure(state="disabled")
    
    def start_monitoring(self):
        """Start the monitoring process."""
        try:
            self.add_activity("Initializing monitoring...")
            
            # Initialize file manager
            self.file_manager = DBFileManager(self.selected_tab, self.local_path)
            
            # Get initial state
            self.previous_sheet_data = self.sheet_manager.read_sheet_data(self.selected_tab)
            
            # Update UI
            self.monitoring = True
            self.start_btn.configure(state="disabled")
            self.monitor_status_label.configure(text="Running", foreground="green")
            self.selected_tab_label.configure(text=self.selected_tab)
            self.local_path_label.configure(text=self.local_path)
            self.stop_btn.configure(state="normal")
            self.refresh_btn.configure(state="normal")
            
            # Switch to monitoring tab
            self.notebook.select(1)
            
            # Start monitoring thread
            self.monitor_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            self.monitor_thread.start()
            
            self.add_activity(f"Monitoring started! Watching '{self.selected_tab}' tab every 10 seconds.")
            
        except Exception as e:
            error_msg = f"Failed to start monitoring: {str(e)}"
            self.add_activity(error_msg)
            messagebox.showerror("Error", error_msg)
    
    def stop_monitoring(self):
        """Stop the monitoring process."""
        self.monitoring = False
        self.monitor_status_label.configure(text="Stopped", foreground="red")
        self.stop_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self.start_btn.configure(state="normal")
        self.add_activity("Monitoring stopped.")
    
    def manual_check(self):
        """Manually check for changes."""
        if self.sheet_manager and self.file_manager and self.selected_tab:
            self.add_activity("Performing manual check...")
            self.check_for_changes()
    
    def monitoring_loop(self):
        """Main monitoring loop."""
        while self.monitoring:
            try:
                self.check_for_changes()
                time.sleep(10)  # Check every 10 seconds
            except Exception as e:
                logging.error(f"Error in monitoring loop: {e}")
                self.add_activity(f"Error in monitoring: {str(e)}")
                time.sleep(10)
    
    def check_for_changes(self):
        """Check for changes in the Google Sheet."""
        try:
            current_sheet_data = self.sheet_manager.read_sheet_data(self.selected_tab)
            
            if not current_sheet_data:
                logging.warning("No data received from sheet")
                return
            
            # Compare with previous state
            all_filenames = set(self.previous_sheet_data.keys()) | set(current_sheet_data.keys())
            
            changes_found = False
            for filename in all_filenames:
                old_status = self.previous_sheet_data.get(filename, "")
                new_status = current_sheet_data.get(filename, "")
                
                if old_status != new_status:
                    changes_found = True
                    result = self.file_manager.process_status_change(filename, new_status, old_status)
                    self.add_activity(f"{filename}: '{old_status}' → '{new_status}' - {result}")
            
            if not changes_found:
                # Only log to activity every minute to avoid spam
                current_time = datetime.now()
                if not hasattr(self, '_last_no_change_log') or (current_time - self._last_no_change_log).seconds >= 60:
                    self.add_activity("No changes detected - monitoring continues...")
                    self._last_no_change_log = current_time
            
            # Update previous state
            self.previous_sheet_data = current_sheet_data
            
        except Exception as e:
            logging.error(f"Error checking for changes: {e}")
            self.add_activity(f"Error checking changes: {str(e)}")
    
    def add_activity(self, message):
        """Add a message to the activity log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"
        
        # Update activity text in thread-safe way
        self.root.after(0, lambda: self._update_activity_text(formatted_message))
    
    def _update_activity_text(self, message):
        """Update activity text widget."""
        self.activity_text.insert(tk.END, message)
        self.activity_text.see(tk.END)
        
        # Keep only last 1000 lines
        lines = int(self.activity_text.index('end-1c').split('.')[0])
        if lines > 1000:
            self.activity_text.delete('1.0', f'{lines-1000}.0')
    
    def refresh_logs(self):
        """Refresh the logs display."""
        try:
            if os.path.exists('google_sheet_db_manager_gui.log'):
                with open('google_sheet_db_manager_gui.log', 'r', encoding='utf-8') as f:
                    logs = f.read()
                    self.logs_text.delete('1.0', tk.END)
                    self.logs_text.insert('1.0', logs)
                    self.logs_text.see(tk.END)
        except Exception as e:
            self.logs_text.delete('1.0', tk.END)
            self.logs_text.insert('1.0', f"Error reading log file: {str(e)}")
    
    def clear_logs(self):
        """Clear the logs display."""
        self.logs_text.delete('1.0', tk.END)
    
    def run(self):
        """Start the GUI application."""
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            self.root.mainloop()
        except KeyboardInterrupt:
            self.on_closing()
    
    def on_closing(self):
        """Handle application closing."""
        if self.monitoring:
            if messagebox.askyesno("Confirm Exit", "Monitoring is still running. Do you want to stop and exit?"):
                self.stop_monitoring()
                time.sleep(1)  # Give time for threads to stop
                self.root.destroy()
        else:
            self.root.destroy()

def main():
    """Main function to run the GUI application."""
    try:
        # Check if credentials file exists
        if not os.path.exists('credentials.json'):
            root = tk.Tk()
            root.withdraw()  # Hide root window
            messagebox.showerror("Missing Credentials", 
                               "credentials.json file not found!\n\n"
                               "Please download it from Google Cloud Console and "
                               "place it in the same folder as this application.")
            return
        
        app = GoogleSheetDBManagerGUI()
        app.run()
        
    except Exception as e:
        logging.error(f"Error in main: {e}")
        if 'app' not in locals():
            messagebox.showerror("Error", f"Failed to start application: {str(e)}")

if __name__ == "__main__":
    main()