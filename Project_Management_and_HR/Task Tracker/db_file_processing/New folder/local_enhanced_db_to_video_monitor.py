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
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import csv
from datetime import datetime
import logging
from tqdm import tqdm
import pandas as pd
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
import shutil

# Configuration
FPS = 3
TABLE_IMAGES = "image_data"
COLUMN_IMAGE = "screenshot"
TABLE_TASK = "task_info"
COLUMN_TASK = "task_description"

# Setup logging with ASCII characters only
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('local_enhanced_video_processor.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class LocalDirectoryManager:
    """Manages local directory structure for DB files, videos, and reports."""
    
    def __init__(self, base_dir=None):
        if base_dir is None:
            base_dir = Path.cwd() / "local_video_processing"
        
        self.base_dir = Path(base_dir)
        self.db_files_dir = self.base_dir / "db_files"
        self.videos_dir = self.base_dir / "videos"
        self.reports_dir = self.base_dir / "reports"
        
        self.setup_directories()
        logging.info(f"Local directory manager initialized at: {self.base_dir}")
    
    def setup_directories(self):
        """Create necessary directories if they don't exist."""
        directories = [self.base_dir, self.db_files_dir, self.videos_dir, self.reports_dir]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logging.info(f"Directory ready: {directory}")
    
    def get_db_files(self):
        """Get list of all .db files in db_files directory."""
        return list(self.db_files_dir.glob("*.db"))
    
    def get_video_files(self):
        """Get list of all .mp4 files in videos directory."""
        return list(self.videos_dir.glob("*.mp4"))

class VideoProcessor:
    """Processes SQLite database files and creates videos."""
    
    def __init__(self):
        self.fps = FPS
        
    def extract_images_from_db(self, db_path):
        """Extract images from SQLite database."""
        images = []
        
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            # Check if the required table and column exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            if TABLE_IMAGES not in tables:
                logging.warning(f"Table '{TABLE_IMAGES}' not found in {db_path.name}")
                return images
            
            # Check if the column exists
            cursor.execute(f"PRAGMA table_info({TABLE_IMAGES})")
            columns = [row[1] for row in cursor.fetchall()]
            
            if COLUMN_IMAGE not in columns:
                logging.warning(f"Column '{COLUMN_IMAGE}' not found in table '{TABLE_IMAGES}' in {db_path.name}")
                return images
            
            # Extract images
            cursor.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES}")
            rows = cursor.fetchall()
            
            for row in rows:
                if row[0]:  # Check if image data exists
                    try:
                        # Convert blob to numpy array
                        nparr = np.frombuffer(row[0], np.uint8)
                        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                        if img is not None:
                            images.append(img)
                    except Exception as e:
                        logging.warning(f"Error decoding image: {e}")
                        continue
            
            conn.close()
            logging.info(f"Extracted {len(images)} images from {db_path.name}")
            
        except Exception as e:
            logging.error(f"Error reading database {db_path.name}: {e}")
        
        return images
    
    def get_task_description(self, db_path):
        """Extract task description from database."""
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            # Check if task table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            if TABLE_TASK in tables:
                cursor.execute(f"PRAGMA table_info({TABLE_TASK})")
                columns = [row[1] for row in cursor.fetchall()]
                
                if COLUMN_TASK in columns:
                    cursor.execute(f"SELECT {COLUMN_TASK} FROM {TABLE_TASK} LIMIT 1")
                    result = cursor.fetchone()
                    if result and result[0]:
                        conn.close()
                        return result[0]
            
            conn.close()
            
        except Exception as e:
            logging.warning(f"Could not extract task description from {db_path.name}: {e}")
        
        return "No task description available"
    
    def create_video_from_images(self, images, output_path, task_description=""):
        """Create video from list of images."""
        if not images:
            logging.warning(f"No images to create video for {output_path}")
            return False
        
        try:
            # Get dimensions from first image
            height, width, layers = images[0].shape
            
            # Define codec and create VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(str(output_path), fourcc, self.fps, (width, height))
            
            # Add title frame if task description exists
            if task_description and task_description != "No task description available":
                title_frame = self.create_title_frame((width, height), task_description)
                if title_frame is not None:
                    # Show title frame for 2 seconds
                    for _ in range(self.fps * 2):
                        video_writer.write(title_frame)
            
            # Add all images to video
            for img in tqdm(images, desc=f"Creating {output_path.name}"):
                video_writer.write(img)
            
            video_writer.release()
            logging.info(f"[SUCCESS] Video created: {output_path.name}")
            return True
            
        except Exception as e:
            logging.error(f"Error creating video {output_path.name}: {e}")
            return False
    
    def create_title_frame(self, dimensions, task_description):
        """Create a title frame with task description."""
        try:
            width, height = dimensions
            
            # Create black background
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Convert to PIL for text rendering
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)
            
            # Try to use a font
            try:
                font_size = min(width, height) // 20
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Wrap text
            words = task_description.split()
            lines = []
            current_line = []
            
            for word in words:
                test_line = " ".join(current_line + [word])
                bbox = draw.textbbox((0, 0), test_line, font=font)
                if bbox[2] - bbox[0] <= width - 40:  # 20px margin on each side
                    current_line.append(word)
                else:
                    if current_line:
                        lines.append(" ".join(current_line))
                        current_line = [word]
                    else:
                        lines.append(word)
            
            if current_line:
                lines.append(" ".join(current_line))
            
            # Calculate total text height
            total_height = 0
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                total_height += bbox[3] - bbox[1] + 5  # 5px line spacing
            
            # Start position for text (centered)
            y_start = (height - total_height) // 2
            
            # Draw each line
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                x = (width - text_width) // 2
                
                draw.text((x, y_start), line, fill=(255, 255, 255), font=font)
                y_start += bbox[3] - bbox[1] + 5
            
            # Convert back to OpenCV format
            return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            logging.warning(f"Error creating title frame: {e}")
            return None

class ReportGenerator:
    """Generates Excel reports for processed files."""
    
    def __init__(self, reports_dir):
        self.reports_dir = Path(reports_dir)
        
    def create_report(self, processed_files):
        """Create Excel report with processed file information."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.reports_dir / f"video_processing_report_{timestamp}.xlsx"
        
        try:
            # Create workbook and worksheet
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Processing Report"
            
            # Define headers
            headers = [
                "Database File", "Video File", "File Size (MB)", 
                "Images Count", "Processing Time", "Status", 
                "Task Description", "Created Date"
            ]
            
            # Write headers with styling
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                cell.alignment = Alignment(horizontal="center")
            
            # Write data
            for row, file_info in enumerate(processed_files, 2):
                for col, value in enumerate(file_info.values(), 1):
                    ws.cell(row=row, column=col, value=value)
            
            # Adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Save workbook
            wb.save(report_path)
            logging.info(f"[REPORT] Excel report created: {report_path.name}")
            return report_path
            
        except Exception as e:
            logging.error(f"Error creating Excel report: {e}")
            return None

class LocalVideoMonitor:
    """Main monitor class for local video processing."""
    
    def __init__(self, base_dir=None):
        self.directory_manager = LocalDirectoryManager(base_dir)
        self.video_processor = VideoProcessor()
        self.report_generator = ReportGenerator(self.directory_manager.reports_dir)
        
        self.processed_files = []
        self.processing_lock = threading.Lock()
        
        # File system watcher
        self.observer = Observer()
        self.event_handler = DBFileHandler(self)
        
        logging.info("Local Video Monitor initialized")
    
    def scan_existing_files(self):
        """Scan for existing DB files and process them."""
        db_files = self.directory_manager.get_db_files()
        existing_videos = {v.stem: v for v in self.directory_manager.get_video_files()}
        
        logging.info(f"[SCAN] Found {len(db_files)} DB files, {len(existing_videos)} existing videos")
        
        files_to_process = []
        for db_file in db_files:
            video_name = db_file.stem
            if video_name not in existing_videos:
                files_to_process.append(db_file)
            else:
                logging.info(f"[SKIP] Video already exists: {video_name}.mp4")
        
        if files_to_process:
            logging.info(f"[PROCESS] Processing {len(files_to_process)} new DB files")
            self.process_batch(files_to_process)
        else:
            logging.info("[SCAN] All DB files already have corresponding videos")
    
    def process_batch(self, db_files):
        """Process a batch of DB files."""
        for db_file in tqdm(db_files, desc="Processing DB files"):
            self.process_single_file(db_file)
    
    def process_single_file(self, db_path):
        """Process a single DB file."""
        start_time = time.time()
        
        try:
            logging.info(f"[PROCESSING] {db_path.name}")
            
            # Extract images from database
            images = self.video_processor.extract_images_from_db(db_path)
            if not images:
                logging.warning(f"No images found in {db_path.name}")
                return False
            
            # Get task description
            task_description = self.video_processor.get_task_description(db_path)
            
            # Create video
            video_path = self.directory_manager.videos_dir / f"{db_path.stem}.mp4"
            success = self.video_processor.create_video_from_images(images, video_path, task_description)
            
            # Record processing info
            processing_time = time.time() - start_time
            file_info = {
                "Database File": db_path.name,
                "Video File": video_path.name if success else "Failed",
                "File Size (MB)": round(db_path.stat().st_size / (1024 * 1024), 2),
                "Images Count": len(images),
                "Processing Time": f"{processing_time:.2f}s",
                "Status": "Success" if success else "Failed",
                "Task Description": task_description[:100] + "..." if len(task_description) > 100 else task_description,
                "Created Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with self.processing_lock:
                self.processed_files.append(file_info)
            
            return success
            
        except Exception as e:
            logging.error(f"Error processing {db_path.name}: {e}")
            return False
    
    def generate_report(self):
        """Generate processing report."""
        if self.processed_files:
            report_path = self.report_generator.create_report(self.processed_files)
            if report_path:
                logging.info(f"[REPORT] Report generated: {report_path}")
                return report_path
        else:
            logging.info("[REPORT] No processed files to report")
        return None
    
    def start_monitoring(self):
        """Start monitoring the db_files directory for new files."""
        # Initial scan
        self.scan_existing_files()
        self.generate_report()
        
        # Start watching for new files
        self.observer.schedule(
            self.event_handler, 
            str(self.directory_manager.db_files_dir), 
            recursive=False
        )
        self.observer.start()
        
        logging.info(f"[MONITOR] Started monitoring: {self.directory_manager.db_files_dir}")
        logging.info("[MONITOR] Press Ctrl+C to stop monitoring")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logging.info("[MONITOR] Stopping monitor...")
            self.observer.stop()
        
        self.observer.join()
        
        # Generate final report
        final_report = self.generate_report()
        if final_report:
            logging.info(f"[FINAL] Final report: {final_report}")

class DBFileHandler(FileSystemEventHandler):
    """Handle file system events for DB files."""
    
    def __init__(self, monitor):
        self.monitor = monitor
        
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.db'):
            db_path = Path(event.src_path)
            logging.info(f"[NEW FILE] Detected: {db_path.name}")
            
            # Wait a moment for file to be fully written
            time.sleep(2)
            
            # Process the new file
            success = self.monitor.process_single_file(db_path)
            if success:
                # Generate updated report
                self.monitor.generate_report()

def main():
    """Main function."""
    print("=" * 60)
    print("LOCAL ENHANCED DB TO VIDEO MONITOR")
    print("=" * 60)
    
    # Use default directory (current working directory + local_video_processing)
    base_dir = None
    
    try:
        monitor = LocalVideoMonitor(base_dir)
        
        print(f"\nDirectories:")
        print(f"  DB Files: {monitor.directory_manager.db_files_dir}")
        print(f"  Videos: {monitor.directory_manager.videos_dir}")
        print(f"  Reports: {monitor.directory_manager.reports_dir}")
        print(f"\nPlace your .db files in: {monitor.directory_manager.db_files_dir}")
        print("Videos will be created in the videos directory.")
        print("\nStarting monitoring...")
        
        monitor.start_monitoring()
        
    except Exception as e:
        logging.error(f"Error: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()