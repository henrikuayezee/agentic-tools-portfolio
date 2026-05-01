# CVAT Email Automation Tool

Automatically add email addresses from Google Sheets to your CVAT workspace. This tool tracks processed emails to avoid duplicates and can run both manually and automatically.

## Features

- ✨ **Graphical User Interface (GUI)** - Easy-to-use visual interface
- 📊 Read emails from Google Sheets
- 👥 Add users to CVAT with "worker" role
- 📝 Track processed emails to avoid duplicates
- 🔍 Dry-run mode to preview changes
- 🔄 Force mode to reprocess all emails
- ✉️ Email validation
- 📋 Detailed logging and error handling
- 💻 Command-line interface also available

## Prerequisites

- Python 3.7 or higher
- CVAT admin credentials or API token
- Google Sheets API credentials (service account)
- Access to the CVAT workspace

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing one)
3. Enable the Google Sheets API
4. Create a Service Account:
   - Go to "IAM & Admin" > "Service Accounts"
   - Click "Create Service Account"
   - Give it a name (e.g., "cvat-automation")
   - Grant it "Editor" role
   - Click "Done"
5. Create credentials:
   - Click on the service account you just created
   - Go to "Keys" tab
   - Click "Add Key" > "Create new key"
   - Choose JSON format
   - Save the file as `credentials.json` in the project directory
6. Share your Google Sheet with the service account email:
   - Open your Google Sheet
   - Click "Share"
   - Add the service account email (found in credentials.json as "client_email")
   - Give it "Viewer" access

### 3. Configure Environment Variables

1. Copy the example environment file:
   ```bash
   copy .env.example .env
   ```

2. Edit `.env` file with your configuration:

   ```env
   # CVAT Configuration
   CVAT_URL=https://cvat.ayadata.ai
   CVAT_USERNAME=your_admin_username
   CVAT_PASSWORD=your_admin_password
   # Or use API token instead:
   # CVAT_API_TOKEN=your_api_token

   # Google Sheets Configuration
   GOOGLE_SHEET_ID=your_spreadsheet_id_here
   GOOGLE_CREDENTIALS_FILE=credentials.json
   EMAIL_COLUMN_NAME=Email

   # Organization ID (if needed)
   CVAT_ORGANIZATION_ID=
   ```

   **How to get your Google Sheet ID:**
   - Open your Google Sheet
   - Look at the URL: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`
   - Copy the SHEET_ID part

### 4. Prepare Your Google Sheet

Your spreadsheet should have a column with email addresses. The tool can read emails using either:

**Option 1: Column Name** (default)
- Set `EMAIL_COLUMN_NAME=Email` in `.env`
- The tool will look for a column header named "Email"

**Option 2: Column Letter**
- Set `EMAIL_COLUMN_NAME=A` (or B, C, AA, etc.) in `.env`
- The tool will read from that specific column (skips header row)

Example spreadsheet structure:

| A (Name) | B (Email) | C (Department) |
|------|-------|-----------|
| John Doe | ***REDACTED_EMAIL*** | Engineering |
| Jane Smith | ***REDACTED_EMAIL*** | Design |

For this example, you could use either:
- `EMAIL_COLUMN_NAME=Email` (column name)
- `EMAIL_COLUMN_NAME=B` (column letter)

## Usage

You can use either the **Graphical Interface (GUI)** or the **Command Line Interface (CLI)**.

### 🖥️ Graphical User Interface (Recommended)

Launch the GUI application:

```bash
python gui.py
```

The GUI provides:
- 📝 Easy configuration editing
- 📊 Real-time statistics
- 📋 List worksheets button
- 🔍 Dry-run and force-all options
- 📜 Live log viewer
- ✅ User-friendly operation

**GUI Features:**
1. **Configuration** - Edit CVAT URL, Google Sheet ID, Email Column, and Worksheet
2. **Options** - Check boxes for "Process all emails" and "Dry run" modes
3. **Statistics** - View total processed emails and last update time
4. **Buttons**:
   - ▶ Run Automation - Start the automation process
   - 📋 List Worksheets - See all available worksheets
   - 📊 Refresh Statistics - Update tracking statistics
   - 🗑 Clear Log - Clear the log display
5. **Live Log** - Watch the automation progress in real-time

### 💻 Command Line Interface

#### Basic Usage (Process New Emails Only)

Run the tool to process only new emails that haven't been added yet:

```bash
python main.py
```

This will:
- Read emails from the first worksheet
- Filter out already processed emails
- Add only new emails to CVAT
- Track processed emails in `processed_emails.json`

#### Dry Run Mode (Preview Changes)

Preview what would be processed without making changes:

```bash
python main.py --dry-run
```

#### Force Mode (Process All Emails)

Reprocess all emails from the spreadsheet, ignoring tracking:

```bash
python main.py --force-all
```

#### Use Specific Worksheet

If your spreadsheet has multiple sheets, specify which one to use:

```bash
python main.py --worksheet "Sheet2"
```

#### List Available Worksheets

See all worksheets in your spreadsheet:

```bash
python main.py --list-worksheets
```

#### View Statistics

Check how many emails have been processed:

```bash
python main.py --stats
```

## Command Line Options

```
--force-all          Process all emails (ignore tracking)
--dry-run            Preview changes without making them
--worksheet NAME     Use specific worksheet (default: first sheet)
--list-worksheets    List all available worksheets
--stats              Show tracking statistics
```

## Automation Setup

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., daily at specific time)
4. Set action: Start a program
   - Program: `python`
   - Arguments: `C:\Users\Henry\Desktop\CVAT Account Automation\main.py`
   - Start in: `C:\Users\Henry\Desktop\CVAT Account Automation`

### Linux/Mac (Cron)

Add to crontab (`crontab -e`):

```bash
# Run every day at 9 AM
0 9 * * * cd /path/to/project && python3 main.py >> automation.log 2>&1
```

## How It Works

1. **Authentication**
   - Authenticates with Google Sheets API using service account
   - Authenticates with CVAT using username/password or API token

2. **Email Collection**
   - Reads emails from specified Google Sheet column
   - Validates email format
   - Removes duplicates

3. **Tracking**
   - Loads previously processed emails from `processed_emails.json`
   - Filters out emails that have already been added
   - Only processes new emails (unless `--force-all` is used)

4. **CVAT Invitation**
   - Invites users to CVAT with "worker" role
   - Handles errors gracefully
   - Updates tracking file after successful additions

## Troubleshooting

### "Spreadsheet not found"
- Check that `GOOGLE_SHEET_ID` is correct in `.env`
- Make sure you shared the sheet with the service account email

### "Authentication failed"
- Verify your CVAT credentials in `.env`
- Check if your account has admin permissions

### "Column 'Email' not found"
- Make sure your spreadsheet has a column matching `EMAIL_COLUMN_NAME`
- Update `EMAIL_COLUMN_NAME` in `.env` if your column has a different name

### "Invalid email format"
- The tool validates email addresses and skips invalid ones
- Check the console output for details on which emails were skipped

## File Structure

```
CVAT Account Automation/
├── main.py                 # Main automation script
├── config.py               # Configuration loader
├── sheets_reader.py        # Google Sheets integration
├── cvat_client.py          # CVAT API client
├── email_tracker.py        # Email tracking system
├── requirements.txt        # Python dependencies
├── .env                    # Configuration (create from .env.example)
├── .env.example            # Example configuration
├── credentials.json        # Google API credentials (from Google Cloud)
├── processed_emails.json   # Tracking file (auto-generated)
└── README.md              # This file
```

## Security Notes

- Never commit `.env` or `credentials.json` to version control
- Keep your CVAT credentials secure
- Rotate API tokens regularly
- Review the `.gitignore` file to ensure sensitive files are excluded

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the console output for error messages
3. Verify your configuration in `.env`

## License

This tool is provided as-is for internal use.
