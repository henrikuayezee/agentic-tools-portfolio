"""
Tool: Spreadsheet Tool
Category: Data Processing
Description: A component of the Spreadsheet Tool tool.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import os
import threading
import time
from datetime import datetime

class AnnotatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Annotation Tool")
        self.root.geometry("1400x700")

        # State
        self.csv_path = None
        self.user_email = None
        self.df = None
        self.filtered_df = None
        self.auto_save_enabled = True
        self.last_modified_time = None

        # Auto-save interval (30 seconds)
        self.auto_save_interval = 30

        # Create UI
        self.create_login_screen()

    def create_login_screen(self):
        """Create the login screen"""
        # Clear existing widgets
        for widget in self.root.winfo_children():
            widget.destroy()

        frame = tk.Frame(self.root)
        frame.pack(expand=True)

        tk.Label(frame, text="Annotation Tool", font=("Arial", 24, "bold")).pack(pady=20)

        tk.Label(frame, text="Enter your email:", font=("Arial", 12)).pack(pady=10)
        self.email_entry = tk.Entry(frame, width=40, font=("Arial", 11))
        self.email_entry.pack(pady=5)
        self.email_entry.focus()

        tk.Button(frame, text="Select CSV File & Login",
                 command=self.login,
                 font=("Arial", 11),
                 bg="#4CAF50", fg="white",
                 padx=20, pady=10).pack(pady=20)

        # Bind Enter key to login
        self.email_entry.bind('<Return>', lambda e: self.login())

    def login(self):
        """Handle login and CSV selection"""
        email = self.email_entry.get().strip()

        if not email:
            messagebox.showerror("Error", "Please enter your email address")
            return

        # Select CSV file
        csv_path = filedialog.askopenfilename(
            title="Select CSV file",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialdir=os.path.dirname(os.path.abspath(__file__))
        )

        if not csv_path:
            return

        self.csv_path = csv_path
        self.user_email = email

        # Load data
        try:
            self.load_data()
            self.create_main_screen()
            self.start_auto_save()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV: {str(e)}")

    def load_data(self):
        """Load CSV and filter by user email"""
        try:
            # Track file modification time
            self.last_modified_time = os.path.getmtime(self.csv_path)

            # Load CSV
            self.df = pd.read_csv(self.csv_path)

            # Filter rows assigned to this user
            self.filtered_df = self.df[self.df['Assignee'] == self.user_email].copy()

            if len(self.filtered_df) == 0:
                messagebox.showwarning("No Data",
                    f"No rows assigned to {self.user_email}")

        except Exception as e:
            raise Exception(f"Error loading CSV: {str(e)}")

    def create_main_screen(self):
        """Create the main data editing screen"""
        # Clear existing widgets
        for widget in self.root.winfo_children():
            widget.destroy()

        # Top bar
        top_frame = tk.Frame(self.root, bg="#2196F3", height=50)
        top_frame.pack(fill=tk.X)
        top_frame.pack_propagate(False)

        tk.Label(top_frame, text=f"Logged in as: {self.user_email}",
                bg="#2196F3", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=20, pady=10)

        tk.Label(top_frame, text=f"Rows: {len(self.filtered_df)}",
                bg="#2196F3", fg="white", font=("Arial", 11)).pack(side=tk.LEFT, padx=20)

        self.save_status_label = tk.Label(top_frame, text="● Auto-save enabled",
                                         bg="#2196F3", fg="#90EE90", font=("Arial", 10))
        self.save_status_label.pack(side=tk.RIGHT, padx=20)

        tk.Button(top_frame, text="Save Now", command=self.manual_save,
                 bg="white", font=("Arial", 9)).pack(side=tk.RIGHT, padx=5)

        tk.Button(top_frame, text="Logout", command=self.logout,
                 bg="white", font=("Arial", 9)).pack(side=tk.RIGHT, padx=5)

        # Create frame for treeview and scrollbars
        tree_frame = tk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Scrollbars
        vsb = tk.Scrollbar(tree_frame, orient="vertical")
        hsb = tk.Scrollbar(tree_frame, orient="horizontal")

        # Treeview
        self.tree = ttk.Treeview(tree_frame,
                                 yscrollcommand=vsb.set,
                                 xscrollcommand=hsb.set,
                                 show='tree headings')

        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)

        # Grid layout
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')

        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Configure columns
        columns = list(self.filtered_df.columns)
        self.tree['columns'] = columns

        # Format column 0 (row index)
        self.tree.column('#0', width=50, anchor='center')
        self.tree.heading('#0', text='#')

        # Configure data columns
        for col in columns:
            self.tree.column(col, width=150, anchor='w')
            self.tree.heading(col, text=col, anchor='w')

        # Insert data
        self.populate_tree()

        # Double-click to edit
        self.tree.bind('<Double-1>', self.on_double_click)

    def populate_tree(self):
        """Populate treeview with filtered data"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Insert rows
        for idx, row in self.filtered_df.iterrows():
            values = [str(row[col]) if pd.notna(row[col]) else "" for col in self.filtered_df.columns]
            self.tree.insert('', 'end', iid=str(idx), text=str(idx), values=values)

    def on_double_click(self, event):
        """Handle double-click to edit cell"""
        region = self.tree.identify('region', event.x, event.y)
        if region != 'cell':
            return

        # Get clicked item and column
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)

        if not item or not column:
            return

        # Get column index
        col_index = int(column.replace('#', '')) - 1
        if col_index < 0:
            return

        column_name = self.filtered_df.columns[col_index]

        # Don't allow editing Assignee column
        if column_name == 'Assignee':
            messagebox.showinfo("Info", "Cannot edit Assignee column")
            return

        # Get current value
        current_value = self.tree.item(item)['values'][col_index]

        # Get cell bbox
        bbox = self.tree.bbox(item, column)
        if not bbox:
            return

        # Create entry widget for editing
        entry = tk.Entry(self.tree, width=bbox[2])
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus()

        entry.place(x=bbox[0], y=bbox[1], width=bbox[2], height=bbox[3])

        def save_edit(event=None):
            new_value = entry.get()

            # Update treeview
            values = list(self.tree.item(item)['values'])
            values[col_index] = new_value
            self.tree.item(item, values=values)

            # Update dataframe
            row_idx = int(item)
            self.filtered_df.loc[row_idx, column_name] = new_value

            entry.destroy()

        def cancel_edit(event=None):
            entry.destroy()

        entry.bind('<Return>', save_edit)
        entry.bind('<Escape>', cancel_edit)
        entry.bind('<FocusOut>', cancel_edit)

    def manual_save(self):
        """Manually trigger save"""
        self.save_changes()

    def save_changes(self):
        """Save changes back to master CSV"""
        try:
            # Check if file was modified externally
            current_mtime = os.path.getmtime(self.csv_path)
            if current_mtime != self.last_modified_time:
                # Reload and merge
                messagebox.showwarning("File Modified",
                    "The CSV file was modified externally. Reloading...")
                self.reload_and_merge()
                return

            # Update main dataframe with filtered changes
            for idx, row in self.filtered_df.iterrows():
                self.df.loc[idx] = row

            # Save to CSV
            self.df.to_csv(self.csv_path, index=False)

            # Update modification time
            self.last_modified_time = os.path.getmtime(self.csv_path)

            # Update status
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.save_status_label.config(text=f"● Saved at {timestamp}")

        except Exception as e:
            messagebox.showerror("Save Error", f"Failed to save: {str(e)}")

    def reload_and_merge(self):
        """Reload CSV and merge changes"""
        try:
            # Load fresh copy
            fresh_df = pd.read_csv(self.csv_path)

            # Update our changes
            for idx, row in self.filtered_df.iterrows():
                if idx in fresh_df.index:
                    fresh_df.loc[idx] = row

            # Save
            fresh_df.to_csv(self.csv_path, index=False)

            # Reload
            self.load_data()
            self.populate_tree()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to reload: {str(e)}")

    def start_auto_save(self):
        """Start auto-save background thread"""
        def auto_save_loop():
            while self.auto_save_enabled:
                time.sleep(self.auto_save_interval)
                if self.auto_save_enabled and self.csv_path:
                    self.root.after(0, self.save_changes)

        thread = threading.Thread(target=auto_save_loop, daemon=True)
        thread.start()

    def logout(self):
        """Logout and return to login screen"""
        # Save before logout
        if self.csv_path:
            self.save_changes()

        self.auto_save_enabled = False
        self.csv_path = None
        self.user_email = None
        self.df = None
        self.filtered_df = None

        self.create_login_screen()

def main():
    root = tk.Tk()
    app = AnnotatorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
