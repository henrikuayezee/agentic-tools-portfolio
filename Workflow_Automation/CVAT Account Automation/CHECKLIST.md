# Setup Checklist

Use this checklist to track your setup progress. Check off each item as you complete it.

## 1. Python Environment
- [ ] Python 3.7+ installed
- [ ] Opened terminal/command prompt in project folder
- [ ] Ran: `pip install -r requirements.txt`
- [ ] All dependencies installed successfully

## 2. Google Sheets API Setup
- [ ] Went to [Google Cloud Console](https://console.cloud.google.com/)
- [ ] Created new project (or selected existing)
- [ ] Enabled Google Sheets API
- [ ] Created Service Account
- [ ] Downloaded JSON credentials file
- [ ] Renamed file to `credentials.json`
- [ ] Placed `credentials.json` in project folder

## 3. Google Sheet Configuration
- [ ] Opened `credentials.json` file
- [ ] Copied the `client_email` value (looks like: ***REDACTED_EMAIL***)
- [ ] Opened Google Spreadsheet
- [ ] Clicked "Share" button
- [ ] Pasted service account email
- [ ] Set permission to "Viewer"
- [ ] Unchecked "Notify people"
- [ ] Clicked "Share"

## 4. Get Sheet ID
- [ ] Opened Google Spreadsheet
- [ ] Copied Sheet ID from URL (the long string between `/d/` and `/edit`)
- [ ] Example: `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`

## 5. CVAT Credentials
- [ ] Have CVAT admin username and password
  - OR have CVAT API token
- [ ] Know the CVAT URL (default: https://cvat.ayadata.ai)

## 6. Environment Configuration
- [ ] Copied `.env.example` to `.env`
- [ ] Opened `.env` file in text editor
- [ ] Updated `CVAT_URL` (if different from default)
- [ ] Updated `CVAT_USERNAME` and `CVAT_PASSWORD` (or `CVAT_API_TOKEN`)
- [ ] Updated `GOOGLE_SHEET_ID` with your Sheet ID
- [ ] Updated `EMAIL_COLUMN_NAME` (default: "Email", or use column letter like "A")
- [ ] Saved `.env` file

## 7. Spreadsheet Setup
- [ ] Google Sheet has emails in a column
- [ ] Column has a header name (e.g., "Email") OR you're using column letter (e.g., "A")
- [ ] Emails are valid format (e.g., ***REDACTED_EMAIL***)
- [ ] Sheet is shared with service account

## 8. Test Setup
- [ ] Ran GUI: `python gui.py`
- [ ] GUI opened successfully
- [ ] Clicked "📋 List Worksheets" to test connection
- [ ] Worksheets displayed successfully
- [ ] OR ran CLI test: `python main.py --dry-run`

## 9. First Run
- [ ] Ran a dry-run test first
- [ ] Reviewed emails that will be processed
- [ ] Ran actual automation
- [ ] Emails successfully added to CVAT
- [ ] Checked `processed_emails.json` file was created

## Troubleshooting

If you encounter issues, check:

- [ ] `credentials.json` is in the correct folder
- [ ] `credentials.json` has correct format (JSON file with client_email, token_uri, etc.)
- [ ] Google Sheet is shared with the service account email
- [ ] Sheet ID in `.env` is correct
- [ ] CVAT credentials are correct
- [ ] Internet connection is working
- [ ] All dependencies are installed

## Files Checklist

Your project folder should have these files:

- [ ] `main.py` - CLI version
- [ ] `gui.py` - GUI version
- [ ] `config.py` - Configuration loader
- [ ] `sheets_reader.py` - Google Sheets integration
- [ ] `cvat_client.py` - CVAT API client
- [ ] `email_tracker.py` - Email tracking
- [ ] `requirements.txt` - Python dependencies
- [ ] `.env` - Your configuration (create from `.env.example`)
- [ ] `credentials.json` - Google API credentials (download from Google Cloud)
- [ ] `README.md` - Full documentation
- [ ] `SETUP_GUIDE.md` - Setup instructions
- [ ] `CHECKLIST.md` - This file
- [ ] `.gitignore` - Git ignore rules

## Quick Commands Reference

```bash
# Install dependencies
pip install -r requirements.txt

# Launch GUI
python gui.py

# Or use the batch file (Windows)
run_gui.bat

# CLI commands
python main.py                    # Process new emails
python main.py --dry-run          # Preview only
python main.py --force-all        # Process all emails
python main.py --list-worksheets  # List sheets
python main.py --stats            # Show statistics
```

---

**Status:** ⬜ Not Started | ⏳ In Progress | ✅ Complete

Mark your overall progress:
- [ ] Setup started
- [ ] Google Sheets API configured
- [ ] Environment file configured
- [ ] First test successful
- [ ] Ready to use!
