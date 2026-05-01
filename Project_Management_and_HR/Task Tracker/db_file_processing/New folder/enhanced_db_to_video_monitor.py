"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import sqlite3
import cv2
import time
import json
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading
import queue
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
import gc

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
        logging.FileHandler('enhanced_video_processor.log', encoding='utf-8'),  # UTF-8 encoding for emojis
        logging.StreamHandler()
    ]
)

class EnhancedGoogleDriveManager:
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
    
    def list_files_in_folder(self, folder_id, mime_type=None, show_progress=True):
        """List ALL files in a folder with pagination to handle large numbers of files (100+)."""
        all_files = []
        page_token = None
        
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        while True:
            try:
                # Use pageSize=1000 (maximum allowed) to get as many files as possible per request
                results = self.service.files().list(
                    q=query,
                    pageSize=1000,  # Maximum allowed by Google Drive API
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, mimeType, size, createdTime, modifiedTime)"
                ).execute()
                
                files = results.get('files', [])
                all_files.extend(files)
                
                page_token = results.get('nextPageToken')
                
                if show_progress and len(all_files) % 100 == 0 and len(all_files) > 0:
                    print(f"[FILES] Loaded {len(all_files)} files so far...")
                
                if not page_token:
                    break
                    
            except Exception as e:
                logging.error(f"Error fetching files: {e}")
                if show_progress:
                    print(f"[WARN] Error fetching files: {e}")
                break
        
        if show_progress and len(all_files) > 100:
            print(f"[INFO] Large dataset detected: {len(all_files)} files found (pagination handled)")
        
        logging.info(f"Listed {len(all_files)} files from folder {folder_id}")
        return all_files
    
    def download_file(self, file_id, local_path, show_progress=True):
        """Download file from Google Drive with progress bar and retry logic."""
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                request = self.service.files().get_media(fileId=file_id)
                fh = io.BytesIO()
                downloader = MediaIoBaseDownload(fh, request)
                
                done = False
                if show_progress:
                    pbar = tqdm(total=100, desc="[DOWNLOAD] Downloading", unit="%", 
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
                return True
                
            except Exception as e:
                retry_count += 1
                logging.warning(f"Download attempt {retry_count} failed: {e}")
                if retry_count >= max_retries:
                    logging.error(f"Failed to download after {max_retries} attempts: {e}")
                    raise e
                else:
                    print(f"[WARN] Download failed, retrying ({retry_count}/{max_retries})...")
                    time.sleep(2)  # Wait before retry
    
    def upload_file(self, local_path, folder_id, filename=None, show_progress=True):
        """Upload file to Google Drive with progress bar and retry logic."""
        if not filename:
            filename = os.path.basename(local_path)
        
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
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
                    pbar = tqdm(total=file_size, desc=f"[UPLOAD] Uploading {filename}", unit="B", unit_scale=True,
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
                    print(f"[OK] Upload complete: {filename}")
                
                logging.info(f"Uploaded: {filename} (ID: {response.get('id')})")
                return response.get('id')
                
            except Exception as e:
                retry_count += 1
                logging.warning(f"Upload attempt {retry_count} failed: {e}")
                if retry_count >= max_retries:
                    logging.error(f"Failed to upload after {max_retries} attempts: {e}")
                    raise e
                else:
                    print(f"[WARN] Upload failed, retrying ({retry_count}/{max_retries})...")
                    time.sleep(2)  # Wait before retry

class EnhancedVideoProcessor:
    def __init__(self):
        self.temp_dir = Path("temp_enhanced_processing")
        self.temp_dir.mkdir(exist_ok=True)
    
    def read_task_description(self, db_path):
        """Read task description from database."""
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(f"SELECT {COLUMN_TASK} FROM {TABLE_TASK} WHERE {COLUMN_TASK} IS NOT NULL")
            rows = [r[0] for r in cur.fetchall() if isinstance(r[0], str) and r[0].strip()]
            conn.close()
            return max(rows, key=lambda s: len(s)) if rows else None
        except Exception as e:
            logging.error(f"Error reading task description: {e}")
            return None
    
    def get_timestamp_info(self, db_path):
        """Get first and last timestamp from database - enhanced from final_report_generator.py."""
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get first and last timestamps
            cur.execute(f"SELECT MIN(timestamp), MAX(timestamp) FROM {TABLE_IMAGES} WHERE timestamp IS NOT NULL")
            result = cur.fetchone()
            conn.close()
            
            if result and result[0] is not None and result[1] is not None:
                min_timestamp, max_timestamp = result
                
                # Convert timestamps to datetime objects
                # Handle different timestamp formats
                start_dt = self.parse_timestamp(min_timestamp)
                end_dt = self.parse_timestamp(max_timestamp)
                
                if start_dt and end_dt:
                    # Extract time portions (HH:MM:SS)
                    start_time = start_dt.strftime("%H:%M:%S")
                    end_time = end_dt.strftime("%H:%M:%S")
                    
                    # Calculate duration
                    duration_seconds = (end_dt - start_dt).total_seconds()
                    duration_formatted = self.format_duration(abs(duration_seconds))
                    
                    return {
                        'start_time': start_time,
                        'end_time': end_time,
                        'duration': duration_formatted,
                        'duration_seconds': abs(duration_seconds)
                    }
            
            return {
                'start_time': 'N/A',
                'end_time': 'N/A',
                'duration': 'N/A',
                'duration_seconds': 0
            }
            
        except Exception as e:
            logging.error(f"Error getting timestamp info: {e}")
            return {
                'start_time': 'Error',
                'end_time': 'Error',
                'duration': 'Error',
                'duration_seconds': 0
            }
    
    def parse_timestamp(self, timestamp):
        """Parse timestamp from various formats - enhanced from final_report_generator.py."""
        try:
            # If it's already a datetime object
            if isinstance(timestamp, datetime):
                return timestamp
            
            # If it's a Unix timestamp (integer or float)
            if isinstance(timestamp, (int, float)):
                return datetime.fromtimestamp(timestamp)
            
            # If it's a string, try various formats
            if isinstance(timestamp, str):
                # First, try the specific format from your database: 2025-08-15-16-53-41-134
                try:
                    # Handle the hyphen-separated format with milliseconds
                    if len(timestamp) >= 23 and timestamp.count('-') >= 6:
                        # Format: YYYY-MM-DD-HH-MM-SS-mmm
                        parts = timestamp.split('-')
                        if len(parts) >= 7:
                            year, month, day, hour, minute, second, millisecond = parts[:7]
                            dt_str = f"{year}-{month}-{day} {hour}:{minute}:{second}.{millisecond}"
                            return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S.%f")
                except:
                    pass
                
                # Try the same format but without milliseconds: 2025-08-15-16-53-41
                try:
                    if len(timestamp) >= 19 and timestamp.count('-') == 5:
                        # Format: YYYY-MM-DD-HH-MM-SS
                        parts = timestamp.split('-')
                        if len(parts) == 6:
                            year, month, day, hour, minute, second = parts
                            dt_str = f"{year}-{month}-{day} {hour}:{minute}:{second}"
                            return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
                except:
                    pass
                
                # Try ISO format with microseconds
                try:
                    return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except:
                    pass
                
                # Try common datetime formats
                formats = [
                    "%Y-%m-%d %H:%M:%S.%f",
                    "%Y-%m-%d %H:%M:%S",
                    "%Y-%m-%dT%H:%M:%S.%fZ",
                    "%Y-%m-%dT%H:%M:%SZ",
                    "%Y-%m-%dT%H:%M:%S.%f",
                    "%Y-%m-%dT%H:%M:%S"
                ]
                
                for fmt in formats:
                    try:
                        return datetime.strptime(timestamp, fmt)
                    except:
                        continue
                
                # Try as Unix timestamp string
                try:
                    return datetime.fromtimestamp(float(timestamp))
                except:
                    pass
            
            return None
            
        except Exception as e:
            logging.error(f"Error parsing timestamp {timestamp}: {e}")
            return None
    
    def extract_frames_batch(self, db_path, batch_size=50, show_progress=True, progress_callback=None):
        """Extract frames from database using batch processing to prevent memory issues."""
        frames = []
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get total count for progress bar
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
            total_frames = cur.fetchone()[0]
            
            if total_frames == 0:
                conn.close()
                return frames
            
            if show_progress:
                pbar = tqdm(total=total_frames, desc="[BATCH] Extracting frames", unit="frames",
                           bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
            
            processed = 0
            for offset in range(0, total_frames, batch_size):
                # Process in small batches using LIMIT and OFFSET
                cur.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL ORDER BY timestamp LIMIT {batch_size} OFFSET {offset}")
                batch_rows = cur.fetchall()
                
                batch_frames = []
                for (blob,) in batch_rows:
                    if isinstance(blob, (bytes, bytearray)) and blob[:2] == b'\xff\xd8':
                        arr = np.frombuffer(blob, dtype=np.uint8)
                        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                        if img is not None:
                            batch_frames.append(img)
                    
                    processed += 1
                    if show_progress:
                        pbar.update(1)
                    
                    # Progress callback for dual progress bars
                    if progress_callback:
                        progress_percentage = (processed / total_frames) * 100
                        progress_callback(progress_percentage)
                
                # Add batch to main frames list
                frames.extend(batch_frames)
                
                # Clear batch memory and force garbage collection
                batch_frames.clear()
                del batch_frames
                gc.collect()
            
            if show_progress:
                pbar.close()
                
            conn.close()
            logging.info(f"Successfully extracted {len(frames)} frames using batch processing (batches of {batch_size})")
            
        except Exception as e:
            logging.error(f"Error extracting frames with batch processing: {e}")
        
        return frames
    
    def extract_frames(self, db_path, show_progress=True):
        """Legacy method - now uses batch processing for memory efficiency."""
        return self.extract_frames_batch(db_path, batch_size=50, show_progress=show_progress)
    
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
    
    def render_video_batch(self, db_path, text, output_path, batch_size=50, show_progress=True, progress_callback=None):
        """Render video directly from database using batch processing to prevent memory issues."""
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get total count and first frame for dimensions
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
            total_frames = cur.fetchone()[0]
            
            if total_frames == 0:
                conn.close()
                return False, "No frames to process"
            
            # Get first frame to determine dimensions
            cur.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL ORDER BY timestamp LIMIT 1")
            first_blob = cur.fetchone()[0]
            
            if not first_blob:
                conn.close()
                return False, "No valid frames found"
            
            # Decode first frame to get dimensions
            arr = np.frombuffer(first_blob, dtype=np.uint8)
            first_frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if first_frame is None:
                conn.close()
                return False, "Could not decode first frame"
            
            original_h, original_w, _ = first_frame.shape
            
            # Calculate required text height
            required_text_height, text_lines = self.calculate_text_requirements(text, original_w) if text else (0, [])
            
            # Determine if we need to resize frames
            max_text_height = int(0.4 * original_h)
            
            if required_text_height > max_text_height:
                scale_factor = (original_h - required_text_height) / original_h
                scale_factor = max(scale_factor, 0.6)
                new_h = int(original_h * scale_factor)
                new_w = int(original_w * scale_factor)
                h, w = new_h, new_w
                required_text_height, text_lines = self.calculate_text_requirements(text, w) if text else (0, [])
                logging.info(f"Will resize frames from {original_w}x{original_h} to {w}x{h} for text")
            else:
                h, w = original_h, original_w
            
            # Setup video writer
            bar_h = max(required_text_height, 80) if text else 0
            text_overlay = self.create_text_overlay(text, w, bar_h) if text else None
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            canvas_h = h + bar_h if text else h
            writer = cv2.VideoWriter(str(output_path), fourcc, FPS, (w, canvas_h))
            
            # Progress bars
            if show_progress:
                overall_pbar = tqdm(total=total_frames, desc="[VIDEO] Batch rendering", unit="frames",
                                  bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})',
                                  position=0)
                batch_pbar = tqdm(total=batch_size, desc="[BATCH] Current batch", unit="frames",
                                bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}%',
                                position=1, leave=False)
            
            processed = 0
            for offset in range(0, total_frames, batch_size):
                # Reset batch progress bar
                if show_progress:
                    current_batch_size = min(batch_size, total_frames - offset)
                    batch_pbar.reset(total=current_batch_size)
                    batch_pbar.set_description(f"[BATCH] Processing {offset//batch_size + 1}/{(total_frames + batch_size - 1)//batch_size}")
                
                # Get batch of images
                cur.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL ORDER BY timestamp LIMIT {batch_size} OFFSET {offset}")
                batch_rows = cur.fetchall()
                
                batch_frames = []
                for (blob,) in batch_rows:
                    if isinstance(blob, (bytes, bytearray)) and blob[:2] == b'\xff\xd8':
                        arr = np.frombuffer(blob, dtype=np.uint8)
                        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                        if img is not None:
                            # Resize if needed
                            if h != original_h or w != original_w:
                                img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
                            batch_frames.append(img)
                    
                    if show_progress:
                        batch_pbar.update(1)
                
                # Write batch frames to video
                for img in batch_frames:
                    if text and text_overlay is not None:
                        canvas = np.zeros((canvas_h, w, 3), dtype=np.uint8)
                        canvas[0:h, 0:w] = img
                        cv2.line(canvas, (0, h), (w, h), (50, 50, 50), 1)
                        canvas[h:h+bar_h, 0:w] = text_overlay
                        writer.write(canvas)
                    else:
                        writer.write(img)
                    
                    processed += 1
                    if show_progress:
                        overall_pbar.update(1)
                    
                    # Progress callback for external progress tracking
                    if progress_callback:
                        progress_percentage = (processed / total_frames) * 100
                        progress_callback(progress_percentage)
                
                # Clear batch memory and force garbage collection
                batch_frames.clear()
                del batch_frames
                gc.collect()
            
            if show_progress:
                batch_pbar.close()
                overall_pbar.close()
            
            writer.release()
            conn.close()
            
            logging.info(f"Successfully rendered video with {processed} frames using batch processing (batches of {batch_size})")
            return True, None
            
        except Exception as e:
            logging.error(f"Error in batch video rendering: {e}")
            return False, str(e)
    
    def render_video(self, frames, text, output_path, show_progress=True):
        """Legacy method - render video with text overlay and progress bar, resizing frames if needed."""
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
                resize_pbar = tqdm(total=len(frames), desc="[SYNC] Resizing frames for text", unit="frames",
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
            pbar = tqdm(total=len(frames), desc="[VIDEO] Rendering video", unit="frames",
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
    
    def process_db_file_batch(self, db_path, output_path, batch_size=50, show_progress=True, progress_callback=None):
        """Process a single DB file using batch processing to prevent memory issues."""
        try:
            # Extract metadata without loading all frames into memory
            desc = self.read_task_description(db_path)
            timestamp_info = self.get_timestamp_info(db_path)
            
            # Get frame count for metrics calculation
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
            frame_count = cur.fetchone()[0]
            conn.close()
            
            if frame_count == 0:
                return {'success': False, 'error': 'No valid frames found in database'}
            
            # Render video using batch processing
            success, error = self.render_video_batch(db_path, desc, output_path, 
                                                    batch_size=batch_size, 
                                                    show_progress=show_progress,
                                                    progress_callback=progress_callback)
            
            if success:
                # Calculate metrics using frame count
                video_length = frame_count / FPS
                real_time_length = video_length * 3  # Simple 3x calculation
                
                return {
                    'success': True,
                    'db_filename': os.path.basename(db_path),
                    'video_filename': f"{os.path.splitext(os.path.basename(db_path))[0]}.mp4",
                    'task_description': desc or "No description available",
                    'video_length_seconds': round(video_length, 2),
                    'video_length_formatted': self.format_duration(video_length),
                    'real_time_length_seconds': round(real_time_length, 2),
                    'real_time_length_formatted': self.format_duration(real_time_length),
                    'db_start_time': timestamp_info['start_time'],
                    'db_end_time': timestamp_info['end_time'],
                    'db_duration': timestamp_info['duration'],
                    'db_duration_seconds': timestamp_info['duration_seconds'],
                    'frame_count': frame_count
                }
            else:
                return {'success': False, 'error': error}
                
        except Exception as e:
            logging.error(f"Error processing {db_path} with batch processing: {e}")
            return {'success': False, 'error': str(e)}
    
    def process_db_file(self, db_path, output_path, show_progress=True):
        """Process a single DB file - now uses batch processing for memory efficiency."""
        return self.process_db_file_batch(db_path, output_path, batch_size=50, show_progress=show_progress)
    
    def format_duration(self, seconds):
        """Format seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

class EnhancedDriveMonitor:
    def __init__(self, config_file='enhanced_drive_config.json'):
        self.config_file = config_file
        self.drive_manager = EnhancedGoogleDriveManager()
        self.video_processor = EnhancedVideoProcessor()
        self.processed_files = set()
        self.csv_data = []
        self.csv_file_id = None  # Store the CSV file ID for updates
        self.csv_filename = "enhanced_video_processing_report.xlsx"  # Enhanced Excel format
        self.session_processed_count = 0  # Counter for current session
        self.session_start_time = datetime.now()  # Track when session started
        self.main_folder_name = None  # Store main folder name
        self.initial_scan_completed = False  # Track if initial scan is done
        self.sync_stats = {'recreated_videos': 0, 'deleted_orphaned_videos': 0}  # Track sync operations
        self.session_new_videos = 0  # Track new videos processed this session
        
        # Smart change detection system
        self.current_state = {
            'db_files': set(),      # Set of DB filenames
            'db_count': 0,          # Count of DB files
            'video_files': set(),   # Set of video filenames  
            'video_count': 0,       # Count of video files
            'report_exists': False  # Whether Excel report exists
        }
        self.silent_mode = False    # Track if we're in silent monitoring mode
        self.console_handler = None  # Store reference to console handler for dynamic log level changes
        
        # Command interface attributes
        self.command_queue = queue.Queue()
        self.command_thread = None
        self.auto_report_enabled = False  # Disable automatic reports by default
        
        self.setup_dynamic_logging()
        self.load_config()
    
    def setup_dynamic_logging(self):
        """Setup dynamic logging that can change console log level during silent monitoring."""
        # Find the existing console handler from the root logger
        root_logger = logging.getLogger()
        for handler in root_logger.handlers:
            if isinstance(handler, logging.StreamHandler) and handler.stream.name == '<stderr>':
                self.console_handler = handler
                break
        
        if not self.console_handler:
            # If no console handler found, create one
            self.console_handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            self.console_handler.setFormatter(formatter)
            root_logger.addHandler(self.console_handler)
    
    def set_silent_logging(self, silent=True):
        """Enable or disable silent logging mode."""
        if self.console_handler:
            if silent:
                # In silent mode: only show WARNING and ERROR on console, INFO still goes to file
                self.console_handler.setLevel(logging.WARNING)
            else:
                # Normal mode: show all INFO and above on console
                self.console_handler.setLevel(logging.INFO)
        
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
            print(f"[FOLDER] Root folder found: {root_folder_info['name']}")
        except Exception as e:
            print(f"[ERROR] Error accessing root folder: {e}")
            print("Please check that the folder ID is correct and you have access to it.")
            return
        
        # Get main folder name from user
        main_folder = input("Enter the name for your main project folder (will be created in the specified root folder): ")
        
        try:
            # Create or find the main folder in the specified root folder
            print(f"[SETUP] Setting up main folder: {main_folder}")
            main_folder_id = self.drive_manager.find_or_create_folder(main_folder, ROOT_FOLDER_ID)
            
            # Store main folder name and ID
            self.main_folder_name = main_folder
            self.main_folder_id = main_folder_id
            
            # Create or find the db files subfolder
            print("[FOLDER] Setting up 'db files' subfolder...")
            self.db_folder_id = self.drive_manager.find_or_create_folder("db files", main_folder_id)
            
            # Create or find the videos subfolder
            print("[FOLDER] Setting up 'videos' subfolder...")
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
            
            print("[OK] Folder structure created successfully!")
            print(f"[FOLDER] Root folder: {root_folder_info['name']}")
            print(f"[FOLDER] Main folder: {self.main_folder_name}")
            print(f"[FOLDER] DB files folder: {self.main_folder_name}/db files")
            print(f"[FOLDER] Videos folder: {self.main_folder_name}/videos")
            
            # Clean up old report files from folders
            self.cleanup_old_reports()
            
            # Test folder access with enhanced file listing
            print("[SCAN] Testing folder access...")
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_count = len([f for f in video_files if f['name'].endswith('.mp4')])
            print(f"[OK] Successfully accessed folders - found {video_count} existing videos")
            
            if video_count > 100:
                print(f"[INFO] Large dataset detected: {video_count} videos (enhanced processing enabled)")
            
        except Exception as e:
            print(f"Error setting up folders: {e}")
            logging.error(f"Error setting up folders: {e}")
            raise
    
    def cleanup_old_reports(self):
        """Remove old report files from videos folder and main folder - enhanced version."""
        try:
            print("[CLEANUP] Cleaning up old report files...")
            
            # Clean up reports from videos folder
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_reports = [f for f in video_files if 
                          (f['name'].startswith('video_processing_report') or 
                           f['name'].startswith('enhanced_video_processing_report')) and 
                          (f['name'].endswith('.xlsx') or f['name'].endswith('.csv'))]
            
            # Clean up reports from main folder
            main_files = self.drive_manager.list_files_in_folder(self.main_folder_id)
            main_reports = [f for f in main_files if 
                          (f['name'].startswith('video_processing_report') or 
                           f['name'].startswith('enhanced_video_processing_report')) and 
                          (f['name'].endswith('.xlsx') or f['name'].endswith('.csv'))]
            
            all_reports = video_reports + main_reports
            
            if all_reports:
                for report in all_reports:
                    try:
                        self.drive_manager.service.files().delete(fileId=report['id']).execute()
                        folder_type = "videos folder" if report in video_reports else "main folder"
                        print(f"[DELETE] Removed old report: {report['name']} (from {folder_type})")
                        logging.info(f"Deleted old report from {folder_type}: {report['name']}")
                    except Exception as e:
                        print(f"[WARN] Could not remove {report['name']}: {e}")
                        logging.error(f"Error deleting old report {report['name']}: {e}")
                
                print(f"[OK] Cleanup complete - removed {len(all_reports)} old report(s)")
            else:
                print("[OK] No old reports found")
                
        except Exception as e:
            print(f"[WARN] Error during cleanup: {e}")
            logging.error(f"Error during cleanup: {e}")
    
    def get_current_folder_state(self, show_progress=False):
        """Get current state of DB files, videos, and report."""
        try:
            # Get DB files with enhanced pagination (silent during monitoring)
            db_files = self.drive_manager.list_files_in_folder(self.db_folder_id, show_progress=show_progress)
            db_list = [f for f in db_files if f['name'].endswith('.db')]
            
            # Get video files with enhanced pagination (silent during monitoring)
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id, show_progress=show_progress)
            video_list = [f for f in video_files if f['name'].endswith('.mp4')]
            
            # Check if Excel report exists (silent during monitoring)
            main_files = self.drive_manager.list_files_in_folder(self.main_folder_id, show_progress=show_progress)
            report_exists = any(f['name'] == self.csv_filename for f in main_files)
            
            return {
                'db_files': {f['name'] for f in db_list},
                'db_count': len(db_list),
                'video_files': {f['name'] for f in video_list},
                'video_count': len(video_list),
                'report_exists': report_exists
            }
            
        except Exception as e:
            logging.error(f"Error getting current folder state: {e}")
            return self.current_state  # Return current state on error
    
    def detect_changes(self):
        """Detect if there are any changes from the last known state."""
        try:
            new_state = self.get_current_folder_state(show_progress=False)  # Silent during change detection
            
            changes_detected = []
            
            # Check DB file changes
            if new_state['db_count'] != self.current_state['db_count']:
                if new_state['db_count'] > self.current_state['db_count']:
                    added = new_state['db_files'] - self.current_state['db_files']
                    changes_detected.append(f"Added {len(added)} DB file(s): {', '.join(list(added)[:3])}{'...' if len(added) > 3 else ''}")
                else:
                    removed = self.current_state['db_files'] - new_state['db_files']
                    changes_detected.append(f"Removed {len(removed)} DB file(s): {', '.join(list(removed)[:3])}{'...' if len(removed) > 3 else ''}")
            elif new_state['db_files'] != self.current_state['db_files']:
                # Same count but different files (renamed files)
                added = new_state['db_files'] - self.current_state['db_files']
                removed = self.current_state['db_files'] - new_state['db_files']
                if added or removed:
                    changes_detected.append(f"DB files changed: +{len(added)} -{len(removed)}")
            
            # Check video file changes
            if new_state['video_count'] != self.current_state['video_count']:
                if new_state['video_count'] > self.current_state['video_count']:
                    added = new_state['video_files'] - self.current_state['video_files']
                    changes_detected.append(f"Added {len(added)} video(s): {', '.join(list(added)[:3])}{'...' if len(added) > 3 else ''}")
                else:
                    removed = self.current_state['video_files'] - new_state['video_files']
                    changes_detected.append(f"Removed {len(removed)} video(s): {', '.join(list(removed)[:3])}{'...' if len(removed) > 3 else ''}")
            elif new_state['video_files'] != self.current_state['video_files']:
                # Same count but different files (renamed files)
                added = new_state['video_files'] - self.current_state['video_files']
                removed = self.current_state['video_files'] - new_state['video_files']
                if added or removed:
                    changes_detected.append(f"Video files changed: +{len(added)} -{len(removed)}")
            
            # Check report existence
            if new_state['report_exists'] != self.current_state['report_exists']:
                if new_state['report_exists']:
                    changes_detected.append("Excel report appeared")
                else:
                    changes_detected.append("Excel report deleted")
            
            # Check for sync issues (mismatched files)
            db_base_names = {os.path.splitext(f)[0] for f in new_state['db_files']}
            video_base_names = {os.path.splitext(f)[0] for f in new_state['video_files']}
            
            missing_videos = db_base_names - video_base_names
            orphaned_videos = video_base_names - db_base_names
            
            if missing_videos:
                changes_detected.append(f"Missing {len(missing_videos)} video(s) for existing DB files")
            if orphaned_videos:
                changes_detected.append(f"Found {len(orphaned_videos)} orphaned video(s) without DB files")
            
            return changes_detected, new_state
            
        except Exception as e:
            logging.error(f"Error detecting changes: {e}")
            return [], self.current_state
    
    def update_current_state(self, new_state):
        """Update the current state after processing changes."""
        self.current_state = new_state.copy()
        logging.debug(f"State updated: {self.current_state['db_count']} DB files, {self.current_state['video_count']} videos, Report: {self.current_state['report_exists']}")
    
    def sync_videos_with_db_files(self):
        """Synchronize videos folder with db files folder - ensure they match perfectly."""
        try:
            print("[SYNC] Synchronizing videos with DB files...")
            
            # Get all DB files with enhanced pagination
            db_files = self.drive_manager.list_files_in_folder(self.db_folder_id)
            db_list = [f for f in db_files if f['name'].endswith('.db')]
            
            # Get all video files with enhanced pagination  
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            video_list = [f for f in video_files if f['name'].endswith('.mp4')]
            
            # Create sets for comparison
            db_names = {os.path.splitext(f['name'])[0] for f in db_list}  # Remove .db extension
            video_names = {os.path.splitext(f['name'])[0] for f in video_list}  # Remove .mp4 extension
            
            # Find missing videos (DB exists but video missing)
            missing_videos = db_names - video_names
            
            # Find orphaned videos (Video exists but DB missing)
            orphaned_videos = video_names - db_names
            
            sync_operations = 0
            
            # Process missing videos immediately
            if missing_videos:
                print(f"[SCAN] Found {len(missing_videos)} missing video(s) to recreate")
                for base_name in missing_videos:
                    db_filename = f"{base_name}.db"
                    db_file = next((f for f in db_list if f['name'] == db_filename), None)
                    
                    if db_file:
                        print(f"[VIDEO] Recreating missing video: {base_name}.mp4")
                        self.process_missing_video(db_file['id'], db_filename, is_recreation=True)
                        self.sync_stats['recreated_videos'] += 1
                        sync_operations += 1
            
            # Delete orphaned videos immediately
            if orphaned_videos:
                print(f"[DELETE] Found {len(orphaned_videos)} orphaned video(s) to delete")
                for base_name in orphaned_videos:
                    video_filename = f"{base_name}.mp4"
                    video_file = next((f for f in video_list if f['name'] == video_filename), None)
                    
                    if video_file:
                        print(f"[DELETE] Deleting orphaned video: {video_filename}")
                        self.delete_orphaned_video(video_file['id'], video_filename)
                        self.sync_stats['deleted_orphaned_videos'] += 1
                        sync_operations += 1
            
            # Handle empty DB folder case
            if not db_list and video_list:
                print(f"[EMPTY] DB folder is empty - deleting all {len(video_list)} video(s)")
                for video_file in video_list:
                    print(f"[DELETE] Deleting video (no DB files): {video_file['name']}")
                    self.delete_orphaned_video(video_file['id'], video_file['name'])
                    self.sync_stats['deleted_orphaned_videos'] += 1
                    sync_operations += 1
            
            if sync_operations > 0:
                print(f"[OK] Sync complete: {self.sync_stats['recreated_videos']} recreated, {self.sync_stats['deleted_orphaned_videos']} deleted")
                logging.info(f"Video-DB sync completed: {self.sync_stats['recreated_videos']} recreated, {self.sync_stats['deleted_orphaned_videos']} deleted")
            else:
                print("[OK] Videos and DB files are in sync")
                
        except Exception as e:
            logging.error(f"Error during video-DB sync: {e}")
            print(f"[WARN] Error during sync: {e}")
    
    def process_missing_video(self, db_file_id, db_filename, is_recreation=False):
        """Process a DB file to recreate its missing video."""
        try:
            # Download DB file
            temp_db_path = self.video_processor.temp_dir / f"sync_{db_filename}"
            self.drive_manager.download_file(db_file_id, temp_db_path, show_progress=False)
            
            # Process to video
            base_name = os.path.splitext(db_filename)[0]
            temp_video_path = self.video_processor.temp_dir / f"sync_{base_name}.mp4"
            
            print(f"[DATA] Processing missing video: {db_filename}")
            result = self.video_processor.process_db_file(temp_db_path, temp_video_path, show_progress=False)
            
            if result['success']:
                # Upload video to Drive
                video_file_id = self.drive_manager.upload_file(
                    temp_video_path, 
                    self.videos_folder_id, 
                    f"{base_name}.mp4",
                    show_progress=False
                )
                
                # Add Google Drive link to result
                video_link = f"https://drive.google.com/file/d/{video_file_id}/view"
                result['video_drive_link'] = video_link
                
                if is_recreation:
                    result['sync_recreated'] = True  # Mark as sync recreation
                    logging.info(f"Successfully recreated missing video: {base_name}.mp4")
                else:
                    result['new_video'] = True  # Mark as new video
                    logging.info(f"Successfully processed new video: {base_name}.mp4")
            else:
                logging.error(f"Failed to recreate video for {db_filename}: {result.get('error')}")
            
            # Cleanup temp files
            if temp_db_path.exists():
                temp_db_path.unlink()
            if temp_video_path.exists():
                temp_video_path.unlink()
                
        except Exception as e:
            logging.error(f"Error processing missing video {db_filename}: {e}")
    
    def delete_orphaned_video(self, video_file_id, video_filename):
        """Delete an orphaned video file from Google Drive."""
        try:
            self.drive_manager.service.files().delete(fileId=video_file_id).execute()
            logging.info(f"Deleted orphaned video: {video_filename}")
            
        except Exception as e:
            logging.error(f"Error deleting orphaned video {video_filename}: {e}")
    
    def smart_check_for_changes(self):
        """Smart monitoring - only process when there are actual changes."""
        try:
            # Detect changes from last known state
            changes_detected, new_state = self.detect_changes()
            
            if not changes_detected:
                # No changes detected - show message only once, then go silent
                if not self.silent_mode:
                    print(f"[OK] No changes detected - monitoring silently... (DB: {new_state['db_count']}, Videos: {new_state['video_count']}, Report: {'OK' if new_state['report_exists'] else 'MISSING'})")
                    self.silent_mode = True  # Enter silent mode
                    self.set_silent_logging(silent=True)  # Suppress INFO logs from console
                # If already in silent mode, don't print anything
                return
            
            # Changes detected! Exit silent mode and process them
            self.silent_mode = False  # Exit silent mode when changes detected
            self.set_silent_logging(silent=False)  # Re-enable INFO logs on console for processing
            print(f"\n[SCAN] CHANGES DETECTED:")
            for change in changes_detected:
                print(f"   • {change}")
            print(f"[SYNC] Processing changes...")
            
            # Run synchronization to handle changes
            self.sync_videos_with_db_files()
            
            # Process new files if any
            self.process_file_changes(new_state)
            
            # Update state after processing
            self.update_current_state(new_state)
            
            print(f"[OK] Changes processed successfully")
            
            # Only update report if auto-reports are enabled
            if self.auto_report_enabled:
                print("[DATA] Auto-updating report after batch processing...")
                self.refresh_complete_report()
            else:
                print("[INFO] Report update skipped (auto-reports disabled)")
                print("       Type 'report' to generate report manually")
            
            # Note: silent_mode will be set to True again on next check if no more changes
            
        except Exception as e:
            logging.error(f"Error in smart change detection: {e}")
    
    def process_file_changes(self, new_state):
        """Process file changes like new DB files, deleted files, etc."""
        try:
            # Use enhanced file listing that handles pagination for 100+ files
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
                print(f"[DELETE] Cleaned up {removed_count} deleted file(s) from report")
                logging.info(f"Removed {removed_count} entries from CSV data for deleted files")
            
            new_files_found = 0
            already_processed = 0
            
            if len(db_files) > 100:
                print(f"[DATA] Processing large dataset: {len(db_files)} DB files found")
            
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
                            print(f"[DATA] Processing existing video data: {filename}")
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
            
            # Always refresh the complete report to reflect ALL current files when there are changes
            should_refresh_report = (
                not self.initial_scan_completed or  # Always refresh during initial scan
                new_files_found > 0 or              # Always refresh when new files are found
                removed_count > 0                   # Always refresh when files are removed
            )
            
            if should_refresh_report:
                if self.auto_report_enabled:
                    self.refresh_complete_report()
                else:
                    print("[INFO] Report refresh skipped (auto-reports disabled)")
            elif not self.initial_scan_completed and new_files_found == 0:
                print("[REPORT] No videos found to process")
                
            self.initial_scan_completed = True
            
            # Show summary if there were skipped files (only during initial scan)
            if not self.initial_scan_completed and (already_processed > 0 or new_files_found > 0):
                print(f"\n[REPORT] Processing Summary:")
                print(f"   • New files processed: {new_files_found}")
                print(f"   • Files skipped (already have videos): {already_processed}")
                print(f"   • Total DB files in folder: {len(db_files)}")
                if len(db_files) > 100:
                    print(f"   • [INFO] Large dataset processing: Enhanced pagination used")
                if self.csv_data:
                    print(f"   • Report updated with {len(self.csv_data)} total videos")
                print()
                    
        except Exception as e:
            logging.error(f"Error checking for new files: {e}")
    
    def add_existing_video_to_report(self, db_filename, video_filename):
        """Add existing video information to CSV data by processing its DB file - enhanced version."""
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
                
                # Extract enhanced data from DB including timestamps - using memory-efficient method
                desc = self.video_processor.read_task_description(temp_db_path)
                timestamp_info = self.video_processor.get_timestamp_info(temp_db_path)
                
                # Get frame count without loading all frames into memory
                conn = sqlite3.connect(temp_db_path)
                cur = conn.cursor()
                cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
                frame_count = cur.fetchone()[0]
                conn.close()
                
                # Calculate real metrics using frame count
                video_length = frame_count / FPS if frame_count else 0
                real_time_length = video_length * 3  # 3x calculation
                
                csv_row = {
                    'success': True,
                    'db_filename': db_filename,
                    'video_filename': video_filename,
                    'task_description': desc or "No description available",
                    'video_length_seconds': round(video_length, 2),
                    'video_length_formatted': self.video_processor.format_duration(video_length),
                    'real_time_length_seconds': round(real_time_length, 2),
                    'real_time_length_formatted': self.video_processor.format_duration(real_time_length),
                    'frame_count': frame_count,
                    'db_start_time': timestamp_info['start_time'],
                    'db_end_time': timestamp_info['end_time'],
                    'db_duration': timestamp_info['duration'],
                    'db_duration_seconds': timestamp_info['duration_seconds'],
                    'video_drive_link': video_link
                }
                self.csv_data.append(csv_row)
                
                # Cleanup temp DB file
                if temp_db_path.exists():
                    temp_db_path.unlink()
                
        except Exception as e:
            logging.error(f"Error processing existing video {db_filename}: {e}")
            # Fallback to basic info if processing fails
            csv_row = {
                'success': True,
                'db_filename': db_filename,
                'video_filename': video_filename,
                'task_description': "Error reading description",
                'video_length_seconds': 0,
                'video_length_formatted': "00:00:00",
                'real_time_length_seconds': 0,
                'real_time_length_formatted': "00:00:00",
                'db_start_time': 'Error',
                'db_end_time': 'Error',
                'db_duration': 'Error',
                'db_duration_seconds': 0,
                'video_drive_link': "Error retrieving link"
            }
            self.csv_data.append(csv_row)
    
    def process_new_file(self, file_id, filename):
        """Process a new DB file with enhanced progress tracking and data collection."""
        try:
            print(f"\n[FILE] Processing: {filename}")
            print("-" * 60)
            
            # Download DB file
            temp_db_path = self.video_processor.temp_dir / filename
            self.drive_manager.download_file(file_id, temp_db_path, show_progress=True)
            
            # Process to video
            base_name = os.path.splitext(filename)[0]
            temp_video_path = self.video_processor.temp_dir / f"{base_name}.mp4"
            
            print("[DATA] Analyzing database...")
            result = self.video_processor.process_db_file(temp_db_path, temp_video_path, show_progress=True)
            
            if result['success']:
                # Upload video to Drive
                print("[UPLOAD] Uploading video...")
                video_file_id = self.drive_manager.upload_file(
                    temp_video_path, 
                    self.videos_folder_id, 
                    f"{base_name}.mp4",
                    show_progress=True
                )
                
                # Add Google Drive link to result
                video_link = f"https://drive.google.com/file/d/{video_file_id}/view"
                result['video_drive_link'] = video_link
                
                # Increment session counters
                self.session_processed_count += 1
                self.session_new_videos += 1  # Track new videos processed
                
                # Calculate session stats
                session_duration = datetime.now() - self.session_start_time
                session_hours = int(session_duration.total_seconds() // 3600)
                session_minutes = int((session_duration.total_seconds() % 3600) // 60)
                
                logging.info(f"Successfully processed: {filename}")
                logging.info(f"SESSION STATS: {self.session_processed_count} videos processed in {session_hours:02d}h {session_minutes:02d}m")
                
                # Show progress in a nice format
                print(f"\n{'='*60}")
                print(f"[OK] NEW VIDEO PROCESSED: {filename}")
                print(f"[INFO] Session Progress: {self.session_new_videos} new videos processed")
                print(f"[TIME] Session Duration: {session_hours:02d}h {session_minutes:02d}m")
                
                # Get actual count of videos in Google Drive folder
                try:
                    video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                    total_videos_in_drive = len([f for f in video_files if f['name'].endswith('.mp4')])
                    print(f"[VIDEO] Total Videos in Drive Folder: {total_videos_in_drive}")
                    
                    if total_videos_in_drive > 100:
                        print(f"[DATA] Large dataset: Enhanced processing active for {total_videos_in_drive} videos")
                except Exception as e:
                    print(f"[VIDEO] Total Videos in Drive Folder: Unable to count ({e})")
                
                print(f"{'='*60}\n")
                
                # Only update report if auto-reports enabled
                if self.auto_report_enabled:
                    print("[DATA] Auto-updating report with new video...")
                    self.refresh_complete_report()
                else:
                    print("[INFO] New video processed - report update skipped")
                    print("       Type 'report' to update report manually")
                
            else:
                print(f"[ERROR] Failed to process: {result.get('error')}")
                logging.error(f"Failed to process {filename}: {result.get('error')}")
            
            # Cleanup temp files
            if temp_db_path.exists():
                temp_db_path.unlink()
            if temp_video_path.exists():
                temp_video_path.unlink()
                
        except Exception as e:
            print(f"[ERROR] Error processing {filename}: {e}")
            logging.error(f"Error processing {filename}: {e}")
    
    def refresh_complete_report(self):
        """Refresh the complete report to include ALL current files in the drive."""
        try:
            print("[DATA] Refreshing complete report with all current files...")
            
            # Get ALL current videos and DB files
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            videos = [f for f in video_files if f['name'].endswith('.mp4')]
            
            # Clear and rebuild csv_data with ALL current files
            self.csv_data = []
            
            print(f"[REPORT] Scanning {len(videos)} current videos for complete report...")
            
            for video in videos:
                video_name = video['name']
                base_name = os.path.splitext(video_name)[0]
                db_filename = f"{base_name}.db"
                
                # Check if we already have processed data for this file
                try:
                    # Get the corresponding DB file
                    db_files = self.drive_manager.list_files_in_folder(self.db_folder_id)
                    db_file = next((f for f in db_files if f['name'] == db_filename), None)
                    
                    if db_file:
                        # Process the DB file to get real data for the report
                        temp_db_path = self.video_processor.temp_dir / f"report_{db_filename}"
                        
                        try:
                            print(f"[DATA] Refreshing data for: {video_name}")
                            self.drive_manager.download_file(db_file['id'], temp_db_path, show_progress=False)
                            
                            # Extract enhanced data from DB including timestamps - using memory-efficient method
                            desc = self.video_processor.read_task_description(temp_db_path)
                            timestamp_info = self.video_processor.get_timestamp_info(temp_db_path)
                            
                            # Get frame count without loading all frames into memory
                            conn = sqlite3.connect(temp_db_path)
                            cur = conn.cursor()
                            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
                            frame_count = cur.fetchone()[0]
                            conn.close()
                            
                            # Calculate real metrics using frame count
                            video_length = frame_count / FPS if frame_count else 0
                            real_time_length = video_length * 3  # 3x calculation
                            
                            # Create video link
                            video_link = f"https://drive.google.com/file/d/{video['id']}/view"
                            
                            csv_row = {
                                'success': True,
                                'db_filename': db_filename,
                                'video_filename': video_name,
                                'task_description': desc or "No description available",
                                'video_length_seconds': round(video_length, 2),
                                'video_length_formatted': self.video_processor.format_duration(video_length),
                                'real_time_length_seconds': round(real_time_length, 2),
                                'real_time_length_formatted': self.video_processor.format_duration(real_time_length),
                                'frame_count': frame_count,
                                'db_start_time': timestamp_info['start_time'],
                                'db_end_time': timestamp_info['end_time'],
                                'db_duration': timestamp_info['duration'],
                                'db_duration_seconds': timestamp_info['duration_seconds'],
                                'video_drive_link': video_link
                            }
                            self.csv_data.append(csv_row)
                            
                            # Cleanup temp DB file
                            if temp_db_path.exists():
                                temp_db_path.unlink()
                                
                        except Exception as e:
                            logging.error(f"Error refreshing data for {video_name}: {e}")
                            # Add basic entry if processing fails
                            video_link = f"https://drive.google.com/file/d/{video['id']}/view"
                            csv_row = {
                                'success': True,
                                'db_filename': db_filename,
                                'video_filename': video_name,
                                'task_description': "Error reading description",
                                'video_length_seconds': 0,
                                'video_length_formatted': "00:00:00",
                                'real_time_length_seconds': 0,
                                'real_time_length_formatted': "00:00:00",
                                'db_start_time': 'Error',
                                'db_end_time': 'Error',
                                'db_duration': 'Error',
                                'db_duration_seconds': 0,
                                'video_drive_link': video_link
                            }
                            self.csv_data.append(csv_row)
                    else:
                        # Video exists but no corresponding DB file (shouldn't happen due to sync, but just in case)
                        logging.warning(f"Video {video_name} has no corresponding DB file")
                        
                except Exception as e:
                    logging.error(f"Error processing video {video_name} for report: {e}")
            
            print(f"[OK] Complete report refreshed with {len(self.csv_data)} total files")
            
            # Now update the enhanced report with the refreshed data
            self.update_enhanced_report()
            
        except Exception as e:
            logging.error(f"Error refreshing complete report: {e}")
            print(f"[WARN] Error refreshing complete report: {e}")
    
    def update_enhanced_report(self):
        """Update enhanced Excel report with comprehensive data and formatting - supports 100+ files."""
        if not self.csv_data:
            # If no data, create empty report or delete existing report
            self.handle_empty_report()
            return
        
        total_steps = 6  # Define total steps for progress bar
        pbar = tqdm(total=total_steps, desc="[REPORT] Generating enhanced Excel report", unit="step",
                   bar_format='{desc}: {n_fmt}/{total_fmt}|{bar}| {percentage:3.0f}% ({elapsed})')
        
        try:
            excel_path = self.video_processor.temp_dir / self.csv_filename
            
            # Step 1: Prepare enhanced data
            pbar.set_description("[REPORT] Preparing enhanced data")
            data_for_excel = []
            for row in self.csv_data:
                if row['success']:
                    data_for_excel.append({
                        'db_filename': row['db_filename'],
                        'video_filename': row.get('video_filename', 'N/A'),
                        'task_description': row['task_description'],
                        'video_length_seconds': row['video_length_seconds'],
                        'video_length_formatted': row['video_length_formatted'],
                        'real_time_length_seconds': row['real_time_length_seconds'],
                        'real_time_length_formatted': row['real_time_length_formatted'],
                        'db_start_time': row.get('db_start_time', 'N/A'),
                        'db_end_time': row.get('db_end_time', 'N/A'),
                        'db_duration': row.get('db_duration', 'N/A'),
                        'video_drive_link': row.get('video_drive_link', 'N/A')
                    })
            pbar.update(1)
            
            # Step 2: Create DataFrame
            pbar.set_description("[REPORT] Creating enhanced DataFrame")
            df = pd.DataFrame(data_for_excel)
            
            # Calculate summary statistics
            total_videos = len(data_for_excel)
            total_video_time = sum(row['video_length_seconds'] for row in data_for_excel)
            total_real_time = sum(row['real_time_length_seconds'] for row in data_for_excel)
            # Frame count removed as per user request
            
            # Calculate total DB duration
            total_db_duration = 0
            for row in data_for_excel:
                db_duration = row.get('db_duration', 'N/A')
                if db_duration and db_duration not in ['N/A', 'Error']:
                    try:
                        time_parts = db_duration.split(':')
                        if len(time_parts) == 3:
                            hours, minutes, seconds = map(int, time_parts)
                            total_db_duration += hours * 3600 + minutes * 60 + seconds
                    except:
                        pass
            
            pbar.update(1)
            
            # Step 3: Create enhanced Excel file with multiple sheets
            pbar.set_description("[REPORT] Creating enhanced Excel file")
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                # Main data sheet
                df.to_excel(writer, sheet_name='Enhanced Video Report', index=False)
                
                # Summary sheet with enhanced statistics
                summary_data = {
                    'Metric': [
                        'Total Videos Processed',
                        'Total Video Length (HH:MM:SS)',
                        'Total Real Time Length (HH:MM:SS)',
                        'Total DB Duration (HH:MM:SS)',
                        'Average Video Length (HH:MM:SS)',
                        'Average Real Time Length (HH:MM:SS)',
                        'Average DB Duration (HH:MM:SS)',
                        'Session Start Time',
                        'New Videos Processed (Session)',
                        'Videos Recreated (Sync)',
                        'Orphaned Videos Deleted (Sync)', 
                        'Report Generated',
                        'Main Folder',
                        'Dataset Size Category'
                    ],
                    'Value': [
                        total_videos,
                        self.video_processor.format_duration(total_video_time),
                        self.video_processor.format_duration(total_real_time),
                        self.video_processor.format_duration(total_db_duration),
                        self.video_processor.format_duration(total_video_time / total_videos) if total_videos > 0 else "00:00:00",
                        self.video_processor.format_duration(total_real_time / total_videos) if total_videos > 0 else "00:00:00",
                        self.video_processor.format_duration(total_db_duration / total_videos) if total_videos > 0 else "00:00:00",
                        self.session_start_time.strftime("%Y-%m-%d %H:%M:%S"),
                        self.session_new_videos,
                        self.sync_stats['recreated_videos'],
                        self.sync_stats['deleted_orphaned_videos'],
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        self.main_folder_name,
                        "Large Dataset (100+)" if total_videos > 100 else "Standard Dataset"
                    ]
                }
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Enhanced Summary', index=False)
                pbar.update(1)
                
                # Step 4: Format enhanced Excel
                pbar.set_description("[REPORT] Applying enhanced formatting")
                from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                from openpyxl.utils import get_column_letter
                
                workbook = writer.book
                
                # Enhanced header formatting
                header_font = Font(bold=True, color="FFFFFF", size=11)
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                
                # Format each sheet
                for sheet_name in workbook.sheetnames:
                    sheet = workbook[sheet_name]
                    
                    # Format headers
                    for cell in sheet[1]:
                        cell.font = header_font
                        cell.fill = header_fill
                        cell.alignment = Alignment(horizontal="center")
                        cell.border = border
                    
                    # Auto-adjust column widths with enhanced logic
                    for column in sheet.columns:
                        max_length = 0
                        column_letter = get_column_letter(column[0].column)
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        # Enhanced width calculation for large datasets
                        if max_length > 50:  # For very long descriptions
                            adjusted_width = 60
                        elif max_length > 30:
                            adjusted_width = min(max_length + 2, 50)
                        else:
                            adjusted_width = max(max_length + 2, 12)
                        sheet.column_dimensions[column_letter].width = adjusted_width
                
                pbar.update(1)
            
            # Step 5: Upload to Drive
            pbar.set_description("[REPORT] Uploading enhanced report")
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
            
            # Step 6: Cleanup and finalize
            pbar.set_description("[REPORT] Finalizing enhanced report")
            excel_path.unlink()  # Cleanup local file
            pbar.update(1)
            
            pbar.set_description("[OK] Enhanced Excel report complete")
            pbar.close()
            
            dataset_info = f" (Large Dataset: 100+ videos)" if len(data_for_excel) > 100 else ""
            print(f"[DATA] Enhanced report saved with {len(data_for_excel)} videos{dataset_info}")
            
        except Exception as e:
            pbar.close()
            logging.error(f"Error updating enhanced Excel report: {e}")
            print(f"[ERROR] Error generating enhanced report: {e}")
    
    def handle_empty_report(self):
        """Handle case when no data exists for report - create enhanced empty report."""
        try:
            print("[REPORT] Creating enhanced empty report (no videos to track)")
            
            # Create empty Excel file
            excel_path = self.video_processor.temp_dir / self.csv_filename
            
            # Create empty DataFrame with enhanced headers
            empty_data = pd.DataFrame(columns=[
                'db_filename', 'video_filename', 'task_description', 'video_length_seconds',
                'video_length_formatted', 'real_time_length_seconds', 'real_time_length_formatted',
                'db_start_time', 'db_end_time', 'db_duration', 'video_drive_link'
            ])
            
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                empty_data.to_excel(writer, sheet_name='Enhanced Video Report', index=False)
                
                # Format headers even for empty report
                workbook = writer.book
                worksheet = writer.sheets['Enhanced Video Report']
                
                from openpyxl.styles import Font, PatternFill
                header_font = Font(bold=True, color="FFFFFF")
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
                print("[DATA] Updated enhanced report with empty data")
            else:
                # Create new file
                self.csv_file_id = self.drive_manager.upload_file(
                    excel_path, self.main_folder_id, self.csv_filename, show_progress=False
                )
                self.save_csv_file_id()
                print("[DATA] Created new enhanced empty report")
            
            # Cleanup temp file
            excel_path.unlink()
            logging.info("Created/updated enhanced empty Excel report")
            
        except Exception as e:
            logging.error(f"Error handling enhanced empty report: {e}")
            print(f"[WARN] Error creating enhanced empty report: {e}")
    
    def update_existing_csv_file(self, local_excel_path, show_upload_progress=True):
        """Update existing Excel file on Google Drive by replacing its content."""
        try:
            # Update the existing file content instead of deleting and recreating
            media = MediaFileUpload(local_excel_path, resumable=True)
            
            if show_upload_progress:
                file_size = os.path.getsize(local_excel_path)
                pbar = tqdm(total=file_size, desc=f"[REPORT] Updating {self.csv_filename}", unit="B", unit_scale=True,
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
            
            logging.info(f"Updated enhanced Excel file content (ID: {self.csv_file_id})")
            
        except Exception as e:
            logging.error(f"Error updating existing enhanced Excel file: {e}")
            # Fallback: if update fails, try delete and recreate
            try:
                self.drive_manager.service.files().delete(fileId=self.csv_file_id).execute()
                logging.info(f"Fallback: Deleted old enhanced Excel file (ID: {self.csv_file_id})")
                
                # Upload new version to main folder
                self.csv_file_id = self.drive_manager.upload_file(
                    local_excel_path, self.main_folder_id, self.csv_filename, show_progress=show_upload_progress
                )
                
                # Update config with new file ID
                self.save_csv_file_id()
                logging.info(f"Fallback: Created new enhanced Excel file (ID: {self.csv_file_id})")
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
            logging.error(f"Error saving enhanced config: {e}")
    
    def setup_command_interface(self):
        """Setup interactive command interface"""
        print(f"\n{'='*60}")
        print("[COMMANDS] Manual Report Control Available:")
        print("   • Type 'report' + Enter: Generate full report")
        print("   • Type 'summary' + Enter: Generate quick summary")
        print("   • Type 'auto on' + Enter: Enable auto-reports")
        print("   • Type 'auto off' + Enter: Disable auto-reports") 
        print("   • Type 'status' + Enter: Show current status")
        print("   • Type 'help' + Enter: Show commands")
        print("   • Ctrl+C: Stop monitoring")
        print(f"{'='*60}\n")
        
        # Start command listening thread
        self.command_thread = threading.Thread(target=self.command_listener, daemon=True)
        self.command_thread.start()
    
    def command_listener(self):
        """Listen for user commands in background thread"""
        try:
            while True:
                try:
                    # Use input() to get user commands
                    command = input().strip().lower()
                    self.command_queue.put(command)
                except (EOFError, KeyboardInterrupt):
                    break
        except Exception as e:
            logging.debug(f"Command listener stopped: {e}")
    
    def process_commands(self):
        """Process any pending commands (called during monitoring loop)"""
        try:
            while not self.command_queue.empty():
                command = self.command_queue.get_nowait()
                self.handle_command(command)
        except queue.Empty:
            pass
    
    def handle_command(self, command):
        """Handle user commands"""
        if command == 'report':
            print("\n[COMMAND] Generating full report...")
            self.refresh_complete_report()
            print("[OK] Full report generated\n")
            
        elif command == 'summary':
            print("\n[COMMAND] Generating quick summary...")
            self.generate_quick_summary()
            print("[OK] Quick summary generated\n")
            
        elif command == 'auto on':
            self.auto_report_enabled = True
            print("\n[COMMAND] Auto-reports ENABLED\n")
            
        elif command == 'auto off':
            self.auto_report_enabled = False
            print("\n[COMMAND] Auto-reports DISABLED\n")
            
        elif command == 'status':
            self.show_current_status()
            
        elif command == 'help':
            self.show_help()
            
        else:
            if command:  # Only show message for non-empty commands
                print(f"\n[COMMAND] Unknown command: '{command}'. Type 'help' for available commands.\n")
    
    def generate_quick_summary(self):
        """Generate lightweight summary without full processing"""
        try:
            # Get current counts without downloading files
            db_files = self.drive_manager.list_files_in_folder(self.db_folder_id, show_progress=False)
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id, show_progress=False)
            
            db_count = len([f for f in db_files if f['name'].endswith('.db')])
            video_count = len([f for f in video_files if f['name'].endswith('.mp4')])
            
            session_duration = datetime.now() - self.session_start_time
            session_hours = int(session_duration.total_seconds() // 3600)
            session_minutes = int((session_duration.total_seconds() % 3600) // 60)
            
            print(f"\n{'='*40}")
            print(f"[SUMMARY] Quick Status Report")
            print(f"{'='*40}")
            print(f"Database files: {db_count}")
            print(f"Video files: {video_count}")
            print(f"Session duration: {session_hours:02d}h {session_minutes:02d}m")
            print(f"Videos processed this session: {self.session_new_videos}")
            print(f"Auto-reports: {'ON' if self.auto_report_enabled else 'OFF'}")
            print(f"Main folder: {self.main_folder_name}")
            print(f"{'='*40}")
            
        except Exception as e:
            print(f"[ERROR] Could not generate summary: {e}")
    
    def show_current_status(self):
        """Show current monitoring status"""
        try:
            state = self.get_current_folder_state(show_progress=False)
            print(f"\n{'='*50}")
            print(f"[STATUS] Current Monitoring Status")
            print(f"{'='*50}")
            print(f"DB files: {state['db_count']}")
            print(f"Videos: {state['video_count']}")  
            print(f"Report exists: {'YES' if state['report_exists'] else 'NO'}")
            print(f"Auto-reports: {'ENABLED' if self.auto_report_enabled else 'DISABLED'}")
            print(f"Silent mode: {'ON' if self.silent_mode else 'OFF'}")
            print(f"Session videos: {self.session_new_videos}")
            print(f"{'='*50}\n")
        except Exception as e:
            print(f"[ERROR] Could not show status: {e}")
    
    def show_help(self):
        """Show available commands"""
        print(f"\n{'='*50}")
        print("[HELP] Available Commands:")
        print(f"{'='*50}")
        print("report     - Generate full Excel report (slow)")
        print("summary    - Show quick statistics (fast)")
        print("auto on    - Enable automatic report generation")
        print("auto off   - Disable automatic report generation")
        print("status     - Show current monitoring status") 
        print("help       - Show this help message")
        print("Ctrl+C     - Stop monitoring gracefully")
        print(f"{'='*50}\n")
    
    def handle_shutdown(self):
        """Handle graceful shutdown with optional final report"""
        session_duration = datetime.now() - self.session_start_time
        session_hours = int(session_duration.total_seconds() // 3600)
        session_minutes = int((session_duration.total_seconds() % 3600) // 60)
        
        print(f"\n{'='*60}")
        print(f"[SHUTDOWN] Enhanced monitoring stopped")
        print(f"[SESSION] Duration: {session_hours:02d}h {session_minutes:02d}m")
        print(f"[SESSION] Videos processed: {self.session_new_videos}")
        print(f"[FOLDER] Main folder: {self.main_folder_name}")
        
        # Ask user if they want to generate final report
        if self.session_new_videos > 0 or not self.auto_report_enabled:
            try:
                response = input("\n[QUESTION] Generate final report before exit? (y/N): ").strip().lower()
                if response in ['y', 'yes']:
                    print("[FINAL] Generating final report...")
                    self.refresh_complete_report()
                    print("[OK] Final report generated")
            except (EOFError, KeyboardInterrupt):
                pass
        
        print(f"[STOP] Goodbye!")
        print(f"{'='*60}")
    
    def start_monitoring(self, check_interval=10):
        """Start monitoring with manual report control and enhanced capabilities."""
        logging.info("Starting Enhanced Google Drive monitoring with manual report control...")
        logging.info(f"Checking every {check_interval} seconds")
        
        # Setup command interface
        self.setup_command_interface()
        
        # Show initial session info with folder details
        print(f"[START] SMART ENHANCED AUTOMATED VIDEO PROCESSOR STARTED")
        print(f"[FAST] Supports 100+ files with enhanced pagination")
        print(f"[SMART] Smart Change Detection - Only processes when needed")
        print(f"[CONTROL] Manual Report Control - Auto-reports: {'ON' if self.auto_report_enabled else 'OFF'}")
        print(f"[FOLDER] Main Folder: {self.main_folder_name or 'Unknown'}")
        print(f"[SESSION] Session Start: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[TIMER] Check Interval: {check_interval} seconds (smart monitoring)")
        print(f"[DATA] Videos Processed This Session: {self.session_processed_count}")
        
        # Show initial video count in folder
        try:
            if hasattr(self, 'videos_folder_id') and self.videos_folder_id:
                video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                initial_video_count = len([f for f in video_files if f['name'].endswith('.mp4')])
                print(f"[VIDEO] Current Videos in Drive Folder: {initial_video_count}")
                
                if initial_video_count > 100:
                    print(f"[INFO] Large Dataset Detected: Enhanced processing active")
            else:
                print(f"[VIDEO] Current Videos in Drive Folder: Setup incomplete")
        except Exception as e:
            print(f"[VIDEO] Current Videos in Drive Folder: Error counting ({str(e)[:50]}...)")
            logging.error(f"Error counting initial videos: {e}")
            
        print(f"{'='*60}\n")
        
        # Initial scan for existing files with startup synchronization
        print("[SCAN] Performing enhanced initial scan and sync...")
        print("[REPORT] Running startup video-DB synchronization...")
        self.sync_videos_with_db_files()  # Run sync before initial scan
        self.process_file_changes(self.get_current_folder_state(show_progress=True))  # Process initial state
        
        # Set initial state after startup processing
        self.update_current_state(self.get_current_folder_state(show_progress=True))
        print("[OK] Startup complete - monitoring with manual report control")
        print("[INFO] Type 'help' for available commands")
        
        try:
            while True:
                # Process any pending user commands
                self.process_commands()
                
                # Normal monitoring
                time.sleep(check_interval)
                self.smart_check_for_changes()  # Use smart change detection instead
        except KeyboardInterrupt:
            self.handle_shutdown()

def main():
    """Main function to start the enhanced automated processor."""
    print("Enhanced Automated Google Drive DB to Video Processor")
    print("=" * 55)
    print("Now supports 100+ files with enhanced pagination!")
    print("Features Manual Report Control for faster processing!")
    print("Auto-reports are DISABLED by default for optimal performance")
    print("=" * 55)
    
    try:
        monitor = EnhancedDriveMonitor()
        
        # Check if we have valid folder IDs
        if not hasattr(monitor, 'db_folder_id') or not monitor.db_folder_id:
            print("Configuration incomplete. Please run setup again.")
            return
        
        print(f"Monitoring Google Drive folders with manual report control...")
        print("Interactive commands available during monitoring!")
        
        monitor.start_monitoring(check_interval=10)  # Check every 10 seconds
        
    except Exception as e:
        logging.error(f"Error starting enhanced monitor: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()