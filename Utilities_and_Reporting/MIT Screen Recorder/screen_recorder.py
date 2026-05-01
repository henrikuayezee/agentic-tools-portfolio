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
import pynput.mouse as mouse
import pynput.keyboard as keyboard


class ScreenRecorderApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Screen Recorder")
        self.root.geometry("600x600")
        self.root.resizable(True, True)
        self.root.minsize(600, 500)
        self.root.configure(bg='white')
        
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
        
        # Create data folder if it doesn't exist
        if not os.path.exists("data"):
            os.makedirs("data")
        
        # Load valid usernames and setup UI
        self.valid_usernames = self.load_usernames()
        self.setup_ui()
        
    def load_usernames(self):
        """Load valid 12-digit usernames from username.txt file"""
        valid_usernames = set()
        
        # Create sample username.txt if it doesn't exist
        if not os.path.exists("username.txt"):
            try:
                with open("username.txt", "w") as file:
                    sample_usernames = [
                        "123456789012", "987654321098", "555666777888",
                        "111222333444", "999888777666"
                    ]
                    for username in sample_usernames:
                        file.write(username + "\n")
                print("Created sample username.txt file")
            except Exception as e:
                print(f"Error creating username.txt: {e}")
                return set()
        
        try:
            with open("username.txt", "r") as file:
                for line in file:
                    username = line.strip()
                    if username.isdigit() and len(username) == 12:
                        valid_usernames.add(username)
            print(f"Loaded {len(valid_usernames)} valid usernames")
        except Exception as e:
            print(f"Error reading username.txt: {e}")
        
        return valid_usernames
    
    def setup_ui(self):
        # Login frame
        self.login_frame = tk.Frame(self.root, bg='white')
        self.login_frame.pack(fill='both', expand=True, padx=50, pady=50)
        
        # Title
        title_label = tk.Label(self.login_frame, text="Screen Recorder", 
                              font=('Arial', 24, 'bold'), bg='white')
        title_label.pack(pady=(0, 30))
        
        # Username input
        tk.Label(self.login_frame, text="Enter Username:", 
                font=('Arial', 12), bg='white').pack(pady=(0, 10))
        
        self.username_var = tk.StringVar()
        username_entry = tk.Entry(self.login_frame, textvariable=self.username_var,
                                 font=('Arial', 12), width=20, justify='center')
        username_entry.pack(pady=(0, 20))
        username_entry.bind("<Return>", lambda e: self.login())
        
        # Login button
        login_btn = tk.Button(self.login_frame, text="Login", 
                             command=self.login, font=('Arial', 12),
                             bg='#4CAF50', fg='white', padx=30)
        login_btn.pack()
        
        # Recording frame (hidden initially) - now with scrollable canvas
        self.recording_canvas = tk.Canvas(self.root, bg='white')
        self.recording_scrollbar = tk.Scrollbar(self.root, orient="vertical", command=self.recording_canvas.yview)
        self.recording_frame = tk.Frame(self.recording_canvas, bg='white')
        
        self.recording_frame.bind(
            "<Configure>",
            lambda e: self.recording_canvas.configure(scrollregion=self.recording_canvas.bbox("all"))
        )
        
        self.recording_canvas.create_window((0, 0), window=self.recording_frame, anchor="nw")
        self.recording_canvas.configure(yscrollcommand=self.recording_scrollbar.set)
        
        # Title
        title_label = tk.Label(self.recording_frame, text="Screen Recorder", 
                              font=('Arial', 24, 'bold'), bg='white')
        title_label.pack(pady=(30, 40))
        
        # Task description
        tk.Label(self.recording_frame, text="Task Description:", 
                font=('Arial', 12), bg='white').pack()
        
        # Create a frame for the text widget with scrollbar
        text_frame = tk.Frame(self.recording_frame, bg='white')
        text_frame.pack(pady=10)
        
        self.task_entry = tk.Text(text_frame, font=('Arial', 12), width=60, height=3, 
                                 wrap=tk.WORD, relief='sunken', bd=2)
        self.task_entry.pack(side='left')
        
        # Add scrollbar for the text widget
        scrollbar = tk.Scrollbar(text_frame, orient='vertical', command=self.task_entry.yview)
        scrollbar.pack(side='right', fill='y')
        self.task_entry.config(yscrollcommand=scrollbar.set)
        
        # Timer
        self.timer_var = tk.StringVar(value="00:00:00")
        timer_label = tk.Label(self.recording_frame, textvariable=self.timer_var,
                              font=('Arial', 24, 'bold'), fg='red', bg='white')
        timer_label.pack(pady=20)
        
        # Buttons frame
        buttons_frame = tk.Frame(self.recording_frame, bg='white')
        buttons_frame.pack(pady=10)
        
        self.start_btn = tk.Button(buttons_frame, text="Start Recording",
                                  command=self.start_recording,
                                  font=('Arial', 12), bg='#4CAF50', fg='white',
                                  padx=20, pady=5)
        self.start_btn.pack(side='left', padx=10)
        
        self.stop_btn = tk.Button(buttons_frame, text="Stop Recording",
                                 command=self.stop_recording, state='disabled',
                                 font=('Arial', 12), bg='#f44336', fg='white',
                                 padx=20, pady=5)
        self.stop_btn.pack(side='left', padx=10)
        
        # Status label
        self.status_var = tk.StringVar(value="Ready to record")
        status_label = tk.Label(self.recording_frame, textvariable=self.status_var,
                               font=('Arial', 12), bg='white')
        status_label.pack(pady=(40, 10))
        
        # Sign out button
        signout_btn = tk.Button(self.recording_frame, text="Sign Out",
                               command=self.sign_out, font=('Arial', 12),
                               bg='#FF9800', fg='white', padx=25, pady=8)
        signout_btn.pack(pady=15)
        
    def login(self):
        username = self.username_var.get().strip()
        
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            return
        
        if not username.isdigit() or len(username) != 12:
            messagebox.showerror("Error", "Username must be exactly 12 digits")
            return
        
        if username not in self.valid_usernames:
            messagebox.showerror("Error", "Username not found")
            return
        
        self.current_user_id = username
        self.login_frame.pack_forget()
        self.recording_canvas.pack(side="left", fill="both", expand=True)
        self.recording_scrollbar.pack(side="right", fill="y")
        self.status_var.set(f"Welcome {username} - Ready to record")
    
    def sign_out(self):
        """Sign out current user and return to login screen"""
        # Stop recording if in progress
        if self.is_recording:
            self.stop_recording()
        
        # Reset user state
        self.current_user_id = None
        self.task_description = ""
        self.recording_start_time = None
        self.recording_duration = 0
        
        # Clear UI elements
        self.username_var.set("")
        self.task_entry.delete("1.0", tk.END)
        self.timer_var.set("00:00:00")
        
        # Reset button states
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.task_entry.config(state='normal')
        
        # Switch back to login frame
        self.recording_canvas.pack_forget()
        self.recording_scrollbar.pack_forget()
        self.login_frame.pack(fill='both', expand=True, padx=50, pady=50)
        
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
        
        cursor.execute("INSERT INTO system_info (key, value) VALUES (?, ?)", 
                      ("version", "v2.1"))
        
        cursor.execute("""
            INSERT INTO task_info (db_filename, task_description, start_time, user_id) 
            VALUES (?, ?, ?, ?)
        """, (self.db_filename, self.task_description, self.recording_start_time, self.current_user_id))
        
        self.db_connection.commit()
    
    def start_recording(self):
        task_desc = self.task_entry.get("1.0", tk.END).strip()
        if not task_desc:
            messagebox.showerror("Error", "Please enter a task description")
            return
        
        self.task_description = task_desc
        self.recording_start_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        self.is_recording = True
        
        self.create_database()
        
        # Update UI
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.task_entry.config(state='disabled')
        self.status_var.set("Recording in progress...")
        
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
        
        self.stop_timer()
        self.stop_event_listeners()
        
        if self.recording_thread and self.recording_thread.is_alive():
            self.recording_thread.join(timeout=2)
        
        self.save_events_to_db()
        
        if self.db_connection:
            self.db_connection.close()
            self.db_connection = None
        
        # Update UI
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.task_entry.config(state='normal')
        self.timer_var.set("00:00:00")
        self.status_var.set(f"Recording saved - {self.db_filename}")
        self.task_entry.delete("1.0", tk.END)
        
        messagebox.showinfo("Success", "Recording saved successfully!")
    
    def recording_loop(self):
        """Main recording loop - takes screenshots every second"""
        while self.is_recording:
            try:
                screenshot = ImageGrab.grab()
                img_buffer = io.BytesIO()
                screenshot.save(img_buffer, format='JPEG', quality=85)
                img_data = img_buffer.getvalue()
                
                timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
                
                if self.db_connection:
                    cursor = self.db_connection.cursor()
                    cursor.execute("""
                        INSERT INTO image_data (timestamp, user_id, screenshot) 
                        VALUES (?, ?, ?)
                    """, (timestamp, self.current_user_id, img_data))
                    self.db_connection.commit()
                
                time.sleep(1)
                
            except Exception as e:
                print(f"Error in recording loop: {e}")
                break
    
    def start_event_listeners(self):
        """Start mouse and keyboard event listeners"""
        try:
            self.mouse_listener = mouse.Listener(on_click=self.on_mouse_click)
            self.keyboard_listener = keyboard.Listener(
                on_press=self.on_key_press,
                on_release=self.on_key_release
            )
            
            self.mouse_listener.start()
            self.keyboard_listener.start()
            print("Event listeners started successfully")
        except Exception as e:
            print(f"Warning: Could not start event listeners: {e}")
            print("Recording will continue without mouse/keyboard event capture")
    
    def stop_event_listeners(self):
        """Stop event listeners"""
        try:
            if self.mouse_listener:
                self.mouse_listener.stop()
                self.mouse_listener = None
            
            if self.keyboard_listener:
                self.keyboard_listener.stop()
                self.keyboard_listener = None
            print("Event listeners stopped successfully")
        except Exception as e:
            print(f"Warning: Error stopping event listeners: {e}")
            # Force reset listeners to None to prevent further issues
            self.mouse_listener = None
            self.keyboard_listener = None
    
    def on_mouse_click(self, x, y, button, pressed):
        """Handle mouse click events"""
        try:
            if pressed and self.is_recording:
                timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
                event = f"click({x},{y})"
                
                with self.events_lock:
                    self.events_queue.append((timestamp, event))
        except Exception as e:
            print(f"Error in mouse click handler: {e}")
            pass
    
    def on_key_press(self, key):
        """Handle key press events"""
        try:
            if self.is_recording:
                timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
                try:
                    key_str = key.char if hasattr(key, 'char') and key.char else str(key).replace('Key.', '')
                    event = f"key_press({key_str})"
                except:
                    event = f"key_press({str(key).replace('Key.', '')})"
                
                with self.events_lock:
                    self.events_queue.append((timestamp, event))
        except Exception as e:
            print(f"Error in key press handler: {e}")
            pass
    
    def on_key_release(self, key):
        """Handle key release events"""
        try:
            if self.is_recording:
                timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")[:-3]
                try:
                    key_str = key.char if hasattr(key, 'char') and key.char else str(key).replace('Key.', '')
                    event = f"key_release({key_str})"
                except:
                    event = f"key_release({str(key).replace('Key.', '')})"
                
                with self.events_lock:
                    self.events_queue.append((timestamp, event))
        except Exception as e:
            print(f"Error in key release handler: {e}")
            pass
    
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
            self.root.after(5000, save_events_periodically)
        
        self.root.after(5000, save_events_periodically)
        self.root.mainloop()


if __name__ == "__main__":
    app = ScreenRecorderApp()
    app.run()