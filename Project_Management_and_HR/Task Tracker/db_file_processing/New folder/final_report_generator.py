"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import sqlite3
import cv2
import json
import time
import gc
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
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

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('final_report_generator.log', encoding='utf-8'),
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
    
    def list_files_in_folder(self, folder_id, mime_type=None):
        """List ALL files in a folder with pagination to handle large numbers of files."""
        all_files = []
        page_token = None
        
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        print(f"📂 Scanning folder for files...")
        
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
                
                print(f"📄 Found {len(files)} files in this batch (Total so far: {len(all_files)})")
                
                if not page_token:
                    break
                    
            except Exception as e:
                logging.error(f"Error fetching files: {e}")
                print(f"⚠️ Error fetching files: {e}")
                break
        
        print(f"✅ Total files found: {len(all_files)}")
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
                return True
                
            except Exception as e:
                retry_count += 1
                logging.warning(f"Download attempt {retry_count} failed: {e}")
                if retry_count >= max_retries:
                    logging.error(f"Failed to download after {max_retries} attempts: {e}")
                    raise e
                else:
                    print(f"⚠️ Download failed, retrying ({retry_count}/{max_retries})...")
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
                
                media = MediaFileUpload(local_path, resumable=True, chunksize=256*1024)
                request = self.service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id'
                )
                
                response = None
                if show_progress:
                    file_size = os.path.getsize(local_path)
                    pbar = tqdm(total=file_size, desc=f"📤 Uploading {filename}", unit="B", unit_scale=True,
                               bar_format='{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} ({rate_fmt})',
                               mininterval=0.1)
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
                
            except Exception as e:
                retry_count += 1
                logging.warning(f"Upload attempt {retry_count} failed: {e}")
                if retry_count >= max_retries:
                    logging.error(f"Failed to upload after {max_retries} attempts: {e}")
                    raise e
                else:
                    print(f"⚠️ Upload failed, retrying ({retry_count}/{max_retries})...")
                    time.sleep(2)  # Wait before retry

class VideoDataProcessor:
    def __init__(self):
        self.temp_dir = Path("temp_final_report")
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
    
    def get_timestamp_info(self, db_path):
        """Get first and last timestamp from database."""
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get first and last timestamps
            cur.execute(f"SELECT MIN(timestamp), MAX(timestamp) FROM {TABLE_IMAGES} WHERE timestamp IS NOT NULL")
            result = cur.fetchone()
            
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
        finally:
            if conn:
                conn.close()
    
    def parse_timestamp(self, timestamp):
        """Parse timestamp from various formats."""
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
    
    def extract_frames(self, db_path, show_progress=True):
        """Extract frame count and basic info without loading all frames into memory."""
        frame_count = 0
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            
            # Get total count - this is all we need for the report
            cur.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES}")
            frame_count = cur.fetchone()[0]
            
            if show_progress and frame_count > 0:
                print(f"🖼️ Found {frame_count} frames in database")
                
            conn.close()
        except Exception as e:
            logging.error(f"Error counting frames: {e}")
        
        return frame_count
    
    def format_duration(self, seconds):
        """Format seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def process_db_data(self, db_path):
        """Process a DB file and extract data without creating video."""
        try:
            desc = self.read_task_description(db_path)
            frame_count = self.extract_frames(db_path, show_progress=False)
            timestamp_info = self.get_timestamp_info(db_path)
            
            # Calculate metrics using frame count instead of loading frames
            video_length = frame_count / FPS if frame_count else 0
            real_time_length = video_length * 3  # 3x calculation
            
            return {
                'success': True,
                'task_description': desc or "No description available",
                'video_length_seconds': round(video_length, 2),
                'video_length_formatted': self.format_duration(video_length),
                'real_time_length_seconds': round(real_time_length, 2),
                'real_time_length_formatted': self.format_duration(real_time_length),
                'frame_count': frame_count,
                'db_start_time': timestamp_info['start_time'],
                'db_end_time': timestamp_info['end_time'],
                'db_duration': timestamp_info['duration'],
                'db_duration_seconds': timestamp_info['duration_seconds']
            }
                
        except Exception as e:
            logging.error(f"Error processing {db_path}: {e}")
            return {
                'success': False,
                'error': str(e),
                'task_description': "Error reading description",
                'video_length_seconds': 0,
                'video_length_formatted': "00:00:00",
                'real_time_length_seconds': 0,
                'real_time_length_formatted': "00:00:00",
                'frame_count': 0,
                'db_start_time': 'Error',
                'db_end_time': 'Error',
                'db_duration': 'Error',
                'db_duration_seconds': 0
            }

class FinalReportGenerator:
    def __init__(self):
        self.drive_manager = GoogleDriveManager()
        self.processor = VideoDataProcessor()
        self.main_folder_name = None
        self.main_folder_id = None
        self.db_folder_id = None
        self.videos_folder_id = None
    
    def setup_folders(self):
        """Setup folder IDs."""
        print("Setting up Google Drive folders...")
        
        # Get main folder name
        main_folder = input("Enter your main Google Drive folder name: ")
        main_folder_id = self.drive_manager.find_folder_by_name(main_folder)
        
        if not main_folder_id:
            print(f"Folder '{main_folder}' not found!")
            return False
        
        self.main_folder_name = main_folder
        self.main_folder_id = main_folder_id
        self.db_folder_id = self.drive_manager.find_folder_by_name("db files", main_folder_id)
        self.videos_folder_id = self.drive_manager.find_folder_by_name("videos", main_folder_id)
        
        if not self.db_folder_id or not self.videos_folder_id:
            print("Could not find 'db files' and 'videos' subfolders!")
            return False
        
        print("✅ Folders found successfully!")
        return True
    
    def cleanup_existing_final_reports(self):
        """Remove existing final reports with the same name pattern."""
        try:
            report_name_pattern = f"final_report_{self.main_folder_name.replace(' ', '_')}"
            
            print(f"🧹 Checking for existing final reports...")
            
            # Check main folder - use the enhanced list_files_in_folder method
            main_files = self.drive_manager.list_files_in_folder(self.main_folder_id)
            existing_reports = [f for f in main_files if 
                              f['name'].startswith(report_name_pattern) and 
                              f['name'].endswith('.xlsx')]
            
            if existing_reports:
                print(f"Found {len(existing_reports)} existing final report(s) to remove:")
                for report in existing_reports:
                    try:
                        self.drive_manager.service.files().delete(fileId=report['id']).execute()
                        print(f"🗑️ Removed: {report['name']}")
                        logging.info(f"Deleted existing final report: {report['name']}")
                    except Exception as e:
                        print(f"⚠️ Could not remove {report['name']}: {e}")
                        logging.error(f"Error deleting final report {report['name']}: {e}")
            else:
                print("✅ No existing final reports found")
                
        except Exception as e:
            print(f"⚠️ Error during cleanup: {e}")
            logging.error(f"Error during cleanup: {e}")
    
    def get_video_db_pairs(self):
        """Get list of ALL videos and their corresponding DB files with no limits."""
        try:
            print("🔍 Scanning for ALL videos and DB files...")
            
            # Get ALL videos - no limit
            print("📹 Getting all video files...")
            video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
            videos = [f for f in video_files if f['name'].endswith('.mp4')]
            print(f"📹 Found {len(videos)} video files")
            
            # Get ALL DB files - no limit
            print("🗄️ Getting all DB files...")
            db_files = self.drive_manager.list_files_in_folder(self.db_folder_id)
            db_list = [f for f in db_files if f['name'].endswith('.db')]
            print(f"🗄️ Found {len(db_list)} DB files")
            
            # Create dictionary for faster lookup
            db_dict = {f['name']: f for f in db_list}
            
            # Match videos to DB files
            pairs = []
            matched_count = 0
            unmatched_videos = 0
            
            print("🔗 Matching videos to DB files...")
            
            for video in videos:
                video_name = video['name']
                base_name = os.path.splitext(video_name)[0]
                db_name = f"{base_name}.db"
                
                if db_name in db_dict:
                    pairs.append({
                        'video_file': video,
                        'db_file': db_dict[db_name],
                        'base_name': base_name
                    })
                    matched_count += 1
                else:
                    # Video without corresponding DB file
                    pairs.append({
                        'video_file': video,
                        'db_file': None,
                        'base_name': base_name
                    })
                    unmatched_videos += 1
            
            print(f"✅ Matching complete:")
            print(f"   📊 Total video files: {len(videos)}")
            print(f"   📊 Total DB files: {len(db_list)}")
            print(f"   🔗 Matched pairs: {matched_count}")
            print(f"   ❓ Videos without DB: {unmatched_videos}")
            print(f"   📈 Total pairs to process: {len(pairs)}")
            
            logging.info(f"Found {len(pairs)} video-DB pairs to process")
            return pairs
            
        except Exception as e:
            logging.error(f"Error getting video-DB pairs: {e}")
            print(f"❌ Error scanning files: {e}")
            return []
    
    def process_all_videos(self):
        """Process ALL videos and generate comprehensive report with no limits."""
        try:
            pairs = self.get_video_db_pairs()
            
            if not pairs:
                print("❌ No videos found to process!")
                return []
            
            print(f"\n📊 Starting analysis of {len(pairs)} video(s)")
            print(f"⚡ Processing in batches to optimize performance...")
            
            report_data = []
            batch_size = 10  # Process in batches to manage memory
            total_batches = (len(pairs) + batch_size - 1) // batch_size
            
            # Process each batch
            for batch_num in range(total_batches):
                start_idx = batch_num * batch_size
                end_idx = min((batch_num + 1) * batch_size, len(pairs))
                batch_pairs = pairs[start_idx:end_idx]
                
                print(f"\n🔄 Processing batch {batch_num + 1}/{total_batches} ({len(batch_pairs)} files)")
                
                # Process each video-DB pair in this batch
                for i, pair in enumerate(batch_pairs, 1):
                    overall_idx = start_idx + i
                    video_name = pair['video_file']['name']
                    db_file = pair['db_file']
                    base_name = pair['base_name']
                    
                    print(f"\n📊 Processing {overall_idx}/{len(pairs)}: {video_name}")
                    
                    if db_file:
                        # Download and process DB file
                        temp_db_path = self.processor.temp_dir / f"temp_{db_file['name']}"
                        
                        try:
                            print(f"📥 Downloading DB file: {db_file['name']}")
                            self.drive_manager.download_file(db_file['id'], temp_db_path, show_progress=True)
                            
                            print(f"🔍 Analyzing data...")
                            result = self.processor.process_db_data(temp_db_path)
                            
                            # Cleanup temp file immediately to save space
                            if temp_db_path.exists():
                                try:
                                    temp_db_path.unlink()
                                except OSError as cleanup_error:
                                    logging.warning(f"Could not delete temp file {temp_db_path}: {cleanup_error}")
                                    time.sleep(1)  # Brief pause before retry
                                    try:
                                        temp_db_path.unlink()
                                    except OSError:
                                        logging.error(f"Failed to delete temp file after retry: {temp_db_path}")
                            
                            # Force garbage collection to free memory
                            gc.collect()
                            
                            if result['success']:
                                video_link = f"https://drive.google.com/file/d/{pair['video_file']['id']}/view"
                                report_data.append({
                                    'video_filename': video_name,
                                    'db_filename': db_file['name'],
                                    'task_description': result['task_description'],
                                    'video_length_seconds': result['video_length_seconds'],
                                    'video_length_formatted': result['video_length_formatted'],
                                    'real_time_length_seconds': result['real_time_length_seconds'],
                                    'real_time_length_formatted': result['real_time_length_formatted'],
                                    'db_start_time': result['db_start_time'],
                                    'db_end_time': result['db_end_time'],
                                    'db_duration': result['db_duration'],
                                    'video_link': video_link
                                })
                                print(f"✅ Successfully analyzed: {video_name}")
                            else:
                                video_link = f"https://drive.google.com/file/d/{pair['video_file']['id']}/view"
                                report_data.append({
                                    'video_filename': video_name,
                                    'db_filename': db_file['name'],
                                    'task_description': f"Error: {result.get('error', 'Unknown error')}",
                                    'video_length_seconds': 0,
                                    'video_length_formatted': "00:00:00",
                                    'real_time_length_seconds': 0,
                                    'real_time_length_formatted': "00:00:00",
                                    'db_start_time': 'Error',
                                    'db_end_time': 'Error',
                                    'db_duration': 'Error',
                                    'video_link': video_link
                                })
                                print(f"❌ Error processing: {video_name}")
                                
                        except Exception as e:
                            print(f"❌ Error downloading/processing {video_name}: {e}")
                            logging.error(f"Error processing {video_name}: {e}")
                            
                            # Clean up temp file if it exists
                            if temp_db_path.exists():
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
                            
                            video_link = f"https://drive.google.com/file/d/{pair['video_file']['id']}/view"
                            report_data.append({
                                'video_filename': video_name,
                                'db_filename': db_file['name'] if db_file else 'N/A',
                                'task_description': f"Processing Error: {str(e)}",
                                'video_length_seconds': 0,
                                'video_length_formatted': "00:00:00",
                                'real_time_length_seconds': 0,
                                'real_time_length_formatted': "00:00:00",
                                'db_start_time': 'Error',
                                'db_end_time': 'Error',
                                'db_duration': 'Error',
                                'video_link': video_link
                            })
                    else:
                        # Video without DB file
                        video_link = f"https://drive.google.com/file/d/{pair['video_file']['id']}/view"
                        report_data.append({
                            'video_filename': video_name,
                            'db_filename': 'N/A',
                            'task_description': 'No corresponding DB file found',
                            'video_length_seconds': 0,
                            'video_length_formatted': "00:00:00",
                            'real_time_length_seconds': 0,
                            'real_time_length_formatted': "00:00:00",
                            'db_start_time': 'N/A',
                            'db_end_time': 'N/A',
                            'db_duration': 'N/A',
                            'video_link': video_link
                        })
                        print(f"⚠️ No DB file found for: {video_name}")
                
                print(f"✅ Batch {batch_num + 1}/{total_batches} complete")
                
                # Force garbage collection after each batch to free memory
                gc.collect()
            
            print(f"\n🎉 All {len(pairs)} videos processed successfully!")
            print(f"📊 Generated {len(report_data)} report entries")
            return report_data
            
        except Exception as e:
            logging.error(f"Error processing videos: {e}")
            print(f"❌ Error processing videos: {e}")
            return []
    
    def generate_excel_report(self, report_data):
        """Generate comprehensive Excel report with enhanced formatting for large datasets."""
        if not report_data:
            print("❌ No data to generate report!")
            return None, None
        
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_folder_name = self.main_folder_name.replace(' ', '_').replace('/', '_')
            filename = f"final_report_{safe_folder_name}_{timestamp}.xlsx"
            excel_path = self.processor.temp_dir / filename
            
            print(f"📋 Generating Excel report: {filename}")
            print(f"📊 Processing {len(report_data)} entries...")
            
            # Create DataFrame with ALL columns in proper order
            column_order = [
                'video_filename',
                'db_filename', 
                'task_description',
                'video_length_seconds',
                'video_length_formatted',
                'real_time_length_seconds',
                'real_time_length_formatted',
                'db_start_time',
                'db_end_time',
                'db_duration',
                'video_link'
            ]
            
            df = pd.DataFrame(report_data)
            
            # Ensure all columns exist, fill missing ones with empty values
            for col in column_order:
                if col not in df.columns:
                    df[col] = 'N/A'
            
            # Reorder columns
            df = df.reindex(columns=column_order)
            
            # Rename columns for better display
            column_display_names = [
                'Video Filename',
                'DB Filename',
                'Task Description',
                'Video Length (Seconds)',
                'Video Length (Formatted)', 
                'Real Time Length (Seconds)',
                'Real Time Length (Formatted)',
                'DB Start Time',
                'DB End Time',
                'DB Duration',
                'Video Link'
            ]
            
            df.columns = column_display_names
            
            # Calculate summary statistics
            successful_videos = [row for row in report_data if 'Error:' not in row.get('task_description', '') and row.get('task_description') != 'No corresponding DB file found']
            total_videos = len(report_data)
            total_video_time = sum(row['video_length_seconds'] for row in successful_videos)
            total_real_time = sum(row['real_time_length_seconds'] for row in successful_videos)
            
            # Calculate total DB duration
            total_db_duration = 0
            for row in report_data:
                if row.get('db_duration') and row['db_duration'] not in ['N/A', 'Error']:
                    try:
                        # Parse HH:MM:SS format back to seconds for summing
                        time_parts = row['db_duration'].split(':')
                        if len(time_parts) == 3:
                            hours, minutes, seconds = map(int, time_parts)
                            total_db_duration += hours * 3600 + minutes * 60 + seconds
                    except:
                        pass
            
            print(f"📈 Creating Excel file with {len(df)} rows...")
            
            # Create Excel file with multiple sheets
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                # Main data sheet
                df.to_excel(writer, sheet_name='Video Analysis Report', index=False)
                
                # Summary sheet
                summary_data = {
                    'Metric': [
                        'Total Videos',
                        'Successfully Processed',
                        'Processing Errors',
                        'Missing DB Files',
                        'Total Video Length (HH:MM:SS)',
                        'Total Real Time Length (HH:MM:SS)',
                        'Total DB Duration (HH:MM:SS)',
                        'Average Video Length (HH:MM:SS)',
                        'Average Real Time Length (HH:MM:SS)',
                        'Average DB Duration (HH:MM:SS)',
                        'Report Generated',
                        'Processing Date',
                        'Main Folder'
                    ],
                    'Value': [
                        total_videos,
                        len(successful_videos),
                        len([r for r in report_data if 'Error:' in r.get('task_description', '')]),
                        len([r for r in report_data if r.get('task_description') == 'No corresponding DB file found']),
                        self.processor.format_duration(total_video_time),
                        self.processor.format_duration(total_real_time),
                        self.processor.format_duration(total_db_duration),
                        self.processor.format_duration(total_video_time / len(successful_videos)) if successful_videos else "00:00:00",
                        self.processor.format_duration(total_real_time / len(successful_videos)) if successful_videos else "00:00:00",
                        self.processor.format_duration(total_db_duration / len(successful_videos)) if successful_videos else "00:00:00",
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        datetime.now().strftime("%Y-%m-%d"),
                        self.main_folder_name
                    ]
                }
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                
                # Create a detailed breakdown sheet for large datasets
                if len(report_data) > 50:
                    # Group by status for breakdown
                    breakdown_data = {
                        'Status': [
                            'Successfully Processed',
                            'Processing Errors', 
                            'Missing DB Files',
                            'Total'
                        ],
                        'Count': [
                            len(successful_videos),
                            len([r for r in report_data if 'Error:' in r.get('task_description', '')]),
                            len([r for r in report_data if r.get('task_description') == 'No corresponding DB file found']),
                            total_videos
                        ],
                        'Percentage': [
                            f"{(len(successful_videos) / total_videos * 100):.1f}%" if total_videos > 0 else "0%",
                            f"{(len([r for r in report_data if 'Error:' in r.get('task_description', '')]) / total_videos * 100):.1f}%" if total_videos > 0 else "0%",
                            f"{(len([r for r in report_data if r.get('task_description') == 'No corresponding DB file found']) / total_videos * 100):.1f}%" if total_videos > 0 else "0%",
                            "100.0%"
                        ]
                    }
                    
                    breakdown_df = pd.DataFrame(breakdown_data)
                    breakdown_df.to_excel(writer, sheet_name='Status Breakdown', index=False)
                
                # Format all sheets
                from openpyxl.styles import Font, PatternFill, Alignment
                from openpyxl.utils import get_column_letter
                
                workbook = writer.book
                
                # Header formatting
                header_font = Font(bold=True, color="FFFFFF")
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                
                # Format each sheet
                for sheet_name in workbook.sheetnames:
                    sheet = workbook[sheet_name]
                    
                    # Format headers
                    for cell in sheet[1]:
                        cell.font = header_font
                        cell.fill = header_fill
                        cell.alignment = Alignment(horizontal="center")
                    
                    # Auto-adjust column widths
                    for column in sheet.columns:
                        max_length = 0
                        column_letter = get_column_letter(column[0].column)
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        # Set reasonable width limits
                        adjusted_width = min(max(max_length + 2, 10), 80)
                        sheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"✅ Excel report generated successfully!")
            print(f"📊 Report contains {len(report_data)} entries across multiple sheets")
            return excel_path, filename
            
        except Exception as e:
            logging.error(f"Error generating Excel report: {e}")
            print(f"❌ Error generating report: {e}")
            return None, None
    
    def upload_final_report(self, excel_path, filename):
        """Upload final report to Google Drive with enhanced error handling."""
        try:
            print(f"📤 Uploading final report to Google Drive...")
            
            file_id = self.drive_manager.upload_file(
                excel_path, 
                self.main_folder_id, 
                filename,
                show_progress=True
            )
            
            # Cleanup local file
            if excel_path.exists():
                excel_path.unlink()
            
            print(f"🎉 Final report uploaded successfully!")
            print(f"📄 Report saved as: {filename}")
            print(f"🔗 File ID: {file_id}")
            return file_id
            
        except Exception as e:
            logging.error(f"Error uploading final report: {e}")
            print(f"❌ Error uploading report: {e}")
            return None
    
    def generate_final_report(self):
        """Main method to generate comprehensive final report with unlimited file processing."""
        print("=" * 80)
        print("🎯 ENHANCED FINAL REPORT GENERATOR - UNLIMITED FILE PROCESSING")
        print("=" * 80)
        
        # Setup folders
        if not self.setup_folders():
            return
        
        # Cleanup existing final reports
        self.cleanup_existing_final_reports()
        
        # Process all videos
        print(f"\n🔍 Scanning folder: {self.main_folder_name}")
        print("⚡ This version processes ALL files with no limits!")
        
        start_time = datetime.now()
        report_data = self.process_all_videos()
        processing_time = datetime.now() - start_time
        
        if not report_data:
            print("❌ No data collected. Exiting.")
            return
        
        print(f"\n⏱️ Processing completed in: {processing_time}")
        
        # Generate Excel report
        excel_path, filename = self.generate_excel_report(report_data)
        
        if excel_path and filename:
            # Upload to Drive
            file_id = self.upload_final_report(excel_path, filename)
            
            if file_id:
                # Show final summary
                successful_videos = [row for row in report_data if 'Error:' not in row.get('task_description', '') and row.get('task_description') != 'No corresponding DB file found']
                error_videos = [row for row in report_data if 'Error:' in row.get('task_description', '')]
                missing_db_videos = [row for row in report_data if row.get('task_description') == 'No corresponding DB file found']
                
                total_video_time = sum(row['video_length_seconds'] for row in successful_videos)
                total_real_time = sum(row['real_time_length_seconds'] for row in successful_videos)
                
                print(f"\n" + "=" * 80)
                print(f"🎉 ENHANCED FINAL REPORT GENERATION COMPLETE")
                print(f"=" * 80)
                print(f"📁 Folder Analyzed: {self.main_folder_name}")
                print(f"📊 Total Videos Processed: {len(report_data)}")
                print(f"✅ Successfully Processed: {len(successful_videos)}")
                print(f"❌ Processing Errors: {len(error_videos)}")
                print(f"❓ Missing DB Files: {len(missing_db_videos)}")
                print(f"⏱️ Total Video Time: {self.processor.format_duration(total_video_time)}")
                print(f"🕐 Total Real Time: {self.processor.format_duration(total_real_time)}")
                print(f"⚡ Processing Duration: {processing_time}")
                print(f"📋 Report File: {filename}")
                print(f"🆔 Drive File ID: {file_id}")
                print(f"💾 Report Link: https://drive.google.com/file/d/{file_id}/view")
                
                if len(successful_videos) > 0:
                    print(f"\n📈 PERFORMANCE METRICS:")
                    print(f"   Average Video Length: {self.processor.format_duration(total_video_time / len(successful_videos))}")
                    print(f"   Average Real Time: {self.processor.format_duration(total_real_time / len(successful_videos))}")
                    print(f"   Success Rate: {(len(successful_videos) / len(report_data) * 100):.1f}%")
                
                print(f"=" * 80)
                
                logging.info(f"Enhanced final report generation completed successfully. Generated {filename} with {len(report_data)} videos processed in {processing_time}.")
            else:
                print("❌ Failed to upload report to Google Drive.")
        else:
            print("❌ Failed to generate Excel report.")

def main():
    """Main function to run the enhanced final report generator."""
    try:
        print("🚀 Starting Enhanced Final Report Generator...")
        print("💡 This version processes ALL files with no limits!")
        print("⚡ Optimized for large datasets with batch processing")
        print("-" * 60)
        
        generator = FinalReportGenerator()
        generator.generate_final_report()
        
    except KeyboardInterrupt:
        print("\n🛑 Report generation cancelled by user.")
        logging.info("Enhanced final report generation cancelled by user")
        
    except Exception as e:
        logging.error(f"Error in main: {e}")
        print(f"❌ Error: {e}")
        print("💡 Check the log file for detailed error information.")

if __name__ == "__main__":
    main()