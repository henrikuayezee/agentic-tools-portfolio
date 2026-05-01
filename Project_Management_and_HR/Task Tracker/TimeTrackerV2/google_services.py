"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import time
import logging
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

from config import DRIVE_ROOT_FOLDER_ID, SHEET_ID, RETRY_ATTEMPTS

# Scope for full Drive and Sheets access
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/spreadsheets'
]

class GoogleServices:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.creds = None
        self.drive_service = None
        self.sheets_service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Google Drive API using User OAuth (like db_file_processing)."""
        creds = None
        
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(f"Please download credentials.json from Google Cloud Console")
                
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.creds = creds
        self.drive_service = build('drive', 'v3', credentials=self.creds)
        self.sheets_service = build('sheets', 'v4', credentials=self.creds)
        print("Authentication Successful")

    def _execute_with_retry(self, func, *args, **kwargs):
        """Execute an API function with exponential backoff retry."""
        for attempt in range(RETRY_ATTEMPTS):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == RETRY_ATTEMPTS - 1:
                    raise e
                time.sleep((2 ** attempt) + 1) # 2s, 3s, 5s...

    def get_projects_from_master(self):
        """Fetch list of projects from the Master Config Sheet."""
        if not self.sheets_service: return []
        
        try:
            # Assuming 'Projects!A2:A' contains the list
            # We can also just grab the first column of the first sheet
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=SHEET_ID, range="A2:A"
            ).execute()
            rows = result.get('values', [])
            return [row[0] for row in rows if row]
        except Exception as e:
            print(f"Error fetching projects: {e}")
            return []

    def find_or_create_folder(self, folder_name, parent_id):
        """Find a folder by name within a parent, or create it if missing."""
        query = f"mimeType='application/vnd.google-apps.folder' and name='{folder_name}' and '{parent_id}' in parents and trashed=false"
        results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get('files', [])

        if files:
            return files[0]['id']
        else:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_id]
            }
            folder = self.drive_service.files().create(body=file_metadata, fields='id').execute()
            return folder.get('id')

    def find_file_in_folder(self, file_name, folder_id):
        """Find a specific file (non-folder) in a parent folder."""
        query = f"name='{file_name}' and '{folder_id}' in parents and trashed=false"
        results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get('files', [])
        return files[0]['id'] if files else None

        return {
            'video_folder_id': video_data_id,
            'stats_sheet_id': sheet_id
        }

    def ensure_project_structure(self, project_name):
        try:
            print(f"DEBUG: Ensuring structure for project '{project_name}' in root '{DRIVE_ROOT_FOLDER_ID}'")
            
            # DIRECT SEARCH for Project Folder to test API
            # This specific query format is the most standard
            query = f"mimeType='application/vnd.google-apps.folder' and '{DRIVE_ROOT_FOLDER_ID}' in parents and name='{project_name}' and trashed=false"
            print(f"DEBUG: Executing Query: {query}")
            
            results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
            files = results.get('files', [])
            
            if files:
                project_id = files[0]['id']
                print(f"DEBUG: Found Project Folder: {project_id}")
            else:
                print("DEBUG: Creating Project Folder...")
                file_metadata = {
                    'name': project_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [DRIVE_ROOT_FOLDER_ID]
                }
                # Using execute() directly
                file = self.drive_service.files().create(body=file_metadata, fields='id').execute()
                project_id = file.get('id')
                print(f"DEBUG: Created Project Folder: {project_id}")

            # 2. Subfolders
            video_data_id = self.find_or_create_folder("video data", project_id)
            stats_data_id = self.find_or_create_folder("stats data", project_id)
            
            # 3. Stats Sheet
            sheet_name = f"{project_name}_Stats"
            sheet_id = self.find_file_in_folder(sheet_name, stats_data_id)
            
            if not sheet_id:
                # Create Google Sheet (works with User OAuth)
                file_metadata = {
                    'name': sheet_name,
                    'mimeType': 'application/vnd.google-apps.spreadsheet',
                    'parents': [stats_data_id]
                }
                file = self.drive_service.files().create(body=file_metadata, fields='id').execute()
                sheet_id = file.get('id')
                self.init_sheet_headers(sheet_id)
                
            return {
                'video_folder_id': video_data_id,
                'stats_sheet_id': sheet_id
            }
        except Exception as e:
            if 'storageQuotaExceeded' in str(e):
                print("\nCRITICAL ERROR: The Service Account's Drive storage is FULL.")
                print("Service Accounts usually have a 15GB limit independent of your personal Drive.")
                print("Please delete old files created by 'task-tracker@...' or empty the trash.\n")
            
            print(f"ERROR in ensure_project_structure: {e}")
            import traceback
            traceback.print_exc()
            raise e

    def init_sheet_headers(self, spreadsheet_id):
        """Write headers to a new stats sheet."""
        headers = [["Task ID", "User Name", "Email", "Task Type", "Start Time", "End Time", "Duration", "Video Link"]]
        body = {'values': headers}
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id, range="A1",
            valueInputOption="RAW", body=body
        ).execute()

    def upload_video(self, local_path, project_name, user_name, task_id):
        """Uploads video to Project/video data/User Name/TaskID.mp4"""
        structure = self.ensure_project_structure(project_name)
        video_root = structure['video_folder_id']
        
        # User Folder
        user_folder_id = self.find_or_create_folder(user_name, video_root)
        
        # Upload File
        file_metadata = {
            'name': f"{task_id}.mp4",
            'parents': [user_folder_id]
        }
        media = MediaFileUpload(local_path, mimetype='video/mp4', resumable=True)
        
        file = self.drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, webViewLink'
        ).execute()
        # _execute_with_retry logic above is slightly flawed for API objects. 
        # Correct approach: Wrapper calls .execute() inside the loop.
        # Simplified for this specific call:
        
        return file.get('webViewLink')

    def log_session(self, project_name, data):
        """Logs the session data to the project-specific sheet."""
        structure = self.ensure_project_structure(project_name)
        sheet_id = structure['stats_sheet_id']
        
        row_data = [[
            data['task_id'],
            data['user'],
            data['email'],
            data['task_type'],
            data['start_time'].strftime("%Y-%m-%d %H:%M:%S"),
            data['end_time'].strftime("%Y-%m-%d %H:%M:%S"),
            data['duration'],
            data.get('video_link', 'Pending')
        ]]
        
        body = {'values': row_data}
        
        self.sheets_service.spreadsheets().values().append(
            spreadsheetId=sheet_id, range="A1",
            valueInputOption="USER_ENTERED", body=body
        ).execute()

