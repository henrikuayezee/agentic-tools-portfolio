# MIT Screen Recorder

A Python screen recording application that captures screenshots every second along with user interactions (mouse clicks and keyboard events), storing everything in a SQLite database.

## Features

- **User Authentication**: Simple username-based login
- **Task Description**: Enter a description for your recording session
- **Screen Capture**: Takes screenshots of the entire screen every second
- **Event Tracking**: Records mouse clicks and keyboard events with timestamps
- **Database Storage**: Saves all data to SQLite database files in the `data` folder
- **Automatic File Management**: Creates timestamped database files

## Installation

1. Make sure you have Python 3.7+ installed
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

1. Run the application:

```bash
python screen_recorder.py
```

2. **Login**: Enter any username and click "Login"

3. **Set Task Description**: Enter a description of what you'll be recording

4. **Start Recording**: Click "Start Recording" to begin capturing screenshots and events

5. **Stop Recording**: Click "Stop Recording" to finish and save the session

## Output

The application creates a SQLite database file in the `data` folder with the following structure:

- **Filename Format**: `{user_id}_{timestamp}.db`
- **Tables**:
  - `system_info`: Application metadata
  - `task_info`: Recording session details
  - `image_data`: Screenshots stored as JPEG blobs
  - `text_events`: Mouse clicks and keyboard events

## Database Schema

### system_info
- `key` (TEXT): Configuration key
- `value` (TEXT): Configuration value

### task_info
- `task_id` (INTEGER): Primary key
- `db_filename` (TEXT): Database filename
- `task_description` (TEXT): User-provided task description
- `start_time` (TEXT): Recording start time
- `user_id` (TEXT): User identifier

### image_data
- `timestamp` (TEXT): Screenshot timestamp (YYYY-MM-DD-HH-MM-SS-mmm)
- `user_id` (TEXT): User identifier
- `screenshot` (BLOB): JPEG image data

### text_events
- `timestamp` (TEXT): Event timestamp
- `user_id` (TEXT): User identifier
- `event` (TEXT): Event description (click(x,y), key_press(key), key_release(key))

## Requirements

- Python 3.7+
- Pillow (PIL) for screenshot capture
- pynput for mouse and keyboard event tracking
- tkinter (usually included with Python) for GUI
- sqlite3 (included with Python) for database operations

## Notes

- The application captures the entire screen every second during recording
- Mouse clicks are recorded with pixel coordinates
- Keyboard events include both press and release actions
- All events are timestamped with millisecond precision
- The `data` folder is automatically created if it doesn't exist