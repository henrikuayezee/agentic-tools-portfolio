# Quick Setup Guide - Google Sheets API Credentials

## Problem
You're seeing this error:
```
Failed to authenticate with Google Sheets: Service account info was not in the expected format
```

This means you need to set up Google Sheets API credentials.

## Solution: Get Google Sheets API Credentials

### Step 1: Go to Google Cloud Console

1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Sign in with your Google account

### Step 2: Create or Select a Project

1. Click the project dropdown at the top of the page
2. Click **"New Project"**
3. Give it a name like "CVAT Automation"
4. Click **"Create"**
5. Wait for the project to be created, then select it

### Step 3: Enable Google Sheets API

1. In the left sidebar, click **"APIs & Services"** → **"Library"**
2. Search for **"Google Sheets API"**
3. Click on it
4. Click **"Enable"** button
5. Wait for it to enable

### Step 4: Create Service Account

1. In the left sidebar, click **"APIs & Services"** → **"Credentials"**
2. Click **"+ CREATE CREDENTIALS"** at the top
3. Select **"Service Account"**
4. Fill in the details:
   - **Service account name**: `cvat-automation`
   - **Service account ID**: (auto-filled)
   - **Description**: `Service account for CVAT email automation`
5. Click **"CREATE AND CONTINUE"**
6. For "Grant this service account access to project":
   - Select role: **"Editor"** (or just skip this step)
7. Click **"CONTINUE"**
8. Click **"DONE"**

### Step 5: Create and Download Credentials (JSON Key)

1. You'll see your service account in the list
2. Click on the **service account email** (looks like: ***REDACTED_EMAIL***)
3. Go to the **"Keys"** tab
4. Click **"ADD KEY"** → **"Create new key"**
5. Choose **"JSON"** format
6. Click **"CREATE"**
7. A JSON file will download automatically

### Step 6: Save the Credentials File

1. Rename the downloaded file to **`credentials.json`**
2. Move it to your project folder:
   ```
   C:\Users\Henry\Desktop\CVAT Account Automation\credentials.json
   ```

### Step 7: Share Your Google Sheet with the Service Account

This is **VERY IMPORTANT** - without this step, the tool cannot access your spreadsheet!

1. Open the downloaded `credentials.json` file
2. Find the line with `"client_email"` - it looks like:
   ```json
   "client_email": "***REDACTED_EMAIL***"
   ```
3. Copy that email address
4. Open your Google Spreadsheet
5. Click the **"Share"** button (top right)
6. Paste the service account email
7. Set permission to **"Viewer"** (read-only is enough)
8. **Uncheck** "Notify people" (it's a service account, not a person)
9. Click **"Share"** or **"Send"**

### Step 8: Get Your Google Sheet ID

1. Open your Google Spreadsheet
2. Look at the URL in your browser:
   ```
   https://docs.google.com/spreadsheets/d/1a2b3c4d5e6f7g8h9i0j/edit
                                        ^^^^^^^^^^^^^^^^^^^^
                                        This is your Sheet ID
   ```
3. Copy the Sheet ID (the long string between `/d/` and `/edit`)

### Step 9: Update Your .env File

1. Open the `.env` file in your project folder (if it doesn't exist, copy from `.env.example`)
2. Update these lines:
   ```env
   CVAT_URL=https://cvat.ayadata.ai
   CVAT_USERNAME=your_admin_username
   CVAT_PASSWORD=your_admin_password

   GOOGLE_SHEET_ID=paste_your_sheet_id_here
   GOOGLE_CREDENTIALS_FILE=credentials.json
   EMAIL_COLUMN_NAME=Email
   ```

### Step 10: Test the Setup

Run the GUI again:
```bash
python gui.py
```

Or test with the command line:
```bash
python main.py --dry-run
```

## What Your credentials.json Should Look Like

The file should have this structure:
```json
{
  "type": "service_account",
  "project_id": "your-project-id",
  "private_key_id": "...",
  "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n",
  "client_email": "***REDACTED_EMAIL***",
  "client_id": "...",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "...",
  "universe_domain": "googleapis.com"
}
```

## Common Issues

### ❌ "Spreadsheet not found"
- Make sure you shared the spreadsheet with the service account email
- Check that the Sheet ID in `.env` is correct

### ❌ "Permission denied"
- The service account needs at least "Viewer" access to the spreadsheet
- Re-share the spreadsheet with the service account email

### ❌ "credentials.json not found"
- Make sure the file is in the same folder as `gui.py`
- Check the filename is exactly `credentials.json` (not `credentials.json.txt`)

### ❌ "Invalid credentials format"
- Make sure you downloaded the JSON key, not the P12 key
- Open the file and verify it looks like the example above

## Security Note

⚠️ **IMPORTANT**: Never share or commit your `credentials.json` file!
- It contains private keys that give access to your Google account
- The `.gitignore` file already excludes it from version control
- Keep it secure and local to your machine

## Quick Checklist

- ✅ Created Google Cloud project
- ✅ Enabled Google Sheets API
- ✅ Created service account
- ✅ Downloaded credentials.json file
- ✅ Saved credentials.json in project folder
- ✅ Copied service account email from credentials.json
- ✅ Shared Google Sheet with service account email
- ✅ Copied Sheet ID from spreadsheet URL
- ✅ Updated .env file with Sheet ID
- ✅ Tested the setup

## Need More Help?

If you're still having issues:
1. Check that all files are in the correct location
2. Verify the credentials.json format matches the example
3. Make sure the spreadsheet is shared with the service account
4. Try running `python main.py --list-worksheets` to test connection

---

Once you complete these steps, you'll be able to run the automation tool successfully!
