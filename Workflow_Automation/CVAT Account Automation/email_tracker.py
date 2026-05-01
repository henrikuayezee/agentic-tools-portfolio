"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import json
import os
from datetime import datetime
from typing import List, Set
from config import Config

class EmailTracker:
    """Track processed emails to avoid duplicates"""

    def __init__(self):
        self.tracking_file = Config.PROCESSED_EMAILS_FILE
        self.processed_emails = self._load_tracking_data()

    def _load_tracking_data(self) -> dict:
        """Load tracking data from file"""
        if os.path.exists(self.tracking_file):
            try:
                with open(self.tracking_file, 'r') as f:
                    data = json.load(f)
                    print(f"✓ Loaded {len(data.get('emails', []))} tracked email(s)")
                    return data
            except Exception as e:
                print(f"⚠ Error loading tracking file: {e}")
                return {'emails': [], 'last_updated': None}
        else:
            print("ℹ No tracking file found, creating new one")
            return {'emails': [], 'last_updated': None}

    def _save_tracking_data(self):
        """Save tracking data to file"""
        try:
            self.processed_emails['last_updated'] = datetime.now().isoformat()
            with open(self.tracking_file, 'w') as f:
                json.dump(self.processed_emails, f, indent=2)
            print(f"✓ Saved tracking data")
        except Exception as e:
            print(f"⚠ Error saving tracking file: {e}")

    def get_processed_emails(self) -> Set[str]:
        """Get set of already processed emails"""
        return set(email.lower() for email in self.processed_emails.get('emails', []))

    def mark_as_processed(self, emails: List[str]):
        """Mark emails as processed"""
        current_emails = set(self.processed_emails.get('emails', []))
        new_emails = set(email.lower() for email in emails)
        current_emails.update(new_emails)

        self.processed_emails['emails'] = sorted(list(current_emails))
        self._save_tracking_data()

    def get_new_emails(self, all_emails: List[str]) -> List[str]:
        """
        Filter out already processed emails

        Args:
            all_emails: List of all emails from spreadsheet

        Returns:
            List of new emails that haven't been processed
        """
        processed = self.get_processed_emails()
        new_emails = [email for email in all_emails if email.lower() not in processed]

        if new_emails:
            print(f"ℹ Found {len(new_emails)} new email(s) to process")
        else:
            print(f"ℹ No new emails found (all {len(all_emails)} already processed)")

        return new_emails

    def reset_tracking(self):
        """Reset all tracking data (use with caution)"""
        self.processed_emails = {'emails': [], 'last_updated': None}
        self._save_tracking_data()
        print("✓ Tracking data reset")

    def get_stats(self) -> dict:
        """Get tracking statistics"""
        return {
            'total_processed': len(self.processed_emails.get('emails', [])),
            'last_updated': self.processed_emails.get('last_updated'),
        }
