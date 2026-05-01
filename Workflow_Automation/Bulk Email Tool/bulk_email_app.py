"""
Bulk Email Tool - A user-friendly GUI application for sending personalized bulk emails
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import csv
import json
import os
from datetime import datetime
import threading
import time
from pathlib import Path


class BulkEmailApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Bulk Email Tool")
        self.root.geometry("1000x700")

        # Variables
        self.is_sending = False
        self.pause_sending = False
        self.recipients = []
        self.attachments = []
        self.settings_file = "email_settings.json"

        # Create main notebook (tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        # Create tabs
        self.compose_tab = ttk.Frame(self.notebook)
        self.recipients_tab = ttk.Frame(self.notebook)
        self.settings_tab = ttk.Frame(self.notebook)
        self.send_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.compose_tab, text="Compose Email")
        self.notebook.add(self.recipients_tab, text="Recipients")
        self.notebook.add(self.settings_tab, text="Settings")
        self.notebook.add(self.send_tab, text="Send & Monitor")

        # Build all tabs
        self.build_compose_tab()
        self.build_recipients_tab()
        self.build_settings_tab()
        self.build_send_tab()

        # Load saved settings
        self.load_settings()

    def build_compose_tab(self):
        """Build the email composition interface"""
        frame = ttk.Frame(self.compose_tab, padding="10")
        frame.pack(fill='both', expand=True)

        # Subject
        ttk.Label(frame, text="Subject:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        self.subject_entry = ttk.Entry(frame, width=80)
        self.subject_entry.grid(row=0, column=1, columnspan=2, sticky='ew', pady=5)

        # Email format selection
        ttk.Label(frame, text="Email Format:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        self.email_format_var = tk.StringVar(value="html")
        format_frame = ttk.Frame(frame)
        format_frame.grid(row=1, column=1, sticky='w', pady=5)
        ttk.Radiobutton(format_frame, text="HTML", variable=self.email_format_var,
                       value="html", command=self.update_format_label).pack(side='left', padx=5)
        ttk.Radiobutton(format_frame, text="Plain Text", variable=self.email_format_var,
                       value="plain", command=self.update_format_label).pack(side='left', padx=5)

        # Email body
        ttk.Label(frame, text="Email Body:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='nw', pady=5)
        self.format_info = ttk.Label(frame, text="(You can use {name} to personalize with recipient's name)",
                                    foreground='gray')
        self.format_info.grid(row=2, column=1, sticky='w')

        self.body_text = scrolledtext.ScrolledText(frame, width=80, height=20, wrap=tk.WORD)
        self.body_text.grid(row=3, column=0, columnspan=3, sticky='nsew', pady=5)

        # Attachments
        ttk.Label(frame, text="Attachments:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky='w', pady=5)
        attach_frame = ttk.Frame(frame)
        attach_frame.grid(row=4, column=1, columnspan=2, sticky='ew', pady=5)

        self.attachment_listbox = tk.Listbox(attach_frame, height=3)
        self.attachment_listbox.pack(side='left', fill='both', expand=True)

        attach_btn_frame = ttk.Frame(attach_frame)
        attach_btn_frame.pack(side='left', padx=5)
        ttk.Button(attach_btn_frame, text="Add File", command=self.add_attachment).pack(pady=2)
        ttk.Button(attach_btn_frame, text="Remove", command=self.remove_attachment).pack(pady=2)

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=10)
        ttk.Button(btn_frame, text="Preview Email", command=self.preview_email).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Save Template", command=self.save_template).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Load Template", command=self.load_template).pack(side='left', padx=5)

        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(3, weight=1)

    def build_recipients_tab(self):
        """Build the recipients management interface"""
        frame = ttk.Frame(self.recipients_tab, padding="10")
        frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Load Recipients from CSV File",
                 font=('Arial', 12, 'bold')).pack(pady=10)

        # Instructions
        info_frame = ttk.LabelFrame(frame, text="CSV File Format", padding="10")
        info_frame.pack(fill='x', pady=10)
        ttk.Label(info_frame, text="Your CSV file should have 2 columns:",
                 foreground='blue').pack(anchor='w')
        ttk.Label(info_frame, text="Column 1: Name (e.g., 'John Doe')",
                 foreground='gray').pack(anchor='w', padx=20)
        ttk.Label(info_frame, text="Column 2: Email (e.g., '***REDACTED_EMAIL***')",
                 foreground='gray').pack(anchor='w', padx=20)

        # File selection
        file_frame = ttk.Frame(frame)
        file_frame.pack(fill='x', pady=10)

        self.csv_file_var = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.csv_file_var, width=60).pack(side='left', padx=5)
        ttk.Button(file_frame, text="Browse CSV File", command=self.load_csv_file).pack(side='left', padx=5)

        # Recipients preview
        ttk.Label(frame, text="Loaded Recipients:", font=('Arial', 10, 'bold')).pack(pady=5)

        # Treeview for recipients
        tree_frame = ttk.Frame(frame)
        tree_frame.pack(fill='both', expand=True, pady=5)

        self.recipients_tree = ttk.Treeview(tree_frame, columns=('Name', 'Email'), show='headings', height=15)
        self.recipients_tree.heading('Name', text='Name')
        self.recipients_tree.heading('Email', text='Email')
        self.recipients_tree.column('Name', width=300)
        self.recipients_tree.column('Email', width=400)

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.recipients_tree.yview)
        self.recipients_tree.configure(yscrollcommand=scrollbar.set)

        self.recipients_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # Count label
        self.recipient_count_label = ttk.Label(frame, text="Total Recipients: 0",
                                              font=('Arial', 10, 'bold'))
        self.recipient_count_label.pack(pady=5)

    def build_settings_tab(self):
        """Build the settings interface"""
        frame = ttk.Frame(self.settings_tab, padding="10")
        frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Gmail Settings", font=('Arial', 12, 'bold')).grid(row=0, column=0,
                                                                                  columnspan=2, pady=10)

        # Gmail address
        ttk.Label(frame, text="Your Gmail Address:", font=('Arial', 10)).grid(row=1, column=0,
                                                                               sticky='w', pady=5, padx=5)
        self.gmail_address_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.gmail_address_var, width=40).grid(row=1, column=1,
                                                                              sticky='w', pady=5)

        # App password
        ttk.Label(frame, text="Gmail App Password:", font=('Arial', 10)).grid(row=2, column=0,
                                                                               sticky='w', pady=5, padx=5)
        self.gmail_password_var = tk.StringVar()
        self.password_entry = ttk.Entry(frame, textvariable=self.gmail_password_var,
                                       width=40, show="*")
        self.password_entry.grid(row=2, column=1, sticky='w', pady=5)

        # Show/hide password
        self.show_password_var = tk.BooleanVar()
        ttk.Checkbutton(frame, text="Show password", variable=self.show_password_var,
                       command=self.toggle_password).grid(row=3, column=1, sticky='w')

        # Info about app password
        info_frame = ttk.LabelFrame(frame, text="How to get Gmail App Password", padding="10")
        info_frame.grid(row=4, column=0, columnspan=2, sticky='ew', pady=10, padx=5)

        info_text = """1. Go to your Google Account settings
2. Select Security → 2-Step Verification (enable if not enabled)
3. Scroll to "App passwords" and click it
4. Select "Mail" and "Windows Computer"
5. Click "Generate" and copy the 16-character password
6. Paste it here (without spaces)"""

        ttk.Label(info_frame, text=info_text, foreground='blue', justify='left').pack(anchor='w')

        # Sending settings
        ttk.Label(frame, text="Sending Settings", font=('Arial', 12, 'bold')).grid(row=5, column=0,
                                                                                     columnspan=2, pady=10)

        ttk.Label(frame, text="Delay between emails (seconds):", font=('Arial', 10)).grid(row=6, column=0,
                                                                                           sticky='w', pady=5, padx=5)
        self.delay_var = tk.StringVar(value="2")
        ttk.Entry(frame, textvariable=self.delay_var, width=10).grid(row=6, column=1, sticky='w', pady=5)

        # Save settings button
        ttk.Button(frame, text="Save Settings", command=self.save_settings,
                  style='Accent.TButton').grid(row=7, column=0, columnspan=2, pady=20)

        frame.columnconfigure(1, weight=1)

    def build_send_tab(self):
        """Build the send and monitor interface"""
        frame = ttk.Frame(self.send_tab, padding="10")
        frame.pack(fill='both', expand=True)

        # Test email section
        test_frame = ttk.LabelFrame(frame, text="Test Email", padding="10")
        test_frame.pack(fill='x', pady=10)

        ttk.Label(test_frame, text="Send a test email to:").pack(side='left', padx=5)
        self.test_email_var = tk.StringVar()
        ttk.Entry(test_frame, textvariable=self.test_email_var, width=30).pack(side='left', padx=5)
        ttk.Button(test_frame, text="Send Test", command=self.send_test_email).pack(side='left', padx=5)

        # Progress section
        progress_frame = ttk.LabelFrame(frame, text="Sending Progress", padding="10")
        progress_frame.pack(fill='both', expand=True, pady=10)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                           maximum=100, length=400)
        self.progress_bar.pack(fill='x', pady=5)

        self.progress_label = ttk.Label(progress_frame, text="Ready to send",
                                       font=('Arial', 10))
        self.progress_label.pack(pady=5)

        # Log display
        ttk.Label(progress_frame, text="Activity Log:", font=('Arial', 10, 'bold')).pack(anchor='w', pady=5)
        self.log_text = scrolledtext.ScrolledText(progress_frame, width=80, height=15,
                                                  wrap=tk.WORD, state='disabled')
        self.log_text.pack(fill='both', expand=True, pady=5)

        # Control buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill='x', pady=10)

        self.send_button = ttk.Button(btn_frame, text="Start Sending",
                                      command=self.start_sending, style='Accent.TButton')
        self.send_button.pack(side='left', padx=5)

        self.pause_button = ttk.Button(btn_frame, text="Pause",
                                       command=self.pause_resume_sending, state='disabled')
        self.pause_button.pack(side='left', padx=5)

        self.stop_button = ttk.Button(btn_frame, text="Stop",
                                     command=self.stop_sending, state='disabled')
        self.stop_button.pack(side='left', padx=5)

        ttk.Button(btn_frame, text="Clear Log", command=self.clear_log).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Export Log", command=self.export_log).pack(side='left', padx=5)

    def update_format_label(self):
        """Update the format information label"""
        if self.email_format_var.get() == "html":
            self.format_info.config(text="(You can use HTML tags. Use {name} for personalization)")
        else:
            self.format_info.config(text="(Plain text only. Use {name} for personalization)")

    def add_attachment(self):
        """Add file attachment"""
        files = filedialog.askopenfilenames(title="Select files to attach")
        for file in files:
            if file not in self.attachments:
                self.attachments.append(file)
                self.attachment_listbox.insert(tk.END, os.path.basename(file))

    def remove_attachment(self):
        """Remove selected attachment"""
        selection = self.attachment_listbox.curselection()
        if selection:
            index = selection[0]
            self.attachment_listbox.delete(index)
            self.attachments.pop(index)

    def preview_email(self):
        """Preview the email in a new window"""
        preview_window = tk.Toplevel(self.root)
        preview_window.title("Email Preview")
        preview_window.geometry("700x600")

        frame = ttk.Frame(preview_window, padding="10")
        frame.pack(fill='both', expand=True)

        # Subject preview
        ttk.Label(frame, text="Subject:", font=('Arial', 10, 'bold')).pack(anchor='w')
        subject = self.subject_entry.get().replace("{name}", "John Doe")
        ttk.Label(frame, text=subject, font=('Arial', 10)).pack(anchor='w', pady=5)

        ttk.Separator(frame, orient='horizontal').pack(fill='x', pady=10)

        # Body preview
        ttk.Label(frame, text="Body:", font=('Arial', 10, 'bold')).pack(anchor='w')

        body = self.body_text.get("1.0", tk.END).replace("{name}", "John Doe")

        if self.email_format_var.get() == "html":
            # For HTML, show rendered view
            try:
                import tkinterweb
                html_frame = tkinterweb.HtmlFrame(frame)
                html_frame.load_html(body)
                html_frame.pack(fill='both', expand=True, pady=5)
            except ImportError:
                # Fallback to text display
                preview_text = scrolledtext.ScrolledText(frame, wrap=tk.WORD)
                preview_text.insert("1.0", body)
                preview_text.config(state='disabled')
                preview_text.pack(fill='both', expand=True, pady=5)
        else:
            # Plain text
            preview_text = scrolledtext.ScrolledText(frame, wrap=tk.WORD)
            preview_text.insert("1.0", body)
            preview_text.config(state='disabled')
            preview_text.pack(fill='both', expand=True, pady=5)

        # Attachments
        if self.attachments:
            ttk.Separator(frame, orient='horizontal').pack(fill='x', pady=10)
            ttk.Label(frame, text=f"Attachments: {len(self.attachments)} file(s)",
                     font=('Arial', 10, 'bold')).pack(anchor='w')
            for att in self.attachments:
                ttk.Label(frame, text=f"  • {os.path.basename(att)}",
                         foreground='gray').pack(anchor='w')

    def save_template(self):
        """Save email template to file"""
        file = filedialog.asksaveasfilename(defaultextension=".json",
                                           filetypes=[("JSON files", "*.json")])
        if file:
            template = {
                "subject": self.subject_entry.get(),
                "body": self.body_text.get("1.0", tk.END),
                "format": self.email_format_var.get(),
                "attachments": self.attachments
            }
            with open(file, 'w') as f:
                json.dump(template, f, indent=4)
            messagebox.showinfo("Success", "Template saved successfully!")

    def load_template(self):
        """Load email template from file"""
        file = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if file:
            try:
                with open(file, 'r') as f:
                    template = json.load(f)

                self.subject_entry.delete(0, tk.END)
                self.subject_entry.insert(0, template.get("subject", ""))

                self.body_text.delete("1.0", tk.END)
                self.body_text.insert("1.0", template.get("body", ""))

                self.email_format_var.set(template.get("format", "html"))

                self.attachments = template.get("attachments", [])
                self.attachment_listbox.delete(0, tk.END)
                for att in self.attachments:
                    self.attachment_listbox.insert(tk.END, os.path.basename(att))

                messagebox.showinfo("Success", "Template loaded successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load template: {str(e)}")

    def load_csv_file(self):
        """Load recipients from CSV file"""
        file = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if file:
            try:
                self.recipients = []
                self.recipients_tree.delete(*self.recipients_tree.get_children())

                with open(file, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    # Skip header if exists
                    first_row = next(reader, None)
                    if first_row:
                        # Check if first row is header
                        if '@' not in first_row[1] if len(first_row) > 1 else '':
                            # It's a header, skip it
                            pass
                        else:
                            # It's data, process it
                            if len(first_row) >= 2:
                                self.recipients.append({'name': first_row[0].strip(),
                                                       'email': first_row[1].strip()})
                                self.recipients_tree.insert('', 'end',
                                                           values=(first_row[0].strip(),
                                                                  first_row[1].strip()))

                    for row in reader:
                        if len(row) >= 2:
                            name = row[0].strip()
                            email = row[1].strip()
                            self.recipients.append({'name': name, 'email': email})
                            self.recipients_tree.insert('', 'end', values=(name, email))

                self.csv_file_var.set(file)
                self.recipient_count_label.config(text=f"Total Recipients: {len(self.recipients)}")
                messagebox.showinfo("Success", f"Loaded {len(self.recipients)} recipients!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load CSV: {str(e)}")

    def toggle_password(self):
        """Toggle password visibility"""
        if self.show_password_var.get():
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="*")

    def save_settings(self):
        """Save settings to JSON file"""
        settings = {
            "gmail_address": self.gmail_address_var.get(),
            "gmail_password": self.gmail_password_var.get(),
            "delay": self.delay_var.get(),
            "last_subject": self.subject_entry.get(),
            "last_body": self.body_text.get("1.0", tk.END),
            "email_format": self.email_format_var.get()
        }

        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=4)
            messagebox.showinfo("Success", "Settings saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {str(e)}")

    def load_settings(self):
        """Load settings from JSON file"""
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f:
                    settings = json.load(f)

                self.gmail_address_var.set(settings.get("gmail_address", ""))
                self.gmail_password_var.set(settings.get("gmail_password", ""))
                self.delay_var.set(settings.get("delay", "2"))
                self.subject_entry.insert(0, settings.get("last_subject", ""))
                self.body_text.insert("1.0", settings.get("last_body", ""))
                self.email_format_var.set(settings.get("email_format", "html"))
            except Exception as e:
                print(f"Failed to load settings: {str(e)}")

    def log_message(self, message, level="INFO"):
        """Add message to log"""
        self.log_text.config(state='normal')
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if level == "ERROR":
            tag = "error"
            self.log_text.tag_config(tag, foreground="red")
        elif level == "SUCCESS":
            tag = "success"
            self.log_text.tag_config(tag, foreground="green")
        else:
            tag = "info"
            self.log_text.tag_config(tag, foreground="black")

        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n", tag)
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')

    def clear_log(self):
        """Clear the log display"""
        self.log_text.config(state='normal')
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state='disabled')

    def export_log(self):
        """Export log to CSV file"""
        if not hasattr(self, 'email_log') or not self.email_log:
            messagebox.showwarning("Warning", "No log data to export!")
            return

        file = filedialog.asksaveasfilename(defaultextension=".csv",
                                           filetypes=[("CSV files", "*.csv")])
        if file:
            try:
                with open(file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Timestamp', 'Name', 'Email', 'Status', 'Message'])
                    writer.writerows(self.email_log)
                messagebox.showinfo("Success", "Log exported successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export log: {str(e)}")

    def send_test_email(self):
        """Send a test email"""
        test_email = self.test_email_var.get().strip()
        if not test_email:
            messagebox.showwarning("Warning", "Please enter a test email address!")
            return

        if not self.validate_settings():
            return

        self.log_message("Sending test email...", "INFO")

        # Use threading to avoid freezing UI
        thread = threading.Thread(target=self._send_test_email_thread, args=(test_email,))
        thread.daemon = True
        thread.start()

    def _send_test_email_thread(self, test_email):
        """Thread function to send test email"""
        try:
            msg = self.create_email_message("Test User", test_email)

            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(self.gmail_address_var.get(), self.gmail_password_var.get())
            server.send_message(msg)
            server.quit()

            self.log_message(f"Test email sent successfully to {test_email}!", "SUCCESS")
            messagebox.showinfo("Success", f"Test email sent to {test_email}!")
        except Exception as e:
            self.log_message(f"Failed to send test email: {str(e)}", "ERROR")
            messagebox.showerror("Error", f"Failed to send test email: {str(e)}")

    def create_email_message(self, name, email):
        """Create email message with personalization"""
        msg = MIMEMultipart()
        msg['From'] = self.gmail_address_var.get()
        msg['To'] = email
        msg['Subject'] = self.subject_entry.get().replace("{name}", name)

        body = self.body_text.get("1.0", tk.END).replace("{name}", name)

        if self.email_format_var.get() == "html":
            msg.attach(MIMEText(body, 'html'))
        else:
            msg.attach(MIMEText(body, 'plain'))

        # Attach files
        for file_path in self.attachments:
            try:
                with open(file_path, 'rb') as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                    encoders.encode_base64(part)
                    part.add_header('Content-Disposition',
                                   f'attachment; filename= {os.path.basename(file_path)}')
                    msg.attach(part)
            except Exception as e:
                self.log_message(f"Failed to attach {file_path}: {str(e)}", "ERROR")

        return msg

    def validate_settings(self):
        """Validate required settings"""
        if not self.gmail_address_var.get():
            messagebox.showerror("Error", "Please enter your Gmail address in Settings!")
            return False

        if not self.gmail_password_var.get():
            messagebox.showerror("Error", "Please enter your Gmail app password in Settings!")
            return False

        if not self.subject_entry.get():
            messagebox.showwarning("Warning", "Email subject is empty!")
            return False

        if not self.body_text.get("1.0", tk.END).strip():
            messagebox.showwarning("Warning", "Email body is empty!")
            return False

        if not self.recipients:
            messagebox.showerror("Error", "Please load recipients from the Recipients tab!")
            return False

        return True

    def start_sending(self):
        """Start sending emails to all recipients"""
        if not self.validate_settings():
            return

        if self.is_sending:
            messagebox.showwarning("Warning", "Email sending is already in progress!")
            return

        # Confirm before sending
        result = messagebox.askyesno("Confirm",
                                    f"Send email to {len(self.recipients)} recipients?")
        if not result:
            return

        self.is_sending = True
        self.pause_sending = False
        self.email_log = []

        # Update UI
        self.send_button.config(state='disabled')
        self.pause_button.config(state='normal')
        self.stop_button.config(state='normal')

        # Start sending in thread
        thread = threading.Thread(target=self._send_emails_thread)
        thread.daemon = True
        thread.start()

    def _send_emails_thread(self):
        """Thread function to send emails"""
        total = len(self.recipients)
        success_count = 0
        fail_count = 0

        try:
            delay = float(self.delay_var.get())
        except:
            delay = 2

        self.log_message(f"Starting to send {total} emails...", "INFO")

        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(self.gmail_address_var.get(), self.gmail_password_var.get())

            for i, recipient in enumerate(self.recipients):
                if not self.is_sending:
                    self.log_message("Sending stopped by user.", "INFO")
                    break

                # Handle pause
                while self.pause_sending and self.is_sending:
                    time.sleep(0.5)

                if not self.is_sending:
                    break

                name = recipient['name']
                email = recipient['email']

                try:
                    msg = self.create_email_message(name, email)
                    server.send_message(msg)

                    success_count += 1
                    self.log_message(f"✓ Sent to {name} ({email})", "SUCCESS")
                    self.email_log.append([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                          name, email, "SUCCESS", "Email sent successfully"])
                except Exception as e:
                    fail_count += 1
                    self.log_message(f"✗ Failed to send to {name} ({email}): {str(e)}", "ERROR")
                    self.email_log.append([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                          name, email, "FAILED", str(e)])

                # Update progress
                progress = ((i + 1) / total) * 100
                self.progress_var.set(progress)
                self.progress_label.config(text=f"Sent {i+1}/{total} emails "
                                              f"(Success: {success_count}, Failed: {fail_count})")

                # Delay before next email
                if i < total - 1 and self.is_sending:
                    time.sleep(delay)

            server.quit()

            if self.is_sending:
                self.log_message(f"Completed! Success: {success_count}, Failed: {fail_count}", "SUCCESS")

                # Auto-export log
                log_filename = f"email_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                with open(log_filename, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Timestamp', 'Name', 'Email', 'Status', 'Message'])
                    writer.writerows(self.email_log)

                self.log_message(f"Log saved to {log_filename}", "INFO")
                messagebox.showinfo("Complete",
                                   f"Email sending complete!\n\n"
                                   f"Success: {success_count}\n"
                                   f"Failed: {fail_count}\n\n"
                                   f"Log saved to {log_filename}")

        except Exception as e:
            self.log_message(f"Critical error: {str(e)}", "ERROR")
            messagebox.showerror("Error", f"Critical error: {str(e)}")

        finally:
            self.is_sending = False
            self.pause_sending = False
            self.send_button.config(state='normal')
            self.pause_button.config(state='disabled', text='Pause')
            self.stop_button.config(state='disabled')

    def pause_resume_sending(self):
        """Pause or resume sending"""
        if self.pause_sending:
            self.pause_sending = False
            self.pause_button.config(text='Pause')
            self.log_message("Resuming...", "INFO")
        else:
            self.pause_sending = True
            self.pause_button.config(text='Resume')
            self.log_message("Paused", "INFO")

    def stop_sending(self):
        """Stop sending emails"""
        result = messagebox.askyesno("Confirm", "Are you sure you want to stop sending?")
        if result:
            self.is_sending = False
            self.pause_sending = False
            self.log_message("Stopping...", "INFO")


def main():
    root = tk.Tk()
    app = BulkEmailApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
