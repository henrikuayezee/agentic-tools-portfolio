"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import json
import time
import threading
from pathlib import Path
from datetime import datetime
import logging
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseDownload
import io
from tqdm import tqdm

# Configuration
SCOPES = ['https://www.googleapis.com/auth/drive']
CHECK_INTERVAL = 30  # seconds

# File extensions for different types
VIDEO_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm']
DB_EXTENSIONS = ['.db', '.sqlite', '.sqlite3', '.sql']

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_downloader.log', encoding='utf-8'),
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
    
    def list_files_in_folder(self, folder_id, extensions=None):
        """List files in a folder with optional extension filtering - with pagination support."""
        query = f"'{folder_id}' in parents and trashed=false"
        
        all_files = []
        page_token = None
        
        # Keep fetching pages until no more pages exist
        while True:
            try:
                # Prepare request parameters
                request_params = {
                    'q': query,
                    'pageSize': 1000,  # Maximum allowed by Google Drive API
                    'fields': 'nextPageToken, files(id, name, size, mimeType, modifiedTime)'
                }
                
                # Add page token for subsequent pages
                if page_token:
                    request_params['pageToken'] = page_token
                
                # Execute the request
                results = self.service.files().list(**request_params).execute()
                
                # Get files from current page
                files = results.get('files', [])
                all_files.extend(files)
                
                # Check if there are more pages
                page_token = results.get('nextPageToken')
                if not page_token:
                    break
                    
                logging.info(f"Fetched {len(files)} files from current page, total so far: {len(all_files)}")
                
            except Exception as e:
                logging.error(f"Error fetching files from folder: {e}")
                break
        
        logging.info(f"Total files found in folder: {len(all_files)}")
        
        # Filter by extensions if specified
        if extensions:
            filtered_files = [f for f in all_files if any(f['name'].lower().endswith(ext.lower()) for ext in extensions)]
            logging.info(f"Files after extension filtering: {len(filtered_files)} (from {len(all_files)} total)")
            return filtered_files
        
        return all_files
    
    def get_file_size(self, file_id):
        """Get file size from Google Drive."""
        try:
            file_metadata = self.service.files().get(fileId=file_id, fields='size').execute()
            return int(file_metadata.get('size', 0))
        except:
            return 0
    
    def download_file(self, file_id, local_path, progress_callback=None):
        """Download file from Google Drive with progress callback."""
        # Get file size for accurate progress
        file_size = self.get_file_size(file_id)
        
        request = self.service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        downloaded_bytes = 0
        
        while done is False:
            status, done = downloader.next_chunk()
            if status and progress_callback:
                # Calculate progress based on actual bytes
                if file_size > 0:
                    downloaded_bytes = int(status.progress() * file_size)
                    progress_percent = int(status.progress() * 100)
                else:
                    progress_percent = int(status.progress() * 100) if status.progress() else 0
                
                progress_callback(progress_percent, downloaded_bytes, file_size)
        
        with open(local_path, 'wb') as f:
            f.write(fh.getvalue())
        
        logging.info(f"Downloaded: {local_path}")

class VideoDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Google Drive Video & DB Downloader")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Variables
        self.drive_manager = None
        self.main_folder_name = tk.StringVar()
        self.local_folder_path = tk.StringVar()
        self.download_type = tk.StringVar(value="both")  # videos, db_files, both
        
        # Folder IDs
        self.videos_folder_id = None
        self.db_files_folder_id = None
        self.main_folder_id = None
        
        # Monitoring
        self.monitoring = False
        self.monitor_thread = None
        self.downloaded_files = {'videos': set(), 'db_files': set()}
        self.config_file = 'downloader_config.json'
        
        # Progress tracking
        self.current_file_progress = 0
        self.overall_progress = 0
        self.total_files = 0
        self.completed_files = 0
        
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
        title_label = ttk.Label(main_frame, text="Google Drive Video & DB Downloader", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Download type selection
        ttk.Label(main_frame, text="Download Type:").grid(row=1, column=0, sticky=tk.W, pady=5)
        type_frame = ttk.Frame(main_frame)
        type_frame.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Radiobutton(type_frame, text="Videos Only", variable=self.download_type, 
                       value="videos", command=self.on_download_type_change).grid(row=0, column=0, padx=(0, 10))
        ttk.Radiobutton(type_frame, text="DB Files Only", variable=self.download_type, 
                       value="db_files", command=self.on_download_type_change).grid(row=0, column=1, padx=(0, 10))
        ttk.Radiobutton(type_frame, text="Both", variable=self.download_type, 
                       value="both", command=self.on_download_type_change).grid(row=0, column=2)
        
        # Google Drive Folder Selection
        ttk.Label(main_frame, text="Google Drive Main Folder:").grid(row=2, column=0, sticky=tk.W, pady=5)
        folder_frame = ttk.Frame(main_frame)
        folder_frame.grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        folder_frame.columnconfigure(0, weight=1)
        
        self.folder_entry = ttk.Entry(folder_frame, textvariable=self.main_folder_name, width=40)
        self.folder_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        self.setup_button = ttk.Button(folder_frame, text="Setup", command=self.setup_folders)
        self.setup_button.grid(row=0, column=1)
        
        # Local Folder Selection
        ttk.Label(main_frame, text="Local Download Folder:").grid(row=3, column=0, sticky=tk.W, pady=5)
        local_frame = ttk.Frame(main_frame)
        local_frame.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        local_frame.columnconfigure(0, weight=1)
        
        self.local_entry = ttk.Entry(local_frame, textvariable=self.local_folder_path, width=40)
        self.local_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        self.browse_button = ttk.Button(local_frame, text="Browse", command=self.browse_local_folder)
        self.browse_button.grid(row=0, column=1)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=20)
        
        self.download_existing_button = ttk.Button(button_frame, text="Download Existing Files", 
                                                  command=self.download_existing_files)
        self.download_existing_button.grid(row=0, column=0, padx=5)
        
        self.start_monitor_button = ttk.Button(button_frame, text="Start Monitoring", 
                                             command=self.start_monitoring)
        self.start_monitor_button.grid(row=0, column=1, padx=5)
        
        self.stop_monitor_button = ttk.Button(button_frame, text="Stop Monitoring", 
                                            command=self.stop_monitoring, state=tk.DISABLED)
        self.stop_monitor_button.grid(row=0, column=2, padx=5)
        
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
        
        # Log area
        ttk.Label(main_frame, text="Log:").grid(row=7, column=0, sticky=tk.W, pady=(10, 5))
        
        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(8, weight=1)
        
        self.log_text = tk.Text(log_frame, height=12, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Statistics frame
        stats_frame = ttk.LabelFrame(main_frame, text="Statistics", padding="5")
        stats_frame.grid(row=9, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.stats_label = ttk.Label(stats_frame, text="No statistics available")
        self.stats_label.grid(row=0, column=0, sticky=tk.W)
    
    def on_download_type_change(self):
        """Handle download type change."""
        self.save_config()
        self.update_statistics()
    
    def load_config(self):
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.main_folder_name.set(config.get('main_folder_name', ''))
                    self.local_folder_path.set(config.get('local_folder_path', ''))
                    self.download_type.set(config.get('download_type', 'both'))
                    self.videos_folder_id = config.get('videos_folder_id')
                    self.db_files_folder_id = config.get('db_files_folder_id')
                    self.main_folder_id = config.get('main_folder_id')
                    
                    # Load downloaded files
                    downloaded = config.get('downloaded_files', {})
                    if isinstance(downloaded, list):  # Backward compatibility
                        self.downloaded_files = {'videos': set(downloaded), 'db_files': set()}
                    else:
                        self.downloaded_files = {
                            'videos': set(downloaded.get('videos', [])),
                            'db_files': set(downloaded.get('db_files', []))
                        }
        except Exception as e:
            self.log_message(f"Error loading config: {e}", "ERROR")
    
    def save_config(self):
        """Save configuration to file."""
        try:
            config = {
                'main_folder_name': self.main_folder_name.get(),
                'local_folder_path': self.local_folder_path.get(),
                'download_type': self.download_type.get(),
                'videos_folder_id': self.videos_folder_id,
                'db_files_folder_id': self.db_files_folder_id,
                'main_folder_id': self.main_folder_id,
                'downloaded_files': {
                    'videos': list(self.downloaded_files['videos']),
                    'db_files': list(self.downloaded_files['db_files'])
                }
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            self.log_message(f"Error saving config: {e}", "ERROR")
    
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
    
    def setup_folders(self):
        """Setup Google Drive folders."""
        if not self.drive_manager:
            messagebox.showerror("Error", "Google Drive authentication failed. Please check credentials.json")
            return
        
        folder_name = self.main_folder_name.get().strip()
        if not folder_name:
            messagebox.showerror("Error", "Please enter a folder name")
            return
        
        try:
            self.status_var.set("Setting up folders...")
            self.log_message(f"Looking for folder: {folder_name}")
            
            # Find main folder
            self.main_folder_id = self.drive_manager.find_folder_by_name(folder_name)
            if not self.main_folder_id:
                messagebox.showerror("Error", f"Folder '{folder_name}' not found!")
                return
            
            # Find subfolders
            download_type = self.download_type.get()
            
            if download_type in ['videos', 'both']:
                self.videos_folder_id = self.drive_manager.find_folder_by_name("videos", self.main_folder_id)
                if not self.videos_folder_id:
                    self.log_message("Warning: 'videos' subfolder not found", "WARNING")
                else:
                    self.log_message("Found 'videos' subfolder")
            
            if download_type in ['db_files', 'both']:
                self.db_files_folder_id = self.drive_manager.find_folder_by_name("db files", self.main_folder_id)
                if not self.db_files_folder_id:
                    self.log_message("Warning: 'db files' subfolder not found", "WARNING")
                else:
                    self.log_message("Found 'db files' subfolder")
            
            # Check if at least one required folder was found
            if ((download_type == 'videos' and not self.videos_folder_id) or
                (download_type == 'db_files' and not self.db_files_folder_id) or
                (download_type == 'both' and not self.videos_folder_id and not self.db_files_folder_id)):
                messagebox.showerror("Error", "Required subfolders not found!")
                return
            
            self.log_message("Folders setup successfully")
            self.status_var.set("Folders setup complete")
            self.save_config()
            self.update_statistics()
            
        except Exception as e:
            self.log_message(f"Error setting up folders: {e}", "ERROR")
            self.status_var.set("Setup failed")
    
    def browse_local_folder(self):
        """Browse for local download folder."""
        folder = filedialog.askdirectory()
        if folder:
            self.local_folder_path.set(folder)
            self.save_config()
    
    def create_local_subfolders(self):
        """Create local subfolders based on download type."""
        base_path = Path(self.local_folder_path.get())
        download_type = self.download_type.get()
        
        created_folders = []
        
        if download_type in ['videos', 'both'] and self.videos_folder_id:
            videos_path = base_path / "videos"
            videos_path.mkdir(parents=True, exist_ok=True)
            created_folders.append("videos")
        
        if download_type in ['db_files', 'both'] and self.db_files_folder_id:
            db_files_path = base_path / "db_files"
            db_files_path.mkdir(parents=True, exist_ok=True)
            created_folders.append("db_files")
        
        if created_folders:
            self.log_message(f"Created local subfolders: {', '.join(created_folders)}")
        
        return created_folders
    
    def update_statistics(self):
        """Update statistics display."""
        try:
            download_type = self.download_type.get()
            stats_parts = []
            
            # Drive statistics
            if download_type in ['videos', 'both'] and self.videos_folder_id:
                video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id, VIDEO_EXTENSIONS)
                stats_parts.append(f"Drive Videos: {len(video_files)}")
            
            if download_type in ['db_files', 'both'] and self.db_files_folder_id:
                db_files = self.drive_manager.list_files_in_folder(self.db_files_folder_id, DB_EXTENSIONS)
                stats_parts.append(f"Drive DB Files: {len(db_files)}")
            
            # Local statistics
            local_path = Path(self.local_folder_path.get())
            if local_path.exists():
                if download_type in ['videos', 'both']:
                    videos_path = local_path / "videos"
                    if videos_path.exists():
                        local_videos = [f for f in videos_path.glob("*") if f.suffix.lower() in [ext.lower() for ext in VIDEO_EXTENSIONS]]
                        stats_parts.append(f"Local Videos: {len(local_videos)}")
                
                if download_type in ['db_files', 'both']:
                    db_files_path = local_path / "db_files"
                    if db_files_path.exists():
                        local_db_files = [f for f in db_files_path.glob("*") if f.suffix.lower() in [ext.lower() for ext in DB_EXTENSIONS]]
                        stats_parts.append(f"Local DB Files: {len(local_db_files)}")
            
            # Downloaded this session
            session_downloads = []
            if download_type in ['videos', 'both']:
                session_downloads.append(f"Videos Downloaded: {len(self.downloaded_files['videos'])}")
            if download_type in ['db_files', 'both']:
                session_downloads.append(f"DB Files Downloaded: {len(self.downloaded_files['db_files'])}")
            
            stats_text = " | ".join(stats_parts + session_downloads) if stats_parts or session_downloads else "No statistics available"
            self.stats_label.config(text=stats_text)
            
        except Exception as e:
            self.log_message(f"Error updating statistics: {e}", "ERROR")
    
    def get_files_to_download(self):
        """Get list of files that need to be downloaded."""
        files_to_download = []
        download_type = self.download_type.get()
        local_path = Path(self.local_folder_path.get())
        
        # Get video files
        if download_type in ['videos', 'both'] and self.videos_folder_id:
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id, VIDEO_EXTENSIONS)
            videos_local_path = local_path / "videos"
            
            existing_videos = set()
            if videos_local_path.exists():
                existing_videos = {f.name for f in videos_local_path.glob("*") 
                                 if f.suffix.lower() in [ext.lower() for ext in VIDEO_EXTENSIONS]}
            
            for video in video_files:
                if video['name'] not in existing_videos:
                    files_to_download.append({
                        'file': video,
                        'type': 'videos',
                        'local_path': videos_local_path / video['name']
                    })
        
        # Get DB files
        if download_type in ['db_files', 'both'] and self.db_files_folder_id:
            db_files = self.drive_manager.list_files_in_folder(self.db_files_folder_id, DB_EXTENSIONS)
            db_files_local_path = local_path / "db_files"
            
            existing_db_files = set()
            if db_files_local_path.exists():
                existing_db_files = {f.name for f in db_files_local_path.glob("*") 
                                   if f.suffix.lower() in [ext.lower() for ext in DB_EXTENSIONS]}
            
            for db_file in db_files:
                if db_file['name'] not in existing_db_files:
                    files_to_download.append({
                        'file': db_file,
                        'type': 'db_files',
                        'local_path': db_files_local_path / db_file['name']
                    })
        
        return files_to_download
    
    def download_existing_files(self):
        """Download all existing files from Drive."""
        if not self.validate_setup():
            return
        
        # Run in separate thread to avoid blocking GUI
        thread = threading.Thread(target=self._download_existing_files_thread)
        thread.daemon = True
        thread.start()
    
    def _download_existing_files_thread(self):
        """Thread function for downloading existing files."""
        try:
            self.root.after(0, lambda: self.status_var.set("Scanning for files..."))
            
            # Create local subfolders
            self.root.after(0, self.create_local_subfolders)
            
            # Get files to download
            files_to_download = self.get_files_to_download()
            
            if not files_to_download:
                self.root.after(0, lambda: self.log_message("No files found to download"))
                self.root.after(0, lambda: self.status_var.set("No files to download"))
                self.root.after(0, self.update_statistics)
                return

            self.total_files = len(files_to_download)
            self.completed_files = 0

            self.root.after(0, lambda: self.log_message(f"Downloading {len(files_to_download)} files..."))

            # Download files
            for i, item in enumerate(files_to_download):
                file_info = item['file']
                file_type = item['type']
                local_path = item['local_path']

                self.root.after(0, lambda name=file_info['name']: self.status_var.set(f"Downloading: {name}"))
                self.root.after(0, lambda name=file_info['name']: self.current_file_label.config(text=name))
                self.root.after(0, lambda: self.current_progress_var.set(0))

                # Ensure parent directory exists
                local_path.parent.mkdir(parents=True, exist_ok=True)

                def progress_callback(progress, downloaded_bytes, total_bytes):
                    self.root.after(0, lambda p=progress: self.current_progress_var.set(p))
                    if total_bytes > 0:
                        size_mb = total_bytes / (1024 * 1024)
                        downloaded_mb = downloaded_bytes / (1024 * 1024)
                        self.root.after(0, lambda: self.current_file_label.config(
                            text=f"{file_info['name']} ({downloaded_mb:.1f}/{size_mb:.1f} MB)"))

                self.drive_manager.download_file(file_info['id'], local_path, progress_callback)
                self.downloaded_files[file_type].add(file_info['name'])

                self.completed_files += 1
                overall_progress = (self.completed_files / self.total_files) * 100

                self.root.after(0, lambda v=file_info['name']: self.log_message(f"Downloaded: {v}"))
                self.root.after(0, lambda p=overall_progress: self.overall_progress_var.set(p))
                self.root.after(0, lambda: self.overall_progress_label.config(
                    text=f"{self.completed_files}/{self.total_files} files"))

            self.root.after(0, lambda: self.status_var.set("Download complete"))
            self.root.after(0, lambda: self.log_message(f"Successfully downloaded {len(files_to_download)} files"))
            self.root.after(0, lambda: self.current_file_label.config(text="Complete"))
            self.root.after(0, self.save_config)
            self.root.after(0, self.update_statistics)
            
        except Exception as e:
            self.root.after(0, lambda: self.log_message(f"Error downloading files: {e}", "ERROR"))
            self.root.after(0, lambda: self.status_var.set("Download failed"))
    
    def start_monitoring(self):
        """Start monitoring for new files."""
        if not self.validate_setup():
            return
        
        if self.monitoring:
            messagebox.showwarning("Warning", "Monitoring is already running")
            return
        
        self.monitoring = True
        self.start_monitor_button.config(state=tk.DISABLED)
        self.stop_monitor_button.config(state=tk.NORMAL)
        
        self.log_message("Starting monitoring for new files...")
        self.status_var.set("Monitoring active")
        
        # Create local subfolders
        self.create_local_subfolders()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_thread)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self.monitoring = False
        self.start_monitor_button.config(state=tk.NORMAL)
        self.stop_monitor_button.config(state=tk.DISABLED)
        
        self.log_message("Monitoring stopped")
        self.status_var.set("Monitoring stopped")
    
    def _monitor_thread(self):
        """Thread function for monitoring new files."""
        while self.monitoring:
            try:
                # Get files that need to be downloaded
                files_to_download = self.get_files_to_download()
                
                if files_to_download:
                    self.root.after(0, lambda: self.log_message(f"Found {len(files_to_download)} new file(s)"))
                    
                    for item in files_to_download:
                        if not self.monitoring:  # Check if monitoring was stopped
                            break
                        
                        file_info = item['file']
                        file_type = item['type']
                        local_path = item['local_path']
                        
                        self.root.after(0, lambda v=file_info['name']: self.status_var.set(f"Downloading: {v}"))
                        self.root.after(0, lambda v=file_info['name']: self.log_message(f"Downloading new file: {v}"))
                        self.root.after(0, lambda name=file_info['name']: self.current_file_label.config(text=name))
                        
                        # Ensure parent directory exists
                        local_path.parent.mkdir(parents=True, exist_ok=True)
                        
                        def progress_callback(progress, downloaded_bytes, total_bytes):
                            self.root.after(0, lambda p=progress: self.current_progress_var.set(p))
                            if total_bytes > 0:
                                size_mb = total_bytes / (1024 * 1024)
                                downloaded_mb = downloaded_bytes / (1024 * 1024)
                                self.root.after(0, lambda: self.current_file_label.config(
                                    text=f"{file_info['name']} ({downloaded_mb:.1f}/{size_mb:.1f} MB)"))
                        
                        self.drive_manager.download_file(file_info['id'], local_path, progress_callback)
                        self.downloaded_files[file_type].add(file_info['name'])
                        
                        self.root.after(0, lambda v=file_info['name']: self.log_message(f"Downloaded: {v}"))
                        self.root.after(0, self.save_config)
                        self.root.after(0, self.update_statistics)
                
                # Update statistics periodically
                self.root.after(0, self.update_statistics)
                
                # Wait before next check
                for _ in range(CHECK_INTERVAL):
                    if not self.monitoring:
                        break
                    time.sleep(1)
                
            except Exception as e:
                self.root.after(0, lambda: self.log_message(f"Error in monitoring: {e}", "ERROR"))
                time.sleep(CHECK_INTERVAL)
    
    def validate_setup(self):
        """Validate that setup is complete."""
        if not self.drive_manager:
            messagebox.showerror("Error", "Google Drive not authenticated")
            return False
        
        download_type = self.download_type.get()
        
        # Check if required folders are available
        if download_type == 'videos' and not self.videos_folder_id:
            messagebox.showerror("Error", "Videos folder not setup. Please setup Google Drive folders first")
            return False
        elif download_type == 'db_files' and not self.db_files_folder_id:
            messagebox.showerror("Error", "DB files folder not setup. Please setup Google Drive folders first")
            return False
        elif download_type == 'both' and not self.videos_folder_id and not self.db_files_folder_id:
            messagebox.showerror("Error", "No folders setup. Please setup Google Drive folders first")
            return False
        
        if not self.local_folder_path.get():
            messagebox.showerror("Error", "Please select a local download folder")
            return False
        
        return True

def main():
    """Main function to start the GUI."""
    root = tk.Tk()
    app = VideoDownloaderGUI(root)
    
    # Handle window closing
    def on_closing():
        if app.monitoring:
            app.stop_monitoring()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()