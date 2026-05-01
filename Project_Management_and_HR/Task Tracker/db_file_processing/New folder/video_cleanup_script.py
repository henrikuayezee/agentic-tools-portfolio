"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import json
import logging
from pathlib import Path
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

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
        """List files in a folder."""
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        results = self.service.files().list(q=query).execute()
        return results.get('files', [])
    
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
    
    def analyze_orphaned_videos(self, db_folder_id, videos_folder_id):
        """Analyze and identify videos without corresponding DB files using exact name matching."""
        print("\nAnalyzing files...")
        
        # Get all files in both folders
        db_files = self.list_files_in_folder(db_folder_id)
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
        
        print(f"\nRaw file analysis:")
        print(f"DB files found: {len([f for f in db_files if f['name'].endswith('.db')])}")
        print(f"Video files found: {len(video_file_objects)}")
        
        print(f"\nDB file names (without .db extension):")
        for i, name in enumerate(sorted(db_file_names), 1):
            print(f"  {i:2d}. '{name}'")
        
        print(f"\nVideo file names (without .mp4 extension):")
        orphaned_videos = []
        for i, (video_obj, video_name) in enumerate(zip(video_file_objects, video_file_names), 1):
            is_orphaned = video_name not in db_file_names
            status = "ORPHANED" if is_orphaned else "HAS MATCH"
            print(f"  {i:2d}. '{video_name}' -> {status}")
            
            if is_orphaned:
                orphaned_videos.append(video_obj)
        
        print(f"\nFinal Results:")
        print(f"- Total DB files: {len(db_file_names)}")
        print(f"- Total video files: {len(video_file_names)}")
        print(f"- Difference (expected orphans): {len(video_file_names) - len(db_file_names)}")
        print(f"- Actual orphaned videos found: {len(orphaned_videos)}")
        
        # Show exact matches for debugging
        print(f"\nExact matching check:")
        for video_name in video_file_names:
            if video_name in db_file_names:
                print(f"  MATCH: '{video_name}' found in both folders")
            else:
                print(f"  ORPHAN: '{video_name}' NOT found in DB folder")
        
        return orphaned_videos
    
    def display_orphaned_videos(self, orphaned_videos):
        """Display list of orphaned videos."""
        if not orphaned_videos:
            print("\nNo orphaned videos found! All videos have corresponding DB files.")
            return
        
        print(f"\nOrphaned Videos (will be deleted):")
        print("=" * 60)
        for i, video in enumerate(orphaned_videos, 1):
            print(f"{i:3d}. {video['name']}")
            print(f"     ID: {video['id']}")
            print(f"     Link: https://drive.google.com/file/d/{video['id']}/view")
        print("=" * 60)
    
    def confirm_deletion(self, orphaned_videos):
        """Ask user to confirm deletion."""
        if not orphaned_videos:
            return False
        
        print(f"\nWARNING: This will permanently delete {len(orphaned_videos)} video file(s) from Google Drive!")
        print("This action cannot be undone.")
        
        while True:
            response = input(f"\nDo you want to delete these {len(orphaned_videos)} orphaned videos? (yes/no): ").lower().strip()
            if response in ['yes', 'y']:
                return True
            elif response in ['no', 'n']:
                return False
            else:
                print("Please enter 'yes' or 'no'")
    
    def delete_orphaned_videos(self, orphaned_videos):
        """Delete orphaned videos with progress tracking."""
        if not orphaned_videos:
            return
        
        print(f"\nDeleting {len(orphaned_videos)} orphaned videos...")
        
        successful_deletions = 0
        failed_deletions = 0
        
        for i, video in enumerate(orphaned_videos, 1):
            print(f"[{i}/{len(orphaned_videos)}] Deleting: {video['name']}")
            
            if self.delete_file(video['id']):
                successful_deletions += 1
                logging.info(f"Successfully deleted: {video['name']} (ID: {video['id']})")
            else:
                failed_deletions += 1
                logging.error(f"Failed to delete: {video['name']} (ID: {video['id']})")
                print(f"  ERROR: Failed to delete {video['name']}")
        
        print(f"\nDeletion Summary:")
        print(f"- Successfully deleted: {successful_deletions}")
        print(f"- Failed deletions: {failed_deletions}")
        print(f"- Total processed: {len(orphaned_videos)}")
        
        if failed_deletions > 0:
            print(f"\nCheck the log file 'video_cleanup.log' for details on failed deletions.")
    
    def run_cleanup(self):
        """Main cleanup process."""
        print("Video Cleanup Tool - Delete Videos Without DB Files")
        print("=" * 60)
        
        # Setup folders
        main_folder, db_folder_id, videos_folder_id = self.setup_folders()
        if not db_folder_id or not videos_folder_id:
            print("Setup failed. Exiting.")
            return
        
        print(f"Using main folder: {main_folder}")
        
        # Analyze orphaned videos
        orphaned_videos = self.analyze_orphaned_videos(db_folder_id, videos_folder_id)
        
        # Display orphaned videos
        self.display_orphaned_videos(orphaned_videos)
        
        # Confirm and delete
        if self.confirm_deletion(orphaned_videos):
            self.delete_orphaned_videos(orphaned_videos)
            print("\nCleanup completed!")
        else:
            print("\nCleanup cancelled by user.")
    
    def dry_run_cleanup(self):
        """Run analysis without deleting anything."""
        print("Video Cleanup Tool - DRY RUN (Analysis Only)")
        print("=" * 60)
        
        # Setup folders
        main_folder, db_folder_id, videos_folder_id = self.setup_folders()
        if not db_folder_id or not videos_folder_id:
            print("Setup failed. Exiting.")
            return
        
        print(f"Using main folder: {main_folder}")
        
        # Analyze orphaned videos
        orphaned_videos = self.analyze_orphaned_videos(db_folder_id, videos_folder_id)
        
        # Display orphaned videos
        self.display_orphaned_videos(orphaned_videos)
        
        print(f"\nDRY RUN COMPLETE - No files were deleted.")
        print(f"Run with actual deletion mode to remove these {len(orphaned_videos)} orphaned videos.")

def main():
    """Main function."""
    print("Choose cleanup mode:")
    print("1. Dry run (analyze only, no deletions)")
    print("2. Full cleanup (analyze and delete)")
    
    while True:
        choice = input("\nEnter your choice (1 or 2): ").strip()
        if choice == '1':
            mode = 'dry_run'
            break
        elif choice == '2':
            mode = 'full'
            break
        else:
            print("Please enter 1 or 2")
    
    try:
        cleanup_manager = VideoCleanupManager()
        
        if mode == 'dry_run':
            cleanup_manager.dry_run_cleanup()
        else:
            cleanup_manager.run_cleanup()
            
    except Exception as e:
        logging.error(f"Error running cleanup: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()