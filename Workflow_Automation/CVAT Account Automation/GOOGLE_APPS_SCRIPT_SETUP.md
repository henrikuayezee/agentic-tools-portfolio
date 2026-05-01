# Google Apps Script Setup Guide

## 🎯 What This Does

When you add a new email to column B in your Google Sheet:
1. ⚡ **Instantly triggers** (no waiting!)
2. 🔍 **Checks** if email was already invited
3. 📧 **Invites** to CVAT automatically
4. ✅ **Logs** result in "CVAT_Audit_Log" sheet
5. 🎨 **Colors** the cell (green=success, red=failed)

## 📋 Setup Steps

### Step 1: Open Script Editor

1. Open your Google Spreadsheet
2. Click **Extensions** → **Apps Script**
3. A new tab opens with the script editor

### Step 2: Copy the Script

1. Open the file: `google_apps_script.js` (in this folder)
2. **Select All** (Ctrl+A) and **Copy** (Ctrl+C)
3. Go back to the Apps Script editor
4. **Delete** any existing code
5. **Paste** the script (Ctrl+V)

### Step 3: Update Configuration (IMPORTANT!)

In the script, find the `CONFIG` section at the top and verify these settings:

```javascript
const CONFIG = {
  // CVAT Settings
  CVAT_URL: 'https://cvat.ayadata.ai',
  CVAT_USERNAME: '***REDACTED_EMAIL***',
  CVAT_PASSWORD: 'NTXxzeu8@CdY5yE',
  CVAT_ORGANIZATION_ID: 3,

  // Sheet Settings
  EMAIL_COLUMN: 2, // Column B (1=A, 2=B, 3=C, etc.)
  DATA_SHEET_NAME: 'Sheet1', // ← CHANGE THIS if your sheet has a different name!
  LOG_SHEET_NAME: 'CVAT_Audit_Log',

  // Other Settings
  DEFAULT_ROLE: 'worker',
  AUTO_PROCESS_ON_EDIT: true
};
```

**Important:** Change `DATA_SHEET_NAME` to match your actual sheet name!

### Step 4: Save the Script

1. Click the **Save** icon (💾) or press Ctrl+S
2. Give it a name: "CVAT Automation"
3. Click **OK**

### Step 5: Authorize the Script

1. Click **Run** → Select `onOpen` function
2. Click the **Run** button (▶️)
3. A dialog appears: "Authorization required"
4. Click **Review Permissions**
5. Choose your Google account
6. Click **Advanced** → **Go to CVAT Automation (unsafe)**
7. Click **Allow**

**Note:** Google shows this warning for all custom scripts - it's safe!

### Step 6: Enable the Trigger

1. In Apps Script, click the **Triggers** icon (⏰) on the left sidebar
2. Click **+ Add Trigger** (bottom right)
3. Configure:
   - Function: `onEdit`
   - Event source: From spreadsheet
   - Event type: On edit
4. Click **Save**

### Step 7: Test It!

1. Go back to your Google Sheet
2. **Add a test email** to column B
3. Watch the magic:
   - Cell turns green ✅ (if successful)
   - Cell gets a note with timestamp
   - Check "CVAT_Audit_Log" sheet for details

## 🎮 Using the Automation

### Automatic Processing (Main Use)

Just add an email to column B - that's it! The script will:
1. Validate the email
2. Check if already invited
3. Invite to CVAT
4. Log the result
5. Color-code the cell

### Manual Processing

If you want to process many emails at once:

1. In your spreadsheet, click **CVAT Automation** menu (top)
2. Click **Process All Emails**
3. Wait for it to complete
4. Check the log for results

### View Logs

1. Click **CVAT Automation** menu → **View Logs**
2. Opens the "CVAT_Audit_Log" sheet
3. See all invitation attempts with color-coded statuses

### Check Settings

1. Click **CVAT Automation** menu → **Settings**
2. Shows current configuration
3. To change settings, edit the `CONFIG` section in the script

## 📊 Understanding the Results

### Cell Colors

- 🟢 **Green**: Successfully invited
- 🔴 **Red**: Failed to invite
- ⚪ **White**: Not yet processed

### Cell Notes

Hover over a cell to see:
- ✓ Success: "Invited to CVAT on [date/time]"
- ✗ Failure: "Failed: [error message]"

### Log Sheet Columns

| Column | Description |
|--------|-------------|
| Timestamp | When the invitation was attempted |
| Email | Email address |
| Status | SUCCESS, SKIPPED, or FAILED |
| Role | User role (usually "worker") |
| Method | API method used |
| Error Message | Error details (if failed) |
| Notes | Additional information |

## 🔧 Troubleshooting

### Emails Not Processing Automatically

1. Check that trigger is enabled:
   - Apps Script → Triggers (⏰)
   - Should see `onEdit` trigger
2. Check configuration:
   - Menu → Settings
   - Verify `Auto-processing: Enabled`
3. Check sheet name:
   - CONFIG → DATA_SHEET_NAME must match actual sheet

### Authorization Errors

1. Re-authorize:
   - Apps Script → Run → onOpen
   - Follow authorization steps again

### Script Not Running

1. Check for errors:
   - Apps Script → View → Execution log
   - Look for error messages
2. Test manually:
   - Apps Script → Select `processAllEmails`
   - Click Run
   - Check execution log

### CVAT Connection Issues

1. Verify credentials in CONFIG:
   - CVAT_URL
   - CVAT_USERNAME
   - CVAT_PASSWORD
   - CVAT_ORGANIZATION_ID
2. Test CVAT login manually in browser

## ⚙️ Advanced Configuration

### Disable Auto-Processing

If you want to process emails manually only:

```javascript
AUTO_PROCESS_ON_EDIT: false  // Change true to false
```

### Change Email Column

If your emails are in a different column:

```javascript
EMAIL_COLUMN: 3  // For column C (1=A, 2=B, 3=C, etc.)
```

### Process Different Role

To invite as a different role:

```javascript
DEFAULT_ROLE: 'supervisor'  // Instead of 'worker'
```

## 📝 Best Practices

### Adding Multiple Emails

1. **Paste all at once**: Copy/paste entire list into column B
2. **Wait between adds**: Script processes each edit sequentially
3. **Use manual processing**: For bulk adds, use "Process All Emails" menu

### Monitoring

1. **Check logs regularly**: Review CVAT_Audit_Log sheet
2. **Look for failures**: Red cells need attention
3. **Review notes**: Hover over cells for details

### Performance

- **Rate limiting**: Script waits 1 second between invitations
- **Batch processing**: Use "Process All Emails" for many emails
- **Daily limits**: Google Apps Script has daily quotas (usually not an issue)

## 🚨 Important Notes

### Security

⚠️ **Your CVAT credentials are in the script**
- Only you can see the script
- Don't share the spreadsheet with untrusted users
- Consider using CVAT API tokens instead of passwords

### Quotas

Google Apps Script has limits:
- **Trigger runtime**: 6 minutes per execution
- **URL fetches**: 20,000 per day
- Usually more than enough for email invitations

### Data Privacy

- Logs are stored in your Google Sheet
- Only people with sheet access can see logs
- Consider who has edit access to the sheet

## 🎓 How It Works

```
User adds email to column B
         ↓
onEdit() trigger fires instantly
         ↓
Script checks if email already invited
         ↓
If new: Authenticate with CVAT
         ↓
Send invitation via CVAT API
         ↓
Log result to CVAT_Audit_Log sheet
         ↓
Color cell and add note
         ↓
Done! ✅
```

## 🔄 Syncing with Python Tool

Both tools can work together:
- **Google Apps Script**: Instant processing in the cloud
- **Python Tool**: Advanced features, local control

They both log to the same format, so you can:
- Use Apps Script for quick adds
- Use Python tool for bulk processing
- View combined logs in both places

---

## ✅ Setup Complete!

Your Google Sheet now automatically invites users to CVAT when you add their emails to column B!

**Test it:** Add a test email and watch the magic happen! 🎉
