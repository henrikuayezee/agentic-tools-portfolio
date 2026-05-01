"""
Tool: New Fi Stats
Category: Data Processing
Description: A component of the New Fi Stats tool.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from tkcalendar import DateEntry
from datetime import date
import threading
import sys
import os

# Import the logic from our other script
# Ensure current directory is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import fi_stats_sheets

class FiStatsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Fi Stats Generator")
        self.root.geometry("500x450")
        
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Main Frame
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Fi Daily Stats Generator", font=("Helvetica", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Date Selection Frame
        date_frame = ttk.LabelFrame(main_frame, text="Select Date Range", padding="10")
        date_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Start Date
        ttk.Label(date_frame, text="Start Date:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.start_date = DateEntry(date_frame, width=12, background='darkblue',
                                    foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.start_date.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        # End Date
        ttk.Label(date_frame, text="End Date (Optional):").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.end_date = DateEntry(date_frame, width=12, background='darkblue',
                                  foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        # Clear the default value for end date to make it optional
        self.end_date.delete(0, "end")
        self.end_date.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        # Generate Button
        self.generate_btn = ttk.Button(main_frame, text="Generate Stats", command=self.start_generation)
        self.generate_btn.pack(pady=(0, 20), fill=tk.X)
        
        # Log Area
        ttk.Label(main_frame, text="Log Output:").pack(anchor="w")
        self.log_area = scrolledtext.ScrolledText(main_frame, height=10, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill=tk.BOTH, expand=True)
        
    def log(self, message):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')
        
    def start_generation(self):
        start = self.start_date.get()
        end = self.end_date.get()
        
        if not start:
            messagebox.showerror("Error", "Please select a start date.")
            return
            
        if not end:
            end = None
            
        self.generate_btn.config(state='disabled')
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        
        # Run in separate thread to keep GUI responsive
        thread = threading.Thread(target=self.run_process, args=(start, end))
        thread.start()
        
    def run_process(self, start, end):
        try:
            fi_stats_sheets.process_stats(start, end, log_callback=self.log)
            self.log("--------------------------------")
            self.log("Process Completed Successfully!")
            messagebox.showinfo("Success", "Stats generated successfully!")
        except Exception as e:
            self.log(f"CRITICAL ERROR: {e}")
            messagebox.showerror("Error", f"An error occurred:\n{e}")
        finally:
            self.root.after(0, lambda: self.generate_btn.config(state='normal'))

if __name__ == "__main__":
    root = tk.Tk()
    app = FiStatsApp(root)
    root.mainloop()
