"""
Tool: New Fi Stats
Category: Data Processing
Description: A component of the New Fi Stats tool.
"""

import csv
import sys
from datetime import datetime

def parse_float(value):
    try:
        return float(value.replace(',', ''))
    except (ValueError, AttributeError):
        return 0.0

def parse_int(value):
    try:
        return int(value.replace(',', ''))
    except (ValueError, AttributeError):
        return 0

def process_data(session_file, stage_file, target_date_session, target_date_stage):
    # Read Session Data
    session_data = []
    current_email = None
    
    with open(session_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        headers = next(reader) # Skip header
        # Headers: Email, Start Date, Step, CountDistinct, Avg Duration, Avg Action
        
        for row in reader:
            if not row: continue
            
            # Fill down Email
            if row[0].strip():
                current_email = row[0].strip()
            
            if not current_email:
                continue
                
            date_str = row[1].strip()
            if date_str != target_date_session:
                continue
                
            step = row[2].strip()
            count_distinct = parse_int(row[3])
            avg_duration = parse_float(row[4])
            avg_action = parse_float(row[5])
            
            session_data.append({
                'Email': current_email,
                'Date': date_str,
                'Step': step,
                'CountDistinct': count_distinct,
                'AvgDuration': avg_duration,
                'AvgAction': avg_action,
                'Hours': (count_distinct * avg_duration) / 60
            })

    # Read Stage Data
    # Structure: Email, Creation Date, Next If Accepted, ANNOTATION, PRESCREEN, REVIEW, Total
    # Note: Headers in file are on line 2 (index 1) based on previous view_file
    
    stage_lookup = {} # Key: (Email, Step) -> False Count
    
    current_email_stage = None
    current_date_stage = None
    
    with open(stage_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        # Skip first line (metadata)
        next(reader) 
        # Read Header
        headers = next(reader)
        # Expected: Email, Creation Date, Next If Accepted, ANNOTATION, PRESCREEN, REVIEW, Total
        
        # Map columns
        try:
            idx_email = 0
            idx_date = 1
            idx_status = 2
            idx_annotation = 3
            idx_prescreen = 4
            idx_review = 5
        except IndexError:
            print("Error: Stage file structure unexpected")
            return

        for row in reader:
            if not row: continue
            
            # Fill down Email
            if row[idx_email].strip():
                current_email_stage = row[idx_email].strip()
            
            # Fill down Date (only if email didn't change, or if it did, date should be there)
            if row[idx_date].strip():
                current_date_stage = row[idx_date].strip()
            
            if current_date_stage != target_date_stage:
                continue
                
            status = row[idx_status].strip().lower()
            if status == 'false':
                # This row contains false counts
                # Store for each step
                if current_email_stage:
                    # Annotation
                    if len(row) > idx_annotation and row[idx_annotation].strip():
                        key = (current_email_stage, 'ANNOTATE') # Map to Session Step Name
                        stage_lookup[key] = parse_int(row[idx_annotation])
                    
                    # Prescreen
                    if len(row) > idx_prescreen and row[idx_prescreen].strip():
                        key = (current_email_stage, 'PRESCREEN')
                        stage_lookup[key] = parse_int(row[idx_prescreen])
                        
                    # Review
                    if len(row) > idx_review and row[idx_review].strip():
                        key = (current_email_stage, 'REVIEW')
                        stage_lookup[key] = parse_int(row[idx_review])

    # Merge and Write to File
    output_file = "c:/Users/Henry/Desktop/New Fi Stats/output_2025_11_27.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Email", "Date", "Step", "CountDistinct", "Avg Duration", "Avg Action", "Hours", "False Count"])
        
        for row in session_data:
            key = (row['Email'], row['Step'])
            false_count = stage_lookup.get(key, 0)
            
            writer.writerow([
                row['Email'],
                row['Date'],
                row['Step'],
                row['CountDistinct'],
                f"{row['AvgDuration']:.2f}",
                f"{row['AvgAction']:.2f}",
                f"{row['Hours']:.2f}",
                false_count
            ])
    print(f"Output written to {output_file}")

if __name__ == "__main__":
    session_path = r"c:/Users/Henry/Desktop/New Fi Stats/Fi Daily Stats - session.csv"
    stage_path = r"c:/Users/Henry/Desktop/New Fi Stats/Fi Daily Stats - stage.csv"
    target_date_session = "2025-11-27"
    target_date_stage = "11/27/2025"
    
    process_data(session_path, stage_path, target_date_session, target_date_stage)
