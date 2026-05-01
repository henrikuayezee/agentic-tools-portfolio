"""
Tool: Fi Stats
Category: Data Processing
Description: A component of the Fi Stats tool.
"""

import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timedelta
import schedule
import time
import logging
from typing import Optional, Dict, Any
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GoogleSheetsKPIProcessor:
    def __init__(self, service_account_file: str, input_sheet_url: str, output_sheet_url: str):
        """
        Initialize the processor with Google Sheets credentials and sheet URLs
        
        Args:
            service_account_file: Path to Google service account JSON file
            input_sheet_url: URL of the input Google Sheet (view access needed)
            output_sheet_url: URL of the output Google Sheet (edit access needed)
        """
        self.service_account_file = service_account_file
        self.input_sheet_url = input_sheet_url
        self.output_sheet_url = output_sheet_url
        self.gc = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            # Define the scope
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Authenticate using service account
            creds = Credentials.from_service_account_file(self.service_account_file, scopes=scope)
            self.gc = gspread.authorize(creds)
            logger.info("Successfully authenticated with Google Sheets API")
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            raise
    
    def _extract_sheet_id(self, url: str) -> str:
        """Extract sheet ID from Google Sheets URL"""
        if '/spreadsheets/d/' in url:
            return url.split('/spreadsheets/d/')[1].split('/')[0]
        else:
            raise ValueError("Invalid Google Sheets URL format")
    
    def _unmerge_and_process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Process the dataframe to handle merged cells by forward filling
        """
        # Forward fill to handle merged cells (using new pandas method)
        df = df.ffill()
        return df
    
    def read_input_sheet(self, sheet_name: str = 'session') -> pd.DataFrame:
        """Read data from the input Google Sheet"""
        try:
            sheet_id = self._extract_sheet_id(self.input_sheet_url)
            spreadsheet = self.gc.open_by_key(sheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
            
            # Get all records
            data = worksheet.get_all_records()
            df = pd.DataFrame(data)
            
            # Process merged cells
            df = self._unmerge_and_process_data(df)
            
            logger.info(f"Successfully read {len(df)} rows from input sheet")
            return df
            
        except Exception as e:
            logger.error(f"Error reading input sheet: {str(e)}")
            raise
    
    def process_all_kpi_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process KPI data for all dates present in the dataset"""
        try:
            # Make a copy to avoid warnings
            df = df.copy()
            
            # Convert Start Date column
            df['Start Date'] = pd.to_datetime(df['Start Date'], errors='coerce')
            df['Step'] = df['Step'].astype(str)
            
            # Drop incomplete rows
            df = df.dropna(subset=['Start Date', 'Step'])
            
            if df.empty:
                logger.warning("No valid data found after cleaning")
                return pd.DataFrame()
            
            # Convert to date for processing
            df['Start Date'] = df['Start Date'].dt.date
            
            # Rename column
            df.rename(columns={'Start Date': 'Date'}, inplace=True)
            
            # Calculate hours
            df['Hours'] = (
                df['CountDistinct of Item Id'] * df['Avg Duration Mins per Item']
            ) / 60
            
            # Select final columns
            result = df[[
                'Email', 'Date', 'Step', 'CountDistinct of Item Id',
                'Avg Duration Mins per Item', 'Avg Action Count per Item', 'Hours'
            ]].copy()
            
            # Convert date objects to strings for Google Sheets compatibility
            result['Date'] = result['Date'].astype(str)
            
            # Sort by date and then by email for better organization
            result = result.sort_values(['Date', 'Email', 'Step'])
            
            # Get unique dates for logging
            unique_dates = result['Date'].unique()
            logger.info(f"Processed {len(result)} records across {len(unique_dates)} dates")
            logger.info(f"Date range: {min(unique_dates)} to {max(unique_dates)}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing KPI data: {str(e)}")
            raise
    
    def process_kpi_data(self, df: pd.DataFrame, target_date: str) -> pd.DataFrame:
        """Process KPI data for a specific date (kept for backward compatibility)"""
        try:
            # Make a copy to avoid warnings
            df = df.copy()
            
            # Convert Start Date column
            df['Start Date'] = pd.to_datetime(df['Start Date'], errors='coerce')
            df['Step'] = df['Step'].astype(str)
            
            # Drop incomplete rows
            df = df.dropna(subset=['Start Date', 'Step'])
            
            # Filter by date
            df['Start Date'] = df['Start Date'].dt.date
            target_date_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
            filtered = df[df['Start Date'] == target_date_obj].copy()
            
            if filtered.empty:
                logger.warning(f"No data found for date: {target_date}")
                return pd.DataFrame()
            
            # Rename column
            filtered.rename(columns={'Start Date': 'Date'}, inplace=True)
            
            # Calculate hours
            filtered['Hours'] = (
                filtered['CountDistinct of Item Id'] * filtered['Avg Duration Mins per Item']
            ) / 60
            
            # Select final columns
            result = filtered[[
                'Email', 'Date', 'Step', 'CountDistinct of Item Id',
                'Avg Duration Mins per Item', 'Avg Action Count per Item', 'Hours'
            ]].copy()
            
            # Convert date objects to strings for Google Sheets compatibility
            result['Date'] = result['Date'].astype(str)
            
            logger.info(f"Processed {len(result)} records for date: {target_date}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing KPI data: {str(e)}")
            raise
    
    def write_to_output_sheet(self, df: pd.DataFrame, sheet_name: str = 'Sheet1', append: bool = True):
        """Write processed data to output Google Sheet"""
        try:
            if df.empty:
                logger.info("No data to write to output sheet")
                return
            
            # Make a copy to avoid modifying original data
            df_to_write = df.copy()
            
            sheet_id = self._extract_sheet_id(self.output_sheet_url)
            spreadsheet = self.gc.open_by_key(sheet_id)
            
            try:
                worksheet = spreadsheet.worksheet(sheet_name)
            except gspread.WorksheetNotFound:
                worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=20)
                logger.info(f"Created new worksheet: {sheet_name}")
            
            # Add timestamp column
            df_to_write['Last Updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Convert all data to strings to ensure Google Sheets compatibility
            for col in df_to_write.columns:
                df_to_write[col] = df_to_write[col].astype(str)
            
            if append:
                # Append to existing data
                existing_data = worksheet.get_all_records()
                if not existing_data:
                    # If sheet is empty, add headers
                    worksheet.append_row(df_to_write.columns.tolist())
                
                # Append rows
                for _, row in df_to_write.iterrows():
                    worksheet.append_row(row.tolist())
            else:
                # Replace all data
                worksheet.clear()
                # Prepare data with headers
                all_data = [df_to_write.columns.tolist()] + df_to_write.values.tolist()
                worksheet.update('A1', all_data)
            
            logger.info(f"Successfully wrote {len(df_to_write)} rows to output sheet")
            
        except Exception as e:
            logger.error(f"Error writing to output sheet: {str(e)}")
            raise
    
    def process_date_range(self, start_date: str, end_date: str):
        """Process KPI data for a date range"""
        try:
            # Read input data once
            input_df = self.read_input_sheet()
            
            # Process each date in range
            start_date_obj = datetime.strptime(start_date, "%Y-%m-%d")
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d")
            
            all_results = []
            current_date = start_date_obj
            
            while current_date <= end_date_obj:
                date_str = current_date.strftime("%Y-%m-%d")
                result_df = self.process_kpi_data(input_df, date_str)
                
                if not result_df.empty:
                    all_results.append(result_df)
                
                current_date += timedelta(days=1)
            
            if all_results:
                combined_df = pd.concat(all_results, ignore_index=True)
                self.write_to_output_sheet(combined_df, append=False)
                logger.info(f"Processed date range {start_date} to {end_date}")
            else:
                logger.warning(f"No data found for date range {start_date} to {end_date}")
                
        except Exception as e:
            logger.error(f"Error processing date range: {str(e)}")
            raise
    
    def process_all_dates(self):
        """Process KPI data for all dates present in the input sheet"""
        try:
            input_df = self.read_input_sheet()
            result_df = self.process_all_kpi_data(input_df)
            
            if not result_df.empty:
                self.write_to_output_sheet(result_df, append=False)  # Replace all data
                logger.info("Completed processing for all dates")
                return result_df
            else:
                logger.warning("No data to process")
                return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error processing all dates: {str(e)}")
            raise


class ScheduledProcessor:
    def __init__(self, processor: GoogleSheetsKPIProcessor):
        self.processor = processor
    
    def run_daily_job(self):
        """Run daily processing job - processes all dates"""
        logger.info("Starting daily KPI processing job")
        try:
            self.processor.process_all_dates()  # Process all dates
            logger.info("Daily job completed successfully")
        except Exception as e:
            logger.error(f"Daily job failed: {str(e)}")
    
    def start_scheduler(self, daily_time: str = "08:00"):
        """
        Start the scheduler
        
        Args:
            daily_time: Time to run daily job (HH:MM format)
        """
        # Schedule daily job
        schedule.every().day.at(daily_time).do(self.run_daily_job)
        logger.info(f"Scheduled daily job at {daily_time}")
        
        logger.info("Scheduler started. Press Ctrl+C to stop.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")


def manual_process():
    """Manual processing function - processes all dates"""
    
    # Configuration - Update these values
    CONFIG = {
        "service_account_file": "C:/Users/Henry/Desktop/Fi Stats/credentials.json",
        "input_sheet_url": "https://docs.google.com/spreadsheets/d/1Cp4YA-D4aVMP7CENnhrfUZGL4sFGPSvEeR0F_5Ml0AM/edit?gid=2022820331#gid=2022820331",
        "output_sheet_url": "https://docs.google.com/spreadsheets/d/1Quqn1YMHkEwkSZ3dfz4Lv97T5Vjgyuy-GTGpAyFG7mw/edit?gid=930168503#gid=930168503"
    }
    
    try:
        print("\n" + "="*60)
        print("           🔄 MANUAL PROCESSING STARTED")
        print("="*60)
        
        # Initialize processor
        print("🔐 Authenticating with Google Sheets...")
        processor = GoogleSheetsKPIProcessor(
            service_account_file=CONFIG["service_account_file"],
            input_sheet_url=CONFIG["input_sheet_url"],
            output_sheet_url=CONFIG["output_sheet_url"]
        )
        
        print("📖 Reading data from input sheet...")
        # Process all dates
        result_df = processor.process_all_dates()
        
        if not result_df.empty:
            print("\n" + "="*60)
            print("           ✅ PROCESSING COMPLETED!")
            print("="*60)
            print(f"📊 Total records processed: {len(result_df)}")
            
            # Show date range summary
            unique_dates = sorted(result_df['Date'].unique())
            print(f"📅 Date range: {unique_dates[0]} to {unique_dates[-1]}")
            print(f"📈 Total dates processed: {len(unique_dates)}")
            
            # Show summary by date
            print(f"\n📋 Records by date:")
            date_summary = result_df.groupby('Date').agg({
                'Email': 'nunique',
                'Hours': 'sum'
            }).round(2)
            date_summary.columns = ['Users', 'Hours']
            
            for date, row in date_summary.iterrows():
                print(f"   📅 {date}: {int(row['Users'])} users, {row['Hours']:.1f} hours")
            
            # Overall summary
            total_users = result_df['Email'].nunique()
            total_hours = result_df['Hours'].sum()
            print(f"\n🎯 SUMMARY:")
            print(f"   👥 Total unique users: {total_users}")
            print(f"   ⏰ Total hours: {total_hours:.2f}")
            print(f"   📊 Average hours per user: {(total_hours/total_users):.2f}")
            
            print(f"\n📤 Data has been written to your output Google Sheet!")
            print("="*60)
            
        else:
            print("\n❌ No data found to process")
            
        # Wait for user input before closing
        input("\nPress Enter to return to main menu...")
            
    except Exception as e:
        print(f"\n❌ Processing failed: {str(e)}")
        logger.error(f"Manual processing failed: {str(e)}")
        input("\nPress Enter to return to main menu...")


def scheduled_process():
    """Scheduled processing function"""
    
    # Configuration - Update these values
    CONFIG = {
        "service_account_file": "C:/Users/Henry/Desktop/Fi Stats/credentials.json",
        "input_sheet_url": "https://docs.google.com/spreadsheets/d/1O-H-fygQGuWVoxL4l3pb-A2Pno8dJrH7GbtuE-3KtSQ/edit?gid=1099049137#gid=1099049137",
        "output_sheet_url": "https://docs.google.com/spreadsheets/d/1Quqn1YMHkEwkSZ3dfz4Lv97T5Vjgyuy-GTGpAyFG7mw/edit?gid=930168503#gid=930168503",
        "daily_run_time": "08:00"  # 8 AM
    }
    
    try:
        print("\n" + "="*60)
        print("           ⏰ AUTOMATED SCHEDULER SETUP")
        print("="*60)
        
        # Test connection first
        print("🔐 Testing authentication...")
        processor = GoogleSheetsKPIProcessor(
            service_account_file=CONFIG["service_account_file"],
            input_sheet_url=CONFIG["input_sheet_url"],
            output_sheet_url=CONFIG["output_sheet_url"]
        )
        
        print("✅ Authentication successful!")
        print(f"⏰ Scheduling daily runs at {CONFIG['daily_run_time']}")
        
        # Initialize scheduler
        scheduler = ScheduledProcessor(processor)
        
        print("\n" + "="*60)
        print("           🤖 SCHEDULER RUNNING")
        print("="*60)
        print(f"📅 Daily processing scheduled for: {CONFIG['daily_run_time']}")
        print("🔄 The processor will run automatically every day")
        print("📊 All dates in the input sheet will be processed")
        print("💾 Results will be written to the output sheet")
        print("\n🛑 Press Ctrl+C to stop the scheduler")
        print("="*60)
        
        # Start automated processing
        scheduler.start_scheduler(
            daily_time=CONFIG["daily_run_time"]
        )
        
    except KeyboardInterrupt:
        print("\n\n🛑 Scheduler stopped by user")
        print("👋 Returning to main menu...")
    except Exception as e:
        print(f"\n❌ Failed to start scheduler: {str(e)}")
        logger.error(f"Failed to start processor: {str(e)}")
        input("\nPress Enter to return to main menu...")


def main():
    """Main function with options for manual or scheduled processing"""
    
    print("=" * 50)
    print("    📊 KPI PROCESSOR - GOOGLE SHEETS EDITION")
    print("=" * 50)
    print()
    print("Choose your processing option:")
    print()
    print("1️⃣  Manual Processing")
    print("   → Process all dates immediately")
    print("   → One-time execution")
    print("   → See results right away")
    print()
    print("2️⃣  Automated Scheduling")
    print("   → Set up daily automated runs")
    print("   → Runs at 8:00 AM every day")
    print("   → Continuous background processing")
    print()
    print("0️⃣  Exit")
    print()
    
    while True:
        choice = input("Enter your choice (1, 2, or 0): ").strip()
        
        if choice == "1":
            print("\n🚀 Starting manual processing...")
            manual_process()
            break
        elif choice == "2":
            print("\n⏰ Setting up automated scheduling...")
            print("This will run the processor daily at 8:00 AM")
            confirm = input("Continue? (y/n): ").strip().lower()
            if confirm in ['y', 'yes']:
                scheduled_process()
            else:
                print("Cancelled. Returning to menu...")
                continue
            break
        elif choice == "0":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please enter 1, 2, or 0.")
            continue


if __name__ == "__main__":
    main()
