"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import gspread
from google.oauth2.service_account import Credentials
from typing import List, Set
import re
from config import Config

class SheetsReader:
    """Google Sheets reader for email addresses"""

    def __init__(self):
        self.client = None
        self.sheet = None
        self._authenticate()

    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets.readonly',
                'https://www.googleapis.com/auth/drive.readonly'
            ]

            creds = Credentials.from_service_account_file(
                Config.GOOGLE_CREDENTIALS_FILE,
                scopes=scopes
            )

            self.client = gspread.authorize(creds)
            print(f"✓ Successfully authenticated with Google Sheets")
        except Exception as e:
            raise Exception(f"Failed to authenticate with Google Sheets: {str(e)}")

    def _validate_email(self, email: str) -> bool:
        """Validate email format"""
        if not email or not isinstance(email, str):
            return False

        # Basic email validation
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email.strip()) is not None

    def _column_letter_to_index(self, column: str) -> int:
        """
        Convert column letter (A, B, AA, etc.) to zero-based index

        Args:
            column: Column letter (e.g., 'A', 'B', 'AA')

        Returns:
            Zero-based column index
        """
        column = column.upper()
        index = 0
        for i, char in enumerate(reversed(column)):
            index += (ord(char) - ord('A') + 1) * (26 ** i)
        return index - 1  # Convert to zero-based index

    def _is_column_letter(self, column: str) -> bool:
        """Check if the column identifier is a letter (A, B, etc.) or a name"""
        if not column:
            return False
        return bool(re.match(r'^[A-Za-z]+$', column.strip()))

    def get_emails(self, worksheet_name: str = None) -> List[str]:
        """
        Read emails from Google Sheet

        Args:
            worksheet_name: Name of the worksheet (default: first sheet)

        Returns:
            List of valid email addresses
        """
        try:
            # Open spreadsheet
            spreadsheet = self.client.open_by_key(Config.GOOGLE_SHEET_ID)

            # Get worksheet
            if worksheet_name:
                self.sheet = spreadsheet.worksheet(worksheet_name)
            else:
                self.sheet = spreadsheet.sheet1

            print(f"✓ Opened spreadsheet: {spreadsheet.title}")
            print(f"✓ Reading worksheet: {self.sheet.title}")

            # Extract emails from the specified column
            emails = []
            email_column = Config.EMAIL_COLUMN_NAME

            # Check if using column letter (A, B, etc.) or column name (Email, etc.)
            if self._is_column_letter(email_column):
                # Using column letter - get all values from that column
                print(f"ℹ Using column letter: {email_column}")
                col_index = self._column_letter_to_index(email_column)
                all_values = self.sheet.get_all_values()

                if not all_values:
                    print("⚠ No data found in spreadsheet")
                    return []

                # Process all rows (including potential header)
                print(f"ℹ Total rows found: {len(all_values)}")

                for idx, row in enumerate(all_values, start=1):  # Start at 1 (first row)
                    if col_index < len(row):
                        email = str(row[col_index]).strip()

                        # Skip if it looks like a header
                        if email.lower() in ['email', 'email address', 'e-mail']:
                            print(f"ℹ Skipping header row {idx}: {email}")
                            continue

                        if email and self._validate_email(email):
                            emails.append(email.lower())  # Normalize to lowercase
                            print(f"ℹ Found valid email in row {idx}: {email}")
                        elif email:
                            print(f"⚠ Invalid email format in row {idx}: {email}")
                    else:
                        if row:  # Only warn if row has data
                            print(f"⚠ Column index {col_index} out of range in row {idx}")

            else:
                # Using column name - get records as dictionaries
                print(f"ℹ Using column name: {email_column}")
                records = self.sheet.get_all_records()

                if not records:
                    print("⚠ No data found in spreadsheet")
                    return []

                for idx, row in enumerate(records, start=2):  # Start at 2 (header is row 1)
                    if email_column in row:
                        email = str(row[email_column]).strip()

                        if email and self._validate_email(email):
                            emails.append(email.lower())  # Normalize to lowercase
                        elif email:
                            print(f"⚠ Invalid email format in row {idx}: {email}")
                    else:
                        print(f"⚠ Column '{email_column}' not found in row {idx}")

            # Remove duplicates while preserving order
            unique_emails = list(dict.fromkeys(emails))

            print(f"✓ Found {len(unique_emails)} valid unique email(s)")

            return unique_emails

        except gspread.exceptions.SpreadsheetNotFound:
            raise Exception(f"Spreadsheet not found. Please check GOOGLE_SHEET_ID in .env")
        except gspread.exceptions.WorksheetNotFound:
            raise Exception(f"Worksheet '{worksheet_name}' not found")
        except Exception as e:
            raise Exception(f"Error reading spreadsheet: {str(e)}")

    def list_worksheets(self) -> List[str]:
        """List all worksheet names in the spreadsheet"""
        try:
            spreadsheet = self.client.open_by_key(Config.GOOGLE_SHEET_ID)
            worksheets = spreadsheet.worksheets()
            return [ws.title for ws in worksheets]
        except Exception as e:
            raise Exception(f"Error listing worksheets: {str(e)}")
