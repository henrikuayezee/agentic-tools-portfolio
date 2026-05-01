"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import time
import os
from datetime import datetime
from PIL import ImageGrab

# Local imports
from config import CREDENTIALS_FILE
try:
    from google_services import GoogleServices
    from video_utils import create_video_from_frames, cleanup_temp_folder
    SERVICES_AVAILABLE = True
except ImportError as e:
    print(f"Import Error: {e}")
    SERVICES_AVAILABLE = False

class TimeTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Project Time Tracker")
        self.root.geometry("500x650")
        self.root.resizable(False, False)
        
        # Check basic requirements
        if not os.path.exists(CREDENTIALS_FILE):
            messagebox.showerror("Configuration Error", f"Missing {CREDENTIALS_FILE}.\nPlease place it in the application folder.")
            # We continue to allow UI to load, but services won't work
        
        # State
        self.current_user_name = ""
        self.current_user_email = ""
        self.current_project = ""
        self.is_recording = False
        self.recording_start_time = None
        self.current_temp_dir = None
        self.upload_queue = queue.Queue()
        
        # Services
        self.google = None
        if SERVICES_AVAILABLE:
            try:
                self.google = GoogleServices()
            except Exception as e:
                print(f"Service Init Error: {e}")
        
        # UI Setup
        self.setup_styles()
        self.create_login_frame()
        self.create_tracker_frame()
        
        # Start background worker
        self.worker_thread = threading.Thread(target=self.background_worker, daemon=True)
        self.worker_thread.start()

        # Show Login initially
        self.show_login()

    def setup_styles(self):
        style = ttk.Style()
        style.configure("TLabel", font=("Segoe UI", 11))
        style.configure("TButton", font=("Segoe UI", 11), padding=8)
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 9), foreground="gray")
        style.configure("Timer.TLabel", font=("Courier New", 32, "bold"))

    def create_login_frame(self):
        self.login_frame = ttk.Frame(self.root, padding="30")
        
        ttk.Label(self.login_frame, text="Time Tracker Login", style="Title.TLabel").pack(pady=(0, 30))
        
        # Name
        ttk.Label(self.login_frame, text="Full Name:").pack(anchor="w")
        self.name_var = tk.StringVar()
        ttk.Entry(self.login_frame, textvariable=self.name_var, width=40).pack(pady=(5, 15))
        
        # Email
        ttk.Label(self.login_frame, text="Email Address:").pack(anchor="w")
        self.email_var = tk.StringVar()
        ttk.Entry(self.login_frame, textvariable=self.email_var, width=40).pack(pady=(5, 15))
        
        # Project
        ttk.Label(self.login_frame, text="Select Project:").pack(anchor="w")
        self.project_var = tk.StringVar()
        self.project_combo = ttk.Combobox(self.login_frame, textvariable=self.project_var, width=38, state="readonly")
        self.project_combo.pack(pady=(5, 10))
        
        # Refresh Projects Button
        ttk.Button(self.login_frame, text="Refresh Projects", command=self.load_projects).pack(anchor="e", pady=(0, 20))
        
        ttk.Button(self.login_frame, text="Continue", command=self.validate_and_login).pack(fill="x", pady=10)

        # Initial Load
        if self.google:
            self.root.after(100, self.load_projects)

    def load_projects(self):
        if not self.google:
            return
        try:
            projects = self.google.get_projects_from_master()
            if projects:
                self.project_combo['values'] = projects
                if not self.project_var.get():
                    self.project_combo.current(0)
            else:
                messagebox.showwarning("Connection", "Could not fetch projects. Check internet or Sheet configuration.")
        except Exception as e:
            print(f"Error loading projects: {e}")

    def create_tracker_frame(self):
        self.tracker_frame = ttk.Frame(self.root, padding="30")
        
        # Header info
        self.header_label = ttk.Label(self.tracker_frame, text="", style="Title.TLabel", justify="center")
        self.header_label.pack(pady=(0, 20))
        
        # Task ID
        ttk.Label(self.tracker_frame, text="Task ID:").pack(anchor="w")
        self.task_id_var = tk.StringVar()
        self.task_id_entry = ttk.Entry(self.tracker_frame, textvariable=self.task_id_var, width=40)
        self.task_id_entry.pack(pady=(5, 15))
        
        # Task Type
        ttk.Label(self.tracker_frame, text="Task Type:").pack(anchor="w")
        self.task_type_var = tk.StringVar()
        type_combo = ttk.Combobox(self.tracker_frame, textvariable=self.task_type_var, width=38, state="readonly")
        type_combo['values'] = ["Annotation", "Review", "QA", "Training", "Other"]
        type_combo.current(0)
        type_combo.pack(pady=(5, 25))
        
        # Timer Display
        self.timer_var = tk.StringVar(value="00:00:00")
        ttk.Label(self.tracker_frame, textvariable=self.timer_var, style="Timer.TLabel").pack(pady=20)
        
        # Controls
        self.start_btn = ttk.Button(self.tracker_frame, text="Start Recording", command=self.start_recording)
        self.start_btn.pack(fill="x", pady=5)
        
        self.end_btn = ttk.Button(self.tracker_frame, text="End Task", command=self.stop_recording, state="disabled")
        self.end_btn.pack(fill="x", pady=5)
        
        # Queue Info
        self.queue_label = ttk.Label(self.tracker_frame, text="Upload Queue: 0", font=("Segoe UI", 9))
        self.queue_label.pack(pady=(10, 0))
        
        # Divider
        ttk.Separator(self.tracker_frame, orient="horizontal").pack(fill="x", pady=20)
        
        # Exit Project
        ttk.Button(self.tracker_frame, text="Exit Project", command=self.exit_project).pack(fill="x")
        
        # Status Bar
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self.tracker_frame, textvariable=self.status_var, style="Status.TLabel", wraplength=400).pack(pady=(20, 0))

    def show_login(self):
        self.tracker_frame.pack_forget()
        self.login_frame.pack(fill="both", expand=True)

    def show_tracker(self):
        self.login_frame.pack_forget()
        self.tracker_frame.pack(fill="both", expand=True)
        self.header_label.config(text=f"{self.current_project}\n{self.current_user_name}")

    def validate_and_login(self):
        name = self.name_var.get().strip()
        email = self.email_var.get().strip()
        project = self.project_var.get()
        
        if len(name) < 2:
            messagebox.showerror("Validation", "Please enter a valid full name.")
            return
            
        if "@" not in email or "." not in email:
            messagebox.showerror("Validation", "Please enter a valid email address.")
            return
            
        if not project:
            messagebox.showerror("Validation", "Please select a project.")
            return
            
        self.current_user_name = name
        self.current_user_email = email
        self.current_project = project
        self.show_tracker()

    def exit_project(self):
        if self.is_recording:
            messagebox.showwarning("Warning", "Please stop the current task before exiting.")
            return
        self.show_login()

    def start_recording(self):
        if not self.task_id_var.get().strip():
            messagebox.showerror("Error", "Please enter a Task ID.")
            return
            
        self.is_recording = True
        self.recording_start_time = datetime.now()
        
        # Setup Temp Directory
        ts = int(time.time())
        self.current_temp_dir = os.path.join("temp_data", f"{ts}_{self.task_id_var.get()}")
        os.makedirs(self.current_temp_dir, exist_ok=True)
        
        # UI Updates
        self.start_btn.config(state="disabled")
        self.task_id_entry.config(state="disabled")
        self.end_btn.config(state="normal")
        self.status_var.set("Recording active...")
        
        # Threads
        threading.Thread(target=self.update_timer, daemon=True).start()
        threading.Thread(target=self.capture_loop, daemon=True).start()

    def stop_recording(self):
        self.is_recording = False
        end_time = datetime.now()
        
        # UI Updates
        self.start_btn.config(state="normal")
        self.task_id_entry.config(state="normal")
        self.end_btn.config(state="disabled")
        self.timer_var.set("00:00:00")
        
        task_id = self.task_id_var.get()
        
        # Prepare Job
        job_data = {
            "project": self.current_project,
            "user": self.current_user_name,
            "email": self.current_user_email,
            "task_id": task_id,
            "task_type": self.task_type_var.get(),
            "start_time": self.recording_start_time,
            "end_time": end_time,
            "temp_dir": self.current_temp_dir
        }
        
        self.upload_queue.put(job_data)
        self.queue_label.config(text=f"Upload Queue: {self.upload_queue.qsize()}")
        self.status_var.set(f"Queued Task {task_id}. You can start next task.")
        
        # Clear ID for next
        self.task_id_var.set("")

    def update_timer(self):
        while self.is_recording:
            elapsed = datetime.now() - self.recording_start_time
            seconds = int(elapsed.total_seconds())
            hours, remainder = divmod(seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            self.timer_var.set(f"{hours:02}:{minutes:02}:{seconds:02}")
            time.sleep(0.5)

    def capture_loop(self):
        frame_count = 0
        target_dir = self.current_temp_dir
        
        while self.is_recording:
            try:
                screenshot = ImageGrab.grab()
                # Optional: resize
                # screenshot.thumbnail((1920, 1080))
                
                filename = os.path.join(target_dir, f"frame_{frame_count:05d}.jpg")
                screenshot.save(filename, "JPEG", quality=60)
                frame_count += 1
                
                # Sleep to match approx 1 FPS
                time.sleep(1.0)
            except Exception as e:
                print(f"Capture warning: {e}")

    def background_worker(self):
        while True:
            try:
                data = self.upload_queue.get()
                self.queue_label.config(text=f"Upload Queue: {self.upload_queue.qsize() + 1}")
                
                task_id = data['task_id']
                temp_dir = data['temp_dir']
                
                # 1. Create Video
                self.status_var.set(f"Processing video for {task_id}...")
                video_filename = f"{task_id}.mp4"
                video_path = os.path.join(temp_dir, video_filename)
                
                success = create_video_from_frames(temp_dir, video_path)
                
                if success and self.google:
                    # 2. Upload
                    self.status_var.set(f"Uploading {task_id} to Drive...")
                    link = self.google.upload_video(
                        video_path, 
                        data['project'], 
                        data['user'], 
                        task_id
                    )
                    data['video_link'] = link
                    
                    # 3. Log
                    self.status_var.set(f"Logging {task_id} to Sheet...")
                    # Calculate duration string
                    dur = data['end_time'] - data['start_time']
                    data['duration'] = str(dur).split('.')[0] # Remove microseconds
                    
                    self.google.log_session(data['project'], data)
                    self.status_var.set(f"Completed {task_id}.")
                else:
                    self.status_var.set(f"Failed to process {task_id}")
                
                # 4. Cleanup
                cleanup_temp_folder(temp_dir)
                
                self.upload_queue.task_done()
                self.queue_label.config(text=f"Upload Queue: {self.upload_queue.qsize()}")
                
            except Exception as e:
                print(f"Worker Error: {e}")
                self.status_var.set(f"Background Error: {str(e)[:30]}...")

if __name__ == "__main__":
    if not os.path.exists("temp_data"):
        os.makedirs("temp_data")
        
    root = tk.Tk()
    app = TimeTrackerApp(root)
    root.mainloop()
