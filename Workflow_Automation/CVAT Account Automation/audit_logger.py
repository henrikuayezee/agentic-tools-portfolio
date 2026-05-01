"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import json
import os
from datetime import datetime
from typing import List, Dict
from config import Config

class AuditLogger:
    """Comprehensive audit logging for email invitations"""

    def __init__(self, enable_sheets_logging=True):
        self.log_file = 'invitation_audit_log.json'
        self.csv_file = 'invitation_audit_log.csv'
        self.logs = self._load_logs()
        self.sheets_logger = None

        # Initialize Google Sheets logger if enabled
        if enable_sheets_logging:
            try:
                from sheets_logger import SheetsLogger
                self.sheets_logger = SheetsLogger()
            except Exception as e:
                print(f"ℹ Google Sheets logging disabled: {str(e)}")
                self.sheets_logger = None

    def _load_logs(self) -> List[Dict]:
        """Load existing logs from file"""
        if os.path.exists(self.log_file):
            try:
                with open(self.log_file, 'r') as f:
                    data = json.load(f)
                    print(f"✓ Loaded {len(data)} existing log entries")
                    return data
            except Exception as e:
                print(f"⚠ Error loading log file: {e}")
                return []
        return []

    def _save_logs(self):
        """Save logs to JSON file"""
        try:
            with open(self.log_file, 'w') as f:
                json.dump(self.logs, f, indent=2)
            self._save_csv()
            print(f"✓ Saved audit log with {len(self.logs)} entries")
        except Exception as e:
            print(f"⚠ Error saving log file: {e}")

    def _save_csv(self):
        """Save logs to CSV file for easy viewing in Excel"""
        try:
            import csv
            with open(self.csv_file, 'w', newline='', encoding='utf-8') as f:
                if self.logs:
                    fieldnames = ['timestamp', 'email', 'status', 'role', 'method', 'error_message', 'notes']
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    for log in self.logs:
                        writer.writerow({
                            'timestamp': log.get('timestamp', ''),
                            'email': log.get('email', ''),
                            'status': log.get('status', ''),
                            'role': log.get('role', ''),
                            'method': log.get('method', ''),
                            'error_message': log.get('error_message', ''),
                            'notes': log.get('notes', '')
                        })
        except Exception as e:
            print(f"⚠ Error saving CSV file: {e}")

    def log_invitation(self, email: str, status: str, role: str = 'worker',
                      method: str = None, error_message: str = None, notes: str = None):
        """
        Log an invitation attempt

        Args:
            email: Email address
            status: 'success', 'skipped', 'failed', 'error'
            role: User role (default: 'worker')
            method: Method used for invitation
            error_message: Error message if failed
            notes: Additional notes
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'email': email.lower(),
            'status': status,
            'role': role,
            'method': method,
            'error_message': error_message,
            'notes': notes
        }

        self.logs.append(log_entry)
        self._save_logs()

        # Also log to Google Sheets if enabled
        if self.sheets_logger:
            try:
                self.sheets_logger.log_invitation(
                    email=email,
                    status=status,
                    role=role,
                    method=method,
                    error_message=error_message,
                    notes=notes
                )
            except Exception as e:
                print(f"ℹ Could not log to Google Sheets: {str(e)}")

    def get_email_history(self, email: str) -> List[Dict]:
        """Get all log entries for a specific email"""
        email = email.lower()
        return [log for log in self.logs if log['email'] == email]

    def get_last_status(self, email: str) -> str:
        """Get the most recent status for an email"""
        history = self.get_email_history(email)
        if history:
            return history[-1]['status']
        return None

    def was_successfully_invited(self, email: str) -> bool:
        """Check if email was successfully invited (not just attempted)"""
        history = self.get_email_history(email)
        for entry in reversed(history):  # Check most recent first
            if entry['status'] == 'success':
                return True
            elif entry['status'] == 'failed':
                return False
        return False

    def get_successfully_invited_emails(self) -> List[str]:
        """Get list of all emails that were successfully invited"""
        successful_emails = set()

        # Get unique emails and check their most recent status
        unique_emails = set(log['email'] for log in self.logs)

        for email in unique_emails:
            if self.was_successfully_invited(email):
                successful_emails.add(email)

        return list(successful_emails)

    def filter_new_emails(self, all_emails: List[str]) -> List[str]:
        """
        Filter out emails using Google Sheets as source of truth
        Skip emails with SUCCESS or SKIPPED status
        Include emails with FAILED status (for retry) and new emails

        Args:
            all_emails: List of all emails from spreadsheet

        Returns:
            List of emails to process
        """
        # Try to use Google Sheets as source of truth
        if self.sheets_logger:
            try:
                logged_emails = self.sheets_logger.get_all_logged_emails()

                emails_to_skip = set()
                emails_to_retry = set()

                for email in all_emails:
                    email_lower = email.lower()

                    if email_lower in logged_emails:
                        status = logged_emails[email_lower]['status']

                        if status in ['SUCCESS', 'SKIPPED']:
                            # Skip - already successfully processed
                            emails_to_skip.add(email_lower)
                        elif status == 'FAILED':
                            # Retry failed emails
                            emails_to_retry.add(email_lower)

                # Filter emails
                new_emails = [email for email in all_emails
                             if email.lower() not in emails_to_skip]

                if emails_to_skip:
                    print(f"ℹ Skipping {len(emails_to_skip)} email(s) with SUCCESS/SKIPPED status in Google Sheets")

                if emails_to_retry:
                    print(f"ℹ Retrying {len(emails_to_retry)} email(s) with FAILED status")

                return new_emails

            except Exception as e:
                print(f"⚠ Could not use Google Sheets for filtering: {str(e)}")
                print(f"ℹ Falling back to local log filtering")

        # Fallback to local JSON filtering if Google Sheets not available
        successfully_invited = set(self.get_successfully_invited_emails())
        new_emails = [email.lower() for email in all_emails if email.lower() not in successfully_invited]

        already_invited_count = len(all_emails) - len(new_emails)
        if already_invited_count > 0:
            print(f"ℹ Skipping {already_invited_count} email(s) that were already successfully invited (local log)")

        return new_emails

    def get_statistics(self) -> Dict:
        """Get statistics from logs"""
        total = len(self.logs)
        if total == 0:
            return {
                'total_attempts': 0,
                'unique_emails': 0,
                'successful': 0,
                'skipped': 0,
                'failed': 0,
                'success_rate': 0
            }

        # Get unique emails
        unique_emails = set(log['email'] for log in self.logs)

        # Count statuses
        successful = sum(1 for log in self.logs if log['status'] == 'success')
        skipped = sum(1 for log in self.logs if log['status'] == 'skipped')
        failed = sum(1 for log in self.logs if log['status'] == 'failed')

        return {
            'total_attempts': total,
            'unique_emails': len(unique_emails),
            'successful': successful,
            'skipped': skipped,
            'failed': failed,
            'success_rate': (successful / total * 100) if total > 0 else 0
        }

    def get_recent_logs(self, limit: int = 10) -> List[Dict]:
        """Get most recent log entries"""
        return sorted(self.logs, key=lambda x: x['timestamp'], reverse=True)[:limit]

    def get_failed_emails(self) -> List[str]:
        """Get list of emails that failed (and haven't succeeded since)"""
        failed_emails = []
        unique_emails = set(log['email'] for log in self.logs)

        for email in unique_emails:
            history = self.get_email_history(email)
            # Check most recent status
            if history and history[-1]['status'] == 'failed':
                failed_emails.append(email)

        return failed_emails

    def generate_report(self) -> str:
        """Generate a text report of the audit log"""
        stats = self.get_statistics()

        report = []
        report.append("=" * 60)
        report.append("  CVAT INVITATION AUDIT REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        report.append("STATISTICS:")
        report.append(f"  Total Invitations Attempted: {stats['total_attempts']}")
        report.append(f"  Unique Emails Processed: {stats['unique_emails']}")
        report.append(f"  Successful: {stats['successful']}")
        report.append(f"  Skipped: {stats['skipped']}")
        report.append(f"  Failed: {stats['failed']}")
        report.append(f"  Success Rate: {stats['success_rate']:.1f}%")
        report.append("")

        # Recent activity
        report.append("RECENT ACTIVITY (Last 10):")
        recent = self.get_recent_logs(10)
        for entry in recent:
            timestamp = datetime.fromisoformat(entry['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
            status_symbol = {
                'success': '✓',
                'skipped': '⚠',
                'failed': '✗'
            }.get(entry['status'], '?')

            report.append(f"  {status_symbol} {timestamp} | {entry['email']} | {entry['status'].upper()}")
            if entry.get('error_message'):
                report.append(f"     Error: {entry['error_message']}")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    def export_report(self, filename: str = None):
        """Export report to a text file"""
        if filename is None:
            filename = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.generate_report())
            print(f"✓ Report exported to: {filename}")
            return filename
        except Exception as e:
            print(f"✗ Error exporting report: {e}")
            return None
