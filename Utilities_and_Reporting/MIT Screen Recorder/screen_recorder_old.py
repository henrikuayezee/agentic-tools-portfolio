"""
Tool: MIT Screen Recorder
Category: Utilities and Reporting
Description: A component of the MIT Screen Recorder tool.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import threading
import time
import os
from datetime import datetime
from PIL import ImageGrab, Image
import io
import random
import pynput.mouse as mouse
import pynput.keyboard as keyboard


class ScreenRecorderApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Screen Recorder")
        self.root.geometry("700x500")
        self.root.resizable(False, False)
        
        # Configure modern color scheme
        self.colors = {
            'primary': '#2c3e50',
            'secondary': '#3498db', 
            'success': '#27ae60',
            'danger': '#e74c3c',
            'warning': '#f39c12',
            'light': '#ecf0f1',
            'dark': '#34495e',
            'background': '#ffffff',
            'text': '#2c3e50'
        }
        
        # Configure root window
        self.root.configure(bg=self.colors['background'])
        
        # Configure modern ttk styles
        self.setup_styles()
        
        # Application state
        self.current_user_id = None
        self.is_recording = False
        self.recording_thread = None
        self.mouse_listener = None
        self.keyboard_listener = None
        self.db_connection = None
        self.task_description = ""
        self.recording_start_time = None
        self.db_filename = ""
        
        # Event storage
        self.events_queue = []
        self.events_lock = threading.Lock()
        
        # Timer tracking
        self.timer_thread = None
        self.recording_duration = 0
        
        # Load valid usernames
        self.valid_usernames = self.load_usernames()
        
        # Create data folder if it doesn't exist
        if not os.path.exists("data"):
            os.makedirs("data")
        
        # Initialize UI
        self.setup_ui()
        
    def setup_styles(self):
        """Configure modern ttk styles"""
        style = ttk.Style()
        
        # Configure button styles
        style.configure('Primary.TButton',
                       background=self.colors['secondary'],
                       foreground='white',
                       borderwidth=0,
                       focuscolor='none',
                       padding=(20, 10))
        style.map('Primary.TButton',
                  background=[('active', '#2980b9'), ('pressed', '#2471a3')])
        
        style.configure('Success.TButton',
                       background=self.colors['success'],
                       foreground='white',
                       borderwidth=0,
                       focuscolor='none',
                       padding=(20, 10))
        style.map('Success.TButton',
                  background=[('active', '#229954'), ('pressed', '#1e8449')])
        
        style.configure('Danger.TButton',
                       background=self.colors['danger'],
                       foreground='white',
                       borderwidth=0,
                       focuscolor='none',
                       padding=(20, 10))
        style.map('Danger.TButton',
                  background=[('active', '#cb4335'), ('pressed', '#b03a2e')])
        
        # Configure label styles
        style.configure('Title.TLabel',
                       background=self.colors['background'],
                       foreground=self.colors['primary'],
                       font=('Segoe UI', 28, 'bold'))
        
        style.configure('Heading.TLabel',
                       background=self.colors['background'],
                       foreground=self.colors['text'],
                       font=('Segoe UI', 12, 'bold'))
        
        style.configure('Info.TLabel',
                       background=self.colors['background'],
                       foreground='#7f8c8d',
                       font=('Segoe UI', 9))
        
        style.configure('Timer.TLabel',
                       background=self.colors['background'],
                       foreground=self.colors['danger'],
                       font=('Consolas', 24, 'bold'))
        
        style.configure('Status.TLabel',
                       background=self.colors['background'],
                       foreground=self.colors['dark'],
                       font=('Segoe UI', 10))
        
        # Configure frame styles
        style.configure('TLabelFrame',
                       background=self.colors['background'],
                       borderwidth=1,
                       relief='solid')
        
        style.configure('TFrame',
                       background=self.colors['background'])
        
        # Configure entry styles  
        style.configure('Modern.TEntry',
                       borderwidth=1,
                       relief='solid',
                       padding=(10, 8),
                       font=('Segoe UI', 11))
        
    def setup_ui(self):
        # Configure grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
        # Main container with gradient-like background
        main_frame = ttk.Frame(self.root, padding="30")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.configure(style='TFrame')
        
        # Header section with logo area
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 40))
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Aya Logo placeholder (you can add an actual image later)
        logo_frame = ttk.Frame(header_frame, width=60, height=60)
        logo_frame.grid(row=0, column=0, padx=(0, 15), sticky=tk.W)
        logo_frame.grid_propagate(False)
        logo_frame.configure(relief='solid', borderwidth=1)
        
        logo_text = ttk.Label(logo_frame, text="Aya", font=('Segoe UI', 16, 'bold'),
                             foreground=self.colors['secondary'])
        logo_text.place(relx=0.5, rely=0.5, anchor='center')
        
        # Title and subtitle
        title_container = ttk.Frame(header_frame)
        title_container.grid(row=0, column=1, sticky=(tk.W, tk.E))
        
        title_label = ttk.Label(title_container, text="Screen Recorder", 
                               style='Title.TLabel')
        title_label.grid(row=0, column=0, sticky=tk.W)
        
        # Login frame with modern card style
        self.login_frame = ttk.LabelFrame(main_frame, text="🔐 Authentication", padding="25")
        self.login_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 30))
        self.login_frame.grid_columnconfigure(0, weight=1)
        
        # Username section
        username_label = ttk.Label(self.login_frame, text="Username", style='Heading.TLabel')
        username_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(self.login_frame, textvariable=self.username_var, 
                                       width=40, style='Modern.TEntry')
        self.username_entry.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        
        # Instruction with icon
        instruction_label = ttk.Label(self.login_frame, text="🔢 Enter your assigned 12-digit username", 
                                     style='Info.TLabel')
        instruction_label.grid(row=2, column=0, sticky=tk.W, pady=(0, 20))
        
        # Login button with modern style
        button_frame = ttk.Frame(self.login_frame)
        button_frame.grid(row=3, column=0, pady=(10, 0))
        
        self.login_button = ttk.Button(button_frame, text="🚀 Sign In", command=self.login,
                                      style='Primary.TButton')
        self.login_button.grid(row=0, column=0)
        
        # Recording frame (initially hidden)
        self.recording_frame = ttk.LabelFrame(main_frame, text="🎥 Recording Studio", 
                                            padding="25")
        self.recording_frame.grid_columnconfigure(0, weight=1)
        
        # Task description section
        task_label = ttk.Label(self.recording_frame, text="Task Description", style='Heading.TLabel')
        task_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        
        self.task_var = tk.StringVar()
        self.task_entry = ttk.Entry(self.recording_frame, textvariable=self.task_var, 
                                   style='Modern.TEntry')
        self.task_entry.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        
        task_hint = ttk.Label(self.recording_frame, text="📝 Enter assigned tasks instruction",
                             style='Info.TLabel')
        task_hint.grid(row=2, column=0, sticky=tk.W, pady=(0, 25))
        
        # Recording status and timer section
        status_frame = ttk.Frame(self.recording_frame)
        status_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 20))
        status_frame.grid_columnconfigure(1, weight=1)
        
        # Timer with modern styling
        self.timer_var = tk.StringVar(value="00:00:00")
        timer_container = ttk.Frame(status_frame)
        timer_container.grid(row=0, column=0, sticky=tk.W)
        
        timer_icon = ttk.Label(timer_container, text="⏱️", font=('Segoe UI', 20))
        timer_icon.grid(row=0, column=0, padx=(0, 10))
        
        self.timer_label = ttk.Label(timer_container, textvariable=self.timer_var, 
                                    style='Timer.TLabel')
        self.timer_label.grid(row=0, column=1)
        
        # Status indicator
        self.status_var = tk.StringVar(value="Ready to record")
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var, 
                                     style='Status.TLabel')
        self.status_label.grid(row=0, column=1, sticky=tk.E)
        
        # Recording controls with modern buttons
        controls_frame = ttk.Frame(self.recording_frame)
        controls_frame.grid(row=4, column=0, pady=(20, 0))
        
        self.start_button = ttk.Button(controls_frame, text="🎬 Start Recording", 
                                      command=self.start_recording, style='Success.TButton')
        self.start_button.grid(row=0, column=0, padx=(0, 15))
        
        self.stop_button = ttk.Button(controls_frame, text="⏹️ Stop Recording", 
                                     command=self.stop_recording, state="disabled",
                                     style='Danger.TButton')
        self.stop_button.grid(row=0, column=1)
        
        # Bind Enter key to login
        self.username_entry.bind("<Return>", lambda e: self.login())
        
    def load_usernames(self):
        """Load valid 12-digit usernames from username.txt file"""
        valid_usernames = set()
        try:
            with open("username.txt", "r") as file:
                for line in file:
                    # Extract the 12-digit number from each line
                    username = line.strip()
                    if username.isdigit() and len(username) == 12:
                        valid_usernames.add(username)
        except FileNotFoundError:
            self.show_error_message("Configuration Error", "username.txt file not found!")
        except Exception as e:
            self.show_error_message("Configuration Error", f"Error reading username.txt: {str(e)}")
        
        return valid_usernames
    
    def login(self):
        username = self.username_var.get().strip()
        if not username:
            self.show_error_message("Authentication Error", "Please enter a username")
            return
        
        # Validate username format (must be 12 digits)
        if not username.isdigit() or len(username) != 12:
            self.show_error_message("Invalid Format", "Username must be exactly 12 digits")
            return
        
        # Check if username exists in the valid usernames list
        if username not in self.valid_usernames:
            self.show_error_message("Authentication Failed", "Username not found in authorized list")
            return
        
        # Use the entered username as the user ID
        self.current_user_id = username
        
        # Hide login frame and show recording frame
        self.login_frame.grid_remove()
        self.recording_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Show modern success message
        self.show_success_message("Login Successful", f"Welcome! ✅\nUser ID: {self.current_user_id}")
        
        # Update status
        self.status_var.set("✅ Authenticated - Ready to record")
    
    def show_success_message(self, title, message):
        """Show a modern success message"""
        messagebox.showinfo(title, message)
    
    def show_error_message(self, title, message):
        """Show a modern error message"""
        messagebox.showerror(title, f"❌ {message}")
    
    def show_warning_message(self, title, message):
        """Show a modern warning message"""
        messagebox.showwarning(title, f"⚠️ {message}")
    
    def start_timer(self):
        """Start the recording timer"""
        def update_timer():
            if self.is_recording:
                self.recording_duration += 1
                hours = self.recording_duration // 3600
                minutes = (self.recording_duration % 3600) // 60
                seconds = self.recording_duration % 60
                time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                self.timer_var.set(time_str)
                # Schedule next update in 1 second
                self.timer_thread = self.root.after(1000, update_timer)
        
        update_timer()
    
    def stop_timer(self):
        """Stop the recording timer"""
        if self.timer_thread:
            self.root.after_cancel(self.timer_thread)
            self.timer_thread = None
    
    def create_database(self):
        """Create database with the required schema"""
        timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
        self.db_filename = f"{self.current_user_id}_{timestamp}.db"
        
        # Create user folder in data directory
        user_folder = os.path.join("data", self.current_user_id)
        if not os.path.exists(user_folder):
            os.makedirs(user_folder)
        
        db_path = os.path.join(user_folder, self.db_filename)
        
        self.db_connection = sqlite3.connect(db_path, check_same_thread=False)
        cursor = self.db_connection.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE system_info (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE task_info (
                task_id INTEGER PRIMARY KEY,
                db_filename TEXT NOT NULL,
                task_description TEXT,
                start_time TEXT,
                user_id TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE image_data (
                timestamp TEXT PRIMARY KEY,
                user_id TEXT,
                screenshot BLOB
            )
        """)
        
        cursor.execute("""
            CREATE TABLE text_events (
                timestamp TEXT PRIMARY KEY,
                user_id TEXT,
                event TEXT
            )
        """)
        
        # Insert system info
        cursor.execute("INSERT INTO system_info (key, value) VALUES (?, ?)", 
                      ("version", "v2.1"))
        
        # Insert task info
        cursor.execute("""
            INSERT INTO task_info (db_filename, task_description, start_time, user_id) 
            VALUES (?, ?, ?, ?)
        """, (self.db_filename, self.task_description, self.recording_start_time, self.current_user_id))
        
        self.db_connection.commit()
    
    def start_recording(self):
        task_desc = self.task_var.get().strip()
        if not task_desc:
            self.show_error_message("Missing Information", "Please enter a task description")
            return
        
        self.task_description = task_desc
        self.recording_start_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        self.is_recording = True
        
        # Create database
        self.create_database()
        
        # Update UI
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.task_entry.config(state="disabled")
        self.status_var.set("🔴 Recording... Taking screenshots every second")
        
        # Reset and start timer
        self.recording_duration = 0
        self.start_timer()
        
        # Start recording thread
        self.recording_thread = threading.Thread(target=self.recording_loop, daemon=True)
        self.recording_thread.start()
        
        # Start event listeners
        self.start_event_listeners()
    
    def stop_recording(self):
        self.is_recording = False
        
        # Stop timer
        self.stop_timer()
        
        # Stop event listeners
        self.stop_event_listeners()
        
        # Wait for recording thread to finish
        if self.recording_thread and self.recording_thread.is_alive():
            self.recording_thread.join(timeout=2)
        
        # Save any remaining events
        self.save_events_to_db()
        
        # Close database
        if self.db_connection:
            self.db_connection.close()
            self.db_connection = None
        
        # Update UI
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.task_entry.config(state="normal")
        self.timer_var.set("00:00:00")
        self.status_var.set(f"💾 Recording saved to data/{self.current_user_id}/{self.db_filename}")
        
        # Clear task description field for next recording
        self.task_var.set("")
        
        self.show_success_message("Recording Complete", 
                                f"📁 Recording saved successfully!\n\nLocation: data/{self.current_user_id}/{self.db_filename}")
    
    def recording_loop(self):
        """Main recording loop - takes screenshots every second"""
        while self.is_recording:
            try:
                # Take screenshot
                screenshot = ImageGrab.grab()
                
                # Convert to JPEG format
                img_buffer = io.BytesIO()
                screenshot.save(img_buffer, format='JPEG', quality=85)
                img_data = img_buffer.getvalue()
                
                # Generate timestamp
                timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
                
                # Save to database
                if self.db_connection:
                    cursor = self.db_connection.cursor()
                    cursor.execute("""
                        INSERT INTO image_data (timestamp, user_id, screenshot) 
                        VALUES (?, ?, ?)
                    """, (timestamp, self.current_user_id, img_data))
                    self.db_connection.commit()
                
                # Wait for next second
                time.sleep(1)
                
            except Exception as e:
                print(f"Error in recording loop: {e}")
                break
    
    def start_event_listeners(self):
        """Start mouse and keyboard event listeners"""
        self.mouse_listener = mouse.Listener(on_click=self.on_mouse_click)
        self.keyboard_listener = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        )
        
        self.mouse_listener.start()
        self.keyboard_listener.start()
    
    def stop_event_listeners(self):
        """Stop event listeners"""
        if self.mouse_listener:
            self.mouse_listener.stop()
            self.mouse_listener = None
        
        if self.keyboard_listener:
            self.keyboard_listener.stop()
            self.keyboard_listener = None
    
    def on_mouse_click(self, x, y, button, pressed):
        """Handle mouse click events"""
        if pressed and self.is_recording:
            timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
            event = f"click({x},{y})"
            
            with self.events_lock:
                self.events_queue.append((timestamp, event))
    
    def on_key_press(self, key):
        """Handle key press events"""
        if self.is_recording:
            timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
            try:
                key_str = key.char if hasattr(key, 'char') and key.char else str(key).replace('Key.', '')
                event = f"key_press({key_str})"
            except:
                event = f"key_press({str(key).replace('Key.', '')})"
            
            with self.events_lock:
                self.events_queue.append((timestamp, event))
    
    def on_key_release(self, key):
        """Handle key release events"""
        if self.is_recording:
            timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
            try:
                key_str = key.char if hasattr(key, 'char') and key.char else str(key).replace('Key.', '')
                event = f"key_release({key_str})"
            except:
                event = f"key_release({str(key).replace('Key.', '')})"
            
            with self.events_lock:
                self.events_queue.append((timestamp, event))
    
    def save_events_to_db(self):
        """Save accumulated events to database"""
        if not self.db_connection:
            return
        
        with self.events_lock:
            if self.events_queue:
                cursor = self.db_connection.cursor()
                for timestamp, event in self.events_queue:
                    cursor.execute("""
                        INSERT INTO text_events (timestamp, user_id, event) 
                        VALUES (?, ?, ?)
                    """, (timestamp, self.current_user_id, event))
                
                self.db_connection.commit()
                self.events_queue.clear()
    
    def run(self):
        # Periodically save events during recording
        def save_events_periodically():
            if self.is_recording:
                self.save_events_to_db()
            self.root.after(5000, save_events_periodically)  # Save every 5 seconds
        
        self.root.after(5000, save_events_periodically)
        self.root.mainloop()


if __name__ == "__main__":
    app = ScreenRecorderApp()
    app.run()