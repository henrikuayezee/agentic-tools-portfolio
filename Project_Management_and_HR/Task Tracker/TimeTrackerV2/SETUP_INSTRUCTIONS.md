# Setup Instructions for Time Tracker V2

## Important: OAuth Client ID Required

The app now uses **User OAuth** (like the working `db_file_processing` app), not Service Accounts.

### Step 1: Get OAuth Client ID Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project: `task-tracker-484508`
3. Go to **APIs & Services** → **Credentials**
4. Click **+ CREATE CREDENTIALS** → **OAuth client ID**
5. Application type: **Desktop app**
6. Name: `Time Tracker Desktop`
7. Click **CREATE**
8. Click **DOWNLOAD JSON**
9. Rename the downloaded file to `credentials.json`
10. Place it in the `TimeTrackerV2` folder (replace the existing Service Account file)

### Step 2: Configure the App

Edit `config.py`:
- `DRIVE_ROOT_FOLDER_ID`: Your Google Drive folder ID where projects will be created
- `SHEET_ID`: Your master Google Sheet ID containing the project list

### Step 3: Run the App

```bash
python main.py
```

**First Run:**
- A browser window will open
- Log in with your Google account (`***REDACTED_EMAIL***`)
- Click "Allow" to grant permissions
- The app will save a `token.json` file for future use

**Subsequent Runs:**
- No browser needed (uses saved token)
- Token auto-refreshes when expired

## Why This Change?

Service Accounts are blocked by your Workspace policy from:
- Creating files in user-owned folders
- Creating Google Sheets/Docs

User OAuth uses YOUR credentials, so everything works as if you manually uploaded the files.
