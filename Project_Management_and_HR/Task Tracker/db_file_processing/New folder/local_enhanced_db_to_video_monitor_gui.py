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
import gc  # For garbage collection
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# Configuration
FPS = 3
TABLE_IMAGES = "image_data"
COLUMN_IMAGE = "screenshot"
TABLE_TASK = "task_info"
COLUMN_TASK = "task_description"

# Setup logging for GUI
class GUILogHandler(logging.Handler):
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget
    
    def emit(self, record):
        msg = self.format(record)
        def append():
            if self.text_widget:
                self.text_widget.configure(state='normal')
                self.text_widget.insert(tk.END, msg + '\n')
                self.text_widget.configure(state='disabled')
                self.text_widget.see(tk.END)
        if self.text_widget:
            self.text_widget.after(0, append)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# File handler - logs all messages to file
file_handler = logging.FileHandler('local_enhanced_video_processor_gui.log', encoding='utf-8')
file_handler.setLevel(logging.INFO)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

class LocalDirectoryManager:
    """Manages local directory structure for DB files, videos, and reports."""
    
    def __init__(self, db_files_dir):
        self.db_files_dir = Path(db_files_dir)
        self.videos_dir = self.db_files_dir.parent / "videos"
        self.reports_dir = self.db_files_dir.parent / "reports"
        
        self.setup_directories()
        logger.info(f"Local directory manager initialized for: {self.db_files_dir}")
    
    def setup_directories(self):
        """Create necessary directories if they don't exist."""
        directories = [self.videos_dir, self.reports_dir]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Directory ready: {directory}")
    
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
                logger.warning(f"Table '{TABLE_IMAGES}' not found in {db_path.name}")
                return images
            
            # Check if the column exists
            cursor.execute(f"PRAGMA table_info({TABLE_IMAGES})")
            columns = [row[1] for row in cursor.fetchall()]
            
            if COLUMN_IMAGE not in columns:
                logger.warning(f"Column '{COLUMN_IMAGE}' not found in table '{TABLE_IMAGES}' in {db_path.name}")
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
                        logger.warning(f"Error decoding image: {e}")
                        continue
            
            conn.close()
            logger.info(f"Extracted {len(images)} images from {db_path.name}")
            
        except Exception as e:
            logger.error(f"Error reading database {db_path.name}: {e}")
        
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
            logger.warning(f"Could not extract task description from {db_path.name}: {e}")
        
        return "No task description available"
    
    def create_video_from_db_batch(self, db_path, output_path, task_description="", progress_callback=None, batch_size=50):
        """Create video directly from database using batch processing to avoid memory issues."""
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            # Check if the required table and column exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            if TABLE_IMAGES not in tables:
                logger.warning(f"Table '{TABLE_IMAGES}' not found in {db_path.name}")
                conn.close()
                return False
            
            # Check if the column exists
            cursor.execute(f"PRAGMA table_info({TABLE_IMAGES})")
            columns = [row[1] for row in cursor.fetchall()]
            
            if COLUMN_IMAGE not in columns:
                logger.warning(f"Column '{COLUMN_IMAGE}' not found in table '{TABLE_IMAGES}' in {db_path.name}")
                conn.close()
                return False
            
            # Count total images first
            cursor.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
            total_images = cursor.fetchone()[0]
            
            if total_images == 0:
                logger.warning(f"No images found in {db_path.name}")
                conn.close()
                return False
            
            logger.info(f"Processing {total_images} images from {db_path.name} in batches of {batch_size}")
            
            # Get first image to determine dimensions
            cursor.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL LIMIT 1")
            first_row = cursor.fetchone()
            
            if not first_row or not first_row[0]:
                logger.warning(f"No valid first image in {db_path.name}")
                conn.close()
                return False
            
            # Decode first image to get dimensions
            nparr = np.frombuffer(first_row[0], np.uint8)
            first_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if first_img is None:
                logger.warning(f"Cannot decode first image in {db_path.name}")
                conn.close()
                return False
            
            original_h, original_w, _ = first_img.shape
            
            # Calculate text overlay requirements
            text_overlay = None
            bar_h = 0
            
            if task_description and task_description != "No task description available":
                required_text_height, text_lines = self.calculate_text_requirements(task_description, original_w)
                bar_h = max(required_text_height, 80)
                text_overlay = self.create_text_overlay(task_description, original_w, bar_h)
            
            # Create video writer with expanded height for text
            canvas_h = original_h + bar_h
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            video_writer = cv2.VideoWriter(str(output_path), fourcc, self.fps, (original_w, canvas_h))
            
            # Process images in batches
            processed_count = 0
            
            # Process in batches using LIMIT and OFFSET
            for offset in range(0, total_images, batch_size):
                cursor.execute(f"SELECT {COLUMN_IMAGE} FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL LIMIT {batch_size} OFFSET {offset}")
                batch_rows = cursor.fetchall()
                
                batch_images = []
                for row in batch_rows:
                    if row[0]:  # Check if image data exists
                        try:
                            # Convert blob to numpy array
                            nparr = np.frombuffer(row[0], np.uint8)
                            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                            if img is not None:
                                batch_images.append(img)
                        except Exception as e:
                            logger.warning(f"Error decoding image in batch: {e}")
                            continue
                
                # Write batch to video
                for img in batch_images:
                    if text_overlay is not None:
                        # Create canvas with original image + text overlay at bottom
                        canvas = np.zeros((canvas_h, original_w, 3), dtype=np.uint8)
                        canvas[0:original_h, 0:original_w] = img
                        # Add separator line
                        cv2.line(canvas, (0, original_h), (original_w, original_h), (50, 50, 50), 1)
                        # Add text overlay at bottom
                        canvas[original_h:canvas_h, 0:original_w] = text_overlay
                        video_writer.write(canvas)
                    else:
                        video_writer.write(img)
                    
                    processed_count += 1
                    
                    if progress_callback:
                        progress = (processed_count / total_images) * 100
                        progress_callback(progress, processed_count, total_images)
                
                # Clear batch from memory and force garbage collection
                batch_images.clear()
                del batch_images
                gc.collect()
                
                logger.info(f"Processed batch: {processed_count}/{total_images} images")
            
            video_writer.release()
            conn.close()
            
            logger.info(f"[SUCCESS] Video created: {output_path.name} ({processed_count} images)")
            return True
            
        except Exception as e:
            logger.error(f"Error creating video {output_path.name}: {e}")
            return False
    
    def calculate_text_requirements(self, text, width, font_size=22):
        """Calculate required height for text display."""
        if not text:
            return 0, []
        
        try:
            # Create temporary PIL image to measure text
            temp_img = Image.new('RGB', (width, 100), color=(0, 0, 0))
            draw = ImageDraw.Draw(temp_img)
            
            # Try to use a font
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Text wrapping
            margin_x, margin_y, line_spacing = 20, 15, 5
            max_text_width = width - 2 * margin_x
            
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
            
            # Calculate total height needed
            bbox = font.getbbox("Ag")
            line_height = bbox[3] - bbox[1]
            total_height = 2 * margin_y + len(lines) * line_height + (len(lines) - 1) * line_spacing
            
            return total_height, lines
            
        except Exception as e:
            logger.warning(f"Error calculating text requirements: {e}")
            return 80, [text]  # Fallback
    
    def create_text_overlay(self, text, width, bar_height, font_size=22):
        """Create text overlay with proper formatting."""
        if not text:
            return None
        
        try:
            pil_img = Image.new('RGB', (width, bar_height), color=(0, 0, 0))
            draw = ImageDraw.Draw(pil_img)
            
            # Try to use a font
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            margin_x, margin_y, line_spacing = 20, 15, 5
            max_text_width = width - 2 * margin_x
            
            # Text wrapping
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
            
            # Draw text lines
            bbox = font.getbbox("Ag")
            line_height = bbox[3] - bbox[1]
            y = margin_y
            
            for line in lines:
                if y + line_height <= bar_height - margin_y:
                    draw.text((margin_x, y), line, font=font, fill=(255, 255, 255))
                y += line_height + line_spacing
            
            # Convert to OpenCV format
            return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            logger.warning(f"Error creating text overlay: {e}")
            return None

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
            logger.warning(f"Error creating title frame: {e}")
            return None

class EnhancedReportGenerator:
    """Generates enhanced Excel reports matching enhanced_db_to_video_monitor format."""
    
    def __init__(self, reports_dir):
        self.reports_dir = Path(reports_dir)
        self.csv_filename = "enhanced_video_processing_report.xlsx"
        self.session_start_time = datetime.now()
        
    def format_duration(self, seconds):
        """Format seconds to HH:MM:SS."""
        if not seconds or seconds == 0:
            return "00:00:00"
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        
    def create_enhanced_report(self, processed_files, session_stats=None):
        """Create enhanced Excel report with comprehensive data and formatting."""
        if not processed_files:
            return self.create_empty_report()
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.reports_dir / f"{self.csv_filename.replace('.xlsx', f'_{timestamp}.xlsx')}"
        
        try:
            # Prepare enhanced data
            data_for_excel = []
            for file_info in processed_files:
                if file_info.get('Status') == 'Success':
                    # Calculate video length and real time length
                    video_length_seconds = file_info.get('Images Count', 0) / FPS if file_info.get('Images Count') else 0
                    real_time_length_seconds = video_length_seconds * 3
                    
                    data_for_excel.append({
                        'db_filename': file_info.get('Database File', 'N/A'),
                        'video_filename': file_info.get('Video File', 'N/A'),
                        'task_description': file_info.get('Task Description', 'N/A'),
                        'video_length_seconds': round(video_length_seconds, 2),
                        'video_length_formatted': self.format_duration(video_length_seconds),
                        'real_time_length_seconds': round(real_time_length_seconds, 2),
                        'real_time_length_formatted': self.format_duration(real_time_length_seconds),
                        'db_start_time': 'N/A',  # Local version doesn't extract timestamps
                        'db_end_time': 'N/A',    # Local version doesn't extract timestamps
                        'db_duration': 'N/A',    # Local version doesn't extract timestamps
                        'file_size_mb': file_info.get('File Size (MB)', 'N/A'),
                        'images_count': file_info.get('Images Count', 0),
                        'processing_time': file_info.get('Processing Time', 'N/A'),
                        'created_date': file_info.get('Created Date', 'N/A'),
                        'video_local_path': 'Local File'  # Since this is local processing
                    })
            
            if not data_for_excel:
                return self.create_empty_report()
            
            # Create DataFrame
            df = pd.DataFrame(data_for_excel)
            
            # Calculate summary statistics
            total_videos = len(data_for_excel)
            total_video_time = sum(row['video_length_seconds'] for row in data_for_excel)
            total_real_time = sum(row['real_time_length_seconds'] for row in data_for_excel)
            total_images = sum(row['images_count'] for row in data_for_excel if isinstance(row['images_count'], (int, float)))
            
            # Create enhanced Excel file with multiple sheets
            with pd.ExcelWriter(report_path, engine='openpyxl') as writer:
                # Main data sheet
                df.to_excel(writer, sheet_name='Enhanced Video Report', index=False)
                
                # Summary sheet with enhanced statistics
                summary_data = {
                    'Metric': [
                        'Total Videos Processed',
                        'Total Video Length (HH:MM:SS)',
                        'Total Real Time Length (HH:MM:SS)',
                        'Total Images Processed',
                        'Average Video Length (HH:MM:SS)',
                        'Average Real Time Length (HH:MM:SS)',
                        'Average Images per Video',
                        'Session Start Time',
                        'Report Generated',
                        'Processing Location',
                        'Dataset Size Category'
                    ],
                    'Value': [
                        total_videos,
                        self.format_duration(total_video_time),
                        self.format_duration(total_real_time),
                        total_images,
                        self.format_duration(total_video_time / total_videos) if total_videos > 0 else "00:00:00",
                        self.format_duration(total_real_time / total_videos) if total_videos > 0 else "00:00:00",
                        round(total_images / total_videos, 1) if total_videos > 0 else 0,
                        self.session_start_time.strftime("%Y-%m-%d %H:%M:%S"),
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        'Local Processing',
                        "Large Dataset (100+)" if total_videos > 100 else "Standard Dataset"
                    ]
                }
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='Enhanced Summary', index=False)
                
                # Apply enhanced formatting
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
                        # Enhanced width calculation
                        if max_length > 50:  # For very long descriptions
                            adjusted_width = 60
                        elif max_length > 30:
                            adjusted_width = min(max_length + 2, 50)
                        else:
                            adjusted_width = max(max_length + 2, 12)
                        sheet.column_dimensions[column_letter].width = adjusted_width
            
            logger.info(f"Enhanced Excel report created: {report_path.name}")
            logger.info(f"Report includes {total_videos} videos with enhanced statistics")
            return report_path
            
        except Exception as e:
            logger.error(f"Error creating enhanced Excel report: {e}")
            return None
    
    def create_empty_report(self):
        """Create enhanced empty report when no data exists."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = self.reports_dir / f"enhanced_empty_report_{timestamp}.xlsx"
            
            # Create empty DataFrame with enhanced headers
            empty_data = pd.DataFrame(columns=[
                'db_filename', 'video_filename', 'task_description', 'video_length_seconds',
                'video_length_formatted', 'real_time_length_seconds', 'real_time_length_formatted',
                'db_start_time', 'db_end_time', 'db_duration', 'file_size_mb',
                'images_count', 'processing_time', 'created_date', 'video_local_path'
            ])
            
            with pd.ExcelWriter(report_path, engine='openpyxl') as writer:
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
            
            logger.info(f"Enhanced empty report created: {report_path.name}")
            return report_path
            
        except Exception as e:
            logger.error(f"Error creating enhanced empty report: {e}")
            return None
    
    # Legacy method for backward compatibility
    def create_report(self, processed_files):
        """Legacy method - calls enhanced report generator."""
        return self.create_enhanced_report(processed_files)

class LocalVideoMonitorGUI:
    """GUI for local video processing monitor."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Local Enhanced DB to Video Monitor")
        self.root.geometry("900x700")
        self.root.configure(bg='#f0f0f0')
        
        # Processing components
        self.directory_manager = None
        self.video_processor = VideoProcessor()
        self.report_generator = None
        
        self.processed_files = []
        self.processing_lock = threading.Lock()
        self.processing = False
        self.monitoring = False
        self.stop_processing = False
        
        # File system watcher
        self.observer = None
        self.event_handler = None
        
        self.setup_gui()
        self.setup_logging()
        
        logger.info("Local Video Monitor GUI initialized")
    
    def setup_logging(self):
        """Setup logging to display in GUI."""
        gui_handler = GUILogHandler(self.log_text)
        gui_handler.setLevel(logging.INFO)
        gui_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        gui_handler.setFormatter(gui_formatter)
        logger.addHandler(gui_handler)
    
    def setup_gui(self):
        """Setup the GUI layout."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(6, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Local Enhanced DB to Video Monitor", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Configuration section
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # DB files directory input
        ttk.Label(config_frame, text="DB Files Directory:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.db_dir_var = tk.StringVar()
        self.db_dir_entry = ttk.Entry(config_frame, textvariable=self.db_dir_var, width=50)
        self.db_dir_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        browse_btn = ttk.Button(config_frame, text="Browse", command=self.browse_db_directory)
        browse_btn.grid(row=0, column=2)
        
        # Directory info
        info_frame = ttk.LabelFrame(main_frame, text="Directory Structure", padding="10")
        info_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        info_frame.columnconfigure(1, weight=1)
        
        self.videos_dir_var = tk.StringVar(value="Not configured")
        self.reports_dir_var = tk.StringVar(value="Not configured")
        
        ttk.Label(info_frame, text="Videos will be saved to:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Label(info_frame, textvariable=self.videos_dir_var, foreground="blue").grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(info_frame, text="Reports will be saved to:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(5, 0))
        ttk.Label(info_frame, textvariable=self.reports_dir_var, foreground="blue").grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="Processing Progress", padding="10")
        progress_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        progress_frame.columnconfigure(0, weight=1)
        
        # Overall progress (files)
        ttk.Label(progress_frame, text="Overall Progress:").grid(row=0, column=0, sticky=tk.W)
        self.overall_progress_var = tk.DoubleVar()
        self.overall_progress_bar = ttk.Progressbar(progress_frame, variable=self.overall_progress_var, maximum=100)
        self.overall_progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.overall_progress_label_var = tk.StringVar(value="Ready")
        self.overall_progress_label = ttk.Label(progress_frame, textvariable=self.overall_progress_label_var, font=('Arial', 9))
        self.overall_progress_label.grid(row=2, column=0, pady=(0, 10))
        
        # Current file progress (batch processing)
        ttk.Label(progress_frame, text="Current File Progress:").grid(row=3, column=0, sticky=tk.W)
        self.file_progress_var = tk.DoubleVar()
        self.file_progress_bar = ttk.Progressbar(progress_frame, variable=self.file_progress_var, maximum=100)
        self.file_progress_bar.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.file_progress_label_var = tk.StringVar(value="")
        self.file_progress_label = ttk.Label(progress_frame, textvariable=self.file_progress_label_var, font=('Arial', 9))
        self.file_progress_label.grid(row=5, column=0)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=(0, 10))
        
        self.scan_btn = ttk.Button(button_frame, text="Scan & Process All", command=self.scan_and_process, state="disabled")
        self.scan_btn.grid(row=0, column=0, padx=(0, 10))
        
        self.stop_btn = ttk.Button(button_frame, text="Stop Processing", command=self.stop_processing_action, state="disabled")
        self.stop_btn.grid(row=0, column=1, padx=(0, 10))
        
        self.monitor_btn = ttk.Button(button_frame, text="Start Monitoring", command=self.toggle_monitoring, state="disabled")
        self.monitor_btn.grid(row=0, column=2, padx=(0, 10))
        
        self.report_btn = ttk.Button(button_frame, text="Generate Report", command=self.generate_report, state="disabled")
        self.report_btn.grid(row=0, column=3)
        
        # Log display
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="10")
        log_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, state='disabled')
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    def browse_db_directory(self):
        """Browse for DB files directory."""
        directory = filedialog.askdirectory(title="Select Directory Containing .db Files")
        if directory:
            self.db_dir_var.set(directory)
            self.setup_directories()
    
    def setup_directories(self):
        """Setup directory structure based on selected DB directory."""
        db_dir = self.db_dir_var.get().strip()
        if not db_dir or not os.path.exists(db_dir):
            messagebox.showerror("Error", "Please select a valid directory!")
            return
        
        try:
            self.directory_manager = LocalDirectoryManager(db_dir)
            self.report_generator = EnhancedReportGenerator(self.directory_manager.reports_dir)
            
            # Update UI
            self.videos_dir_var.set(str(self.directory_manager.videos_dir))
            self.reports_dir_var.set(str(self.directory_manager.reports_dir))
            
            # Enable buttons
            self.scan_btn.config(state="normal")
            self.monitor_btn.config(state="normal")
            self.report_btn.config(state="normal")
            
            logger.info(f"Directory structure configured for: {db_dir}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to setup directories: {e}")
            logger.error(f"Error setting up directories: {e}")
    
    def scan_and_process(self):
        """Scan for existing DB files and process them."""
        if not self.directory_manager:
            messagebox.showwarning("Warning", "Please select a DB files directory first!")
            return
        
        if self.processing:
            messagebox.showwarning("Warning", "Processing already in progress!")
            return
        
        # Start processing in separate thread
        self.processing = True
        self.stop_processing = False
        self.scan_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        
        thread = threading.Thread(target=self._scan_and_process_thread, daemon=True)
        thread.start()
    
    def _scan_and_process_thread(self):
        """Thread function for scanning and processing."""
        try:
            db_files = self.directory_manager.get_db_files()
            existing_videos = {v.stem: v for v in self.directory_manager.get_video_files()}
            
            logger.info(f"[SCAN] Found {len(db_files)} DB files, {len(existing_videos)} existing videos")
            
            files_to_process = []
            for db_file in db_files:
                video_name = db_file.stem
                if video_name not in existing_videos:
                    files_to_process.append(db_file)
                else:
                    logger.info(f"[SKIP] Video already exists: {video_name}.mp4")
            
            if files_to_process:
                logger.info(f"[PROCESS] Processing {len(files_to_process)} new DB files")
                
                total_files = len(files_to_process)
                for i, db_file in enumerate(files_to_process):
                    # Check if stop was requested
                    if self.stop_processing:
                        logger.info("[STOP] Processing stopped by user")
                        self.overall_progress_label_var.set("Processing stopped by user")
                        self.file_progress_label_var.set("")
                        break
                    
                    # Update overall progress
                    overall_progress = ((i / total_files) * 100)
                    self.overall_progress_var.set(overall_progress)
                    self.overall_progress_label_var.set(f"Processing file {i+1} of {total_files}: {db_file.name}")
                    
                    # Reset file progress
                    self.file_progress_var.set(0)
                    self.file_progress_label_var.set("Starting...")
                    
                    # Process file with file-level progress callback
                    def file_progress_callback(progress, current_image=None, total_images=None):
                        self.file_progress_var.set(progress)
                        # Also update overall progress to show partial progress within current file
                        combined_progress = overall_progress + (progress / total_files)
                        self.overall_progress_var.set(min(combined_progress, 100))
                        
                        # Update file progress label with batch info
                        if current_image and total_images:
                            self.file_progress_label_var.set(f"Processing images: {current_image}/{total_images} ({progress:.1f}%)")
                        else:
                            self.file_progress_label_var.set(f"Processing: {progress:.1f}%")
                    
                    self.process_single_file(db_file, progress_callback=file_progress_callback)
                
                self.overall_progress_var.set(100)
                self.overall_progress_label_var.set("Processing complete!")
                self.file_progress_var.set(100)
                self.file_progress_label_var.set("All files processed")
                
            else:
                logger.info("[SCAN] All DB files already have corresponding videos")
                self.progress_label_var.set("No new files to process")
            
            # Generate report
            if self.processed_files:
                self.generate_report()
            
        except Exception as e:
            logger.error(f"Error in scan and process: {e}")
            
        finally:
            self.processing = False
            self.stop_processing = False
            self.scan_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
    
    def stop_processing_action(self):
        """Stop the current processing operation."""
        if not self.processing:
            messagebox.showinfo("Info", "No processing is currently running!")
            return
        
        self.stop_processing = True
        logger.info("[STOP] Stop request received - will stop after current file")
        messagebox.showinfo("Stop Requested", "Processing will stop after the current file completes.")
    
    def process_single_file(self, db_path, progress_callback=None):
        """Process a single DB file using batch processing."""
        start_time = time.time()
        
        try:
            logger.info(f"[PROCESSING] {db_path.name}")
            
            # Get task description
            task_description = self.video_processor.get_task_description(db_path)
            
            # Create video using batch processing (no need to load all images into memory)
            video_path = self.directory_manager.videos_dir / f"{db_path.stem}.mp4"
            success = self.video_processor.create_video_from_db_batch(
                db_path, video_path, task_description, progress_callback
            )
            
            if not success:
                logger.warning(f"Failed to create video for {db_path.name}")
                return False
            
            # Get image count from database
            image_count = self.get_image_count_from_db(db_path)
            
            # Record processing info
            processing_time = time.time() - start_time
            file_info = {
                "Database File": db_path.name,
                "Video File": video_path.name if success else "Failed",
                "File Size (MB)": round(db_path.stat().st_size / (1024 * 1024), 2),
                "Images Count": image_count,
                "Processing Time": f"{processing_time:.2f}s",
                "Status": "Success" if success else "Failed",
                "Task Description": task_description[:100] + "..." if len(task_description) > 100 else task_description,
                "Created Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with self.processing_lock:
                self.processed_files.append(file_info)
            
            return success
            
        except Exception as e:
            logger.error(f"Error processing {db_path.name}: {e}")
            return False
    
    def get_image_count_from_db(self, db_path):
        """Get the count of images in database."""
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT COUNT(*) FROM {TABLE_IMAGES} WHERE {COLUMN_IMAGE} IS NOT NULL")
            count = cursor.fetchone()[0]
            conn.close()
            return count
            
        except Exception as e:
            logger.warning(f"Error getting image count from {db_path.name}: {e}")
            return 0
    
    def toggle_monitoring(self):
        """Toggle file monitoring on/off."""
        if not self.directory_manager:
            messagebox.showwarning("Warning", "Please select a DB files directory first!")
            return
        
        if self.monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()
    
    def start_monitoring(self):
        """Start monitoring for new DB files."""
        try:
            self.event_handler = DBFileHandler(self)
            self.observer = Observer()
            self.observer.schedule(
                self.event_handler,
                str(self.directory_manager.db_files_dir),
                recursive=False
            )
            self.observer.start()
            
            self.monitoring = True
            self.monitor_btn.config(text="Stop Monitoring")
            logger.info(f"[MONITOR] Started monitoring: {self.directory_manager.db_files_dir}")
            
        except Exception as e:
            logger.error(f"Error starting monitoring: {e}")
            messagebox.showerror("Error", f"Failed to start monitoring: {e}")
    
    def stop_monitoring(self):
        """Stop monitoring for new DB files."""
        try:
            if self.observer:
                self.observer.stop()
                self.observer.join()
                self.observer = None
            
            self.monitoring = False
            self.monitor_btn.config(text="Start Monitoring")
            logger.info("[MONITOR] Monitoring stopped")
            
        except Exception as e:
            logger.error(f"Error stopping monitoring: {e}")
    
    def generate_report(self):
        """Generate processing report."""
        if not self.report_generator:
            messagebox.showwarning("Warning", "Please setup directories first!")
            return
        
        if not self.processed_files:
            messagebox.showinfo("Info", "No processed files to report!")
            return
        
        try:
            report_path = self.report_generator.create_report(self.processed_files)
            if report_path:
                messagebox.showinfo("Success", f"Report generated: {report_path.name}")
                logger.info(f"[REPORT] Report generated: {report_path}")
            else:
                messagebox.showerror("Error", "Failed to generate report!")
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            messagebox.showerror("Error", f"Failed to generate report: {e}")

class DBFileHandler(FileSystemEventHandler):
    """Handle file system events for DB files."""
    
    def __init__(self, gui):
        self.gui = gui
        
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.db'):
            db_path = Path(event.src_path)
            logger.info(f"[NEW FILE] Detected: {db_path.name}")
            
            # Wait a moment for file to be fully written
            time.sleep(2)
            
            # Process the new file
            self.gui.progress_label_var.set(f"Processing new file: {db_path.name}")
            success = self.gui.process_single_file(db_path)
            
            if success:
                # Generate updated report
                self.gui.generate_report()
                
            self.gui.progress_label_var.set("Monitoring for new files...")

def main():
    """Main function to run the GUI application."""
    root = tk.Tk()
    app = LocalVideoMonitorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()