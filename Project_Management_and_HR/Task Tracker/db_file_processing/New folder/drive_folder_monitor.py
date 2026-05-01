"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import os
import time
import json
from datetime import datetime, timedelta
import logging
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
import threading
from collections import defaultdict
import sys

# Configuration
SCOPES = ['https://www.googleapis.com/auth/drive']
MONITOR_CONFIG_FILE = 'monitor_config.json'

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('folder_monitor.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class DrivefolderMonitor:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self.monitoring = False
        self.folder_stats = {}
        self.previous_stats = {}
        self.change_history = []
        self.session_start = datetime.now()
        self.authenticate()
        
    def authenticate(self):
        """Authenticate with Google Drive API."""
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
        
        self.service = build('drive', 'v3', credentials=creds)
        logging.info("Google Drive authentication successful")
    
    def find_folder_by_name(self, folder_name, parent_id=None):
        """Find folder by name."""
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
        if parent_id:
            query += f" and '{parent_id}' in parents"
        
        results = self.service.files().list(q=query).execute()
        items = results.get('files', [])
        return items[0] if items else None
    
    def list_files_in_folder(self, folder_id, mime_type=None):
        """List files in a folder with metadata."""
        query = f"'{folder_id}' in parents and trashed=false"
        if mime_type:
            query += f" and mimeType='{mime_type}'"
        
        results = self.service.files().list(
            q=query,
            fields="files(id,name,mimeType,size,modifiedTime,createdTime)"
        ).execute()
        return results.get('files', [])
    
    def get_folder_stats(self, folder_id, folder_name):
        """Get comprehensive statistics for a folder."""
        try:
            files = self.list_files_in_folder(folder_id)
            
            stats = {
                'folder_name': folder_name,
                'folder_id': folder_id,
                'total_files': len(files),
                'file_types': defaultdict(int),
                'size_by_type': defaultdict(int),
                'recent_files': [],
                'oldest_file': None,
                'newest_file': None,
                'total_size': 0,
                'last_updated': datetime.now().isoformat()
            }
            
            # Analyze files
            file_times = []
            for file in files:
                # Count by file type
                if file['name'].endswith('.db'):
                    stats['file_types']['🗄️ database'] += 1
                elif file['name'].endswith('.mp4'):
                    stats['file_types']['🎬 video'] += 1
                elif file['name'].endswith(('.xlsx', '.csv')):
                    stats['file_types']['📊 report'] += 1
                else:
                    stats['file_types']['📄 other'] += 1
                
                # Size tracking
                if 'size' in file and file['size']:
                    size = int(file['size'])
                    stats['total_size'] += size
                    
                    if file['name'].endswith('.db'):
                        stats['size_by_type']['🗄️ database'] += size
                    elif file['name'].endswith('.mp4'):
                        stats['size_by_type']['🎬 video'] += size
                    elif file['name'].endswith(('.xlsx', '.csv')):
                        stats['size_by_type']['📊 report'] += size
                    else:
                        stats['size_by_type']['📄 other'] += size
                
                # Time tracking
                if 'modifiedTime' in file:
                    modified_time = datetime.fromisoformat(file['modifiedTime'].replace('Z', '+00:00'))
                    file_times.append((file['name'], modified_time))
                    
                    # Check if file is recent (last 24 hours)
                    if modified_time > datetime.now().replace(tzinfo=modified_time.tzinfo) - timedelta(hours=24):
                        stats['recent_files'].append({
                            'name': file['name'],
                            'modified': modified_time.strftime('%Y-%m-%d %H:%M:%S'),
                            'size': self.format_size(int(file['size'])) if 'size' in file and file['size'] else 'Unknown'
                        })
            
            # Sort recent files by modification time
            stats['recent_files'].sort(key=lambda x: x['modified'], reverse=True)
            stats['recent_files'] = stats['recent_files'][:10]  # Keep only 10 most recent
            
            # Find oldest and newest files
            if file_times:
                file_times.sort(key=lambda x: x[1])
                stats['oldest_file'] = {
                    'name': file_times[0][0],
                    'modified': file_times[0][1].strftime('%Y-%m-%d %H:%M:%S')
                }
                stats['newest_file'] = {
                    'name': file_times[-1][0],
                    'modified': file_times[-1][1].strftime('%Y-%m-%d %H:%M:%S')
                }
            
            return stats
            
        except Exception as e:
            logging.error(f"Error getting folder stats: {e}")
            return None
    
    def format_size(self, size_bytes):
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def detect_changes(self, current_stats, previous_stats):
        """Detect changes between current and previous stats."""
        changes = []
        
        if not previous_stats:
            return changes
        
        for folder_name, current in current_stats.items():
            if folder_name not in previous_stats:
                continue
                
            previous = previous_stats[folder_name]
            
            # Check total file count changes
            if current['total_files'] != previous['total_files']:
                diff = current['total_files'] - previous['total_files']
                icon = "📈" if diff > 0 else "📉"
                changes.append({
                    'folder': folder_name,
                    'type': f'{icon} file_count',
                    'change': f"{'+' if diff > 0 else ''}{diff}",
                    'current': current['total_files'],
                    'previous': previous['total_files'],
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                })
            
            # Check file type changes
            for file_type in current['file_types']:
                current_count = current['file_types'][file_type]
                previous_count = previous['file_types'].get(file_type, 0)
                
                if current_count != previous_count:
                    diff = current_count - previous_count
                    icon = "📈" if diff > 0 else "📉"
                    changes.append({
                        'folder': folder_name,
                        'type': f'{icon} {file_type}',
                        'change': f"{'+' if diff > 0 else ''}{diff}",
                        'current': current_count,
                        'previous': previous_count,
                        'timestamp': datetime.now().strftime('%H:%M:%S')
                    })
            
            # Check size changes
            if current['total_size'] != previous['total_size']:
                diff = current['total_size'] - previous['total_size']
                icon = "📈" if diff > 0 else "📉"
                changes.append({
                    'folder': folder_name,
                    'type': f'{icon} 💾 size',
                    'change': f"{'+' if diff > 0 else ''}{self.format_size(diff)}",
                    'current': self.format_size(current['total_size']),
                    'previous': self.format_size(previous['total_size']),
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                })
        
        return changes
    
    def setup_monitoring(self):
        """Setup folders to monitor."""
        print("📡 Google Drive Folder Monitor Setup")
        print("=" * 40)
        
        # Get main folder name
        main_folder_name = input("📁 Enter the main folder name to monitor: ")
        
        try:
            # Find main folder
            main_folder = self.find_folder_by_name(main_folder_name)
            if not main_folder:
                print(f"❌ Folder '{main_folder_name}' not found!")
                return None
            
            print(f"✅ Found main folder: {main_folder['name']}")
            
            # Find subfolders
            subfolders = self.list_files_in_folder(main_folder['id'], 'application/vnd.google-apps.folder')
            
            if not subfolders:
                print("⚠️ No subfolders found. Monitoring main folder only.")
                folders_to_monitor = {main_folder_name: main_folder['id']}
            else:
                print(f"📂 Found {len(subfolders)} subfolders:")
                folders_to_monitor = {main_folder_name: main_folder['id']}
                
                for subfolder in subfolders:
                    print(f"  📁 {subfolder['name']}")
                    folders_to_monitor[f"{main_folder_name}/{subfolder['name']}"] = subfolder['id']
            
            print(f"💾 Ready to monitor {len(folders_to_monitor)} folder(s)")
            return folders_to_monitor
            
        except Exception as e:
            print(f"❌ Error setting up monitoring: {e}")
            logging.error(f"Error setting up monitoring: {e}")
            return None
    
    def clear_screen(self):
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_dashboard(self, current_stats, recent_changes, folders_to_monitor):
        """Display the monitoring dashboard."""
        self.clear_screen()
        
        session_duration = datetime.now() - self.session_start
        hours = int(session_duration.total_seconds() // 3600)
        minutes = int((session_duration.total_seconds() % 3600) // 60)
        seconds = int(session_duration.total_seconds() % 60)
        
        print("=" * 80)
        print(f"📡 GOOGLE DRIVE FOLDER MONITOR - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️ Session Duration: {hours:02d}:{minutes:02d}:{seconds:02d}")
        print("=" * 80)
        
        # Display folder statistics
        for folder_name, stats in current_stats.items():
            print(f"\n📁 FOLDER: {folder_name}")
            print("-" * 50)
            print(f"📊 Total Files: {stats['total_files']}")
            print(f"💾 Total Size: {self.format_size(stats['total_size'])}")
            
            if stats['file_types']:
                print("📋 File Types:")
                for file_type, count in stats['file_types'].items():
                    size_info = ""
                    if file_type in stats['size_by_type']:
                        size_info = f" ({self.format_size(stats['size_by_type'][file_type])})"
                    print(f"  {file_type}: {count}{size_info}")
            
            if stats['newest_file']:
                print(f"🆕 Newest File: {stats['newest_file']['name']} ({stats['newest_file']['modified']})")
            
            if stats['recent_files']:
                print(f"🔥 Recent Files (last 24h): {len(stats['recent_files'])}")
                for recent in stats['recent_files'][:3]:  # Show top 3
                    print(f"  📄 {recent['name']} - {recent['modified']} ({recent['size']})")
        
        # Display recent changes
        if recent_changes:
            print(f"\n🔔 RECENT CHANGES")
            print("-" * 50)
            for change in recent_changes[-10:]:  # Show last 10 changes
                print(f"⏰ [{change['timestamp']}] 📁 {change['folder']} - {change['type']}: {change['change']}")
        else:
            print(f"\n😴 No changes detected this session")
        
        print("\n" + "=" * 80)
        print("❌ Press Ctrl+C to stop monitoring")
        print("🔄 Press 'c' + Enter to change folders (during next refresh)")
        print("🔄 Refreshing data...")
    
    def check_for_input(self):
        """Check for user input during monitoring."""
        import select
        import sys
        
        if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
            input_line = input().strip().lower()
            if input_line == 'c':
                return 'change_folder'
        return None
    
    def start_monitoring(self, refresh_interval=30):
        """Start the monitoring loop."""
        # Always setup folders fresh each time
        folders_to_monitor = self.setup_monitoring()
        if not folders_to_monitor:
            print("❌ Failed to setup monitoring. Exiting.")
            return
        
        print(f"🚀 Starting monitoring for {len(folders_to_monitor)} folder(s)...")
        print(f"⏰ Refresh interval: {refresh_interval} seconds")
        print("⚠️ Press Ctrl+C to stop")
        print("🔄 Type 'c' + Enter to change folders anytime")
        input("📋 Press Enter to start monitoring...")
        
        self.monitoring = True
        
        try:
            while self.monitoring:
                # Collect current stats
                current_stats = {}
                for folder_name, folder_id in folders_to_monitor.items():
                    stats = self.get_folder_stats(folder_id, folder_name)
                    if stats:
                        current_stats[folder_name] = stats
                
                # Detect changes
                changes = self.detect_changes(current_stats, self.previous_stats)
                
                # Add changes to history
                for change in changes:
                    self.change_history.append(change)
                    logging.info(f"Change detected: {change}")
                
                # Display dashboard
                self.display_dashboard(current_stats, self.change_history, folders_to_monitor)
                
                # Update previous stats
                self.previous_stats = current_stats.copy()
                
                # Wait for next refresh with input check
                start_time = time.time()
                while time.time() - start_time < refresh_interval:
                    time.sleep(0.5)
                    
                    # Check for folder change request
                    try:
                        user_input = self.check_for_input()
                        if user_input == 'change_folder':
                            print("\n🔄 Changing folders...")
                            new_folders = self.setup_monitoring()
                            if new_folders:
                                folders_to_monitor = new_folders
                                self.previous_stats = {}  # Reset stats for new folders
                                self.change_history = []  # Reset change history
                                print("✅ Folder changed successfully!")
                                input("📋 Press Enter to continue monitoring...")
                            break
                    except:
                        pass  # Input checking might not work on all systems
                
        except KeyboardInterrupt:
            self.monitoring = False
            print(f"\n🛑 Monitoring stopped by user")
            
            # Show final summary
            session_duration = datetime.now() - self.session_start
            hours = int(session_duration.total_seconds() // 3600)
            minutes = int((session_duration.total_seconds() % 3600) // 60)
            
            print(f"\n📊 Session Summary:")
            print(f"⏱️ Duration: {hours:02d}h {minutes:02d}m")
            print(f"🔔 Total Changes Detected: {len(self.change_history)}")
            print(f"📁 Folders Monitored: {len(folders_to_monitor)}")
            
            if self.change_history:
                print(f"📈 Change Types:")
                change_types = defaultdict(int)
                for change in self.change_history:
                    change_types[change['type']] += 1
                for change_type, count in change_types.items():
                    print(f"  {change_type}: {count}")
        
        except Exception as e:
            print(f"❌ Error during monitoring: {e}")
            logging.error(f"Error during monitoring: {e}")
        
        finally:
            logging.info("Monitoring session ended")

def main():
    """Main function to start the folder monitor."""
    print("📡 Google Drive Folder Monitor")
    print("=" * 30)
    
    try:
        monitor = DrivefolderMonitor()
        
        # Ask for refresh interval
        try:
            interval = input("⏰ Enter refresh interval in seconds (default: 30): ").strip()
            interval = int(interval) if interval else 30
            if interval < 5:
                print("⚠️ Minimum interval is 5 seconds, using 5 seconds")
                interval = 5
        except ValueError:
            print("⚠️ Invalid interval, using default 30 seconds")
            interval = 30
        
        monitor.start_monitoring(refresh_interval=interval)
        
    except Exception as e:
        logging.error(f"Error starting monitor: {e}")
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()