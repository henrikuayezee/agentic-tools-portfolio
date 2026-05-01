"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

# app_enhanced.py
# Full-featured web app with all original features

import streamlit as st
import os
import json
import threading
import time
from datetime import datetime
import pandas as pd
from pathlib import Path
import asyncio
import queue
import logging

# Import your processor directly
try:
    from automated_drive_processor import DriveMonitor, GoogleDriveManager, VideoProcessor
    PROCESSOR_AVAILABLE = True
except ImportError:
    PROCESSOR_AVAILABLE = False

class StreamlitDriveMonitor(DriveMonitor):
    """Enhanced DriveMonitor that works with Streamlit and provides real-time updates."""
    
    def __init__(self, progress_callback=None, status_callback=None):
        self.progress_callback = progress_callback
        self.status_callback = status_callback
        self.config_file = 'drive_config.json'
        self.drive_manager = GoogleDriveManager()
        self.video_processor = VideoProcessor()
        self.processed_files = set()
        self.csv_data = []
        self.csv_file_id = None
        self.csv_filename = "video_processing_report.xlsx"
        self.session_processed_count = 0
        self.session_start_time = datetime.now()
        self.main_folder_name = None
        self.initial_scan_completed = False
        self.is_running = False
        
    def load_config(self, main_folder_name):
        """Load configuration without deleting existing config."""
        self.main_folder_name = main_folder_name
        
        try:
            # Find main folder
            main_folder_id = self.drive_manager.find_folder_by_name(main_folder_name)
            if not main_folder_id:
                raise Exception(f"Folder '{main_folder_name}' not found in Google Drive")
            
            self.main_folder_id = main_folder_id
            self.db_folder_id = self.drive_manager.find_folder_by_name("db files", main_folder_id)
            self.videos_folder_id = self.drive_manager.find_folder_by_name("videos", main_folder_id)
            
            if not self.db_folder_id or not self.videos_folder_id:
                raise Exception("Could not find 'db files' and 'videos' subfolders")
            
            # Clean up old reports
            self.cleanup_old_reports()
            
            self.update_status("Configuration successful")
            return True
            
        except Exception as e:
            self.update_status(f"Configuration failed: {str(e)}")
            return False
    
    def update_status(self, message):
        """Update status through callback."""
        if self.status_callback:
            self.status_callback(message)
    
    def update_progress(self, current, total, description="Processing"):
        """Update progress through callback."""
        if self.progress_callback:
            self.progress_callback(current, total, description)
    
    def process_new_file(self, file_id, filename):
        """Enhanced process_new_file with progress updates."""
        try:
            self.update_status(f"Processing: {filename}")
            self.update_progress(0, 5, f"Starting {filename}")
            
            # Download DB file
            temp_db_path = self.video_processor.temp_dir / filename
            self.update_progress(1, 5, "Downloading DB file")
            self.drive_manager.download_file(file_id, temp_db_path, show_progress=False)
            
            # Process to video
            base_name = os.path.splitext(filename)[0]
            temp_video_path = self.video_processor.temp_dir / f"{base_name}.mp4"
            
            self.update_progress(2, 5, "Extracting frames")
            result = self.video_processor.process_db_file(temp_db_path, temp_video_path, show_progress=False)
            
            if result['success']:
                # Upload video
                self.update_progress(3, 5, "Uploading video")
                self.drive_manager.upload_file(
                    temp_video_path, 
                    self.videos_folder_id, 
                    f"{base_name}.mp4",
                    show_progress=False
                )
                
                # Update CSV data and report
                self.csv_data.append(result)
                self.update_progress(4, 5, "Updating report")
                self.update_csv_report()
                
                # Update session stats
                self.session_processed_count += 1
                session_duration = datetime.now() - self.session_start_time
                session_minutes = int(session_duration.total_seconds() // 60)
                
                self.update_progress(5, 5, "Complete")
                self.update_status(f"✅ Completed: {filename} | Session: {self.session_processed_count} videos in {session_minutes}m")
                
                # Get video count
                video_files = self.drive_manager.list_files_in_folder(self.videos_folder_id)
                total_videos = len([f for f in video_files if f['name'].endswith('.mp4')])
                
                return {
                    'success': True,
                    'processed_count': self.session_processed_count,
                    'total_videos': total_videos,
                    'session_duration': session_minutes
                }
            else:
                self.update_status(f"❌ Failed: {filename} - {result.get('error')}")
                return {'success': False, 'error': result.get('error')}
            
            # Cleanup
            if temp_db_path.exists():
                temp_db_path.unlink()
            if temp_video_path.exists():
                temp_video_path.unlink()
                
        except Exception as e:
            self.update_status(f"❌ Error processing {filename}: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def start_monitoring_web(self, check_interval=10):
        """Web-friendly monitoring that doesn't block."""
        self.is_running = True
        self.update_status("Starting monitoring...")
        
        # Initial scan
        self.check_for_new_files()
        
        while self.is_running:
            time.sleep(check_interval)
            if self.is_running:
                self.check_for_new_files()
    
    def stop_monitoring(self):
        """Stop monitoring."""
        self.is_running = False
        self.update_status("Monitoring stopped")

def main():
    st.set_page_config(
        page_title="DB Video Processor - Full Featured",
        page_icon="🎬",
        layout="wide"
    )
    
    # Custom CSS for progress bars and styling
    st.markdown("""
    <style>
    .stProgress .st-bo {
        background-color: #e0e0e0;
    }
    .stProgress .st-bp {
        background-color: #1f77b4;
    }
    .big-metric {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .status-success { color: #4caf50; font-weight: bold; }
    .status-error { color: #f44336; font-weight: bold; }
    .status-processing { color: #ff9800; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)
    
    st.title("🎬 DB Video Processor - Full Featured")
    st.markdown("**Complete video processing with real-time progress, statistics, and reports**")
    
    # Initialize session state
    if 'monitor' not in st.session_state:
        st.session_state.monitor = None
        st.session_state.monitor_thread = None
        st.session_state.is_running = False
        st.session_state.current_progress = 0
        st.session_state.progress_total = 100
        st.session_state.progress_description = "Ready"
        st.session_state.current_status = "Ready to start"
        st.session_state.processed_count = 0
        st.session_state.total_videos = 0
        st.session_state.session_duration = 0
        st.session_state.activity_log = []
    
    # Check processor availability
    if not PROCESSOR_AVAILABLE:
        st.error("🚨 automated_drive_processor.py not found! Please copy your processor file here.")
        return
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Credentials
        st.subheader("📁 Upload Credentials")
        credentials_file = st.file_uploader("Upload credentials.json", type=['json'])
        
        credentials_ready = False
        if credentials_file:
            try:
                credentials_data = json.loads(credentials_file.getvalue())
                with open("credentials.json", "wb") as f:
                    f.write(credentials_file.getbuffer())
                credentials_ready = True
                st.success("✅ Credentials uploaded!")
            except Exception as e:
                st.error(f"❌ Invalid credentials: {e}")
        
        # Folder configuration
        st.subheader("📂 Folder Configuration")
        main_folder = st.text_input("Main Folder Name", value="test")
        
        # Settings
        st.subheader("⚙️ Settings")
        check_interval = st.slider("Check Interval (seconds)", 5, 60, 10)
        
        # Status indicators
        st.subheader("📊 Quick Status")
        if credentials_ready:
            st.success("🔑 Credentials: Ready")
        else:
            st.error("🔑 Credentials: Missing")
        
        if main_folder:
            st.success(f"📁 Folder: {main_folder}")
        else:
            st.error("📁 Folder: Not set")
    
    # Main content
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Real-time metrics
        st.header("📊 Live Statistics")
        
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        
        with metric_col1:
            st.metric(
                "Videos Processed", 
                st.session_state.processed_count,
                delta=None
            )
        
        with metric_col2:
            st.metric(
                "Total Videos", 
                st.session_state.total_videos,
                delta=None
            )
        
        with metric_col3:
            st.metric(
                "Session Time", 
                f"{st.session_state.session_duration}m",
                delta=None
            )
        
        with metric_col4:
            status_color = "🟢" if st.session_state.is_running else "🔴"
            st.metric("Status", f"{status_color} {'Running' if st.session_state.is_running else 'Stopped'}")
        
        # Control panel
        st.header("🎮 Control Panel")
        
        can_start = credentials_ready and main_folder and not st.session_state.is_running
        
        control_col1, control_col2, control_col3 = st.columns(3)
        
        with control_col1:
            if st.button("▶️ Start Processing", disabled=not can_start, type="primary"):
                start_processing(main_folder, check_interval)
        
        with control_col2:
            if st.button("⏹️ Stop Processing", disabled=not st.session_state.is_running):
                stop_processing()
        
        with control_col3:
            if st.button("🔄 Refresh Status"):
                st.rerun()
        
        # Live progress section
        if st.session_state.is_running:
            st.header("📈 Live Progress")
            
            # Current file progress
            if st.session_state.progress_total > 0:
                progress_percent = st.session_state.current_progress / st.session_state.progress_total
                st.progress(progress_percent)
                st.text(f"Current: {st.session_state.progress_description}")
            
            # Status display
            st.subheader("🔍 Current Status")
            status_classes = {
                "✅": "status-success",
                "❌": "status-error", 
                "🔄": "status-processing"
            }
            
            status_class = "status-processing"
            for emoji, css_class in status_classes.items():
                if emoji in st.session_state.current_status:
                    status_class = css_class
                    break
            
            st.markdown(f'<p class="{status_class}">{st.session_state.current_status}</p>', unsafe_allow_html=True)
            
            # Auto-refresh every 2 seconds when running
            time.sleep(2)
            st.rerun()
        
        # Report section
        st.header("📊 Reports")
        
        # Check for report files
        report_files = list(Path(".").glob("*video_processing_report*.xlsx"))
        if report_files:
            latest_report = max(report_files, key=os.path.getctime)
            file_size = os.path.getsize(latest_report) / 1024  # KB
            
            st.success(f"📄 Latest Report: {latest_report.name} ({file_size:.1f} KB)")
            
            with open(latest_report, "rb") as file:
                st.download_button(
                    label="📥 Download Excel Report",
                    data=file.read(),
                    file_name=f"video_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
        else:
            st.info("📋 No reports available yet. Process some videos first!")
    
    with col2:
        st.header("📋 Activity Feed")
        
        # Activity log
        if st.session_state.activity_log:
            for activity in reversed(st.session_state.activity_log[-15:]):
                st.text(activity)
        else:
            st.info("No activity yet...")
        
        if st.button("🗑️ Clear Activity"):
            st.session_state.activity_log = []
            st.rerun()

def progress_callback(current, total, description):
    """Handle progress updates."""
    st.session_state.current_progress = current
    st.session_state.progress_total = total
    st.session_state.progress_description = description

def status_callback(message):
    """Handle status updates."""
    st.session_state.current_status = message
    timestamp = datetime.now().strftime("%H:%M:%S")
    st.session_state.activity_log.append(f"[{timestamp}] {message}")
    
    # Keep only last 50 entries
    if len(st.session_state.activity_log) > 50:
        st.session_state.activity_log = st.session_state.activity_log[-50:]

def start_processing(main_folder, check_interval):
    """Start the enhanced processing."""
    try:
        # Create monitor with callbacks
        monitor = StreamlitDriveMonitor(
            progress_callback=progress_callback,
            status_callback=status_callback
        )
        
        # Configure monitor
        if monitor.load_config(main_folder):
            st.session_state.monitor = monitor
            st.session_state.is_running = True
            
            # Start monitoring in background thread
            def monitor_worker():
                monitor.start_monitoring_web(check_interval)
            
            thread = threading.Thread(target=monitor_worker, daemon=True)
            thread.start()
            st.session_state.monitor_thread = thread
            
            status_callback("🚀 Processing started successfully!")
            st.success("✅ Processing started!")
        else:
            st.error("❌ Failed to configure Google Drive folders")
            
    except Exception as e:
        st.error(f"❌ Error starting processing: {str(e)}")
        status_callback(f"❌ Startup error: {str(e)}")

def stop_processing():
    """Stop processing."""
    if st.session_state.monitor:
        st.session_state.monitor.stop_monitoring()
    
    st.session_state.is_running = False
    status_callback("⏹️ Processing stopped by user")
    st.info("Processing stopped")

if __name__ == "__main__":
    main()
