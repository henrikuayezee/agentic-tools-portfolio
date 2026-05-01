"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

# app.py
# Working Streamlit Web Interface with Real Processing

import streamlit as st
import os
import json
import threading
import time
from datetime import datetime
import subprocess
import sys
from pathlib import Path

# Global variables for monitoring
processor_thread = None
stop_flag = False

def main():
    st.set_page_config(
        page_title="DB Video Processor",
        page_icon="🎬",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS
    st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 10px;
        border: 2px solid #e0e0e0;
        margin: 1rem 0;
    }
    .success-box { border-color: #4caf50; background-color: #f1f8e9; }
    .error-box { border-color: #f44336; background-color: #ffebee; }
    .running-box { border-color: #ff9800; background-color: #fff3e0; }
    </style>
    """, unsafe_allow_html=True)
    
    # Main header
    st.markdown('<h1 class="main-header">🎬 DB Video Processor</h1>', unsafe_allow_html=True)
    st.markdown("**Convert database files to videos with automatic Google Drive monitoring**")
    
    # Initialize session state
    if 'processor_running' not in st.session_state:
        st.session_state.processor_running = False
        st.session_state.processed_count = 0
        st.session_state.total_videos = 0
        st.session_state.activity_log = []
        st.session_state.credentials_uploaded = False
        st.session_state.folder_configured = False
        st.session_state.processor_process = None
    
    # Check for processor file
    processor_exists = os.path.exists("automated_drive_processor.py")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # System status
        if not processor_exists:
            st.error("❌ automated_drive_processor.py not found!")
            st.info("Please copy your processor file to this folder")
        else:
            st.success("✅ Processor file found")
        
        # Step 1: Credentials
        st.subheader("📁 Step 1: Upload Credentials")
        credentials_file = st.file_uploader(
            "Upload credentials.json",
            type=['json'],
            help="Download this from Google Cloud Console"
        )
        
        if credentials_file is not None:
            try:
                credentials_data = json.loads(credentials_file.getvalue())
                with open("credentials.json", "wb") as f:
                    f.write(credentials_file.getbuffer())
                st.session_state.credentials_uploaded = True
                st.success("✅ Valid credentials uploaded!")
                client_id = credentials_data.get('installed', {}).get('client_id', 'Unknown')
                st.info(f"🔑 Client ID: {client_id[:20]}...")
            except Exception as e:
                st.error(f"❌ Error uploading credentials: {str(e)}")
        
        # Step 2: Folder Configuration
        st.subheader("📂 Step 2: Configure Folder")
        main_folder = st.text_input(
            "Google Drive Main Folder Name",
            placeholder="e.g., test",
            help="Name of your main folder in Google Drive",
            value=st.session_state.get('main_folder', 'test')
        )
        
        if main_folder:
            st.session_state.folder_configured = True
            st.session_state.main_folder = main_folder
            st.success(f"✅ Folder set: {main_folder}")
        
        # Step 3: Settings
        st.subheader("⚙️ Step 3: Settings")
        check_interval = st.slider(
            "Check Interval (seconds)",
            min_value=5,
            max_value=60,
            value=10
        )
    
    # Main content
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Setup status
        st.header("📋 Setup Status")
        
        setup_col1, setup_col2 = st.columns(2)
        with setup_col1:
            if st.session_state.credentials_uploaded:
                st.markdown('<div class="status-box success-box">✅ Credentials Ready</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-box error-box">❌ Credentials Missing</div>', unsafe_allow_html=True)
        
        with setup_col2:
            if st.session_state.folder_configured:
                st.markdown('<div class="status-box success-box">✅ Folder Configured</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-box error-box">❌ Folder Not Set</div>', unsafe_allow_html=True)
        
        # Processing Status
        st.header("📊 Processing Status")
        
        # Check if processor is actually running
        if st.session_state.processor_process:
            if st.session_state.processor_process.poll() is None:
                # Process is still running
                st.session_state.processor_running = True
            else:
                # Process has ended
                st.session_state.processor_running = False
                st.session_state.processor_process = None
        
        status_col1, status_col2, status_col3 = st.columns(3)
        
        with status_col1:
            st.metric("Videos Processed", st.session_state.processed_count)
        
        with status_col2:
            st.metric("Total Videos in Folder", st.session_state.total_videos)
        
        with status_col3:
            if st.session_state.processor_running:
                st.metric("Status", "🟢 Running")
            else:
                st.metric("Status", "🔴 Stopped")
        
        # Control buttons
        st.header("🎮 Controls")
        
        can_start = (st.session_state.credentials_uploaded and 
                    st.session_state.folder_configured and 
                    processor_exists)
        
        button_col1, button_col2, button_col3 = st.columns(3)
        
        with button_col1:
            if st.button("▶️ Start Processing", disabled=st.session_state.processor_running or not can_start):
                if can_start:
                    success = start_real_processor(main_folder)
                    if success:
                        st.session_state.processor_running = True
                        add_activity_log("🚀 Real processor started!")
                        st.success("✅ Processing started!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Failed to start processor")
                else:
                    st.error("❌ Please complete setup first")
        
        with button_col2:
            if st.button("⏹️ Stop Processing", disabled=not st.session_state.processor_running):
                success = stop_real_processor()
                if success:
                    st.session_state.processor_running = False
                    add_activity_log("⏹️ Processor stopped")
                    st.info("Processing stopped")
                    st.rerun()
        
        with button_col3:
            if st.button("🔄 Refresh Status"):
                refresh_processor_status()
                st.rerun()
        
        # Live progress
        if st.session_state.processor_running:
            st.header("📈 Live Progress")
            
            # Read log file to show real progress
            log_content = read_processor_log()
            if log_content:
                st.text_area("Recent Activity", log_content, height=200)
            else:
                st.info("🔍 Monitoring for new files...")
            
            # Auto-refresh every 10 seconds
            time.sleep(2)
            st.rerun()
    
    with col2:
        st.header("📋 Activity Log")
        
        if st.session_state.activity_log:
            for activity in reversed(st.session_state.activity_log[-10:]):
                st.text(activity)
        else:
            st.info("No activity yet...")
        
        if st.button("🗑️ Clear Log"):
            st.session_state.activity_log = []
            st.rerun()
        
        st.header("📄 Downloads")
        
        # Check for report files
        report_files = list(Path(".").glob("*video_processing_report*.xlsx"))
        if report_files:
            latest_report = max(report_files, key=os.path.getctime)
            with open(latest_report, "rb") as file:
                st.download_button(
                    label="📊 Download Latest Report",
                    data=file.read(),
                    file_name=f"video_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        else:
            st.info("📋 No report available yet")

def start_real_processor(main_folder):
    """Start the actual processor as a subprocess."""
    try:
        # Create a modified version of your processor that doesn't ask for input
        create_automated_processor(main_folder)
        
        # Start the processor
        process = subprocess.Popen([
            sys.executable, "web_processor_clean.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, 
           encoding='utf-8', errors='replace')  # Handle encoding issues
        
        st.session_state.processor_process = process
        add_activity_log(f"🔧 Started processor for folder: {main_folder}")
        return True
        
    except Exception as e:
        add_activity_log(f"❌ Error starting processor: {str(e)}")
        return False

def stop_real_processor():
    """Stop the running processor."""
    try:
        if st.session_state.processor_process:
            st.session_state.processor_process.terminate()
            st.session_state.processor_process = None
        return True
    except Exception as e:
        add_activity_log(f"❌ Error stopping processor: {str(e)}")
        return False

def refresh_processor_status():
    """Refresh status from processor."""
    # Read log file or check process status
    if st.session_state.processor_process:
        if st.session_state.processor_process.poll() is None:
            add_activity_log("🔄 Processor still running")
        else:
            add_activity_log("⚠️ Processor has stopped")
            st.session_state.processor_running = False
            st.session_state.processor_process = None

def read_processor_log():
    """Read the processor log file to show real activity."""
    try:
        # Try to read the web processor log first
        if os.path.exists("web_video_processor.log"):
            with open("web_video_processor.log", "r", encoding="utf-8") as f:
                lines = f.readlines()
                return "".join(lines[-15:])
        # Fallback to original log
        elif os.path.exists("video_processor.log"):
            with open("video_processor.log", "r", encoding="utf-8") as f:
                lines = f.readlines()
                return "".join(lines[-15:])
    except Exception:
        pass
    return "No log data available"

def create_automated_processor(main_folder):
    """Create a web-friendly version of your processor."""
    # Use the clean processor code without emojis
    clean_processor_code = '''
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
        folder_name = "''' + main_folder + '''"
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
'''
    
    with open("web_processor_clean.py", "w", encoding="utf-8") as f:
        f.write(clean_processor_code)

def add_activity_log(message):
    """Add message to activity log."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    formatted_message = f"[{timestamp}] {message}"
    st.session_state.activity_log.append(formatted_message)
    
    if len(st.session_state.activity_log) > 50:
        st.session_state.activity_log = st.session_state.activity_log[-50:]

if __name__ == "__main__":
    main()
