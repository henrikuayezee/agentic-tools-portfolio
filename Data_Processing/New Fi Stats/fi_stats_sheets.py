"""
Tool: New Fi Stats
Category: Data Processing
Description: A component of the New Fi Stats tool.
"""

import gspread
from oauth2client.service_account import ServiceAccountCredentials
import datetime
import sys

# CONFIGURATION
SPREADSHEET_NAME = "Fi Daily Stats" # Exact name of your Google Sheet
SHEET_NAMES = {
    'SESSION': 'session',
    'STAGE': 'stage',
    'OUTPUT': 'stats from Fi'
}
CREDENTIALS_FILE = 'credentials.json'

def get_service():
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
    client = gspread.authorize(creds)
    return client

def parse_float(value):
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value.replace(',', ''))
    except (ValueError, AttributeError):
        return 0.0

def parse_int(value):
    if isinstance(value, (int, float)):
        return int(value)
    try:
        return int(value.replace(',', ''))
    except (ValueError, AttributeError):
        return 0

def normalize_date(date_str):
    """
    Normalizes date to YYYY-MM-DD string.
    Handles '2025-11-27' and '11/27/2025'.
    """
    if not date_str:
        return None
    
    # Check if already YYYY-MM-DD
    try:
        datetime.datetime.strptime(date_str, '%Y-%m-%d')
        return date_str
    except ValueError:
        pass
        
    # Check if MM/DD/YYYY
    try:
        dt = datetime.datetime.strptime(date_str, '%m/%d/%Y')
        return dt.strftime('%Y-%m-%d')
    except ValueError:
        pass
        
    return None

def get_sheet_data(sheet):
    """Reads all data from a sheet."""
    return sheet.get_all_values()

def process_stats(target_date_start, target_date_end=None, log_callback=print):
    log_callback("Connecting to Google Sheets...")
    client = get_service()
    
    try:
        ss = client.open(SPREADSHEET_NAME)
    except gspread.SpreadsheetNotFound:
        log_callback(f"Error: Could not find spreadsheet named '{SPREADSHEET_NAME}'.")
        log_callback("Please ensure the name is correct and the sheet is shared with the service account.")
        return

    log_callback("Reading data...")
    try:
        session_sheet = ss.worksheet(SHEET_NAMES['SESSION'])
        stage_sheet = ss.worksheet(SHEET_NAMES['STAGE'])
    except gspread.WorksheetNotFound as e:
        log_callback(f"Error: Could not find worksheet. {e}")
        return

    session_rows = get_sheet_data(session_sheet)
    stage_rows = get_sheet_data(stage_sheet)

    log_callback(f"Processing data for {target_date_start}...")
    
    # Parse target dates
    start_dt = datetime.datetime.strptime(target_date_start, '%Y-%m-%d')
    end_dt = datetime.datetime.strptime(target_date_end, '%Y-%m-%d') if target_date_end else start_dt
    
    target_dates = []
    curr = start_dt
    while curr <= end_dt:
        target_dates.append(curr.strftime('%Y-%m-%d'))
        curr += datetime.timedelta(days=1)

    # --- PROCESS STAGE DATA ---
    # Logic: Fill down Email AND Date.
    # Filter by target dates.
    # Store False counts.
    
    stage_lookup = {} # Key: (Email, Date, Step) -> Count
    
    # Find headers in Stage (row 2, index 1)
    # But we need to be dynamic like the Apps Script was trying to be?
    # Let's stick to the Python script logic which assumed row 2.
    # Or better, find "Email" row.
    
    stage_header_idx = -1
    for i, row in enumerate(stage_rows):
        if row and row[0].lower().strip() == 'email':
            stage_header_idx = i
            break
            
    if stage_header_idx == -1:
        log_callback("Error: Could not find 'Email' header in Stage sheet.")
        return

    stage_headers = [h.lower() for h in stage_rows[stage_header_idx]]
    try:
        idx_email = stage_headers.index('email')
        idx_date = stage_headers.index('creation date')
        # Find status column (Next If Accepted)
        idx_status = -1
        for i, h in enumerate(stage_headers):
            if 'next if' in h:
                idx_status = i
                break
        
        idx_annotate = stage_headers.index('annotation')
        idx_prescreen = stage_headers.index('prescreen')
        idx_review = stage_headers.index('review')
    except ValueError as e:
        log_callback(f"Error: Missing required column in Stage sheet: {e}")
        return

    current_email = None
    current_date = None
    
    for i in range(stage_header_idx + 1, len(stage_rows)):
        row = stage_rows[i]
        if not row: continue
        
        # Pad row if short
        if len(row) < len(stage_headers):
            row += [''] * (len(stage_headers) - len(row))

        # Fill down Email
        if row[idx_email].strip():
            current_email = row[idx_email].strip()
            
        # Fill down Date
        if row[idx_date].strip():
            raw_date = row[idx_date].strip()
            current_date = normalize_date(raw_date)
            
        if not current_email or not current_date:
            continue
            
        if current_date not in target_dates:
            continue
            
        status = row[idx_status].strip().lower()
        if status == 'false':
            # Store counts
            if row[idx_annotate].strip():
                key = (current_email, current_date, 'ANNOTATE') # Map to Session Step Name
                stage_lookup[key] = parse_int(row[idx_annotate])
            
            if row[idx_prescreen].strip():
                key = (current_email, current_date, 'PRESCREEN')
                stage_lookup[key] = parse_int(row[idx_prescreen])
                
            if row[idx_review].strip():
                key = (current_email, current_date, 'REVIEW')
                stage_lookup[key] = parse_int(row[idx_review])

    # --- PROCESS SESSION DATA ---
    # Logic: Fill down Email. DO NOT Fill down Date (Skip empty dates).
    
    session_header_idx = -1
    for i, row in enumerate(session_rows):
        if row and row[0].lower().strip() == 'email':
            session_header_idx = i
            break
            
    if session_header_idx == -1:
        # Fallback to row 0
        session_header_idx = 0
        
    session_headers = [h.lower() for h in session_rows[session_header_idx]]
    
    # Map columns
    try:
        s_idx_email = session_headers.index('email')
        s_idx_date = -1
        for i, h in enumerate(session_headers):
            if 'start date' in h or 'date' in h:
                s_idx_date = i
                break
        s_idx_step = session_headers.index('step')
        s_idx_count = -1
        for i, h in enumerate(session_headers):
            if 'countdistinct' in h:
                s_idx_count = i
                break
        s_idx_dur = -1
        for i, h in enumerate(session_headers):
            if 'avg duration' in h:
                s_idx_dur = i
                break
        s_idx_act = -1
        for i, h in enumerate(session_headers):
            if 'avg action' in h:
                s_idx_act = i
                break
    except ValueError as e:
        log_callback(f"Error: Missing column in Session sheet: {e}")
        return

    results = []
    current_email_sess = None
    
    for i in range(session_header_idx + 1, len(session_rows)):
        row = session_rows[i]
        if not row: continue
        
        if len(row) < len(session_headers):
            row += [''] * (len(session_headers) - len(row))
            
        # Fill down Email
        if row[s_idx_email].strip():
            current_email_sess = row[s_idx_email].strip()
            
        if not current_email_sess:
            continue
            
        # Check Date (No Fill Down!)
        date_val = row[s_idx_date].strip()
        if not date_val:
            continue
            
        norm_date = normalize_date(date_val)
        if not norm_date or norm_date not in target_dates:
            continue
            
        step = row[s_idx_step].strip()
        count_distinct = parse_int(row[s_idx_count])
        avg_duration = parse_float(row[s_idx_dur])
        avg_action = parse_float(row[s_idx_act])
        
        hours = (count_distinct * avg_duration) / 60
        
        # Lookup False Count
        # Key: (Email, Date, Step)
        # Note: Session step 'ANNOTATE' maps to 'ANNOTATION' in Stage logic?
        # Wait, in buildStageLookup I mapped 'ANNOTATION' -> 'ANNOTATE'.
        # So keys should match 'ANNOTATE'.
        
        lookup_key = (current_email_sess, norm_date, step)
        false_count = stage_lookup.get(lookup_key, 0)
        
        results.append([
            current_email_sess,
            norm_date,
            step,
            count_distinct,
            round(avg_duration, 2),
            round(avg_action, 2),
            round(hours, 2),
            false_count
        ])

    # --- WRITE OUTPUT ---
    log_callback(f"Writing {len(results)} rows to output sheet...")
    
    try:
        output_sheet = ss.worksheet(SHEET_NAMES['OUTPUT'])
    except gspread.WorksheetNotFound:
        output_sheet = ss.add_worksheet(title=SHEET_NAMES['OUTPUT'], rows=1000, cols=20)
        
    output_sheet.clear()
    output_sheet.append_row(["Email", "Date", "Step", "CountDistinct", "Avg Duration", "Avg Action", "Hours", "False Count"])
    if results:
        output_sheet.append_rows(results)
        
    log_callback("Done!")

if __name__ == "__main__":
    # Default to today or prompt?
    # Let's prompt or take args
    if len(sys.argv) > 1:
        start_date = sys.argv[1]
        end_date = sys.argv[2] if len(sys.argv) > 2 else None
    else:
        print("Usage: python fi_stats_sheets.py YYYY-MM-DD [YYYY-MM-DD]")
        print("Defaulting to 2025-11-27 for testing...")
        start_date = "2025-11-27"
        end_date = None
        
    process_stats(start_date, end_date)
