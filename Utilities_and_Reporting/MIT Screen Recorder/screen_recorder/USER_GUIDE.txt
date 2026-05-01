# Screen Recorder - User Guide

## Overview
The Screen Recorder is a desktop application that captures screenshots and user interactions (mouse clicks and keyboard events) for research and analysis purposes.

## System Requirements
- Windows operating system
- Python 3.x with required dependencies (if running from source)
- Valid 12-digit username from username.txt

## Getting Started

### 1. Launch the Application
- Double-click the executable file (.exe)
- The application window will open with the title "Screen Recorder"

### 2. Login Process
- Enter your **12-digit username** in the login field
- Your username must be exactly 12 digits (numbers only)
- Your username must be in the authorized list (username.txt file)
- Click "Login" or press Enter to proceed

**Note**: If you receive an error, verify that:
- Your username is exactly 12 digits
- Your username exists in the authorized list
- The username.txt file is present in the application folder

### 3. Recording Setup
After successful login:
- Enter a **Task Description** that explains what you'll be doing during the recording
- This description helps identify the recording later

### 4. Start Recording
- Click "Start Recording" to begin
- The timer will start showing elapsed time (HH:MM:SS format)
- The application will now:
  - Take a screenshot every second
  - Record all mouse clicks with coordinates
  - Record all keyboard key presses and releases

### 5. During Recording
- Continue with your normal computer activities
- The red timer shows how long you've been recording
- All interactions are automatically captured
- **Do not close the application while recording**

### 6. Stop Recording
- Click "Stop Recording" when finished
- The application will:
  - Stop capturing screenshots and events
  - Save all data to a database file
  - Display the file location where your recording is saved

## Output Files

### Database Location
Recordings are saved in: `data/[your_username]/[username]_[timestamp].db`

## Important Notes

### Privacy and Data
- This application captures everything visible on your screen
- All keyboard input is recorded (including passwords)
- Use only for authorized tasks
- Ensure sensitive information is not displayed during recording

### Best Practices
- Keep recordings focused on specific tasks
- Stop recording when finished with the task
- Verify the database file was created successfully

### Troubleshooting

**Login Issues:**
- Verify username is exactly 12 digits
- Check that username.txt file exists
- Contact administrator if username not in authorized list

**Recording Issues:**
- Ensure task description is entered before starting
- Don't minimize or close the application during recording
- If recording stops unexpectedly, restart the application

**File Not Found:**
- Check the data folder in the application directory
- Look for your username folder within the data directory
- Database files are named with timestamp for uniqueness

## Support
For technical issues or questions about authorization, contact your ***REDACTED_EMAIL***