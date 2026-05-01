"""
Gmail Bulk Email Sender - GUI Version
A user-friendly interface for sending personalized emails with PDF attachments.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
import csv
import os
import json
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import webbrowser
from dataclasses import dataclass, asdict
from enum import Enum

# Import the backend classes from the original script
import sys
import pickle
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Google API imports
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_APIS_AVAILABLE = True
except ImportError:
    GOOGLE_APIS_AVAILABLE = False


class EmailStatus(Enum):
    """Email sending status."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    PDF_MISSING = "pdf_missing"
    SKIPPED = "skipped"


@dataclass
class Recipient:
    """Recipient data structure."""
    full_name: str
    email_address: str
    pdf_path: Optional[str] = None
    status: EmailStatus = EmailStatus.PENDING
    error_message: str = ""
    sent_timestamp: Optional[str] = None


@dataclass
class AppConfig:
    """Application configuration."""
    subject: str = "Aya Data Annotation Certificate"
    email_body_template: str = ""
    delay_between_emails: int = 2
    csv_file_path: str = ""
    pdf_directory: str = ""
    test_mode: bool = True
    test_email: str = ""
    gmail_credentials_path: str = "credentials.json"
    last_window_geometry: str = "1200x800"


class GmailSender:
    """Gmail API wrapper for sending emails."""

    SCOPES = ['https://www.googleapis.com/auth/gmail.send']

    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.pickle"):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None

    def authenticate(self) -> bool:
        """Authenticate with Gmail API."""
        if not GOOGLE_APIS_AVAILABLE:
            return False

        creds = None

        # Load existing token
        if os.path.exists(self.token_path):
            try:
                with open(self.token_path, 'rb') as token:
                    creds = pickle.load(token)
            except Exception:
                pass

        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    creds = None

            if not creds:
                if not os.path.exists(self.credentials_path):
                    return False

                try:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, self.SCOPES)
                    creds = flow.run_local_server(port=0)
                except Exception:
                    return False

            # Save credentials for next run
            try:
                with open(self.token_path, 'wb') as token:
                    pickle.dump(creds, token)
            except Exception:
                pass

        try:
            self.service = build('gmail', 'v1', credentials=creds)
            return True
        except Exception:
            return False

    def create_message_with_attachment(self, to: str, subject: str, body: str,
                                     attachment_path: str) -> Optional[Dict]:
        """Create email message with attachment."""
        try:
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject

            # Add body
            message.attach(MIMEText(body, 'plain'))

            # Add attachment
            with open(attachment_path, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())

            encoders.encode_base64(part)
            filename = os.path.basename(attachment_path)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {filename}',
            )
            message.attach(part)

            return {'raw': base64.urlsafe_b64encode(message.as_bytes()).decode()}
        except Exception:
            return None

    def send_message(self, message: Dict) -> bool:
        """Send email message."""
        try:
            result = self.service.users().messages().send(
                userId='me', body=message).execute()
            return True
        except Exception:
            return False


class GmailBulkSenderGUI:
    """Main GUI application for Gmail bulk sender."""

    def __init__(self):
        # Initialize configuration
        self.config = AppConfig()
        self.load_config()

        # Initialize data
        self.recipients: List[Recipient] = []
        self.gmail_sender = GmailSender(self.config.gmail_credentials_path)
        self.is_authenticated = False
        self.sending_thread = None
        self.progress_q = queue.Queue()

        # Create main window
        self.root = tk.Tk()
        self.root.title("Gmail Bulk Email Sender v2.0")
        self.root.geometry(self.config.last_window_geometry)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Create GUI
        self.create_gui()

        # Start checking for updates from background thread
        self.root.after(100, self.check_progress_queue)

        # Check for Google APIs on startup
        if not GOOGLE_APIS_AVAILABLE:
            self.show_dependency_error()

    def create_gui(self):
        """Create the main GUI layout."""
        # Create main notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create tabs
        self.create_setup_tab()
        self.create_email_tab()
        self.create_recipients_tab()
        self.create_sending_tab()
        self.create_settings_tab()

    def create_setup_tab(self):
        """Create the setup and authentication tab."""
        setup_frame = ttk.Frame(self.notebook)
        self.notebook.add(setup_frame, text="1. Setup & Auth")

        # Title
        title_label = tk.Label(setup_frame, text="Gmail Bulk Email Sender Setup",
                              font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        # Authentication section
        auth_frame = ttk.LabelFrame(setup_frame, text="Gmail Authentication", padding=10)
        auth_frame.pack(fill=tk.X, padx=20, pady=10)

        # Credentials file selection
        cred_frame = tk.Frame(auth_frame)
        cred_frame.pack(fill=tk.X, pady=5)

        tk.Label(cred_frame, text="Credentials File:").pack(side=tk.LEFT)
        self.cred_path_var = tk.StringVar(value=self.config.gmail_credentials_path)
        cred_entry = tk.Entry(cred_frame, textvariable=self.cred_path_var, width=50)
        cred_entry.pack(side=tk.LEFT, padx=(10, 5), fill=tk.X, expand=True)

        tk.Button(cred_frame, text="Browse",
                 command=self.browse_credentials_file).pack(side=tk.RIGHT)

        # Authentication status
        self.auth_status_var = tk.StringVar(value="Not Authenticated")
        auth_status_frame = tk.Frame(auth_frame)
        auth_status_frame.pack(fill=tk.X, pady=5)

        tk.Label(auth_status_frame, text="Status:").pack(side=tk.LEFT)
        self.auth_status_label = tk.Label(auth_status_frame, textvariable=self.auth_status_var,
                                         fg="red")
        self.auth_status_label.pack(side=tk.LEFT, padx=10)

        # Authentication buttons
        button_frame = tk.Frame(auth_frame)
        button_frame.pack(fill=tk.X, pady=10)

        self.auth_button = tk.Button(button_frame, text="Authenticate with Gmail",
                                    command=self.authenticate_gmail, bg="#4285f4", fg="white")
        self.auth_button.pack(side=tk.LEFT, padx=5)

        tk.Button(button_frame, text="Setup Instructions",
                 command=self.show_setup_instructions).pack(side=tk.LEFT, padx=5)

        # File selection section
        files_frame = ttk.LabelFrame(setup_frame, text="File Selection", padding=10)
        files_frame.pack(fill=tk.X, padx=20, pady=10)

        # CSV file selection
        csv_frame = tk.Frame(files_frame)
        csv_frame.pack(fill=tk.X, pady=5)

        tk.Label(csv_frame, text="CSV File:").pack(side=tk.LEFT, anchor=tk.W)
        self.csv_path_var = tk.StringVar(value=self.config.csv_file_path)
        csv_entry = tk.Entry(csv_frame, textvariable=self.csv_path_var, width=60)
        csv_entry.pack(side=tk.LEFT, padx=(10, 5), fill=tk.X, expand=True)

        tk.Button(csv_frame, text="Browse",
                 command=self.browse_csv_file).pack(side=tk.RIGHT)

        # PDF directory selection
        pdf_frame = tk.Frame(files_frame)
        pdf_frame.pack(fill=tk.X, pady=5)

        tk.Label(pdf_frame, text="PDF Directory:").pack(side=tk.LEFT, anchor=tk.W)
        self.pdf_dir_var = tk.StringVar(value=self.config.pdf_directory)
        pdf_entry = tk.Entry(pdf_frame, textvariable=self.pdf_dir_var, width=60)
        pdf_entry.pack(side=tk.LEFT, padx=(10, 5), fill=tk.X, expand=True)

        tk.Button(pdf_frame, text="Browse",
                 command=self.browse_pdf_directory).pack(side=tk.RIGHT)

        # Load recipients button
        load_frame = tk.Frame(files_frame)
        load_frame.pack(fill=tk.X, pady=10)

        self.load_button = tk.Button(load_frame, text="📂 Load Recipients from CSV",
                                    command=self.load_recipients, font=("Arial", 10, "bold"),
                                    bg="#34a853", fg="white")
        self.load_button.pack(side=tk.LEFT)

        self.recipients_count_var = tk.StringVar(value="No recipients loaded")
        tk.Label(load_frame, textvariable=self.recipients_count_var).pack(side=tk.LEFT, padx=20)

    def create_email_tab(self):
        """Create the email composition tab."""
        email_frame = ttk.Frame(self.notebook)
        self.notebook.add(email_frame, text="2. Email Template")

        # Title
        title_label = tk.Label(email_frame, text="Email Template", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        # Subject line
        subject_frame = ttk.LabelFrame(email_frame, text="Email Subject", padding=10)
        subject_frame.pack(fill=tk.X, padx=20, pady=10)

        self.subject_var = tk.StringVar(value=self.config.subject)
        subject_entry = tk.Entry(subject_frame, textvariable=self.subject_var, font=("Arial", 12))
        subject_entry.pack(fill=tk.X, pady=5)

        # Email body template
        body_frame = ttk.LabelFrame(email_frame, text="Email Body Template", padding=10)
        body_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Instructions
        instruction_text = ("Enter your email template below. The greeting will be automatically personalized.\n"
                          "Example: If you write your message, it will become 'Hello John,' + your message")
        tk.Label(body_frame, text=instruction_text, wraplength=600, justify=tk.LEFT,
                fg="blue").pack(anchor=tk.W, pady=(0, 10))

        # Text area for email body
        self.email_body_text = scrolledtext.ScrolledText(body_frame, height=12, font=("Arial", 11))
        self.email_body_text.pack(fill=tk.BOTH, expand=True, pady=5)
        self.email_body_text.insert(tk.END, self.config.email_body_template)

        # Preview section
        preview_frame = tk.Frame(body_frame)
        preview_frame.pack(fill=tk.X, pady=10)

        tk.Button(preview_frame, text="📧 Preview Email",
                 command=self.preview_email).pack(side=tk.LEFT)

        # Test email
        tk.Label(preview_frame, text="Test Email:").pack(side=tk.LEFT, padx=(20, 5))
        self.test_email_var = tk.StringVar(value=self.config.test_email)
        test_email_entry = tk.Entry(preview_frame, textvariable=self.test_email_var, width=25)
        test_email_entry.pack(side=tk.LEFT, padx=5)

    def create_recipients_tab(self):
        """Create the recipients management tab."""
        recipients_frame = ttk.Frame(self.notebook)
        self.notebook.add(recipients_frame, text="3. Recipients")

        # Title
        title_label = tk.Label(recipients_frame, text="Recipients Overview", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        # Summary frame
        summary_frame = ttk.LabelFrame(recipients_frame, text="Summary", padding=10)
        summary_frame.pack(fill=tk.X, padx=20, pady=10)

        self.summary_text = tk.Text(summary_frame, height=4, font=("Arial", 10))
        self.summary_text.pack(fill=tk.X, pady=5)
        self.summary_text.config(state=tk.DISABLED)

        # Recipients list
        list_frame = ttk.LabelFrame(recipients_frame, text="Recipients List", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Create treeview for recipients
        columns = ("Name", "Email", "PDF Status", "Send Status")
        self.recipients_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)

        # Configure columns
        self.recipients_tree.heading("Name", text="Full Name")
        self.recipients_tree.heading("Email", text="Email Address")
        self.recipients_tree.heading("PDF Status", text="PDF File")
        self.recipients_tree.heading("Send Status", text="Status")

        self.recipients_tree.column("Name", width=200)
        self.recipients_tree.column("Email", width=250)
        self.recipients_tree.column("PDF Status", width=100)
        self.recipients_tree.column("Send Status", width=100)

        # Add scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.recipients_tree.yview)
        self.recipients_tree.configure(yscrollcommand=scrollbar.set)

        self.recipients_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Refresh button
        refresh_frame = tk.Frame(list_frame)
        refresh_frame.pack(fill=tk.X, pady=10)

        tk.Button(refresh_frame, text="🔄 Refresh List",
                 command=self.refresh_recipients_display).pack(side=tk.LEFT)

    def create_sending_tab(self):
        """Create the email sending tab."""
        sending_frame = ttk.Frame(self.notebook)
        self.notebook.add(sending_frame, text="4. Send Emails")

        # Title
        title_label = tk.Label(sending_frame, text="Send Emails", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        # Pre-send checks
        checks_frame = ttk.LabelFrame(sending_frame, text="Pre-Send Checks", padding=10)
        checks_frame.pack(fill=tk.X, padx=20, pady=10)

        self.check_results = tk.Text(checks_frame, height=6, font=("Arial", 10))
        self.check_results.pack(fill=tk.X, pady=5)
        self.check_results.config(state=tk.DISABLED)

        tk.Button(checks_frame, text="🔍 Run Pre-Send Checks",
                 command=self.run_pre_send_checks).pack(pady=5)

        # Test mode section
        test_frame = ttk.LabelFrame(sending_frame, text="Test Mode", padding=10)
        test_frame.pack(fill=tk.X, padx=20, pady=10)

        self.test_mode_var = tk.BooleanVar(value=self.config.test_mode)
        test_check = tk.Checkbutton(test_frame, text="Enable Test Mode (Recommended for first run)",
                                   variable=self.test_mode_var)
        test_check.pack(anchor=tk.W)

        test_info = ("Test mode will preview emails and optionally send test emails to your specified address.\n"
                    "No emails will be sent to actual recipients.")
        tk.Label(test_frame, text=test_info, wraplength=600, justify=tk.LEFT, fg="blue").pack(anchor=tk.W, pady=5)

        # Progress section
        progress_frame = ttk.LabelFrame(sending_frame, text="Sending Progress", padding=10)
        progress_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                          maximum=100, length=400)
        self.progress_bar.pack(fill=tk.X, pady=5)

        # Status label
        self.status_var = tk.StringVar(value="Ready to send")
        status_label = tk.Label(progress_frame, textvariable=self.status_var, font=("Arial", 10))
        status_label.pack(pady=5)

        # Log display
        self.log_display = scrolledtext.ScrolledText(progress_frame, height=12, font=("Courier", 9))
        self.log_display.pack(fill=tk.BOTH, expand=True, pady=5)

        # Control buttons
        button_frame = tk.Frame(progress_frame)
        button_frame.pack(fill=tk.X, pady=10)

        self.send_button = tk.Button(button_frame, text="📧 START SENDING EMAILS",
                                    command=self.start_sending, font=("Arial", 12, "bold"),
                                    bg="#ea4335", fg="white", height=2)
        self.send_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = tk.Button(button_frame, text="⏹️ STOP",
                                    command=self.stop_sending, font=("Arial", 12, "bold"),
                                    bg="#fbbc04", state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        tk.Button(button_frame, text="📊 View Report",
                 command=self.view_report).pack(side=tk.RIGHT, padx=5)

    def create_settings_tab(self):
        """Create the settings tab."""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="5. Settings")

        # Title
        title_label = tk.Label(settings_frame, text="Settings & Configuration", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        # Email settings
        email_settings_frame = ttk.LabelFrame(settings_frame, text="Email Settings", padding=10)
        email_settings_frame.pack(fill=tk.X, padx=20, pady=10)

        # Delay setting
        delay_frame = tk.Frame(email_settings_frame)
        delay_frame.pack(fill=tk.X, pady=5)

        tk.Label(delay_frame, text="Delay between emails (seconds):").pack(side=tk.LEFT)
        self.delay_var = tk.IntVar(value=self.config.delay_between_emails)
        delay_spin = tk.Spinbox(delay_frame, from_=1, to=60, textvariable=self.delay_var, width=10)
        delay_spin.pack(side=tk.LEFT, padx=10)

        tk.Label(delay_frame, text="(Higher values reduce rate limiting risk)",
                fg="gray").pack(side=tk.LEFT, padx=10)

        # Configuration management
        config_frame = ttk.LabelFrame(settings_frame, text="Configuration", padding=10)
        config_frame.pack(fill=tk.X, padx=20, pady=10)

        config_button_frame = tk.Frame(config_frame)
        config_button_frame.pack(fill=tk.X, pady=5)

        tk.Button(config_button_frame, text="💾 Save Configuration",
                 command=self.save_config).pack(side=tk.LEFT, padx=5)
        tk.Button(config_button_frame, text="📁 Load Configuration",
                 command=self.load_config_from_file).pack(side=tk.LEFT, padx=5)
        tk.Button(config_button_frame, text="🔄 Reset to Defaults",
                 command=self.reset_config).pack(side=tk.LEFT, padx=5)

        # About section
        about_frame = ttk.LabelFrame(settings_frame, text="About", padding=10)
        about_frame.pack(fill=tk.X, padx=20, pady=20)

        about_text = """Gmail Bulk Email Sender v2.0

A tool for sending personalized emails with PDF attachments to multiple recipients.

Features:
• Personalized greetings with recipient names
• PDF attachment matching by name
• Test mode for safe testing
• Progress tracking and resume capability
• Comprehensive logging and reporting
• Rate limiting to respect Gmail limits

Created with Python and tkinter."""

        tk.Label(about_frame, text=about_text, justify=tk.LEFT, font=("Arial", 10)).pack(anchor=tk.W)

    # Event handlers and methods

    def browse_credentials_file(self):
        """Browse for Gmail credentials file."""
        filename = filedialog.askopenfilename(
            title="Select Gmail Credentials File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            self.cred_path_var.set(filename)
            self.config.gmail_credentials_path = filename

    def browse_csv_file(self):
        """Browse for CSV file."""
        filename = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            self.csv_path_var.set(filename)
            self.config.csv_file_path = filename

    def browse_pdf_directory(self):
        """Browse for PDF directory."""
        directory = filedialog.askdirectory(title="Select PDF Directory")
        if directory:
            self.pdf_dir_var.set(directory)
            self.config.pdf_directory = directory

    def authenticate_gmail(self):
        """Authenticate with Gmail."""
        if not GOOGLE_APIS_AVAILABLE:
            self.show_dependency_error()
            return

        if not os.path.exists(self.cred_path_var.get()):
            messagebox.showerror("Error", "Please select a valid credentials.json file first.")
            return

        self.auth_status_var.set("Authenticating...")
        self.auth_button.config(state=tk.DISABLED)

        def authenticate():
            self.gmail_sender.credentials_path = self.cred_path_var.get()
            success = self.gmail_sender.authenticate()
            self.progress_q.put(("auth_result", success))

        threading.Thread(target=authenticate, daemon=True).start()

    def show_setup_instructions(self):
        """Show setup instructions."""
        instructions_window = tk.Toplevel(self.root)
        instructions_window.title("Setup Instructions")
        instructions_window.geometry("800x600")

        text_widget = scrolledtext.ScrolledText(instructions_window, wrap=tk.WORD, font=("Arial", 10))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        instructions = """GMAIL BULK EMAIL SENDER SETUP INSTRUCTIONS

1. GOOGLE CLOUD CONSOLE SETUP:
   • Go to https://console.cloud.google.com/
   • Create a new project or select existing one
   • Enable Gmail API in APIs & Services > Library
   • Configure OAuth consent screen (External type)
   • Create OAuth 2.0 Client ID credentials (Desktop application)
   • Download the credentials.json file

2. PREPARE YOUR FILES:
   • CSV file with columns: "Full Name" and "Email Address"
   • PDF files named exactly as "FULL NAME IN CAPS.pdf"
   • Example: For "John Smith" in CSV, PDF should be "JOHN SMITH.pdf"

3. AUTHENTICATION:
   • Click "Browse" and select your downloaded credentials.json
   • Click "Authenticate with Gmail"
   • Browser will open for Google login
   • Grant permissions to the app
   • You'll see "Authentication flow completed" message

4. FIRST RUN:
   • Always use Test Mode for first run
   • Preview emails before sending
   • Send test email to yourself
   • Verify attachments work correctly

5. PRODUCTION SENDING:
   • Disable test mode
   • Set appropriate delay between emails (2-5 seconds recommended)
   • Monitor progress in real-time
   • Check logs for any issues

6. TROUBLESHOOTING:
   • "Credentials file not found" - Download credentials.json again
   • "Authentication failed" - Delete token.pickle and re-authenticate
   • "PDF not found" - Check PDF filenames match names in CAPS exactly
   • Rate limiting - Increase delay between emails

For detailed instructions, visit Google Cloud Console documentation."""

        text_widget.insert(tk.END, instructions)
        text_widget.config(state=tk.DISABLED)

        # Add button to open Google Cloud Console
        button_frame = tk.Frame(instructions_window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(button_frame, text="Open Google Cloud Console",
                 command=lambda: webbrowser.open("https://console.cloud.google.com/")).pack(side=tk.LEFT)

    def load_recipients(self):
        """Load recipients from CSV file."""
        if not self.csv_path_var.get() or not os.path.exists(self.csv_path_var.get()):
            messagebox.showerror("Error", "Please select a valid CSV file first.")
            return

        if not self.pdf_dir_var.get() or not os.path.exists(self.pdf_dir_var.get()):
            messagebox.showerror("Error", "Please select a valid PDF directory first.")
            return

        try:
            self.recipients = []
            csv_path = Path(self.csv_path_var.get())
            pdf_dir = Path(self.pdf_dir_var.get())

            with open(csv_path, 'r', encoding='utf-8') as file:
                csv_reader = csv.DictReader(file)

                # Check for required columns
                required_columns = ['Full Name', 'Email Address']
                if not all(col in csv_reader.fieldnames for col in required_columns):
                    messagebox.showerror("Error", f"CSV must contain columns: {required_columns}\nFound: {csv_reader.fieldnames}")
                    return

                for row_num, row in enumerate(csv_reader, start=2):
                    full_name = row['Full Name'].strip()
                    email_address = row['Email Address'].strip()

                    if not full_name or not email_address:
                        continue

                    # Find corresponding PDF
                    pdf_filename = f"{full_name.upper()}.pdf"
                    pdf_path = pdf_dir / pdf_filename

                    recipient = Recipient(
                        full_name=full_name,
                        email_address=email_address,
                        pdf_path=str(pdf_path) if pdf_path.exists() else None,
                        status=EmailStatus.PDF_MISSING if not pdf_path.exists() else EmailStatus.PENDING
                    )

                    if not pdf_path.exists():
                        recipient.error_message = f"PDF file not found: {pdf_filename}"

                    self.recipients.append(recipient)

            # Update display
            self.refresh_recipients_display()
            self.update_recipients_count()

            messagebox.showinfo("Success", f"Loaded {len(self.recipients)} recipients from CSV file.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV file: {str(e)}")

    def refresh_recipients_display(self):
        """Refresh the recipients display."""
        # Clear existing items
        for item in self.recipients_tree.get_children():
            self.recipients_tree.delete(item)

        # Add recipients to tree
        for recipient in self.recipients:
            pdf_status = "✓ Found" if recipient.pdf_path else "✗ Missing"
            send_status = recipient.status.value.replace('_', ' ').title()

            # Color coding
            if recipient.status == EmailStatus.SENT:
                tags = ("sent",)
            elif recipient.status == EmailStatus.FAILED:
                tags = ("failed",)
            elif recipient.status == EmailStatus.PDF_MISSING:
                tags = ("pdf_missing",)
            else:
                tags = ("pending",)

            self.recipients_tree.insert("", tk.END, values=(
                recipient.full_name,
                recipient.email_address,
                pdf_status,
                send_status
            ), tags=tags)

        # Configure tag colors
        self.recipients_tree.tag_configure("sent", background="#d4f6d4")
        self.recipients_tree.tag_configure("failed", background="#ffd4d4")
        self.recipients_tree.tag_configure("pdf_missing", background="#fff4d4")
        self.recipients_tree.tag_configure("pending", background="white")

        # Update summary
        self.update_summary_display()

    def update_recipients_count(self):
        """Update recipients count display."""
        count = len(self.recipients)
        pdf_found = sum(1 for r in self.recipients if r.pdf_path)
        self.recipients_count_var.set(f"{count} recipients loaded ({pdf_found} PDFs found)")

    def update_summary_display(self):
        """Update the summary display."""
        if not self.recipients:
            summary = "No recipients loaded."
        else:
            total = len(self.recipients)
            sent = sum(1 for r in self.recipients if r.status == EmailStatus.SENT)
            failed = sum(1 for r in self.recipients if r.status == EmailStatus.FAILED)
            pdf_missing = sum(1 for r in self.recipients if r.status == EmailStatus.PDF_MISSING)
            pending = sum(1 for r in self.recipients if r.status == EmailStatus.PENDING)

            summary = f"""Total Recipients: {total}
Emails Sent: {sent}
Failed: {failed}
PDF Missing: {pdf_missing}
Pending: {pending}"""

        self.summary_text.config(state=tk.NORMAL)
        self.summary_text.delete(1.0, tk.END)
        self.summary_text.insert(tk.END, summary)
        self.summary_text.config(state=tk.DISABLED)

    def preview_email(self):
        """Preview an email with sample data."""
        if not self.recipients:
            messagebox.showwarning("Warning", "Please load recipients first.")
            return

        # Use first recipient for preview
        sample_recipient = self.recipients[0]

        subject = self.subject_var.get()
        body_template = self.email_body_text.get(1.0, tk.END).strip()

        # Create personalized email
        first_name = sample_recipient.full_name.split()[0]
        personalized_body = f"Hello {first_name},\n\n{body_template}"

        # Show preview window
        preview_window = tk.Toplevel(self.root)
        preview_window.title("Email Preview")
        preview_window.geometry("600x500")

        # Preview content
        preview_frame = tk.Frame(preview_window)
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        tk.Label(preview_frame, text="EMAIL PREVIEW", font=("Arial", 14, "bold")).pack(pady=10)

        tk.Label(preview_frame, text=f"To: {sample_recipient.email_address}",
                font=("Arial", 10)).pack(anchor=tk.W, pady=2)
        tk.Label(preview_frame, text=f"Subject: {subject}",
                font=("Arial", 10)).pack(anchor=tk.W, pady=2)

        attachment_text = f"Attachment: {os.path.basename(sample_recipient.pdf_path)}" if sample_recipient.pdf_path else "Attachment: MISSING"
        tk.Label(preview_frame, text=attachment_text,
                font=("Arial", 10)).pack(anchor=tk.W, pady=2)

        tk.Label(preview_frame, text="Body:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))

        body_text = tk.Text(preview_frame, height=15, font=("Arial", 11), wrap=tk.WORD)
        body_text.pack(fill=tk.BOTH, expand=True, pady=5)
        body_text.insert(tk.END, personalized_body)
        body_text.config(state=tk.DISABLED)

        # Send test email button
        if self.test_email_var.get():
            tk.Button(preview_frame, text=f"Send Test Email to {self.test_email_var.get()}",
                     command=lambda: self.send_test_email(preview_window)).pack(pady=10)

    def send_test_email(self, preview_window):
        """Send a test email."""
        if not self.is_authenticated:
            messagebox.showerror("Error", "Please authenticate with Gmail first.")
            return

        if not self.test_email_var.get():
            messagebox.showerror("Error", "Please enter a test email address.")
            return

        if not self.recipients:
            messagebox.showerror("Error", "Please load recipients first.")
            return

        # Use first recipient for test
        sample_recipient = self.recipients[0]
        if not sample_recipient.pdf_path:
            messagebox.showerror("Error", "Cannot send test email - PDF file missing for sample recipient.")
            return

        try:
            subject = self.subject_var.get()
            body_template = self.email_body_text.get(1.0, tk.END).strip()
            first_name = sample_recipient.full_name.split()[0]
            personalized_body = f"Hello {first_name},\n\n{body_template}\n\n[This is a test email]"

            message = self.gmail_sender.create_message_with_attachment(
                to=self.test_email_var.get(),
                subject=f"[TEST] {subject}",
                body=personalized_body,
                attachment_path=sample_recipient.pdf_path
            )

            if message and self.gmail_sender.send_message(message):
                messagebox.showinfo("Success", f"Test email sent to {self.test_email_var.get()}")
                preview_window.destroy()
            else:
                messagebox.showerror("Error", "Failed to send test email.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to send test email: {str(e)}")

    def run_pre_send_checks(self):
        """Run pre-send validation checks."""
        checks = []

        # Check authentication
        if self.is_authenticated:
            checks.append("✓ Gmail authentication: OK")
        else:
            checks.append("✗ Gmail authentication: NOT AUTHENTICATED")

        # Check files
        if os.path.exists(self.csv_path_var.get()):
            checks.append("✓ CSV file: Found")
        else:
            checks.append("✗ CSV file: Not found")

        if os.path.exists(self.pdf_dir_var.get()):
            checks.append("✓ PDF directory: Found")
        else:
            checks.append("✗ PDF directory: Not found")

        # Check recipients
        if self.recipients:
            total = len(self.recipients)
            with_pdf = sum(1 for r in self.recipients if r.pdf_path)
            without_pdf = total - with_pdf

            checks.append(f"✓ Recipients loaded: {total}")
            checks.append(f"✓ Recipients with PDFs: {with_pdf}")
            if without_pdf > 0:
                checks.append(f"⚠ Recipients without PDFs: {without_pdf} (will be skipped)")
        else:
            checks.append("✗ Recipients: Not loaded")

        # Check email template
        if self.subject_var.get().strip():
            checks.append("✓ Email subject: Set")
        else:
            checks.append("✗ Email subject: Empty")

        if self.email_body_text.get(1.0, tk.END).strip():
            checks.append("✓ Email body: Set")
        else:
            checks.append("✗ Email body: Empty")

        # Display results
        self.check_results.config(state=tk.NORMAL)
        self.check_results.delete(1.0, tk.END)
        self.check_results.insert(tk.END, "\n".join(checks))
        self.check_results.config(state=tk.DISABLED)

    def start_sending(self):
        """Start sending emails."""
        # Update config from GUI
        self.update_config_from_gui()

        # Validation
        if not self.is_authenticated:
            messagebox.showerror("Error", "Please authenticate with Gmail first.")
            return

        if not self.recipients:
            messagebox.showerror("Error", "Please load recipients first.")
            return

        # Count recipients that can be sent
        sendable = [r for r in self.recipients if r.pdf_path and r.status in [EmailStatus.PENDING, EmailStatus.FAILED]]
        if not sendable:
            messagebox.showwarning("Warning", "No recipients available for sending.")
            return

        # Confirmation
        if not self.test_mode_var.get():
            result = messagebox.askyesno("Confirm Sending",
                                       f"Ready to send emails to {len(sendable)} recipients.\n\nThis will send actual emails. Continue?")
            if not result:
                return

        # Start sending
        self.send_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.progress_var.set(0)

        # Clear log display
        self.log_display.delete(1.0, tk.END)

        # Start sending thread
        self.sending_thread = threading.Thread(target=self.send_emails_worker, daemon=True)
        self.sending_thread.start()

    def send_emails_worker(self):
        """Worker thread for sending emails."""
        try:
            sendable_recipients = [r for r in self.recipients
                                 if r.pdf_path and r.status in [EmailStatus.PENDING, EmailStatus.FAILED]]

            total_count = len(sendable_recipients)
            sent_count = 0
            failed_count = 0

            self.progress_q.put(("status", f"Starting to send {total_count} emails..."))

            for i, recipient in enumerate(sendable_recipients):
                # Check if we should stop
                if hasattr(self, 'stop_sending_flag') and self.stop_sending_flag:
                    self.progress_q.put(("status", "Sending stopped by user."))
                    break

                try:
                    self.progress_q.put(("status", f"Sending to {recipient.email_address} ({i+1}/{total_count})"))

                    # Create personalized email
                    subject = self.config.subject
                    first_name = recipient.full_name.split()[0]
                    body_template = self.config.email_body_template
                    personalized_body = f"Hello {first_name},\n\n{body_template}"

                    # Test mode handling
                    if self.config.test_mode:
                        self.progress_q.put(("log", f"TEST MODE: Would send to {recipient.email_address}"))
                        if self.config.test_email:
                            # Send to test email instead
                            to_email = self.config.test_email
                            subject = f"[TEST] {subject}"
                            personalized_body += f"\n\n[This is a test email for: {recipient.full_name}]"
                        else:
                            # Just log what would be sent
                            recipient.status = EmailStatus.SENT
                            sent_count += 1
                            self.progress_q.put(("recipient_update", recipient))
                            time.sleep(0.1)  # Small delay for demo
                            continue
                    else:
                        to_email = recipient.email_address

                    # Create and send message
                    message = self.gmail_sender.create_message_with_attachment(
                        to=to_email,
                        subject=subject,
                        body=personalized_body,
                        attachment_path=recipient.pdf_path
                    )

                    if message and self.gmail_sender.send_message(message):
                        recipient.status = EmailStatus.SENT
                        recipient.sent_timestamp = datetime.now().isoformat()
                        sent_count += 1
                        self.progress_q.put(("log", f"✓ Sent to {recipient.email_address}"))
                    else:
                        recipient.status = EmailStatus.FAILED
                        recipient.error_message = "Failed to send via Gmail API"
                        failed_count += 1
                        self.progress_q.put(("log", f"✗ Failed to send to {recipient.email_address}"))

                    # Update progress
                    progress_percent = ((i + 1) / total_count) * 100
                    self.progress_q.put(("progress", progress_percent))
                    self.progress_q.put(("recipient_update", recipient))

                    # Delay between emails
                    if i < total_count - 1:  # Don't delay after last email
                        time.sleep(self.config.delay_between_emails)

                except Exception as e:
                    recipient.status = EmailStatus.FAILED
                    recipient.error_message = str(e)
                    failed_count += 1
                    self.progress_q.put(("log", f"✗ Error sending to {recipient.email_address}: {str(e)}"))
                    continue

            # Final status
            self.progress_q.put(("status", f"Completed! Sent: {sent_count}, Failed: {failed_count}"))
            self.progress_q.put(("sending_complete", sent_count, failed_count))

        except Exception as e:
            self.progress_q.put(("error", f"Sending failed: {str(e)}"))

    def stop_sending(self):
        """Stop email sending."""
        self.stop_sending_flag = True
        self.stop_button.config(state=tk.DISABLED)

    def check_progress_queue(self):
        """Check for updates from the sending thread."""
        try:
            while True:
                item = self.progress_q.get_nowait()
                msg_type = item[0]

                if msg_type == "auth_result":
                    success = item[1]
                    if success:
                        self.is_authenticated = True
                        self.auth_status_var.set("✓ Authenticated")
                        self.auth_status_label.config(fg="green")
                        messagebox.showinfo("Success", "Gmail authentication successful!")
                    else:
                        self.auth_status_var.set("✗ Authentication Failed")
                        self.auth_status_label.config(fg="red")
                        messagebox.showerror("Error", "Gmail authentication failed. Please check your credentials file and try again.")

                    self.auth_button.config(state=tk.NORMAL)

                elif msg_type == "status":
                    self.status_var.set(item[1])

                elif msg_type == "progress":
                    self.progress_var.set(item[1])

                elif msg_type == "log":
                    self.log_display.insert(tk.END, f"{datetime.now().strftime('%H:%M:%S')} - {item[1]}\n")
                    self.log_display.see(tk.END)

                elif msg_type == "recipient_update":
                    self.refresh_recipients_display()

                elif msg_type == "sending_complete":
                    self.send_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                    sent_count, failed_count = item[1], item[2]
                    messagebox.showinfo("Sending Complete",
                                      f"Email sending completed!\n\nSent: {sent_count}\nFailed: {failed_count}")

                elif msg_type == "error":
                    self.send_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                    messagebox.showerror("Error", item[1])

        except queue.Empty:
            pass

        # Schedule next check
        self.root.after(100, self.check_progress_queue)

    def view_report(self):
        """View sending report."""
        if not self.recipients:
            messagebox.showwarning("Warning", "No recipients loaded.")
            return

        # Generate report
        report_window = tk.Toplevel(self.root)
        report_window.title("Sending Report")
        report_window.geometry("800x600")

        report_text = scrolledtext.ScrolledText(report_window, font=("Courier", 10))
        report_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create report content
        total = len(self.recipients)
        sent = sum(1 for r in self.recipients if r.status == EmailStatus.SENT)
        failed = sum(1 for r in self.recipients if r.status == EmailStatus.FAILED)
        pdf_missing = sum(1 for r in self.recipients if r.status == EmailStatus.PDF_MISSING)
        pending = sum(1 for r in self.recipients if r.status == EmailStatus.PENDING)

        report = f"""EMAIL SENDING REPORT
{'='*50}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

SUMMARY:
Total Recipients: {total}
Emails Sent: {sent}
Failed: {failed}
PDF Missing: {pdf_missing}
Pending: {pending}

DETAILED BREAKDOWN:
{'-'*30}
"""

        # Add detailed breakdown
        for status in EmailStatus:
            recipients_with_status = [r for r in self.recipients if r.status == status]
            if recipients_with_status:
                report += f"\n{status.value.upper().replace('_', ' ')} ({len(recipients_with_status)}):\n"
                for recipient in recipients_with_status:
                    report += f"  • {recipient.full_name} ({recipient.email_address})"
                    if recipient.error_message:
                        report += f" - {recipient.error_message}"
                    report += "\n"

        report_text.insert(tk.END, report)
        report_text.config(state=tk.DISABLED)

    def update_config_from_gui(self):
        """Update configuration from GUI values."""
        self.config.subject = self.subject_var.get()
        self.config.email_body_template = self.email_body_text.get(1.0, tk.END).strip()
        self.config.csv_file_path = self.csv_path_var.get()
        self.config.pdf_directory = self.pdf_dir_var.get()
        self.config.test_mode = self.test_mode_var.get()
        self.config.test_email = self.test_email_var.get()
        self.config.delay_between_emails = self.delay_var.get()
        self.config.gmail_credentials_path = self.cred_path_var.get()

    def save_config(self):
        """Save configuration to file."""
        self.update_config_from_gui()
        self.config.last_window_geometry = self.root.geometry()

        try:
            config_data = asdict(self.config)
            with open("email_sender_config.json", "w") as f:
                json.dump(config_data, f, indent=2)
            messagebox.showinfo("Success", "Configuration saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save configuration: {str(e)}")

    def load_config(self):
        """Load configuration from file."""
        try:
            if os.path.exists("email_sender_config.json"):
                with open("email_sender_config.json", "r") as f:
                    config_data = json.load(f)

                # Update config object
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)

                # Update GUI
                self.subject_var.set(self.config.subject)
                self.csv_path_var.set(self.config.csv_file_path)
                self.pdf_dir_var.set(self.config.pdf_directory)
                self.test_email_var.set(self.config.test_email)
                self.test_mode_var.set(self.config.test_mode)
                self.delay_var.set(self.config.delay_between_emails)
                self.cred_path_var.set(self.config.gmail_credentials_path)
                self.email_body_text.delete(1.0, tk.END)
                self.email_body_text.insert(tk.END, self.config.email_body_template)

        except Exception as e:
            pass  # Silent fail for missing config

    def load_config_from_file(self):
        """Load configuration from selected file."""
        filename = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, "r") as f:
                    config_data = json.load(f)

                # Update config and GUI
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)

                # Update GUI elements
                self.subject_var.set(self.config.subject)
                self.csv_path_var.set(self.config.csv_file_path)
                self.pdf_dir_var.set(self.config.pdf_directory)
                self.test_email_var.set(self.config.test_email)
                self.test_mode_var.set(self.config.test_mode)
                self.delay_var.set(self.config.delay_between_emails)
                self.cred_path_var.set(self.config.gmail_credentials_path)
                self.email_body_text.delete(1.0, tk.END)
                self.email_body_text.insert(tk.END, self.config.email_body_template)

                messagebox.showinfo("Success", "Configuration loaded successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load configuration: {str(e)}")

    def reset_config(self):
        """Reset configuration to defaults."""
        result = messagebox.askyesno("Confirm Reset", "Reset all settings to defaults?")
        if result:
            self.config = AppConfig()
            # Update GUI with defaults
            self.subject_var.set(self.config.subject)
            self.csv_path_var.set(self.config.csv_file_path)
            self.pdf_dir_var.set(self.config.pdf_directory)
            self.test_email_var.set(self.config.test_email)
            self.test_mode_var.set(self.config.test_mode)
            self.delay_var.set(self.config.delay_between_emails)
            self.cred_path_var.set(self.config.gmail_credentials_path)
            self.email_body_text.delete(1.0, tk.END)
            self.email_body_text.insert(tk.END, self.config.email_body_template)

    def show_dependency_error(self):
        """Show error about missing Google API dependencies."""
        error_msg = """Google API libraries not found!

To use this application, you need to install the required packages:

pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

Or install from requirements.txt:
pip install -r requirements.txt

Please install these packages and restart the application."""

        messagebox.showerror("Missing Dependencies", error_msg)

    def on_closing(self):
        """Handle application closing."""
        # Save configuration
        try:
            self.update_config_from_gui()
            self.config.last_window_geometry = self.root.geometry()
            self.save_config()
        except:
            pass

        # Stop any running threads
        if hasattr(self, 'stop_sending_flag'):
            self.stop_sending_flag = True

        self.root.destroy()

    def run(self):
        """Start the GUI application."""
        self.load_config()
        self.root.mainloop()


def main():
    """Main entry point."""
    app = GmailBulkSenderGUI()
    app.run()


if __name__ == "__main__":
    main()