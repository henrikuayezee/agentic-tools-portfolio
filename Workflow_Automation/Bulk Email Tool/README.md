# Bulk Email Tool

A user-friendly desktop application for sending personalized bulk emails using Gmail.

## Features

✅ **User-Friendly GUI** - Clean, tabbed interface for easy navigation
✅ **Personalized Emails** - Use {name} placeholder to personalize emails
✅ **HTML & Plain Text** - Support for both email formats
✅ **Email Preview** - Preview how your email will look before sending
✅ **Attachments** - Attach multiple files to your emails
✅ **CSV Recipients** - Load recipients from CSV file (Name, Email columns)
✅ **Test Email** - Send test emails before bulk sending
✅ **Progress Tracking** - Real-time progress bar and activity log
✅ **Pause/Resume** - Control email sending flow
✅ **Auto Logging** - Automatic CSV logs for sent/failed emails
✅ **Settings Persistence** - Save your settings for next time
✅ **Template System** - Save and load email templates

## Installation

### Prerequisites
- Python 3.7 or higher
- Gmail account with 2-Step Verification enabled

### Setup

1. **Install Python** (if not already installed)
   - Download from [python.org](https://www.python.org/downloads/)
   - Make sure to check "Add Python to PATH" during installation

2. **No additional packages needed!**
   - The application uses only Python's built-in libraries
   - Optional: Install `tkinterweb` for better HTML preview:
     ```bash
     pip install -r requirements.txt
     ```

3. **Set up Gmail App Password**
   - Go to your Google Account: https://myaccount.google.com/
   - Navigate to Security → 2-Step Verification (enable if not enabled)
   - Scroll down to "App passwords"
   - Click "App passwords"
   - Select "Mail" and "Windows Computer"
   - Click "Generate"
   - Copy the 16-character password (you'll enter this in the app)

## Usage

### Running the Application

```bash
python bulk_email_app.py
```

Or simply double-click `bulk_email_app.py` on Windows.

### Quick Start Guide

1. **Settings Tab**
   - Enter your Gmail address
   - Enter your Gmail App Password (from setup step above)
   - Set delay between emails (recommended: 2-3 seconds)
   - Click "Save Settings"

2. **Compose Email Tab**
   - Enter email subject (use {name} for personalization)
   - Choose HTML or Plain Text format
   - Write your email body (use {name} for personalization)
   - Add attachments if needed
   - Click "Preview Email" to see how it looks
   - Save as template for future use (optional)

3. **Recipients Tab**
   - Click "Browse CSV File"
   - Select your CSV file with 2 columns: Name, Email
   - Verify loaded recipients in the table
   - Sample CSV format:
     ```
     Name,Email
     John Doe,***REDACTED_EMAIL***
     Jane Smith,***REDACTED_EMAIL***
     ```

4. **Send & Monitor Tab**
   - Optional: Send a test email first
   - Click "Start Sending" to begin
   - Monitor progress in real-time
   - Use Pause/Resume/Stop as needed
   - Log is automatically saved to CSV file

## CSV File Format

Your recipients CSV file should have exactly 2 columns:

| Name | Email |
|------|-------|
| John Doe | ***REDACTED_EMAIL*** |
| Jane Smith | ***REDACTED_EMAIL*** |

- Column 1: Recipient's name (used for {name} personalization)
- Column 2: Recipient's email address

See `sample_recipients.csv` for an example.

## Email Personalization

Use `{name}` in your subject or body to personalize emails:

**Example:**
- Subject: `Hello {name}, Special Offer Inside!`
- Body: `Dear {name}, We have an exclusive offer for you...`

**Result for "John Doe":**
- Subject: `Hello John Doe, Special Offer Inside!`
- Body: `Dear John Doe, We have an exclusive offer for you...`

## HTML Email Example

```html
<!DOCTYPE html>
<html>
<body>
    <h1>Hello {name}!</h1>
    <p>This is a <strong>personalized</strong> HTML email.</p>
    <p style="color: blue;">You can use colors and styles!</p>
    <ul>
        <li>Feature 1</li>
        <li>Feature 2</li>
    </ul>
</body>
</html>
```

## Tips & Best Practices

### Gmail Sending Limits
- **Free Gmail**: ~500 emails per day
- **Google Workspace**: ~2000 emails per day
- Use a 2-3 second delay between emails
- Send test emails first to verify everything works

### Avoiding Spam Filters
- Use a clear, relevant subject line
- Include an unsubscribe option in your email
- Don't use excessive capitalization or exclamation marks
- Include your real contact information
- Only send to people who expect your emails

### Email Deliverability
- Keep your email concise and relevant
- Avoid spam trigger words
- Use proper HTML formatting
- Test with different email providers
- Check your spam score before sending

## Troubleshooting

### "Authentication failed" error
- Verify you're using an App Password, not your regular Gmail password
- Make sure 2-Step Verification is enabled on your Gmail account
- Check that you copied the App Password correctly (no spaces)

### Emails going to spam
- Send a test to yourself first
- Check your email content for spam triggers
- Make sure your Gmail account has a good sending reputation
- Consider warming up your account by sending smaller batches first

### "Connection refused" error
- Check your internet connection
- Verify Gmail SMTP is not blocked by your firewall
- Some corporate networks block SMTP - try from home network

### CSV file not loading
- Ensure your CSV has exactly 2 columns
- Save as CSV (not Excel format)
- Check for special characters in names/emails
- Use UTF-8 encoding

## File Structure

```
Bulk Email Tool/
├── bulk_email_app.py          # Main application
├── requirements.txt            # Python dependencies (optional)
├── sample_recipients.csv       # Example CSV file
├── README.md                   # This file
├── email_settings.json         # Auto-generated settings file
└── email_log_YYYYMMDD_HHMMSS.csv  # Auto-generated log files
```

## Security Notes

- Your Gmail App Password is saved locally in `email_settings.json`
- Keep this file secure and don't share it
- The App Password only has access to Mail (not your full Google account)
- You can revoke the App Password anytime from your Google Account settings

## Support

For issues or questions:
1. Check the Troubleshooting section above
2. Verify your Gmail App Password setup
3. Test with the sample CSV file first
4. Send a test email before bulk sending

## License

Free to use for personal and commercial purposes.

## Disclaimer

This tool is for legitimate email marketing and communication only. Always:
- Comply with anti-spam laws (CAN-SPAM, GDPR, etc.)
- Only email people who opted in to receive your emails
- Include an unsubscribe option
- Respect privacy and data protection laws

---

**Happy Emailing!** 📧
