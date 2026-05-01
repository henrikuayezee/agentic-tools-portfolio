"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import json
import sqlite3
import logging
from pathlib import Path
from collections import defaultdict
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import tempfile
import subprocess

# Configuration
SCOPES = ['https://www.googleapis.com/auth/drive']

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_cleanup.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class VideoCleanupManager:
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
        """List ALL files in a folder with detailed info using pagination."""
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        all_files = []
        page_token = None
        page_count = 0
        
        while True:
            page_count += 1
            print(f"  Fetching page {page_count}...", end=" ", flush=True)
            
            # Get files with pagination
            request_params = {
                'q': query,
                'fields': "nextPageToken,files(id,name,size,createdTime,modifiedTime,mimeType)",
                'pageSize': 1000  # Maximum allowed by Google Drive API
            }
            
            if page_token:
                request_params['pageToken'] = page_token
            
            results = self.service.files().list(**request_params).execute()
            
            files_in_page = results.get('files', [])
            all_files.extend(files_in_page)
            print(f"({len(files_in_page)} files)")
            
            # Check if there are more pages
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        print(f"  Total files retrieved: {len(all_files)}")
        return all_files
    
    def download_db_file(self, file_id, file_name):
        """Download a DB file from Google Drive to a temporary location."""
        try:
            request = self.service.files().get_media(fileId=file_id)
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
            
            with open(temp_file.name, 'wb') as f:
                downloader = request
                content = downloader.execute()
                f.write(content)
            
            return temp_file.name
        except Exception as e:
            logging.error(f"Error downloading DB file {file_name}: {e}")
            return None
    
    def analyze_db_file(self, db_path):
        """Analyze a DB file to check for empty task descriptions."""
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Check if the task_info table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='task_info'")
            if not cursor.fetchone():
                logging.warning(f"No 'task_info' table found in DB file")
                conn.close()
                return None
            
            # Check for task_description column
            cursor.execute("PRAGMA table_info(task_info)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'task_description' not in columns:
                logging.warning(f"No 'task_description' column found in task_info table. Available columns: {columns}")
                conn.close()
                return None
            
            # Count total tasks and empty descriptions
            cursor.execute("SELECT COUNT(*) FROM task_info")
            total_tasks = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM task_info WHERE task_description IS NULL OR TRIM(task_description) = ''")
            empty_descriptions = cursor.fetchone()[0]
            
            conn.close()
            return {
                'total_tasks': total_tasks,
                'empty_descriptions': empty_descriptions,
                'description_column': 'task_description'
            }
            
        except Exception as e:
            logging.error(f"Error analyzing DB file: {e}")
            return None
    
    def get_video_duration(self, file_id, file_name):
        """Get video duration using ffprobe (requires ffmpeg to be installed)."""
        try:
            # Download video to temporary file
            request = self.service.files().get_media(fileId=file_id)
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
            
            print(f"    Downloading {file_name} for duration analysis...", end=" ", flush=True)
            with open(temp_file.name, 'wb') as f:
                content = request.execute()
                f.write(content)
            
            # Use ffprobe to get duration
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', 
                '-show_format', temp_file.name
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Clean up temporary file
            os.unlink(temp_file.name)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                duration = float(data['format']['duration'])
                print(f"({duration:.1f}s)")
                return duration
            else:
                print("(failed)")
                return None
                
        except Exception as e:
            print(f"(error: {e})")
            logging.error(f"Error getting video duration for {file_name}: {e}")
            return None
    
    def analyze_db_files_content(self, db_files):
        """Analyze DB files for empty task descriptions with progress bar."""
        print("\nAnalyzing DB files for empty task descriptions...")
        
        db_files_with_empty_tasks = []
        
        if not db_files:
            print("No DB files to analyze.")
            return db_files_with_empty_tasks
        
        # Filter to only .db files
        db_files_filtered = [f for f in db_files if f['name'].endswith('.db')]
        
        if not db_files_filtered:
            print("No .db files found to analyze.")
            return db_files_with_empty_tasks
        
        total_files = len(db_files_filtered)
        processed = 0
        
        print(f"Processing {total_files} DB files...")
        
        for db_file in db_files_filtered:
            processed += 1
            # Update progress bar
            progress = int(50 * processed / total_files)
            bar = '█' * progress + '░' * (50 - progress)
            print(f"\r[{bar}] {processed}/{total_files} ({processed/total_files*100:.1f}%)", end='', flush=True)
            
            # Download the DB file
            temp_db_path = self.download_db_file(db_file['id'], db_file['name'])
            if not temp_db_path:
                continue
            
            # Analyze the DB file
            analysis_result = self.analyze_db_file(temp_db_path)
            
            # Clean up temporary file
            os.unlink(temp_db_path)
            
            if analysis_result and analysis_result['empty_descriptions'] > 0:
                db_file['analysis'] = analysis_result
                db_files_with_empty_tasks.append(db_file)
        
        print()  # New line after progress bar
        print(f"Analysis complete: {len(db_files_with_empty_tasks)} DB files have empty task descriptions")
        
        return db_files_with_empty_tasks
    
    def analyze_video_durations(self, video_files, min_duration=150, max_duration=1500):
        """Analyze video files for duration issues (default: 2.5-25 minutes)."""
        print(f"\nAnalyzing video durations (flagging <{min_duration/60:.1f} min or >{max_duration/60:.1f} min)...")
        
        # Check if ffprobe is available
        try:
            subprocess.run(['ffprobe', '-version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("ERROR: ffprobe not found. Please install ffmpeg to analyze video durations.")
            print("Visit: https://ffmpeg.org/download.html")
            return []
        
        videos_with_duration_issues = []
        
        if not video_files:
            print("No video files to analyze.")
            return videos_with_duration_issues
        
        for i, video_file in enumerate(video_files, 1):
            if not video_file['name'].endswith('.mp4'):
                continue
                
            print(f"[{i}/{len(video_files)}] ", end="")
            duration = self.get_video_duration(video_file['id'], video_file['name'])
            
            if duration is not None:
                if duration < min_duration or duration > max_duration:
                    video_file['duration'] = duration
                    video_file['duration_issue'] = 'too_short' if duration < min_duration else 'too_long'
                    videos_with_duration_issues.append(video_file)
        
        return videos_with_duration_issues
    
    def display_db_files_with_empty_tasks(self, db_files_with_empty_tasks):
        """Display DB files that have empty task descriptions."""
        if not db_files_with_empty_tasks:
            print("\nAll DB files have proper task descriptions!")
            return
        
        print(f"\nDB Files with Empty Task Descriptions:")
        print("=" * 80)
        
        for i, db_file in enumerate(db_files_with_empty_tasks, 1):
            analysis = db_file['analysis']
            size_mb = int(db_file.get('size', 0)) / (1024 * 1024) if db_file.get('size') else 0
            created = db_file.get('createdTime', 'Unknown')[:10] if db_file.get('createdTime') else 'Unknown'
            
            print(f"{i:3d}. {db_file['name']}")
            print(f"     ID: {db_file['id']}")
            print(f"     Size: {size_mb:.2f} MB")
            print(f"     Created: {created}")
            print(f"     Empty descriptions: {analysis['empty_descriptions']}/{analysis['total_tasks']} tasks")
            print(f"     Link: https://drive.google.com/file/d/{db_file['id']}/view")
            print()
        
        print("=" * 80)
    
    def display_videos_with_duration_issues(self, videos_with_duration_issues):
        """Display videos with duration issues."""
        if not videos_with_duration_issues:
            print("\nAll videos have acceptable durations!")
            return
        
        print(f"\nVideos with Duration Issues:")
        print("=" * 80)
        
        too_short = [v for v in videos_with_duration_issues if v['duration_issue'] == 'too_short']
        too_long = [v for v in videos_with_duration_issues if v['duration_issue'] == 'too_long']
        
        if too_short:
            print(f"\nTOO SHORT (< 2.5 minutes):")
            print("-" * 40)
            for i, video in enumerate(too_short, 1):
                size_mb = int(video.get('size', 0)) / (1024 * 1024) if video.get('size') else 0
                created = video.get('createdTime', 'Unknown')[:10] if video.get('createdTime') else 'Unknown'
                duration_min = video['duration'] / 60
                
                print(f"{i:3d}. {video['name']}")
                print(f"     Duration: {duration_min:.2f} minutes ({video['duration']:.1f} seconds)")
                print(f"     Size: {size_mb:.2f} MB")
                print(f"     Created: {created}")
                print(f"     Link: https://drive.google.com/file/d/{video['id']}/view")
                print()
        
        if too_long:
            print(f"\nTOO LONG (> 25 minutes):")
            print("-" * 40)
            for i, video in enumerate(too_long, 1):
                size_mb = int(video.get('size', 0)) / (1024 * 1024) if video.get('size') else 0
                created = video.get('createdTime', 'Unknown')[:10] if video.get('createdTime') else 'Unknown'
                duration_min = video['duration'] / 60
                
                print(f"{i:3d}. {video['name']}")
                print(f"     Duration: {duration_min:.2f} minutes ({video['duration']:.1f} seconds)")
                print(f"     Size: {size_mb:.2f} MB")
                print(f"     Created: {created}")
                print(f"     Link: https://drive.google.com/file/d/{video['id']}/view")
                print()
        
        print("=" * 80)
    
    def delete_file(self, file_id):
        """Delete a file from Google Drive."""
        try:
            self.service.files().delete(fileId=file_id).execute()
            return True
        except Exception as e:
            logging.error(f"Error deleting file: {e}")
            return False
    
    def setup_folders(self):
        """Setup folder IDs."""
        print("Setting up Google Drive folders...")
        
        # Get main folder name
        main_folder = input("Enter your main Google Drive folder name: ")
        main_folder_id = self.find_folder_by_name(main_folder)
        
        if not main_folder_id:
            print(f"Folder '{main_folder}' not found!")
            return None, None, None
        
        db_folder_id = self.find_folder_by_name("db files", main_folder_id)
        videos_folder_id = self.find_folder_by_name("videos", main_folder_id)
        
        if not db_folder_id or not videos_folder_id:
            print("Could not find 'db files' and 'videos' subfolders!")
            return None, None, None
        
        return main_folder, db_folder_id, videos_folder_id
    
    def find_duplicates_by_name(self, files, extension):
        """Find duplicate files based on name (without extension)."""
        name_groups = defaultdict(list)
        
        for file in files:
            if file['name'].endswith(extension):
                name_without_ext = file['name'][:-len(extension)]
                name_groups[name_without_ext].append(file)
        
        # Return only groups with more than one file
        duplicates = {name: files for name, files in name_groups.items() if len(files) > 1}
        return duplicates
    
    def find_duplicates_by_size(self, files, extension):
        """Find duplicate files based on file size."""
        size_groups = defaultdict(list)
        
        for file in files:
            if file['name'].endswith(extension) and 'size' in file:
                size_groups[file['size']].append(file)
        
        # Return only groups with more than one file
        duplicates = {size: files for size, files in size_groups.items() if len(files) > 1}
        return duplicates
    
    def display_duplicates(self, duplicates, duplicate_type, file_type):
        """Display duplicate files in a formatted way."""
        if not duplicates:
            print(f"\nNo {duplicate_type} duplicates found in {file_type} folder.")
            return 0
        
        total_duplicates = sum(len(files) for files in duplicates.values())
        total_groups = len(duplicates)
        
        print(f"\n{duplicate_type.title()} Duplicates in {file_type.title()} Folder:")
        print("=" * 80)
        print(f"Found {total_groups} duplicate groups with {total_duplicates} total files")
        print("=" * 80)
        
        for i, (key, files) in enumerate(duplicates.items(), 1):
            if duplicate_type == "name":
                print(f"\nGroup {i}: Files with name '{key}'")
            else:
                print(f"\nGroup {i}: Files with size {key} bytes")
            
            for j, file in enumerate(files, 1):
                size_mb = int(file.get('size', 0)) / (1024 * 1024) if file.get('size') else 0
                created = file.get('createdTime', 'Unknown')[:10] if file.get('createdTime') else 'Unknown'
                modified = file.get('modifiedTime', 'Unknown')[:10] if file.get('modifiedTime') else 'Unknown'
                
                print(f"  {j}. {file['name']}")
                print(f"     ID: {file['id']}")
                print(f"     Size: {size_mb:.2f} MB")
                print(f"     Created: {created}")
                print(f"     Modified: {modified}")
                print(f"     Link: https://drive.google.com/file/d/{file['id']}/view")
        
        return total_duplicates
    
    def analyze_duplicates(self, db_folder_id, videos_folder_id):
        """Analyze duplicates in both folders."""
        print("\nAnalyzing duplicates...")
        
        # Get all files in both folders with pagination
        print("Fetching DB files...")
        db_files = self.list_files_in_folder(db_folder_id)
        
        print("Fetching video files...")
        video_files = self.list_files_in_folder(videos_folder_id)
        
        print(f"\nFiles found:")
        print(f"DB folder: {len(db_files)} total files")
        print(f"Videos folder: {len(video_files)} total files")
        
        # Filter to only relevant file types
        db_files_filtered = [f for f in db_files if f['name'].endswith('.db')]
        video_files_filtered = [f for f in video_files if f['name'].endswith('.mp4')]
        
        print(f"Filtered files:")
        print(f"DB files (.db): {len(db_files_filtered)}")
        print(f"Video files (.mp4): {len(video_files_filtered)}")
        
        # Find duplicates by name
        db_name_duplicates = self.find_duplicates_by_name(db_files, '.db')
        video_name_duplicates = self.find_duplicates_by_name(video_files, '.mp4')
        
        # Find duplicates by size
        db_size_duplicates = self.find_duplicates_by_size(db_files, '.db')
        video_size_duplicates = self.find_duplicates_by_size(video_files, '.mp4')
        
        # Display results
        db_name_count = self.display_duplicates(db_name_duplicates, "name", "db")
        video_name_count = self.display_duplicates(video_name_duplicates, "name", "video")
        db_size_count = self.display_duplicates(db_size_duplicates, "size", "db")
        video_size_count = self.display_duplicates(video_size_duplicates, "size", "video")
        
        return {
            'db_name_duplicates': db_name_duplicates,
            'video_name_duplicates': video_name_duplicates,
            'db_size_duplicates': db_size_duplicates,
            'video_size_duplicates': video_size_duplicates,
            'db_files': db_files_filtered,
            'video_files': video_files_filtered
        }
    
    def analyze_orphaned_videos(self, db_folder_id, videos_folder_id):
        """Analyze and identify videos without corresponding DB files using exact name matching."""
        print("\nAnalyzing orphaned videos...")
        
        # Get all files in both folders with pagination
        print("Fetching DB files for orphan analysis...")
        db_files = self.list_files_in_folder(db_folder_id)
        
        print("Fetching video files for orphan analysis...")
        video_files = self.list_files_in_folder(videos_folder_id)
        
        # Filter and extract names
        db_file_names = []
        for f in db_files:
            if f['name'].endswith('.db'):
                db_file_names.append(f['name'][:-3])  # Remove .db extension
        
        video_file_objects = []
        video_file_names = []
        for f in video_files:
            if f['name'].endswith('.mp4'):
                video_file_objects.append(f)
                video_file_names.append(f['name'][:-4])  # Remove .mp4 extension
        
        print(f"\nOrphaned video analysis:")
        print(f"DB files (.db) found: {len(db_file_names)}")
        print(f"Video files (.mp4) found: {len(video_file_objects)}")
        
        orphaned_videos = []
        for video_obj, video_name in zip(video_file_objects, video_file_names):
            if video_name not in db_file_names:
                orphaned_videos.append(video_obj)
        
        print(f"Orphaned videos found: {len(orphaned_videos)}")
        
        return orphaned_videos

    def analyze_orphaned_db_files(self, db_folder_id, videos_folder_id):
        """Analyze and identify DB files without corresponding video files using exact name matching."""
        print("\nAnalyzing orphaned DB files...")
        
        # Get all files in both folders with pagination
        print("Fetching files for orphaned DB analysis...")
        db_files = self.list_files_in_folder(db_folder_id)
        video_files = self.list_files_in_folder(videos_folder_id)
        
        # Filter and extract names
        video_file_names = []
        for f in video_files:
            if f['name'].endswith('.mp4'):
                video_file_names.append(f['name'][:-4])  # Remove .mp4 extension
        
        db_file_objects = []
        db_file_names = []
        for f in db_files:
            if f['name'].endswith('.db'):
                db_file_objects.append(f)
                db_file_names.append(f['name'][:-3])  # Remove .db extension
        
        print(f"\nOrphaned DB analysis:")
        print(f"Video files (.mp4) found: {len(video_file_names)}")
        print(f"DB files (.db) found: {len(db_file_objects)}")
        
        orphaned_db_files = []
        for db_obj, db_name in zip(db_file_objects, db_file_names):
            if db_name not in video_file_names:
                orphaned_db_files.append(db_obj)
        
        print(f"Orphaned DB files found: {len(orphaned_db_files)}")
        
        return orphaned_db_files
    
    def display_orphaned_videos(self, orphaned_videos):
        """Display list of orphaned videos."""
        if not orphaned_videos:
            print("\nNo orphaned videos found! All videos have corresponding DB files.")
            return
        
        print(f"\nOrphaned Videos (videos without corresponding .db files):")
        print("=" * 80)
        for i, video in enumerate(orphaned_videos, 1):
            size_mb = int(video.get('size', 0)) / (1024 * 1024) if video.get('size') else 0
            created = video.get('createdTime', 'Unknown')[:10] if video.get('createdTime') else 'Unknown'
            
            print(f"{i:3d}. {video['name']}")
            print(f"     ID: {video['id']}")
            print(f"     Size: {size_mb:.2f} MB")
            print(f"     Created: {created}")
            print(f"     Link: https://drive.google.com/file/d/{video['id']}/view")
        print("=" * 80)

    def display_orphaned_db_files(self, orphaned_db_files):
        """Display list of orphaned DB files."""
        if not orphaned_db_files:
            print("\nNo orphaned DB files found! All DB files have corresponding video files.")
            return
        
        print(f"\nOrphaned DB Files (DB files without corresponding .mp4 files):")
        print("=" * 80)
        for i, db_file in enumerate(orphaned_db_files, 1):
            size_mb = int(db_file.get('size', 0)) / (1024 * 1024) if db_file.get('size') else 0
            created = db_file.get('createdTime', 'Unknown')[:10] if db_file.get('createdTime') else 'Unknown'
            
            print(f"{i:3d}. {db_file['name']}")
            print(f"     ID: {db_file['id']}")
            print(f"     Size: {size_mb:.2f} MB")
            print(f"     Created: {created}")
            print(f"     Link: https://drive.google.com/file/d/{db_file['id']}/view")
        print("=" * 80)
    
    def get_duplicate_deletion_choices(self, duplicates, duplicate_type, file_type):
        """Get user choices for which duplicates to delete."""
        if not duplicates:
            return []
        
        files_to_delete = []
        
        print(f"\n--- {duplicate_type.title()} Duplicate Deletion for {file_type.title()} Files ---")
        
        for key, files in duplicates.items():
            if len(files) <= 1:
                continue
                
            print(f"\nDuplicate group: {key}")
            for i, file in enumerate(files, 1):
                size_mb = int(file.get('size', 0)) / (1024 * 1024) if file.get('size') else 0
                created = file.get('createdTime', 'Unknown')[:10] if file.get('createdTime') else 'Unknown'
                print(f"  {i}. {file['name']} ({size_mb:.2f} MB, created: {created})")
            
            while True:
                try:
                    choice = input(f"Which files to delete? (1-{len(files)}, comma-separated, or 'skip'): ").strip()
                    if choice.lower() == 'skip':
                        break
                    
                    indices = [int(x.strip()) for x in choice.split(',')]
                    if all(1 <= i <= len(files) for i in indices):
                        for idx in indices:
                            files_to_delete.append(files[idx-1])
                        break
                    else:
                        print(f"Please enter numbers between 1 and {len(files)}")
                except ValueError:
                    print("Please enter valid numbers or 'skip'")
        
        return files_to_delete
    
    def confirm_deletion_extended(self, orphaned_videos, orphaned_db_files, duplicate_files):
        """Ask user to confirm deletion including orphaned DB files."""
        total_files = len(orphaned_videos) + len(orphaned_db_files) + len(duplicate_files)
        if total_files == 0:
            return False
        
        print(f"\nDELETION SUMMARY:")
        print("=" * 50)
        print(f"Orphaned videos to delete: {len(orphaned_videos)}")
        print(f"Orphaned DB files to delete: {len(orphaned_db_files)}")
        print(f"Duplicate files to delete: {len(duplicate_files)}")
        print(f"Total files to delete: {total_files}")
        print("=" * 50)
        
        print(f"\nWARNING: This will permanently delete {total_files} file(s) from Google Drive!")
        print("This action cannot be undone.")
        
        while True:
            response = input(f"\nDo you want to delete these {total_files} files? (yes/no): ").lower().strip()
            if response in ['yes', 'y']:
                return True
            elif response in ['no', 'n']:
                return False
            else:
                print("Please enter 'yes' or 'no'")
    
    def delete_files(self, files_to_delete, file_description):
        """Delete files with progress tracking."""
        if not files_to_delete:
            return 0, 0
        
        print(f"\nDeleting {len(files_to_delete)} {file_description}...")
        
        successful_deletions = 0
        failed_deletions = 0
        
        for i, file in enumerate(files_to_delete, 1):
            print(f"[{i}/{len(files_to_delete)}] Deleting: {file['name']}")
            
            if self.delete_file(file['id']):
                successful_deletions += 1
                logging.info(f"Successfully deleted {file_description}: {file['name']} (ID: {file['id']})")
            else:
                failed_deletions += 1
                logging.error(f"Failed to delete {file_description}: {file['name']} (ID: {file['id']})")
                print(f"  ERROR: Failed to delete {file['name']}")
        
        return successful_deletions, failed_deletions
    
    def run_full_analysis(self):
        """Run complete analysis including duplicates, orphaned videos, orphaned DB files, DB content, and video durations."""
        print("Enhanced Video Cleanup Tool - Full Analysis")
        print("=" * 80)
        
        # Setup folders
        main_folder, db_folder_id, videos_folder_id = self.setup_folders()
        if not db_folder_id or not videos_folder_id:
            print("Setup failed. Exiting.")
            return
        
        print(f"Using main folder: {main_folder}")
        
        # Analyze duplicates (this also returns the file lists)
        duplicates_result = self.analyze_duplicates(db_folder_id, videos_folder_id)
        duplicates = {k: v for k, v in duplicates_result.items() if k.endswith('duplicates')}
        db_files = duplicates_result.get('db_files', [])
        video_files = duplicates_result.get('video_files', [])
        
        # Analyze orphaned videos
        orphaned_videos = self.analyze_orphaned_videos(db_folder_id, videos_folder_id)
        self.display_orphaned_videos(orphaned_videos)
        
        # NEW: Analyze orphaned DB files
        orphaned_db_files = self.analyze_orphaned_db_files(db_folder_id, videos_folder_id)
        self.display_orphaned_db_files(orphaned_db_files)
        
        # NEW: Analyze DB files for empty task descriptions
        db_files_with_empty_tasks = self.analyze_db_files_content(db_files)
        self.display_db_files_with_empty_tasks(db_files_with_empty_tasks)
        
        # NEW: Analyze video durations
        videos_with_duration_issues = self.analyze_video_durations(video_files)
        self.display_videos_with_duration_issues(videos_with_duration_issues)
        
        return duplicates, orphaned_videos, orphaned_db_files, db_files_with_empty_tasks, videos_with_duration_issues
    
    def run_cleanup_with_duplicates(self):
        """Run cleanup including duplicate handling."""
        print("Enhanced Video Cleanup Tool - Full Cleanup")
        print("=" * 80)
        
        # Run analysis
        analysis_results = self.run_full_analysis()
        if len(analysis_results) == 5:
            duplicates, orphaned_videos, orphaned_db_files, db_files_with_empty_tasks, videos_with_duration_issues = analysis_results
        else:
            # Fallback for compatibility
            duplicates, orphaned_videos = analysis_results[0], analysis_results[1]
            orphaned_db_files = []
        
        # Handle duplicate deletion choices
        duplicate_files_to_delete = []
        
        if any(duplicates.values()):
            print("\n" + "="*80)
            print("DUPLICATE FILE MANAGEMENT")
            print("="*80)
            
            for dup_type, file_type in [
                ('db_name_duplicates', 'db'),
                ('video_name_duplicates', 'video'),
                ('db_size_duplicates', 'db'),
                ('video_size_duplicates', 'video')
            ]:
                if duplicates[dup_type]:
                    dup_category = "name" if "name" in dup_type else "size"
                    chosen_files = self.get_duplicate_deletion_choices(
                        duplicates[dup_type], dup_category, file_type
                    )
                    duplicate_files_to_delete.extend(chosen_files)
        
        # Confirm and delete (now includes orphaned DB files)
        all_files_to_delete = orphaned_videos + orphaned_db_files + duplicate_files_to_delete
        if self.confirm_deletion_extended(orphaned_videos, orphaned_db_files, duplicate_files_to_delete):
            total_successful = 0
            total_failed = 0
            
            # Delete orphaned videos
            if orphaned_videos:
                success, failed = self.delete_files(orphaned_videos, "orphaned videos")
                total_successful += success
                total_failed += failed
            
            # Delete orphaned DB files
            if orphaned_db_files:
                success, failed = self.delete_files(orphaned_db_files, "orphaned DB files")
                total_successful += success
                total_failed += failed
            
            # Delete duplicate files
            if duplicate_files_to_delete:
                success, failed = self.delete_files(duplicate_files_to_delete, "duplicate files")
                total_successful += success
                total_failed += failed
            
            print(f"\nFINAL CLEANUP SUMMARY:")
            print("=" * 50)
            print(f"Successfully deleted: {total_successful}")
            print(f"Failed deletions: {total_failed}")
            print(f"Total processed: {len(all_files_to_delete)}")
            
            if total_failed > 0:
                print(f"\nCheck the log file 'video_cleanup.log' for details on failed deletions.")
            
            print("\nCleanup completed!")
        else:
            print("\nCleanup cancelled by user.")

def main():
    """Main function."""
    print("Enhanced Video Cleanup Tool v2.0")
    print("Choose cleanup mode:")
    print("1. Analysis only (find duplicates, orphaned files, empty DB tasks, and duration issues)")
    print("2. Full cleanup (analyze and delete selected files)")
    
    while True:
        choice = input("\nEnter your choice (1 or 2): ").strip()
        if choice == '1':
            mode = 'analysis'
            break
        elif choice == '2':
            mode = 'full'
            break
        else:
            print("Please enter 1 or 2")
    
    try:
        cleanup_manager = VideoCleanupManager()
        
        if mode == 'analysis':
            cleanup_manager.run_full_analysis()
            print(f"\nANALYSIS COMPLETE - No files were deleted.")
            print("\nSummary of features:")
            print("- Duplicate files (by name and size)")
            print("- Orphaned videos (videos without matching DB files)")
            print("- Orphaned DB files (DB files without matching videos)")
            print("- DB files with empty task descriptions")
            print("- Videos with duration issues (<2.5 min or >25 min)")
            print("- Install ffmpeg if you want video duration analysis to work")
        else:
            cleanup_manager.run_cleanup_with_duplicates()
            
    except Exception as e:
        logging.error(f"Error running cleanup: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()