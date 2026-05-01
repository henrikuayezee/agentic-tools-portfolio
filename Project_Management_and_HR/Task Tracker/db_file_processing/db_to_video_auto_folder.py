"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import sqlite3
import cv2
import time
import gc
import json
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import csv
from datetime import datetime
import logging
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
import io
from tqdm import tqdm
import pandas as pd

# Configuration
SCOPES = ['https://www.googleapis.com/auth/drive']
FPS = 3
TABLE_IMAGES = "image_data"
COLUMN_IMAGE = "screenshot"
TABLE_TASK = "task_info"
COLUMN_TASK = "task_description"

# Fixed root folder ID where main project folders will be created
ROOT_FOLDER_ID = "14KLX6y_EuAxnmOulBC_GMMl8MuHCf8Ei"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_processor.log', encoding='utf-8'),  # UTF-8 encoding for emojis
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
    
    def find_folder_by_name(self, folder_name, parent_id=None):
        """Find folder by name."""
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
        if parent_id:
            query += f" and '{parent_id}' in parents"
        
        results = self.service.files().list(q=query).execute()
        items = results.get('files', [])
        return items[0]['id'] if items else None
    
    def find_or_create_folder(self, folder_name, parent_id=None):
        """Find existing folder or create new one."""
        folder_id = self.find_folder_by_name(folder_name, parent_id)
        if folder_id:
            print(f"Found existing folder: {folder_name}")
            return folder_id
        else:
            print(f"Creating new folder: {folder_name}")
            return self.create_folder(folder_name, parent_id)
    
    def list_files_in_folder(self, folder_id, mime_type=None):
        """List files in a folder."""
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        results = self.service.files().list(q=query).execute()
        return results.get('files', [])
    
    def download_file(self, file_id, local_path, show_progress=True):
        """Download file from Google Drive with progress bar."""
        request = self.service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        if show_progress:
            pbar = tqdm(total=100, desc="📥 Downloading", unit="%", 
                       bar_format='{desc}: {percentage:3.0f}%|{bar}| {elapsed}')
        
        while done is False:
            status, done = downloader.next_chunk()
            if show_progress and status:
                pbar.update(int(status.progress() * 100) - pbar.n)
        
        if show_progress:
            pbar.close()
        
        with open(local_path, 'wb') as f:
            f.write(fh.getvalue())
        
        logging.info(f"Downloaded: {local_path}")
    
    def upload_file(self, local_path, folder_id, filename=None, show_progress=True):
        """Upload file to Google Drive with progress bar."""
        if not filename:
            filename = os.path.basename(local_path)
        
        file_metadata = {
            'name': filename,
            'parents': [folder_id]
        }
        
        # Use smaller chunk size for more frequent updates
        media = MediaFileUpload(local_path, resumable=True, chunksize=256*1024)  # 256KB chunks
        request = self.service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        )
        
        response = None
        if show_progress:
            # Get file size for progress bar
            file_size = os.path.getsize(local_path)
            pbar = tqdm(total=file_size, desc=f"📤 Uploading {filename}", unit="B", unit_scale=True,
                       bar_format='{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} ({rate_fmt})',
                       mininterval=0.1)  # Update every 0.1 seconds
            uploaded_bytes = 0
        
        while response is None:
            try:
                status, response = request.next_chunk()
                if show_progress and status:
                    current_bytes = status.resumable_progress or 0
                    if current_bytes > uploaded_bytes:
                        pbar.update(current_bytes - uploaded_bytes)
                        uploaded_bytes = current_bytes
                elif show_progress and response:
                    # Upload completed, ensure we reach 100%
                    remaining = file_size - uploaded_bytes
                    if remaining > 0:
                        pbar.update(remaining)
            except Exception as e:
                if show_progress:
                    pbar.close()
                raise e
        
        if show_progress:
            pbar.close()
            print(f"✅ Upload complete: {filename}")
        
        logging.info(f"Uploaded: {filename} (ID: {response.get('id')})")
        return response.get('id')

class VideoProcessor:
    def __init__(self):
        self.temp_dir = Path("temp_processing")
        self.temp_dir.mkdir(exist_ok=True)
    
    def read_task_description(self, db_path):
        """Read task description from database."""
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(f"SELECT {COLUMN_TASK} FROM {TABLE_TASK} WHERE {COLUMN_TASK} IS NOT NULL")
            rows = [r[0] for r in cur.fetchall() if isinstance(r[0], str) and r[0].strip()]
            return max(rows, key=lambda s: len(s)) if rows else None
        except Exception as e:
            logging.error(f"Error reading task description: {e}")
            return None
        finally:
            if conn:
                conn.close()
    
    def extract_frames(self, db_path, show_progress=True):
        """Extract frames from database with progress bar."""
        frames = []
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get total count for progress bar
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES}")
            total_frames = cur.fetchone()[0]
            
            cur.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} ORDER BY timestamp")
            
            if show_progress and total_frames > 0:
                pbar = tqdm(total=total_frames, desc="🖼️ Extracting frames", unit="frames",
                           bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
            
            for (blob,) in cur.fetchall():
                if isinstance(blob, (bytes, bytearray)) and blob[:2] == b'\xff\xd8':
                    arr = np.frombuffer(blob, dtype=np.uint8)
                    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if img is not None:
                        frames.append(img)
                
                if show_progress and total_frames > 0:
                    pbar.update(1)
            
            if show_progress and total_frames > 0:
                pbar.close()
                
        except Exception as e:
            logging.error(f"Error extracting frames: {e}")
        finally:
            if conn:
                conn.close()
        
        return frames
    
    def count_frames(self, db_path):
        """Count frames in database without loading them into memory (for reports)."""
        frame_count = 0
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES}")
            frame_count = cur.fetchone()[0]
        except Exception as e:
            logging.error(f"Error counting frames: {e}")
        finally:
            if conn:
                conn.close()
        return frame_count
    
    def get_default_font(self, size=22):
        """Get Unicode-compatible font with increased default size."""
        fonts_to_try = [
            "arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "NotoSans-Regular.ttf",
            "segoeui.ttf", "/System/Library/Fonts/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        ]
        
        for font_path in fonts_to_try:
            try:
                return ImageFont.truetype(font_path, size)
            except (OSError, IOError):
                continue
        
        return ImageFont.load_default()
    
    def calculate_text_requirements(self, text, width, font_size=22):
        """Calculate the height needed for text without truncation."""
        if not text:
            return 0, []
        
        font = self.get_default_font(font_size)
        margin_x, margin_y, line_spacing = 20, 15, 5
        max_text_width = width - 2 * margin_x
        
        # Simple text wrapping
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = f"{current_line} {word}".strip()
            bbox = font.getbbox(test_line)
            if bbox[2] - bbox[0] <= max_text_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        # Calculate required height
        bbox = font.getbbox("Ag")
        line_height = bbox[3] - bbox[1]
        required_height = 2 * margin_y + len(lines) * line_height + (len(lines) - 1) * line_spacing
        
        return required_height, lines
    
    def create_text_overlay(self, text, width, bar_height, font_size=22):
        """Create text overlay with Unicode support and no truncation."""
        if not text:
            return None
        
        pil_img = Image.new('RGB', (width, bar_height), color=(0, 0, 0))
        draw = ImageDraw.Draw(pil_img)
        font = self.get_default_font(font_size)
        
        margin_x, margin_y, line_spacing = 20, 15, 5
        max_text_width = width - 2 * margin_x
        
        # Simple text wrapping
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = f"{current_line} {word}".strip()
            bbox = font.getbbox(test_line)
            if bbox[2] - bbox[0] <= max_text_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        # Draw all lines without truncation
        bbox = font.getbbox("Ag")
        line_height = bbox[3] - bbox[1]
        y = margin_y
        
        for line in lines:
            if y + line_height <= bar_height - margin_y:  # Only draw if it fits
                draw.text((margin_x, y), line, font=font, fill=(255, 255, 255))
            y += line_height + line_spacing
        
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    def render_video(self, frames, text, output_path, show_progress=True):
        """Render video with text overlay and progress bar, resizing frames if needed."""
        if not frames:
            return False, "No frames to process"
        
        original_h, original_w, _ = frames[0].shape
        
        # Calculate required text height
        required_text_height, text_lines = self.calculate_text_requirements(text, original_w) if text else (0, [])
        
        # Determine if we need to resize frames
        max_text_height = int(0.4 * original_h)  # Allow text to take up to 40% of video height
        
        if required_text_height > max_text_height:
            # Need to resize frames to accommodate text
            scale_factor = (original_h - required_text_height) / original_h
            scale_factor = max(scale_factor, 0.6)  # Don't scale below 60% of original
            
            new_h = int(original_h * scale_factor)
            new_w = int(original_w * scale_factor)
            
            # Resize all frames
            if show_progress:
                resize_pbar = tqdm(total=len(frames), desc="🔄 Resizing frames for text", unit="frames",
                                 bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
            
            resized_frames = []
            for frame in frames:
                resized_frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
                resized_frames.append(resized_frame)
                
                if show_progress:
                    resize_pbar.update(1)
            
            if show_progress:
                resize_pbar.close()
            
            frames = resized_frames
            h, w = new_h, new_w
            
            # Recalculate text height for new width
            required_text_height, text_lines = self.calculate_text_requirements(text, w) if text else (0, [])
            
            logging.info(f"Resized frames from {original_w}x{original_h} to {w}x{h} to accommodate text")
        else:
            h, w = original_h, original_w
        
        # Use calculated text height or minimum
        bar_h = max(required_text_height, 80) if text else 0
        text_overlay = self.create_text_overlay(text, w, bar_h) if text else None
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        canvas_h = h + bar_h if text else h
        writer = cv2.VideoWriter(str(output_path), fourcc, FPS, (w, canvas_h))
        
        if show_progress:
            pbar = tqdm(total=len(frames), desc="🎬 Rendering video", unit="frames",
                       bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
        
        for img in frames:
            if text and text_overlay is not None:
                canvas = np.zeros((canvas_h, w, 3), dtype=np.uint8)
                canvas[0:h, 0:w] = img
                cv2.line(canvas, (0, h), (w, h), (50, 50, 50), 1)
                canvas[h:h+bar_h, 0:w] = text_overlay
                writer.write(canvas)
            else:
                writer.write(img)
            
            if show_progress:
                pbar.update(1)
        
        if show_progress:
            pbar.close()
        
        writer.release()
        
        if required_text_height > max_text_height:
            logging.info(f"Text was long ({len(text_lines)} lines), frames were resized to accommodate full text")
        
        return True, None
    
    def process_db_file(self, db_path, output_path, show_progress=True):
        """Process a single DB file with progress tracking."""
        try:
            # Extract data
            desc = self.read_task_description(db_path)
            frames = self.extract_frames(db_path, show_progress=show_progress)
            
            # Render video
            success, error = self.render_video(frames, desc, output_path, show_progress=show_progress)
            
            if success:
                # Calculate metrics
                video_length = len(frames) / FPS if frames else 0
                real_time_length = video_length * 3  # Simple 3x calculation
                
                return {
                    'success': True,
                    'db_filename': os.path.basename(db_path),
                    'task_description': desc or "No description available",
                    'video_length_seconds': round(video_length, 2),
                    'video_length_formatted': self.format_duration(video_length),
                    'real_time_length_seconds': round(real_time_length, 2),
                    'real_time_length_formatted': self.format_duration(real_time_length)
                }
            else:
                return {'success': False, 'error': error}
                
        except Exception as e:
            logging.error(f"Error processing {db_path}: {e}")
            return {'success': False, 'error': str(e)}
    
    def format_duration(self, seconds):
        """Format seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

class DriveMonitor:
    def __init__(self, config_file='drive_config.json'):
        self.config_file = config_file
        self.drive_manager = GoogleDriveManager()
        self.video_processor = VideoProcessor()
        self.processed_files = set()
        self.csv_data = []
        self.csv_file_id = None  # Store the CSV file ID for updates
        self.csv_filename = "video_processing_report.xlsx"  # Changed to Excel format
        self.session_processed_count = 0  # Counter for current session
        self.session_start_time = datetime.now()  # Track when session started
        self.main_folder_name = None  # Store main folder name
        self.initial_scan_completed = False  # Track if initial scan is done
        self.load_config()
        
    def load_config(self):
        """Load or create configuration."""
        # Always delete existing config file for fresh setup each time
        if os.path.exists(self.config_file):
            os.remove(self.config_file)
            print("Removed old configuration file for fresh setup")
        
        # Always setup folders fresh
        self.setup_folders()
    
    def setup_folders(self):
        """Setup folder IDs and save config with automatic folder creation."""
        print("Setting up Google Drive folders...")
        
        # First, verify we can access the root folder
        try:
            root_folder_info = self.drive_manager.service.files().get(fileId=ROOT_FOLDER_ID).execute()
            print(f"📁 Root folder found: {root_folder_info['name']}")
        except Exception as e:
            print(f"❌ Error accessing root folder: {e}")
            print("Please check that the folder ID is correct and you have access to it.")
            return
        
        # Get main folder name from user
        main_folder = input("Enter the name for your main project folder (will be created in the specified root folder): ")
        
        try:
            # Create or find the main folder in the specified root folder
            print(f"🔧 Setting up main folder: {main_folder}")
            main_folder_id = self.drive_manager.find_or_create_folder(main_folder, ROOT_FOLDER_ID)
            
            # Store main folder name and ID
            self.main_folder_name = main_folder
            self.main_folder_id = main_folder_id
            
            # Create or find the db files subfolder
            print("📂 Setting up 'db files' subfolder...")
            self.db_folder_id = self.drive_manager.find_or_create_folder("db files", main_folder_id)
            
            # Create or find the videos subfolder
            print("🎥 Setting up 'videos' subfolder...")
            self.videos_folder_id = self.drive_manager.find_or_create_folder("videos", main_folder_id)
            
            # Save config
            config = {
                'db_folder_id': self.db_folder_id,
                'videos_folder_id': self.videos_folder_id,
                'main_folder_id': self.main_folder_id,
                'csv_file_id': None,  # Will be set when first CSV is created
                'main_folder_name': self.main_folder_name,
                'root_folder_id': ROOT_FOLDER_ID
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
            
            print("✅ Folder structure created successfully!")
            print(f"📁 Root folder: {root_folder_info['name']}")
            print(f"📁 Main folder: {self.main_folder_name}")
            print(f"📂 DB files folder: {self.main_folder_name}/db files")
            print(f"🎥 Videos folder: {self.main_folder_name}/videos")
            
            # Clean up old report files from folders
            self.cleanup_old_reports()
            
            # Test folder access
            print("🔍 Testing folder access...")
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_count = len([f for f in video_files if f['name'].endswith('.mp4')])
            print(f"✅ Successfully accessed folders - found {video_count} existing videos")
            
        except Exception as e:
            print(f"Error setting up folders: {e}")
            logging.error(f"Error setting up folders: {e}")
            raise
    
    def cleanup_old_reports(self):
        """Remove old report files from videos folder and main folder."""
        try:
            print("🧹 Cleaning up old report files...")
            
            # Clean up reports from videos folder
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_reports = [f for f in video_files if 
                          f['name'].startswith('video_processing_report') and 
                          (f['name'].endswith('.xlsx') or f['name'].endswith('.csv'))]
            
            # Clean up reports from main folder
            main_files = self.drive_manager.list_files_in_folder(self.main_folder_id)
            main_reports = [f for f in main_files if 
                          f['name'].startswith('video_processing_report') and 
                          (f['name'].endswith('.xlsx') or f['name'].endswith('.csv'))]
            
            all_reports = video_reports + main_reports
            
            if all_reports:
                for report in all_reports:
                    try:
                        self.drive_manager.service.files().delete(fileId=report['id']).execute()
                        folder_type = "videos folder" if report in video_reports else "main folder"
                        print(f"🗑️ Removed old report: {report['name']} (from {folder_type})")
                        logging.info(f"Deleted old report from {folder_type}: {report['name']}")
                    except Exception as e:
                        print(f"⚠️ Could not remove {report['name']}: {e}")
                        logging.error(f"Error deleting old report {report['name']}: {e}")
                
                print(f"✅ Cleanup complete - removed {len(all_reports)} old report(s)")
            else:
                print("✅ No old reports found")
                
        except Exception as e:
            print(f"⚠️ Error during cleanup: {e}")
            logging.error(f"Error during cleanup: {e}")
    
    def check_for_new_files(self):
        """Check for new DB files in the folder and clean up deleted files from report."""
        try:
            files = self.drive_manager.list_files_in_folder(self.db_folder_id)
            db_files = [f for f in files if f['name'].endswith('.db')]
            
            # Get existing videos to check for already processed files
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            existing_video_names = {f['name'] for f in video_files if f['name'].endswith('.mp4')}
            
            # Get current DB filenames from Drive
            current_db_filenames = {f['name'] for f in db_files}
            
            # Clean up CSV data - remove entries for deleted DB files
            original_csv_count = len(self.csv_data)
            self.csv_data = [
                row for row in self.csv_data 
                if row.get('db_filename') in current_db_filenames
            ]
            
            # Log cleanup if files were removed from report
            removed_count = original_csv_count - len(self.csv_data)
            if removed_count > 0:
                print(f"🗑️ Cleaned up {removed_count} deleted file(s) from report")
                logging.info(f"Removed {removed_count} entries from CSV data for deleted files")
            
            new_files_found = 0
            already_processed = 0
            
            for file in db_files:
                file_id = file['id']
                filename = file['name']
                base_name = os.path.splitext(filename)[0]
                expected_video_name = f"{base_name}.mp4"
                
                if file_id not in self.processed_files:
                    if expected_video_name in existing_video_names:
                        # File already has a corresponding video - process DB to get real data for report
                        logging.info(f"Skipping {filename} - video already exists ({expected_video_name})")
                        self.processed_files.add(file_id)  # Mark as processed to avoid future checks
                        already_processed += 1
                        
                        # Add existing video to CSV data with real data (only during initial scan)
                        if not self.initial_scan_completed:
                            print(f"📊 Processing existing video data: {filename}")
                            self.add_existing_video_to_report(filename, expected_video_name)
                        
                    else:
                        # New file to process
                        logging.info(f"New DB file detected: {filename}")
                        self.process_new_file(file_id, filename)
                        self.processed_files.add(file_id)
                        new_files_found += 1
            
            # Also clean up processed_files set - remove IDs that no longer exist
            current_file_ids = {f['id'] for f in db_files}
            removed_processed_ids = self.processed_files - current_file_ids
            if removed_processed_ids:
                self.processed_files = self.processed_files & current_file_ids
                logging.info(f"Cleaned up {len(removed_processed_ids)} deleted file IDs from processed set")
            
            # Generate report when we have any data (new or existing) or when files were deleted
            if not self.initial_scan_completed or new_files_found > 0 or removed_count > 0:
                if self.csv_data:
                    self.update_csv_report()
                elif not self.initial_scan_completed and new_files_found == 0:
                    print("📋 No videos found to process")
                self.initial_scan_completed = True
            
            # Show summary if there were skipped files (only during initial scan)
            if not self.initial_scan_completed and (already_processed > 0 or new_files_found > 0):
                print(f"\n📋 Processing Summary:")
                print(f"   • New files processed: {new_files_found}")
                print(f"   • Files skipped (already have videos): {already_processed}")
                print(f"   • Total DB files in folder: {len(db_files)}")
                if self.csv_data:
                    print(f"   • Report updated with {len(self.csv_data)} total videos")
                print()
                    
        except Exception as e:
            logging.error(f"Error checking for new files: {e}")
    
    def add_existing_video_to_report(self, db_filename, video_filename):
        """Add existing video information to CSV data by processing its DB file."""
        try:
            # Download and process the DB file to get real data
            db_files = self.drive_manager.list_files_in_folder(self.db_folder_id)
            db_file = next((f for f in db_files if f['name'] == db_filename), None)
            
            # Find the corresponding video file to get its Drive link
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_file = next((f for f in video_files if f['name'] == video_filename), None)
            video_link = f"https://drive.google.com/file/d/{video_file['id']}/view" if video_file else "Video not found"
            
            if db_file:
                # Download DB file temporarily
                temp_db_path = self.video_processor.temp_dir / f"temp_{db_filename}"
                self.drive_manager.download_file(db_file['id'], temp_db_path, show_progress=False)
                
                # Extract real data from DB
                desc = self.video_processor.read_task_description(temp_db_path)
                frame_count = self.video_processor.count_frames(temp_db_path)
                
                # Calculate real metrics
                video_length = frame_count / FPS if frame_count else 0
                real_time_length = video_length * 3  # 3x calculation
                
                csv_row = {
                    'success': True,
                    'db_filename': db_filename,
                    'task_description': desc or "No description available",
                    'video_length_seconds': round(video_length, 2),
                    'video_length_formatted': self.video_processor.format_duration(video_length),
                    'real_time_length_seconds': round(real_time_length, 2),
                    'real_time_length_formatted': self.video_processor.format_duration(real_time_length),
                    'video_drive_link': video_link
                }
                self.csv_data.append(csv_row)
                
                # Cleanup temp DB file
                if temp_db_path.exists():
                    try:
                        temp_db_path.unlink()
                    except OSError as cleanup_error:
                        logging.warning(f"Could not delete temp file {temp_db_path}: {cleanup_error}")
                        time.sleep(1)
                        try:
                            temp_db_path.unlink()
                        except OSError:
                            logging.error(f"Failed to delete temp file after retry: {temp_db_path}")
                
                # Force garbage collection to free memory
                gc.collect()
                
        except Exception as e:
            logging.error(f"Error processing existing video {db_filename}: {e}")
            
            # Cleanup temp DB file in case of error
            if 'temp_db_path' in locals() and temp_db_path.exists():
                try:
                    temp_db_path.unlink()
                except OSError as cleanup_error:
                    logging.warning(f"Could not delete temp file after error {temp_db_path}: {cleanup_error}")
                    time.sleep(1)
                    try:
                        temp_db_path.unlink()
                    except OSError:
                        logging.error(f"Failed to delete temp file after error retry: {temp_db_path}")
            
            # Force garbage collection
            gc.collect()
            
            # Fallback to basic info if processing fails
            csv_row = {
                'success': True,
                'db_filename': db_filename,
                'task_description': "Error reading description",
                'video_length_seconds': 0,
                'video_length_formatted': "00:00:00",
                'real_time_length_seconds': 0,
                'real_time_length_formatted': "00:00:00",
                'video_drive_link': "Error retrieving link"
            }
            self.csv_data.append(csv_row)
    
    def process_new_file(self, file_id, filename):
        """Process a new DB file with progress tracking."""
        try:
            print(f"\n📄 Processing: {filename}")
            print("-" * 60)
            
            # Download DB file
            temp_db_path = self.video_processor.temp_dir / filename
            self.drive_manager.download_file(file_id, temp_db_path, show_progress=True)
            
            # Process to video
            base_name = os.path.splitext(filename)[0]
            temp_video_path = self.video_processor.temp_dir / f"{base_name}.mp4"
            
            print("📊 Analyzing database...")
            result = self.video_processor.process_db_file(temp_db_path, temp_video_path, show_progress=True)
            
            if result['success']:
                # Upload video to Drive
                print("📤 Uploading video...")
                video_file_id = self.drive_manager.upload_file(
                    temp_video_path, 
                    self.videos_folder_id, 
                    f"{base_name}.mp4",
                    show_progress=True
                )
                
                # Add Google Drive link to result
                video_link = f"https://drive.google.com/file/d/{video_file_id}/view"
                result['video_drive_link'] = video_link
                
                # Add to CSV data
                self.csv_data.append(result)
                self.update_csv_report()
                
                # Increment session counter
                self.session_processed_count += 1
                
                # Calculate session stats
                session_duration = datetime.now() - self.session_start_time
                session_hours = int(session_duration.total_seconds() // 3600)
                session_minutes = int((session_duration.total_seconds() % 3600) // 60)
                
                logging.info(f"Successfully processed: {filename}")
                logging.info(f"SESSION STATS: {self.session_processed_count} videos processed in {session_hours:02d}h {session_minutes:02d}m")
                
                # Show progress in a nice format
                print(f"\n{'='*60}")
                print(f"✅ VIDEO PROCESSED: {filename}")
                print(f"📈 Session Progress: {self.session_processed_count} videos completed")
                print(f"⏱️ Session Duration: {session_hours:02d}h {session_minutes:02d}m")
                
                # Get actual count of videos in Google Drive folder
                try:
                    video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                    total_videos_in_drive = len([f for f in video_files if f['name'].endswith('.mp4')])
                    print(f"🎬 Total Videos in Drive Folder: {total_videos_in_drive}")
                except Exception as e:
                    print(f"🎬 Total Videos in Drive Folder: Unable to count ({e})")
                
                print(f"{'='*60}\n")
            else:
                print(f"❌ Failed to process: {result.get('error')}")
                logging.error(f"Failed to process {filename}: {result.get('error')}")
            
            # Cleanup temp files
            if temp_db_path.exists():
                temp_db_path.unlink()
            if temp_video_path.exists():
                temp_video_path.unlink()
                
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            logging.error(f"Error processing {filename}: {e}")
    
    def update_csv_report(self):
        """Update single Excel report and upload to Drive with progress tracking."""
        if not self.csv_data:
            # If no data, create empty report or delete existing report
            self.handle_empty_report()
            return
        
        total_steps = 5  # Define total steps for progress bar
        pbar = tqdm(total=total_steps, desc="📋 Generating Excel report", unit="step",
                   bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
        
        try:
            excel_path = self.video_processor.temp_dir / self.csv_filename
            
            # Step 1: Prepare data
            pbar.set_description("📋 Preparing data")
            data_for_excel = []
            for row in self.csv_data:
                if row['success']:
                    data_for_excel.append({
                        'db_filename': row['db_filename'],
                        'task_description': row['task_description'],
                        'video_length_seconds': row['video_length_seconds'],
                        'video_length_formatted': row['video_length_formatted'],
                        'real_time_length_seconds': row['real_time_length_seconds'],
                        'real_time_length_formatted': row['real_time_length_formatted']
                    })
            pbar.update(1)
            
            # Step 2: Create Excel file
            pbar.set_description("📋 Creating Excel file")
            df = pd.DataFrame(data_for_excel)
            pbar.update(1)
            
            # Step 3: Format Excel
            pbar.set_description("📋 Formatting Excel")
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Video Processing Report', index=False)
                
                # Get the workbook and worksheet
                workbook = writer.book
                worksheet = writer.sheets['Video Processing Report']
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                
                # Format headers
                from openpyxl.styles import Font, PatternFill
                header_font = Font(bold=True)
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                
                for cell in worksheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
            pbar.update(1)
            
            # Step 4: Upload to Drive
            pbar.set_description("📋 Uploading to Drive")
            if self.csv_file_id:
                # Update existing Excel file
                self.update_existing_csv_file(excel_path, show_upload_progress=False)
            else:
                # Create new Excel file in main folder
                self.csv_file_id = self.drive_manager.upload_file(
                    excel_path, self.main_folder_id, self.csv_filename, show_progress=False
                )
                # Save the file ID to config
                self.save_csv_file_id()
            pbar.update(1)
            
            # Step 5: Cleanup
            pbar.set_description("📋 Finalizing")
            excel_path.unlink()  # Cleanup local file
            pbar.update(1)
            
            pbar.set_description("✅ Excel report complete")
            pbar.close()
            print(f"📊 Report saved with {len(data_for_excel)} videos")
            
        except Exception as e:
            pbar.close()
            logging.error(f"Error updating Excel report: {e}")
            print(f"❌ Error generating report: {e}")
    
    def handle_empty_report(self):
        """Handle case when no data exists for report - create empty report."""
        try:
            print("📋 Creating empty report (no videos to track)")
            
            # Create empty Excel file
            excel_path = self.video_processor.temp_dir / self.csv_filename
            
            # Create empty DataFrame with headers
            empty_data = pd.DataFrame(columns=[
                'db_filename', 'task_description', 'video_length_seconds',
                'video_length_formatted', 'real_time_length_seconds', 'real_time_length_formatted'
            ])
            
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                empty_data.to_excel(writer, sheet_name='Video Processing Report', index=False)
                
                # Format headers even for empty report
                workbook = writer.book
                worksheet = writer.sheets['Video Processing Report']
                
                from openpyxl.styles import Font, PatternFill
                header_font = Font(bold=True)
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                
                for cell in worksheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
                
                # Auto-adjust column widths for headers
                for column in worksheet.columns:
                    column_letter = column[0].column_letter
                    worksheet.column_dimensions[column_letter].width = 20
            
            # Upload or update the report
            if self.csv_file_id:
                # Update existing file
                self.update_existing_csv_file(excel_path, show_upload_progress=False)
                print("📊 Updated report with empty data")
            else:
                # Create new file
                self.csv_file_id = self.drive_manager.upload_file(
                    excel_path, self.main_folder_id, self.csv_filename, show_progress=False
                )
                self.save_csv_file_id()
                print("📊 Created new empty report")
            
            # Cleanup temp file
            excel_path.unlink()
            logging.info("Created/updated empty Excel report")
            
        except Exception as e:
            logging.error(f"Error handling empty report: {e}")
            print(f"⚠️ Error creating empty report: {e}")
    
    def update_existing_csv_file(self, local_excel_path, show_upload_progress=True):
        """Update existing Excel file on Google Drive by replacing its content."""
        try:
            # Update the existing file content instead of deleting and recreating
            media = MediaFileUpload(local_excel_path, resumable=True)
            
            if show_upload_progress:
                file_size = os.path.getsize(local_excel_path)
                pbar = tqdm(total=file_size, desc=f"📋 Updating {self.csv_filename}", unit="B", unit_scale=True,
                           bar_format='{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} ({rate_fmt})',
                           mininterval=0.1)
                uploaded_bytes = 0
            
            # Update the file content while keeping the same file ID
            request = self.drive_manager.service.files().update(
                fileId=self.csv_file_id,
                media_body=media
            )
            
            response = None
            while response is None:
                try:
                    status, response = request.next_chunk()
                    if show_upload_progress and status:
                        current_bytes = status.resumable_progress or 0
                        if current_bytes > uploaded_bytes:
                            pbar.update(current_bytes - uploaded_bytes)
                            uploaded_bytes = current_bytes
                    elif show_upload_progress and response:
                        # Upload completed, ensure we reach 100%
                        remaining = file_size - uploaded_bytes
                        if remaining > 0:
                            pbar.update(remaining)
                except Exception as e:
                    if show_upload_progress:
                        pbar.close()
                    raise e
            
            if show_upload_progress:
                pbar.close()
            
            logging.info(f"Updated Excel file content (ID: {self.csv_file_id})")
            
        except Exception as e:
            logging.error(f"Error updating existing Excel file: {e}")
            # Fallback: if update fails, try delete and recreate
            try:
                self.drive_manager.service.files().delete(fileId=self.csv_file_id).execute()
                logging.info(f"Fallback: Deleted old Excel file (ID: {self.csv_file_id})")
                
                # Upload new version to main folder
                self.csv_file_id = self.drive_manager.upload_file(
                    local_excel_path, self.main_folder_id, self.csv_filename, show_progress=show_upload_progress
                )
                
                # Update config with new file ID
                self.save_csv_file_id()
                logging.info(f"Fallback: Created new Excel file (ID: {self.csv_file_id})")
            except Exception as fallback_error:
                logging.error(f"Fallback also failed: {fallback_error}")
                raise fallback_error
    
    def save_csv_file_id(self):
        """Save CSV file ID to config."""
        try:
            config = {
                'db_folder_id': self.db_folder_id,
                'videos_folder_id': self.videos_folder_id,
                'main_folder_id': self.main_folder_id,  # Save main folder ID
                'csv_file_id': self.csv_file_id,
                'main_folder_name': self.main_folder_name
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
        except Exception as e:
            logging.error(f"Error saving config: {e}")
    
    def start_monitoring(self, check_interval=10):
        """Start monitoring for new files."""
        logging.info("Starting Google Drive monitoring...")
        logging.info(f"Checking every {check_interval} seconds")
        
        # Show initial session info with folder details
        print(f"\n{'='*60}")
        print(f"🚀 AUTOMATED VIDEO PROCESSOR STARTED")
        print(f"📁 Main Folder: {self.main_folder_name or 'Unknown'}")
        print(f"📅 Session Start: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📄 Check Interval: {check_interval} seconds")
        print(f"📊 Videos Processed This Session: {self.session_processed_count}")
        
        # Show initial video count in folder
        try:
            if hasattr(self, 'videos_folder_id') and self.videos_folder_id:
                video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                initial_video_count = len([f for f in video_files if f['name'].endswith('.mp4')])
                print(f"🎬 Current Videos in Drive Folder: {initial_video_count}")
            else:
                print(f"🎬 Current Videos in Drive Folder: Setup incomplete")
        except Exception as e:
            print(f"🎬 Current Videos in Drive Folder: Error counting ({str(e)[:50]}...)")
            logging.error(f"Error counting initial videos: {e}")
            
        print(f"{'='*60}\n")
        
        # Initial scan for existing files
        print("🔍 Performing initial scan...")
        self.check_for_new_files()
        
        try:
            while True:
                time.sleep(check_interval)
                self.check_for_new_files()
        except KeyboardInterrupt:
            # Show final session summary
            session_duration = datetime.now() - self.session_start_time
            session_hours = int(session_duration.total_seconds() // 3600)
            session_minutes = int((session_duration.total_seconds() % 3600) // 60)
            
            print(f"\n{'='*60}")
            print(f"🛑 MONITORING STOPPED")
            print(f"📁 Main Folder: {self.main_folder_name or 'Unknown'}")
            print(f"📊 Final Session Stats:")
            print(f"   • Videos Processed This Session: {self.session_processed_count}")
            print(f"   • Session Duration: {session_hours:02d}h {session_minutes:02d}m")
            
            # Get actual count of videos in Google Drive folder
            try:
                video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                total_videos_in_drive = len([f for f in video_files if f['name'].endswith('.mp4')])
                print(f"   • Total Videos in Drive Folder: {total_videos_in_drive}")
            except Exception as e:
                print(f"   • Total Videos in Drive Folder: Unable to count")
            
            print(f"{'='*60}")
            
            logging.info(f"Monitoring stopped by user. Session processed {self.session_processed_count} videos in {session_hours:02d}h {session_minutes:02d}m")

def main():
    """Main function to start the automated processor."""
    print("Automated Google Drive DB to Video Processor")
    print("=" * 50)
    
    try:
        monitor = DriveMonitor()
        
        # Check if we have valid folder IDs
        if not hasattr(monitor, 'db_folder_id') or not monitor.db_folder_id:
            print("Configuration incomplete. Please run setup again.")
            return
        
        print(f"Monitoring Google Drive folders...")
        print("Press Ctrl+C to stop")
        
        monitor.start_monitoring(check_interval=10)  # Check every 10 seconds instead of 30
        
    except Exception as e:
        logging.error(f"Error starting monitor: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()