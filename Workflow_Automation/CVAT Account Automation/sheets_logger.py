"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from typing import List, Dict
from config import Config

class SheetsLogger:
    """Log audit information to Google Sheets"""

    def __init__(self):
        self.client = None
        self.spreadsheet = None
        self.log_sheet = None
        self._authenticate()

    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]

            creds = Credentials.from_service_account_file(
                Config.GOOGLE_CREDENTIALS_FILE,
                scopes=scopes
            )

            self.client = gspread.authorize(creds)
            print(f"✓ Authenticated with Google Sheets for logging")
        except Exception as e:
            print(f"⚠ Could not authenticate for Google Sheets logging: {str(e)}")
            self.client = None

    def _get_or_create_log_sheet(self):
        """Get or create the audit log worksheet"""
        if not self.client:
            return None

        try:
            # Open the spreadsheet
            self.spreadsheet = self.client.open_by_key(Config.GOOGLE_SHEET_ID)

            # Try to find existing audit log sheet
            try:
                self.log_sheet = self.spreadsheet.worksheet('CVAT_Audit_Log')
                print(f"✓ Using existing audit log sheet")
            except gspread.exceptions.WorksheetNotFound:
                # Create new sheet
                self.log_sheet = self.spreadsheet.add_worksheet(
                    title='CVAT_Audit_Log',
                    rows=1000,
                    cols=7
                )

                # Add headers
                headers = [
                    'Timestamp',
                    'Email',
                    'Status',
                    'Role',
                    'Method',
                    'Error Message',
                    'Notes'
                ]
                self.log_sheet.append_row(headers)

                # Format headers (bold)
                self.log_sheet.format('A1:G1', {
                    'textFormat': {'bold': True},
                    'backgroundColor': {'red': 0.9, 'green': 0.9, 'blue': 0.9}
                })

                print(f"✓ Created new audit log sheet: CVAT_Audit_Log")

            return self.log_sheet

        except Exception as e:
            print(f"⚠ Error accessing Google Sheets for logging: {str(e)}")
            return None

    def get_all_logged_emails(self) -> Dict[str, Dict]:
        """
        Get all emails from the log with their current status

        Returns:
            Dictionary with email as key and {status, row_number} as value
        """
        try:
            sheet = self._get_or_create_log_sheet()
            if not sheet:
                return {}

            all_data = sheet.get_all_values()

            if len(all_data) <= 1:  # Only header or empty
                return {}

            email_data = {}
            # Skip header row (index 0)
            for idx, row in enumerate(all_data[1:], start=2):
                if len(row) >= 3 and row[1]:  # Has email and status
                    email = row[1].lower().strip()
                    status = row[2].upper().strip()
                    email_data[email] = {
                        'status': status,
                        'row_number': idx
                    }

            return email_data

        except Exception as e:
            print(f"⚠ Could not load emails from Google Sheets: {str(e)}")
            return {}

    def log_invitation(self, email: str, status: str, role: str = 'worker',
                      method: str = None, error_message: str = None, notes: str = None):
        """
        Log an invitation to Google Sheets
        Updates existing row if email with FAILED status exists, otherwise adds new row

        Args:
            email: Email address
            status: 'success', 'skipped', 'failed'
            role: User role
            method: Method used
            error_message: Error if failed
            notes: Additional notes
        """
        try:
            sheet = self._get_or_create_log_sheet()
            if not sheet:
                return False

            # Check if email already exists in log
            existing_emails = self.get_all_logged_emails()
            email_lower = email.lower()

            # Prepare row data
            row = [
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                email,
                status.upper(),
                role,
                method or '',
                error_message or '',
                notes or ''
            ]

            # Check if we should update or add new
            if email_lower in existing_emails:
                existing_status = existing_emails[email_lower]['status']
                existing_row = existing_emails[email_lower]['row_number']

                # Only update if existing status is FAILED (retry case)
                # Don't update if SUCCESS or SKIPPED (shouldn't happen due to filtering)
                if existing_status == 'FAILED':
                    print(f"  ℹ Updating existing FAILED entry for: {email}")
                    # Update the existing row
                    range_name = f'A{existing_row}:G{existing_row}'
                    sheet.update(range_name, [row])
                    row_number = existing_row
                else:
                    # Email exists with SUCCESS/SKIPPED - should not log
                    # This shouldn't happen due to filtering, but skip silently
                    return True
            else:
                # New email - append new row
                sheet.append_row(row)
                row_number = len(sheet.get_all_values())

            # Apply color coding based on status
            if status == 'success':
                color = {'red': 0.85, 'green': 1, 'blue': 0.85}  # Light green
            elif status == 'skipped':
                color = {'red': 1, 'green': 0.95, 'blue': 0.8}  # Light orange
            elif status == 'failed':
                color = {'red': 1, 'green': 0.85, 'blue': 0.85}  # Light red
            else:
                color = {'red': 1, 'green': 1, 'blue': 1}  # White

            sheet.format(f'A{row_number}:G{row_number}', {
                'backgroundColor': color
            })

            return True

        except Exception as e:
            print(f"⚠ Could not log to Google Sheets: {str(e)}")
            return False

    def get_statistics(self) -> Dict:
        """Get statistics from Google Sheets log"""
        try:
            sheet = self._get_or_create_log_sheet()
            if not sheet:
                return None

            # Get all data (skip header)
            data = sheet.get_all_values()[1:]

            if not data:
                return {
                    'total': 0,
                    'success': 0,
                    'skipped': 0,
                    'failed': 0
                }

            # Count statuses (column 2 is status)
            success = sum(1 for row in data if row[2].lower() == 'success')
            skipped = sum(1 for row in data if row[2].lower() == 'skipped')
            failed = sum(1 for row in data if row[2].lower() == 'failed')

            return {
                'total': len(data),
                'success': success,
                'skipped': skipped,
                'failed': failed,
                'success_rate': (success / len(data) * 100) if len(data) > 0 else 0
            }

        except Exception as e:
            print(f"⚠ Could not get statistics from Google Sheets: {str(e)}")
            return None

    def clear_logs(self):
        """Clear all logs from Google Sheets (use with caution!)"""
        try:
            sheet = self._get_or_create_log_sheet()
            if not sheet:
                return False

            # Keep header, delete all other rows
            sheet.delete_rows(2, sheet.row_count)
            print("✓ Cleared all logs from Google Sheets")
            return True

        except Exception as e:
            print(f"⚠ Could not clear logs: {str(e)}")
            return False

    def get_sheet_url(self) -> str:
        """Get the URL to the audit log sheet"""
        try:
            if not self.spreadsheet or not self.log_sheet:
                self._get_or_create_log_sheet()

            if self.spreadsheet and self.log_sheet:
                sheet_id = self.log_sheet.id
                return f"{self.spreadsheet.url}#gid={sheet_id}"
            return None

        except Exception as e:
            print(f"⚠ Could not get sheet URL: {str(e)}")
            return None
