"""
Tool: MIT Screen Recorder
Category: Utilities and Reporting
Description: A component of the MIT Screen Recorder tool.
"""

import tkinter as tk

# Simple test to show what the recording frame should look like
root = tk.Tk()
root.title("Test UI")
root.geometry("600x500")
root.configure(bg='white')

frame = tk.Frame(root, bg='white')
frame.pack(fill='both', expand=True)

# Title
title = tk.Label(frame, text="Screen Recorder", font=('Arial', 24, 'bold'), bg='white')
title.pack(pady=(30, 40))

# Task description
tk.Label(frame, text="Task Description:", font=('Arial', 12), bg='white').pack()

# Text widget
text_frame = tk.Frame(frame, bg='white')
text_frame.pack(pady=10)
task_entry = tk.Text(text_frame, font=('Arial', 12), width=60, height=3, wrap=tk.WORD)
task_entry.pack(side='left')

# Timer
timer_var = tk.StringVar(value="00:00:00")
timer_label = tk.Label(frame, textvariable=timer_var, font=('Arial', 24, 'bold'), fg='red', bg='white')
timer_label.pack(pady=20)

# Buttons
buttons_frame = tk.Frame(frame, bg='white')
buttons_frame.pack(pady=10)

start_btn = tk.Button(buttons_frame, text="Start Recording", font=('Arial', 12), bg='#4CAF50', fg='white', padx=20, pady=5)
start_btn.pack(side='left', padx=10)

stop_btn = tk.Button(buttons_frame, text="Stop Recording", state='disabled', font=('Arial', 12), bg='#f44336', fg='white', padx=20, pady=5)
stop_btn.pack(side='left', padx=10)

# Status
status_var = tk.StringVar(value="Ready to record")
status_label = tk.Label(frame, textvariable=status_var, font=('Arial', 12), bg='white')
status_label.pack(pady=(40, 10))

# Sign out button - THIS SHOULD BE VISIBLE
signout_btn = tk.Button(frame, text="Sign Out", font=('Arial', 12), bg='#FF9800', fg='white', padx=25, pady=8)
signout_btn.pack(pady=15)

print("UI created - Sign out button should be visible at the bottom")
root.mainloop()