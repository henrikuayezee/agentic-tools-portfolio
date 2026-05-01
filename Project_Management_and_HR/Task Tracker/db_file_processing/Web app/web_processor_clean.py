"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""


# web_processor_clean.py - Clean version without emojis
import os
import sys
import json
import logging

# Set up clean logging without emojis
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_video_processor.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

def main():
    try:
        # Import original processor classes
        sys.path.append('.')
        from automated_drive_processor import GoogleDriveManager, VideoProcessor
        
        print("Starting web processor...")
        folder_name = "test"
        print(f"Processing folder: {folder_name}")
        
        # Initialize components
        drive_manager = GoogleDriveManager()
        video_processor = VideoProcessor()
        
        print("Authenticating with Google Drive...")
        
        # Find folders
        print(f"Looking for folder: {folder_name}")
        main_folder_id = drive_manager.find_folder_by_name(folder_name)
        
        if not main_folder_id:
            raise Exception(f"Folder '{folder_name}' not found")
        
        print("Found main folder")
        db_folder_id = drive_manager.find_folder_by_name("db files", main_folder_id)
        videos_folder_id = drive_manager.find_folder_by_name("videos", main_folder_id)
        
        if not db_folder_id or not videos_folder_id:
            raise Exception("Could not find subfolders")
        
        print("Configuration complete - starting monitoring...")
        
        # Simple monitoring loop
        processed_files = set()
        check_count = 0
        
        while True:
            check_count += 1
            print(f"Check #{check_count} - Scanning for new files...")
            
            try:
                # Get DB files
                files = drive_manager.list_files_in_folder(db_folder_id)
                db_files = [f for f in files if f['name'].endswith('.db')]
                
                # Get existing videos
                video_files = drive_manager.list_files_in_folder(videos_folder_id)
                existing_video_names = {f['name'] for f in video_files if f['name'].endswith('.mp4')}
                
                new_files_found = 0
                
                for file in db_files:
                    file_id = file['id']
                    filename = file['name']
                    base_name = os.path.splitext(filename)[0]
                    expected_video_name = f"{base_name}.mp4"
                    
                    if file_id not in processed_files:
                        if expected_video_name in existing_video_names:
                            print(f"Skipping {filename} - video exists")
                            processed_files.add(file_id)
                        else:
                            print(f"NEW FILE: {filename}")
                            
                            # Process the file
                            success = process_db_file(
                                drive_manager, 
                                video_processor, 
                                file_id, 
                                filename, 
                                videos_folder_id
                            )
                            
                            if success:
                                print(f"SUCCESS: {filename}")
                                new_files_found += 1
                            else:
                                print(f"FAILED: {filename}")
                            
                            processed_files.add(file_id)
                
                if new_files_found == 0:
                    print("No new files found")
                
                import time
                time.sleep(10)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {str(e)}")
                import time
                time.sleep(10)
        
    except Exception as e:
        print(f"FATAL: {str(e)}")
        return 1
    
    return 0

def process_db_file(drive_manager, video_processor, file_id, filename, videos_folder_id):
    try:
        print(f"Processing: {filename}")
        
        # Download
        temp_dir = video_processor.temp_dir
        temp_db_path = temp_dir / filename
        drive_manager.download_file(file_id, temp_db_path, show_progress=False)
        
        # Process
        base_name = os.path.splitext(filename)[0]
        temp_video_path = temp_dir / f"{base_name}.mp4"
        
        desc = video_processor.read_task_description(temp_db_path)
        frames = video_processor.extract_frames(temp_db_path, show_progress=False)
        
        if not frames:
            return False
        
        success, error = video_processor.render_video(frames, desc, temp_video_path, show_progress=False)
        if not success:
            return False
        
        # Upload
        drive_manager.upload_file(temp_video_path, videos_folder_id, f"{base_name}.mp4", show_progress=False)
        
        # Cleanup
        if temp_db_path.exists():
            temp_db_path.unlink()
        if temp_video_path.exists():
            temp_video_path.unlink()
        
        return True
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return False

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
