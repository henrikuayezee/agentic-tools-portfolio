# Gmail Bulk Email Sender Setup Instructions

## Prerequisites
- Python 3.7 or higher
- Gmail account
- Google Cloud Project (free)

## 1. Install Required Packages
```bash
pip install -r requirements.txt
```

## 2. Google Cloud Console Setup

### Step 1: Create a Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter project name (e.g., "Email Automation") → "Create"

### Step 2: Enable Gmail API
1. In your project, go to "APIs & Services" → "Library"
2. Search for "Gmail API" → Click on it → "Enable"

### Step 3: Configure OAuth Consent Screen
1. Go to "APIs & Services" → "OAuth consent screen"
2. Choose "External" (unless you have a Google Workspace) → "Create"
3. Fill in required fields:
   - App name: "Email Automation" (or your choice)
   - User support email: Your email
   - Developer contact email: Your email
4. Click "Save and Continue"
5. Skip "Scopes" → "Save and Continue"
6. Add test users (add your own email) → "Save and Continue"

### Step 4: Create Credentials
1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth 2.0 Client IDs"
3. Application type: "Desktop application"
4. Name: "Gmail Automation" (or your choice)
5. Click "Create"
6. **IMPORTANT**: Download the JSON file
7. Rename it to `credentials.json` and place it in the same folder as `gmail_bulk_sender.py`

## 3. Prepare Your Files

### CSV File Format
Create a CSV file with exactly these column headers:
```
Full Name,Email Address
John Smith,***REDACTED_EMAIL***
Jane Doe,***REDACTED_EMAIL***
```

### PDF Files
- Place all PDF files in a single directory
- Name each PDF file exactly as the person's full name in **ALL CAPS**
- Example: If CSV has "John Smith", the PDF should be "JOHN SMITH.pdf"

## 4. Running the Script

### First Run (Authentication)
```bash
python gmail_bulk_sender.py
```

The first time you run it:
1. A browser window will open for Google authentication
2. Sign in with your Gmail account
3. Click "Advanced" → "Go to [App Name] (unsafe)" if you see a warning
4. Click "Allow" to grant permissions
5. The browser will show "The authentication flow has completed"

### Script Prompts
The script will ask you for:
1. **CSV file path**: Full path to your CSV file
2. **PDF directory path**: Full path to folder containing PDFs
3. **Email body**: Your email message (press Enter twice when done)
4. **Test mode**: Recommended for first run
5. **Delay**: Seconds between emails (default: 2)

## 5. Test Mode (Recommended)
Always run in test mode first:
- Preview emails without sending
- Send test emails to your own address
- Verify PDF attachments work correctly

## 6. Production Run
After testing:
- Run again without test mode
- Monitor the log files for progress
- Script can be interrupted (Ctrl+C) and resumed later

## 7. Generated Files
The script creates:
- `email_sender_[timestamp].log`: Detailed log of all operations
- `email_progress.json`: Progress tracking for resume capability
- `email_report_[timestamp].txt`: Final summary report
- `token.pickle`: Saved authentication token (don't delete)

## 8. Resume Capability
If the script is interrupted:
- Run it again with the same settings
- It will automatically skip already sent emails
- Continue from where it left off

## 9. Rate Limiting
- Default: 2 seconds between emails
- Increase delay if you hit rate limits
- Gmail allows ~100-500 emails per day for new accounts
- Established accounts can send more

## 10. Troubleshooting

### "Credentials file not found"
- Make sure `credentials.json` is in the script directory
- Download it again from Google Cloud Console

### "Authentication failed"
- Delete `token.pickle` and re-authenticate
- Check OAuth consent screen is configured
- Ensure Gmail API is enabled

### "PDF not found" errors
- Check PDF filenames exactly match full names in CAPS
- Verify PDF directory path is correct
- Check for extra spaces or special characters

### Rate limiting issues
- Increase delay between emails
- Reduce batch size
- Wait 24 hours and retry

## Sample File Structure
```
your-folder/
├── gmail_bulk_sender.py
├── requirements.txt
├── credentials.json
├── recipients.csv
├── pdfs/
│   ├── JOHN SMITH.pdf
│   ├── JANE DOE.pdf
│   └── ...
└── (generated files will appear here)
```

## Security Notes
- Keep `credentials.json` secure (contains your API keys)
- Don't share `token.pickle` (contains your access token)
- Test with a small batch first
- Be aware of Gmail's sending limits