"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import threading

class FileCopierUI:
    def __init__(self, root):
        self.root = root
        self.root.title("File Copier Tool")
        self.root.geometry("600x500")
        
        # Variables
        self.source_dir = tk.StringVar()
        self.dest_dir = tk.StringVar()
        self.filelist_path = tk.StringVar()
        
        self.create_widgets()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="File Copier Tool", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Source directory
        ttk.Label(main_frame, text="Source Directory:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.source_dir, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 5))
        ttk.Button(main_frame, text="Browse", command=self.browse_source).grid(row=1, column=2, padx=(5, 0))
        
        # Destination directory
        ttk.Label(main_frame, text="Destination Directory:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.dest_dir, width=50).grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(5, 5))
        ttk.Button(main_frame, text="Browse", command=self.browse_dest).grid(row=2, column=2, padx=(5, 0))
        
        # File list
        ttk.Label(main_frame, text="File List (txt):").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.filelist_path, width=50).grid(row=3, column=1, sticky=(tk.W, tk.E), padx=(5, 5))
        ttk.Button(main_frame, text="Browse", command=self.browse_filelist).grid(row=3, column=2, padx=(5, 0))
        
        # Instructions
        instructions = ttk.LabelFrame(main_frame, text="Instructions", padding="10")
        instructions.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(20, 10))
        
        instruction_text = """1. Select the source directory containing files to copy
2. Select the destination directory where files will be copied
3. Select a text file containing filenames (one per line, without extensions)
4. Click 'Copy Files' to start the process

Example text file content:
document1
image_2023  
report_final"""
        
        ttk.Label(instructions, text=instruction_text, justify=tk.LEFT).pack()
        
        # Copy button
        self.copy_button = ttk.Button(main_frame, text="Copy Files", command=self.copy_files_threaded)
        self.copy_button.grid(row=5, column=0, columnspan=3, pady=(10, 10))
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Results text area
        self.results_frame = ttk.LabelFrame(main_frame, text="Results", padding="5")
        self.results_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        self.results_text = tk.Text(self.results_frame, height=12, width=70)
        scrollbar = ttk.Scrollbar(self.results_frame, orient=tk.VERTICAL, command=self.results_text.yview)
        self.results_text.configure(yscrollcommand=scrollbar.set)
        
        self.results_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(7, weight=1)
        self.results_frame.columnconfigure(0, weight=1)
        self.results_frame.rowconfigure(0, weight=1)
    
    def browse_source(self):
        folder = filedialog.askdirectory(title="Select Source Directory")
        if folder:
            self.source_dir.set(folder)
    
    def browse_dest(self):
        folder = filedialog.askdirectory(title="Select Destination Directory")
        if folder:
            self.dest_dir.set(folder)
    
    def browse_filelist(self):
        file = filedialog.askopenfilename(
            title="Select File List",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file:
            self.filelist_path.set(file)
    
    def log_message(self, message):
        """Add message to results text area"""
        self.results_text.insert(tk.END, message + "\n")
        self.results_text.see(tk.END)
        self.root.update_idletasks()
    
    def copy_files_threaded(self):
        """Run file copying in a separate thread to prevent UI freezing"""
        threading.Thread(target=self.copy_files, daemon=True).start()
    
    def copy_files(self):
        # Validate inputs
        if not all([self.source_dir.get(), self.dest_dir.get(), self.filelist_path.get()]):
            messagebox.showerror("Error", "Please fill in all fields")
            return
        
        if not os.path.exists(self.source_dir.get()):
            messagebox.showerror("Error", "Source directory does not exist")
            return
        
        if not os.path.exists(self.filelist_path.get()):
            messagebox.showerror("Error", "File list does not exist")
            return
        
        # Clear results and start progress
        self.results_text.delete(1.0, tk.END)
        self.progress.start()
        self.copy_button.config(state='disabled')
        
        try:
            # Create destination directory if it doesn't exist
            os.makedirs(self.dest_dir.get(), exist_ok=True)
            
            # Read the list of filenames
            with open(self.filelist_path.get(), 'r') as f:
                filenames = [line.strip() for line in f if line.strip()]
            
            copied_count = 0
            not_found_count = 0
            
            self.log_message(f"Looking for files in: {self.source_dir.get()}")
            self.log_message(f"Copying files to: {self.dest_dir.get()}")
            self.log_message(f"Processing {len(filenames)} filenames from list...\n")
            
            for filename_no_ext in filenames:
                # Find files with this name (any extension)
                source_path = Path(self.source_dir.get())
                matching_files = list(source_path.glob(f"{filename_no_ext}.*"))
                
                if matching_files:
                    for file_path in matching_files:
                        try:
                            dest_path = Path(self.dest_dir.get()) / file_path.name
                            shutil.copy2(str(file_path), str(dest_path))
                            self.log_message(f"✓ Copied: {file_path.name}")
                            copied_count += 1
                        except Exception as e:
                            self.log_message(f"✗ Error copying {file_path.name}: {e}")
                else:
                    self.log_message(f"✗ Not found: {filename_no_ext}.*")
                    not_found_count += 1
            
            self.log_message(f"\nSummary:")
            self.log_message(f"Files copied: {copied_count}")
            self.log_message(f"Files not found: {not_found_count}")
            
            if copied_count > 0:
                messagebox.showinfo("Complete", f"Successfully copied {copied_count} files!")
            else:
                messagebox.showwarning("Complete", "No files were copied.")
                
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")
            self.log_message(f"Error: {e}")
        
        finally:
            self.progress.stop()
            self.copy_button.config(state='normal')

def main():
    root = tk.Tk()
    app = FileCopierUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()