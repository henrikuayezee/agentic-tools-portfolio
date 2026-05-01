"""
Tool: Fi Stats
Category: Data Processing
Description: A component of the Fi Stats tool.
"""

import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DebugKPIProcessor:
    def __init__(self, service_account_file: str, input_sheet_url: str):
        self.service_account_file = service_account_file
        self.input_sheet_url = input_sheet_url
        self.gc = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            creds = Credentials.from_service_account_file(self.service_account_file, scopes=scope)
            self.gc = gspread.authorize(creds)
            print("✅ Authentication successful!")
        except Exception as e:
            print(f"❌ Authentication failed: {str(e)}")
            raise
    
    def _extract_sheet_id(self, url: str) -> str:
        """Extract sheet ID from Google Sheets URL"""
        if '/spreadsheets/d/' in url:
            return url.split('/spreadsheets/d/')[1].split('/')[0]
        else:
            raise ValueError("Invalid Google Sheets URL format")
    
    def debug_sheet_info(self):
        """Debug function to explore the sheet structure"""
        try:
            print("\n🔍 DEBUGGING SHEET STRUCTURE")
            print("="*50)
            
            sheet_id = self._extract_sheet_id(self.input_sheet_url)
            print(f"📄 Sheet ID: {sheet_id}")
            
            spreadsheet = self.gc.open_by_key(sheet_id)
            print(f"📚 Spreadsheet title: {spreadsheet.title}")
            
            # List all worksheets
            worksheets = spreadsheet.worksheets()
            print(f"\n📋 Available worksheets:")
            for i, ws in enumerate(worksheets):
                print(f"   {i+1}. '{ws.title}' - {ws.row_count} rows, {ws.col_count} cols")
            
            # Try to access the 'session' worksheet
            print(f"\n🎯 Trying to access 'session' worksheet...")
            try:
                session_ws = spreadsheet.worksheet('session')
                print(f"✅ Found 'session' worksheet: {session_ws.row_count} rows, {session_ws.col_count} cols")
                
                # Get first few rows to see the structure
                print(f"\n📊 First 5 rows of data:")
                try:
                    first_rows = session_ws.get_all_values()[:5]
                    for i, row in enumerate(first_rows):
                        print(f"   Row {i+1}: {row[:10]}...")  # Show first 10 columns
                except Exception as e:
                    print(f"❌ Error getting values: {str(e)}")
                
                # Try to get headers
                print(f"\n📝 Headers (first row):")
                try:
                    headers = session_ws.row_values(1)
                    print(f"   {headers}")
                except Exception as e:
                    print(f"❌ Error getting headers: {str(e)}")
                
                # Try to get records
                print(f"\n📋 Trying get_all_records()...")
                try:
                    records = session_ws.get_all_records()
                    print(f"✅ Successfully got {len(records)} records")
                    if records:
                        print(f"📊 First record keys: {list(records[0].keys())}")
                        print(f"📊 First record sample: {dict(list(records[0].items())[:5])}")
                except Exception as e:
                    print(f"❌ Error with get_all_records(): {str(e)}")
                    
            except gspread.WorksheetNotFound:
                print("❌ 'session' worksheet not found!")
                print("🔄 Trying first worksheet instead...")
                
                first_ws = worksheets[0]
                print(f"📄 Using worksheet: '{first_ws.title}'")
                
                # Get first few rows
                print(f"\n📊 First 5 rows of data:")
                try:
                    first_rows = first_ws.get_all_values()[:5]
                    for i, row in enumerate(first_rows):
                        print(f"   Row {i+1}: {row[:10]}...")
                except Exception as e:
                    print(f"❌ Error getting values: {str(e)}")
                
                # Try headers
                print(f"\n📝 Headers (first row):")
                try:
                    headers = first_ws.row_values(1)
                    print(f"   {headers}")
                except Exception as e:
                    print(f"❌ Error getting headers: {str(e)}")
                    
        except Exception as e:
            print(f"❌ Debug failed: {str(e)}")
            import traceback
            traceback.print_exc()

def debug_main():
    """Debug function"""
    CONFIG = {
        "service_account_file": "C:/Users/Henry/Desktop/Fi Stats/credentials.json",
        "input_sheet_url": "https://docs.google.com/spreadsheets/d/1O-H-fygQGuWVoxL4l3pb-A2Pno8dJrH7GbtuE-3KtSQ/edit?gid=1099049137#gid=1099049137"
    }
    
    try:
        print("🔍 Starting debug session...")
        
        processor = DebugKPIProcessor(
            service_account_file=CONFIG["service_account_file"],
            input_sheet_url=CONFIG["input_sheet_url"]
        )
        
        processor.debug_sheet_info()
        
    except Exception as e:
        print(f"❌ Debug session failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    debug_main()
