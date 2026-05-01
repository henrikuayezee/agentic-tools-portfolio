"""
Google Sheets Uploader
Uploads benchmark results to a centralized Google Sheet.
"""

import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime
import os
import socket
import json
from pathlib import Path


class GoogleSheetsUploader:
    """Upload benchmark results to Google Sheets."""

    def __init__(self, sheet_url: str, credentials_path: str):
        """
        Initialize Google Sheets uploader.

        Args:
            sheet_url: URL of the Google Sheet
            credentials_path: Path to service account JSON key file
        """
        self.sheet_url = sheet_url
        self.credentials_path = credentials_path
        self.client = None
        self.spreadsheet = None
        self.computer_name = socket.gethostname()

        # Extract sheet ID from URL
        self.sheet_id = self._extract_sheet_id(sheet_url)

    def _extract_sheet_id(self, url: str) -> str:
        """Extract sheet ID from Google Sheets URL."""
        # URL format: https://docs.google.com/spreadsheets/d/SHEET_ID/edit...
        if '/d/' in url:
            parts = url.split('/d/')
            if len(parts) > 1:
                sheet_id = parts[1].split('/')[0]
                return sheet_id
        raise ValueError(f"Invalid Google Sheets URL: {url}")

    def connect(self):
        """Connect to Google Sheets API."""
        try:
            # Check if credentials file exists
            if not Path(self.credentials_path).exists():
                raise FileNotFoundError(
                    f"Credentials file not found: {self.credentials_path}\n\n"
                    f"Please ensure the service account JSON key is in the correct location."
                )

            # Define the scope
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]

            # Authenticate
            credentials = Credentials.from_service_account_file(
                self.credentials_path,
                scopes=scope
            )
            self.client = gspread.authorize(credentials)

            # Open the spreadsheet
            self.spreadsheet = self.client.open_by_key(self.sheet_id)

            return True

        except FileNotFoundError as e:
            raise Exception(f"Credentials file error: {str(e)}")
        except gspread.exceptions.APIError as e:
            raise Exception(f"Google Sheets API error: {str(e)}")
        except Exception as e:
            raise Exception(f"Failed to connect to Google Sheets: {str(e)}")

    def upload_results(self,
                      tool_name: str,
                      results_df: pd.DataFrame,
                      report_type: str,
                      tab_name: str):
        """
        Upload results to Google Sheets.

        Args:
            tool_name: Name of the tool (e.g., "Segmentation", "BoundingBox")
            results_df: DataFrame with results
            report_type: "summary" or "aggregate"
            tab_name: Name of the tab/worksheet in Google Sheets

        Behavior:
            - Adds metadata columns (timestamp, computer_name)
            - Groups by submission_folder
            - Replaces existing data for same submission_folder
            - Keeps data from other submission_folders
        """
        if not self.client or not self.spreadsheet:
            raise Exception("Not connected to Google Sheets. Call connect() first.")

        try:
            # Add metadata columns
            results_df = results_df.copy()

            # Clean data: replace inf and NaN values
            import numpy as np
            results_df = results_df.replace([np.inf, -np.inf], np.nan)
            results_df = results_df.fillna('')

            results_df.insert(0, 'timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            results_df.insert(1, 'computer_name', self.computer_name)

            # Get or create worksheet
            try:
                worksheet = self.spreadsheet.worksheet(tab_name)
            except gspread.exceptions.WorksheetNotFound:
                # Create the worksheet if it doesn't exist
                worksheet = self.spreadsheet.add_worksheet(title=tab_name, rows=1000, cols=50)

            # Get existing data
            try:
                existing_data = worksheet.get_all_values()
                if len(existing_data) > 1:  # At least header + 1 row
                    # First row is header
                    headers = existing_data[0]
                    data_rows = existing_data[1:]
                    existing_df = pd.DataFrame(data_rows, columns=headers)
                else:
                    existing_df = pd.DataFrame()
            except Exception as e:
                print(f"Warning: Could not read existing data: {e}")
                existing_df = pd.DataFrame()

            # Determine the key columns for matching duplicates
            # For summary reports: match on submission_folder + image_name
            # For aggregate reports: match on submission_folder only
            key_columns = []
            if 'submission_folder' in results_df.columns:
                key_columns.append('submission_folder')
            if 'image_name' in results_df.columns and report_type == 'summary':
                key_columns.append('image_name')

            # Merge data intelligently - ONLY update/add, NEVER remove
            if not existing_df.empty and key_columns:
                # Check if all key columns exist in existing data
                if all(col in existing_df.columns for col in key_columns):
                    # Create a composite key for matching
                    # For new data
                    results_df['_merge_key'] = results_df[key_columns].astype(str).agg('||'.join, axis=1)
                    new_keys = set(results_df['_merge_key'].unique())

                    # For existing data
                    existing_df['_merge_key'] = existing_df[key_columns].astype(str).agg('||'.join, axis=1)

                    # Keep rows from existing data that DON'T match new data (preserve them)
                    rows_to_keep = existing_df[~existing_df['_merge_key'].isin(new_keys)].copy()

                    # Drop the temporary merge key column
                    rows_to_keep = rows_to_keep.drop(columns=['_merge_key'])
                    existing_df = existing_df.drop(columns=['_merge_key'])
                    results_df = results_df.drop(columns=['_merge_key'])

                    # Combine: old rows (that don't match) + new rows (updates/additions)
                    if not rows_to_keep.empty:
                        merged_df = pd.concat([rows_to_keep, results_df], ignore_index=True, sort=False)
                    else:
                        merged_df = results_df
                else:
                    # Key columns don't exist in existing data, append new to existing
                    merged_df = pd.concat([existing_df, results_df], ignore_index=True, sort=False)
            else:
                # No existing data or no key columns
                if not existing_df.empty:
                    # Existing data but no key columns - just append
                    merged_df = pd.concat([existing_df, results_df], ignore_index=True, sort=False)
                else:
                    # No existing data at all
                    merged_df = results_df

            # Clear the worksheet
            worksheet.clear()

            # Write headers
            headers = merged_df.columns.tolist()
            worksheet.append_row(headers)

            # Write data in batches (Google Sheets API has limits)
            batch_size = 1000
            data_values = merged_df.values.tolist()

            for i in range(0, len(data_values), batch_size):
                batch = data_values[i:i + batch_size]
                worksheet.append_rows(batch)

            return True

        except gspread.exceptions.APIError as e:
            raise Exception(f"Google Sheets API error: {str(e)}")
        except Exception as e:
            raise Exception(f"Failed to upload to Google Sheets: {str(e)}")

    def test_connection(self) -> dict:
        """
        Test the connection to Google Sheets.

        Returns:
            Dict with connection status and info
        """
        try:
            self.connect()

            # Get spreadsheet info
            info = {
                'status': 'success',
                'title': self.spreadsheet.title,
                'url': self.spreadsheet.url,
                'num_worksheets': len(self.spreadsheet.worksheets()),
                'worksheets': [ws.title for ws in self.spreadsheet.worksheets()]
            }

            return info

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }


def load_config() -> dict:
    """Load configuration from config.json."""
    config_path = Path(__file__).parent / "config.json"

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n\n"
            f"Please create a config.json file with Google Sheets settings."
        )

    with open(config_path, 'r') as f:
        config = json.load(f)

    return config


def get_uploader() -> GoogleSheetsUploader:
    """
    Get configured GoogleSheetsUploader instance.

    Returns:
        GoogleSheetsUploader instance

    Raises:
        Exception if Google Sheets is not enabled or not configured
    """
    config = load_config()

    if not config.get('google_sheets', {}).get('enabled', False):
        raise Exception("Google Sheets integration is disabled in config.json")

    sheet_url = config['google_sheets'].get('sheet_url')
    credentials_path = config['google_sheets'].get('credentials_path')

    if not sheet_url or not credentials_path:
        raise Exception("Google Sheets URL or credentials path not configured in config.json")

    # Make credentials path relative to script location
    script_dir = Path(__file__).parent
    credentials_path = script_dir / credentials_path

    uploader = GoogleSheetsUploader(sheet_url, str(credentials_path))
    uploader.connect()

    return uploader


def get_tab_name(tool_name: str, report_type: str) -> str:
    """
    Get the worksheet tab name for a tool and report type.

    Args:
        tool_name: Name of the tool (e.g., "Segmentation", "BoundingBox")
        report_type: "summary" or "aggregate"

    Returns:
        Tab name from config
    """
    config = load_config()
    tab_names = config['google_sheets'].get('tab_names', {})

    if tool_name not in tab_names:
        raise Exception(f"Tab name not configured for tool: {tool_name}")

    return tab_names[tool_name].get(report_type, f"{tool_name}_{report_type}")


# Test function
if __name__ == "__main__":
    print("Testing Google Sheets connection...")
    try:
        uploader = get_uploader()
        result = uploader.test_connection()

        if result['status'] == 'success':
            print("\n[SUCCESS] Connection successful!")
            print(f"Spreadsheet: {result['title']}")
            print(f"URL: {result['url']}")
            print(f"Worksheets found: {result['num_worksheets']}")
            print("Tabs:")
            for ws in result['worksheets']:
                print(f"  - {ws}")
        else:
            print("\n[ERROR] Connection failed!")
            print(f"Error: {result['error']}")

    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
