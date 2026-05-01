"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import time
import json
from pathlib import Path
from datetime import datetime
import logging
import threading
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

# Setup logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# File handler - logs all INFO messages to file
file_handler = logging.FileHandler('google_drive_sheet_manager.log', encoding='utf-8')
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)

# Console handler - only shows WARNING and above
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.WARNING)
console_formatter = logging.Formatter('%(levelname)s - %(message)s')
console_handler.setFormatter(console_formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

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
            for row in data_rows:
                if len(row) > max(filename_col, status_col):
                    filename = row[filename_col].strip() if row[filename_col] else ""
                    status = row[status_col].strip().lower() if len(row) > status_col and row[status_col] else ""
                    
                    if filename:  # Only process rows with filenames
                        sheet_data[filename] = status
            
            logger.info(f"Read {len(sheet_data)} entries from sheet tab: {tab_name}")
            return sheet_data
            
        except Exception as e:
            logger.error(f"Error reading sheet data from tab {tab_name}: {e}")
            return {}

class DriveSheetManager:
    def __init__(self):
        self.drive_manager = None
        self.sheet_manager = None
        self.root_folder_id = None  # This will hold the working folder ID
        self.db_files_folder_id = None
        self.videos_folder_id = None
        self.valid_folder_id = None
        self.local_valid_path = None
        self.tab_name = None
        self.previous_sheet_data = {}
        self.check_interval = 10
    
    def setup(self):
        """Setup the manager with user configuration."""
        try:
            print("=" * 60)
            print("[START] GOOGLE DRIVE SHEET MANAGER SETUP")
            print("=" * 60)
            
            # Initialize managers
            print("[SHEET] Connecting to Google Sheets and Drive...")
            self.sheet_manager = GoogleSheetManager()
            self.drive_manager = GoogleDriveManager()
            
            # Get folder name from user (using embedded root folder ID)
            folder_name = input("Enter your working folder name: ").strip()
            if not folder_name:
                print("[ERROR] Folder name is required")
                return False
            
            # Find or create the working folder within the root folder
            self.root_folder_id = self.drive_manager.find_or_create_folder(folder_name, ROOT_FOLDER_ID)
            print(f"[OK] Working folder set up: {folder_name} (ID: {self.root_folder_id})")
            
            # Setup folder structure
            print("[FOLDER] Setting up Google Drive folder structure...")
            self.db_files_folder_id = self.drive_manager.find_or_create_folder("db files", self.root_folder_id)
            self.videos_folder_id = self.drive_manager.find_or_create_folder("videos", self.root_folder_id)
            self.valid_folder_id = self.drive_manager.find_or_create_folder("valid", self.root_folder_id)
            
            print(f"[OK] Subfolders ready within {folder_name}:")
            print(f"   • db files: {self.db_files_folder_id}")
            print(f"   • videos: {self.videos_folder_id}")
            print(f"   • valid: {self.valid_folder_id}")
            
            # Get sheet tab
            print("\n[LIST] Getting available sheet tabs...")
            tabs = self.sheet_manager.get_available_tabs()
            
            if not tabs:
                print("[ERROR] No tabs found in the Google Sheet!")
                return False
            
            print(f"\n[TABS] Available tabs:")
            for i, tab in enumerate(tabs, 1):
                print(f"   {i}. {tab}")
            
            while True:
                try:
                    choice = input(f"Select tab to monitor (1-{len(tabs)}): ").strip()
                    tab_index = int(choice) - 1
                    if 0 <= tab_index < len(tabs):
                        self.tab_name = tabs[tab_index]
                        break
                    else:
                        print(f"Please enter a number between 1 and {len(tabs)}")
                except ValueError:
                    print("Please enter a valid number")
            
            print(f"[OK] Selected tab: {self.tab_name}")
            
            # Get local download path
            print(f"\n[FOLDER] Local Configuration:")
            while True:
                local_path = input("Enter local download directory (e.g., C:\\Users\\Henry\\Downloads): ").strip()
                if local_path:
                    try:
                        local_path_obj = Path(local_path)
                        local_path_obj.mkdir(parents=True, exist_ok=True)
                        self.local_valid_path = local_path_obj / "valid"
                        self.local_valid_path.mkdir(exist_ok=True)
                        print(f"[OK] Local valid folder: {self.local_valid_path}")
                        break
                    except Exception as e:
                        print(f"[ERROR] Error with path '{local_path}': {e}")
                else:
                    print("Please enter a path")
            
            return True
            
        except Exception as e:
            logger.error(f"Error in setup: {e}")
            print(f"[ERROR] Setup error: {e}")
            return False
    
    def process_file_status(self, filename, status, old_status):
        """Process a file based on its status."""
        try:
            logger.info(f"Processing {filename}: '{old_status}' -> '{status}'")
            
            # Find the source file in db files folder
            source_file = self.drive_manager.find_file_by_name(filename, self.db_files_folder_id)
            
            if not source_file:
                logger.error(f"Source file not found in db files folder: {filename}")
                return
            
            local_file_path = self.local_valid_path / filename
            
            if status == 'valid':
                # Copy to valid folder on Drive
                valid_file = self.drive_manager.find_file_by_name(filename, self.valid_folder_id)
                if not valid_file:
                    self.drive_manager.copy_file(source_file['id'], self.valid_folder_id)
                    print(f"[OK] Copied {filename} to valid folder on Drive")
                    logger.info(f"Copied {filename} to valid folder")
                
                # Download to local valid folder
                if not local_file_path.exists():
                    self.drive_manager.download_file(source_file['id'], local_file_path)
                    print(f"[DOWNLOAD] Downloaded {filename} to local valid folder")
                    logger.info(f"Downloaded {filename} to local valid folder")
            
            elif old_status == 'valid' and status != 'valid':
                # Remove from valid folder on Drive
                valid_file = self.drive_manager.find_file_by_name(filename, self.valid_folder_id)
                if valid_file:
                    self.drive_manager.delete_file(valid_file['id'])
                    print(f"[DELETE] Removed {filename} from valid folder on Drive")
                    logger.info(f"Removed {filename} from valid folder")
                
                # Remove from local valid folder
                if local_file_path.exists():
                    local_file_path.unlink()
                    print(f"[DELETE] Removed {filename} from local valid folder")
                    logger.info(f"Removed {filename} from local valid folder")
            
        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")
            print(f"[ERROR] Error processing {filename}: {e}")
    
    def monitor_sheet_changes(self):
        """Monitor Google Sheet for changes and process them."""
        try:
            current_data = self.sheet_manager.read_sheet_data(self.tab_name)
            
            if not current_data:
                logger.warning("No data received from sheet, skipping this check")
                return
            
            # Check for changes
            for filename, current_status in current_data.items():
                old_status = self.previous_sheet_data.get(filename, '')
                
                if current_status != old_status:
                    self.process_file_status(filename, current_status, old_status)
            
            # Update previous state
            self.previous_sheet_data = current_data
            
        except Exception as e:
            logger.error(f"Error monitoring sheet changes: {e}")
    
    def start_monitoring(self):
        """Start the monitoring loop."""
        print(f"\n[MONITOR] Starting live monitoring...")
        print(f"   • Sheet tab: {self.tab_name}")
        print(f"   • Check interval: {self.check_interval} seconds")
        print(f"   • Valid files go to Drive 'valid' folder and local '{self.local_valid_path}'")
        print(f"   • Press Ctrl+C to stop")
        print("=" * 60)
        
        # Initial load
        self.previous_sheet_data = self.sheet_manager.read_sheet_data(self.tab_name)
        print(f"[SHEET] Initial load: {len(self.previous_sheet_data)} files in sheet")
        
        try:
            while True:
                time.sleep(self.check_interval)
                self.monitor_sheet_changes()
        
        except KeyboardInterrupt:
            print("\n[STOP] Monitoring stopped by user")
            logger.info("Monitoring stopped by user")

def main():
    """Main function to run the Drive Sheet Manager."""
    try:
        manager = DriveSheetManager()
        
        if manager.setup():
            manager.start_monitoring()
        else:
            print("[ERROR] Setup failed. Please try again.")
    
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"[ERROR] Fatal error: {e}")

if __name__ == "__main__":
    main()