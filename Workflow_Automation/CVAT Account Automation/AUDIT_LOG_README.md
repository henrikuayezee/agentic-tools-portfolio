# Audit Logging System

The CVAT Email Automation Tool includes a comprehensive audit logging system that tracks every invitation attempt with detailed status information.

## Features

- **Complete History**: Every invitation attempt is logged with timestamp, email, status, and method used
- **Multiple Formats**: Logs are saved in both JSON (for programmatic access) and CSV (for Excel)
- **Detailed Reports**: Generate human-readable reports with statistics
- **Status Tracking**: Track which emails were successful, skipped, or failed
- **Error Logging**: Capture error messages for failed attempts

## Log Files

### invitation_audit_log.json
- **Format**: JSON
- **Purpose**: Complete structured log of all invitation attempts
- **Location**: Project root directory
- **Fields**:
  - `timestamp`: When the invitation was attempted (ISO format)
  - `email`: Email address
  - `status`: success, skipped, or failed
  - `role`: User role (usually 'worker')
  - `method`: Which API method was used
  - `error_message`: Error details (if failed)
  - `notes`: Additional information

### invitation_audit_log.csv
- **Format**: CSV (Excel-compatible)
- **Purpose**: Easy viewing in Excel or Google Sheets
- **Location**: Project root directory
- **Opens with**: Excel, Google Sheets, or any text editor

## Viewing the Audit Log

### GUI Method
The audit log is automatically created in the background. You can open the CSV file directly:
```
Open: invitation_audit_log.csv
```

### Command Line Method
```bash
python main.py --audit-log
```

This will display:
- Total invitation attempts
- Success rate
- Recent activity (last 10 entries)
- Option to export full report

## Log Entry Statuses

### ✓ Success
- Invitation was successfully sent to CVAT
- User will receive an email invitation
- Status in CVAT: "Invitation pending"

### ⚠ Skipped
- User already exists or was already invited
- No action needed
- Email was already processed successfully before

### ✗ Failed
- All invitation methods failed
- Error message captured in log
- May require manual investigation

## Example Log Entries

```json
{
  "timestamp": "2025-11-04T15:30:45.123456",
  "email": "***REDACTED_EMAIL***",
  "status": "success",
  "role": "worker",
  "method": "Organization Invitation (org_id param)",
  "error_message": null,
  "notes": "Server returned 500 but invitation created (status: pending in CVAT)"
}
```

```json
{
  "timestamp": "2025-11-04T15:31:02.654321",
  "email": "***REDACTED_EMAIL***",
  "status": "skipped",
  "role": "worker",
  "method": "Organization Invitation (org_id param)",
  "error_message": null,
  "notes": "User already exists or invited"
}
```

## Viewing Statistics

### Quick Stats
```bash
python main.py --stats
```

Shows:
- Total emails processed
- Last update time

### Full Audit Report
```bash
python main.py --audit-log
```

Shows:
- Total invitation attempts
- Unique emails processed
- Success count
- Skipped count
- Failed count
- Success rate percentage
- Recent activity

## Exporting Reports

When viewing the audit log, you'll be prompted:
```
Export report to file? (y/N):
```

Type `y` to export a detailed text report with timestamp in filename:
```
audit_report_20251104_153045.txt
```

## Integration with Excel

The CSV file can be opened directly in Excel for:
- **Filtering**: Filter by status, date, email domain, etc.
- **Sorting**: Sort by timestamp, status, email
- **Charts**: Create charts showing success rates over time
- **Pivot Tables**: Analyze patterns in invitations

### Excel Tips

1. **Open the CSV**:
   ```
   File → Open → invitation_audit_log.csv
   ```

2. **Filter by Status**:
   - Click the filter button in the header row
   - Select status column → Filter by "success", "skipped", or "failed"

3. **Find Failed Invitations**:
   - Filter status column → Show only "failed"
   - Review error_message column for details

4. **Check Recent Activity**:
   - Sort by timestamp (newest first)
   - See the most recent invitations

## Use Cases

### Daily Monitoring
Check how many invitations were sent today:
```bash
python main.py --audit-log
```

### Troubleshooting
Find failed invitations:
1. Open `invitation_audit_log.csv` in Excel
2. Filter by status = "failed"
3. Check error_message column

### Compliance & Reporting
Export monthly reports:
1. Run `python main.py --audit-log`
2. Type `y` to export
3. Share the text file with your team

### Verify Invitations
Check if a specific email was invited:
1. Open CSV in Excel
2. Use Ctrl+F to search for email
3. Check status and timestamp

## Data Retention

- **Logs are permanent**: Entries are never automatically deleted
- **Growing file**: The log files grow over time
- **Backup recommended**: Consider backing up log files periodically
- **Manual cleanup**: You can manually archive old logs if needed

## Privacy & Security

- **Local storage**: All logs are stored locally on your machine
- **No cloud sync**: Logs are not sent anywhere
- **Git ignored**: Log files are excluded from version control
- **Sensitive data**: Contains email addresses - keep secure

## File Locations

All log files are in the project root directory:
```
CVAT Account Automation/
├── invitation_audit_log.json     # Main log file (JSON)
├── invitation_audit_log.csv      # Excel-compatible log
└── audit_report_*.txt            # Exported reports (when created)
```

## Programmatic Access

For developers who want to access the logs programmatically:

```python
from audit_logger import AuditLogger

# Create logger instance
logger = AuditLogger()

# Get statistics
stats = logger.get_statistics()
print(f"Success rate: {stats['success_rate']}%")

# Get email history
history = logger.get_email_history("***REDACTED_EMAIL***")
for entry in history:
    print(f"{entry['timestamp']}: {entry['status']}")

# Get failed emails
failed = logger.get_failed_emails()
print(f"Failed invitations: {failed}")

# Generate report
report = logger.generate_report()
print(report)
```

## Troubleshooting

### Log file not created
- Run the automation at least once
- Check file permissions in project directory

### Can't open CSV in Excel
- Try opening with Notepad first to verify format
- Use "Open With" → Excel
- Check for Excel macro security settings

### Missing entries
- Each invitation is logged immediately
- Check timestamp to verify timing
- Verify the automation completed successfully

## Benefits

1. **Full Transparency**: Know exactly what happened with each email
2. **Accountability**: Track when and how invitations were sent
3. **Debugging**: Quickly identify and fix issues
4. **Reporting**: Generate reports for stakeholders
5. **Compliance**: Maintain records of all user invitations
6. **No Duplicates**: Easily see which emails were already processed

---

The audit logging system runs automatically in the background - no configuration needed! Just run your automations as normal and check the logs anytime you need detailed information.
