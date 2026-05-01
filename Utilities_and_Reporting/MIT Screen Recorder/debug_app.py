"""
Tool: MIT Screen Recorder
Category: Utilities and Reporting
Description: A component of the MIT Screen Recorder tool.
"""

import tkinter as tk
from tkinter import messagebox

class TestApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Debug Sign Out Button")
        self.root.geometry("600x500")
        self.root.configure(bg='white')
        
        # Create recording frame
        self.recording_frame = tk.Frame(self.root, bg='white')
        self.recording_frame.pack(fill='both', expand=True)
        
        # Add some content to simulate the real app
        tk.Label(self.recording_frame, text="Screen Recorder", font=('Arial', 24, 'bold'), bg='white').pack(pady=(30, 40))
        
        tk.Label(self.recording_frame, text="Task Description:", font=('Arial', 12), bg='white').pack()
        
        task_entry = tk.Text(self.recording_frame, font=('Arial', 12), width=60, height=3, wrap=tk.WORD)
        task_entry.pack(pady=10)
        
        timer_var = tk.StringVar(value="00:00:00")
        tk.Label(self.recording_frame, textvariable=timer_var, font=('Arial', 24, 'bold'), fg='red', bg='white').pack(pady=20)
        
        buttons_frame = tk.Frame(self.recording_frame, bg='white')
        buttons_frame.pack(pady=10)
        
        tk.Button(buttons_frame, text="Start Recording", font=('Arial', 12), bg='#4CAF50', fg='white', padx=20, pady=5).pack(side='left', padx=10)
        tk.Button(buttons_frame, text="Stop Recording", font=('Arial', 12), bg='#f44336', fg='white', padx=20, pady=5).pack(side='left', padx=10)
        
        status_var = tk.StringVar(value="Ready to record")
        tk.Label(self.recording_frame, textvariable=status_var, font=('Arial', 12), bg='white').pack(pady=(40, 10))
        
        # THE SIGN OUT BUTTON - with debug message
        print("Creating sign out button...")
        signout_btn = tk.Button(self.recording_frame, text="SIGN OUT BUTTON", 
                               command=self.test_sign_out, font=('Arial', 14, 'bold'),
                               bg='red', fg='white', padx=30, pady=10)
        signout_btn.pack(pady=20)
        print("Sign out button created and packed!")
        
    def test_sign_out(self):
        messagebox.showinfo("Success", "Sign out button works!")
        
    def run(self):
        print("Starting app...")
        self.root.mainloop()

if __name__ == "__main__":
    app = TestApp()
    app.run()