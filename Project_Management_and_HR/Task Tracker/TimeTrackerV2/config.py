"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""


# Configuration for Time Tracker V2

# Google Drive Root Folder ID (Where project folders will be created)
# REPLACE THIS with the actual ID
DRIVE_ROOT_FOLDER_ID = "1zIb23EFV3Ub8EMo52Afg4F1g0BS_V-vd"

# Google Sheet ID (For project lists and logging)
# REPLACE THIS with the actual ID
SHEET_ID = "1tBm6qS-3uVe0V6auJ3IavNtrn7xxrennGb8EY-9vaoE"

# Service Account Credentials File Path
# This file should be placed in the same directory as the executable/script
CREDENTIALS_FILE = "credentials.json"

# App Settings
FPS = 1  # Frames per second for recording
VIDEO_SCALE = 1.0  # Scale factor for video recording (1.0 = original size)
RETRY_ATTEMPTS = 3 # Number of retries for API calls
