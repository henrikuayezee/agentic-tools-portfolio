# implementation Plan: Time Tracker V2

## Overview
A desktop application for Windows and MacOS that allows users to track time against specific projects. Video evidence of work is captured, processed locally, and uploaded to Google Drive. Session data is handled via Google Sheets.

## Architecture

### 1. User Interface (UI)
**Framework**: `tkinter` + `ttk` (Standard Python GUI)

**Screens**:
1.  **Login/Setup**:
    *   Form: Full Name, Email, Project Selection (Dropdown).
    *   Logic: Fetches valid projects from a **Master Configuration Sheet**.
2.  **Tracker Dashboard**:
    *   Form: Task ID, Task Type (Dropdown: Annotation, Review, etc).
    *   Controls: Start, Stop, Exit Project.
    *   Feedback: Status of uploads/processing (e.g., "Uploading 2 videos...").

### 2. Core Logic
*   **Recorder**: Captures screenshots at 1 FPS. Stores temporarily on disk.
*   **Video Processor**: Compiles screenshots into `.mp4` using `cv2` (OpenCV).
*   **Cloud Handler**:
    *   **Folder Structure Enforcement**:
        *   Checks/Creates: `Root/ProjectName/`
        *   Checks/Creates: `Root/ProjectName/video data/`
        *   Checks/Creates: `Root/ProjectName/stats data/`
        *   Checks/Creates: `Root/ProjectName/video data/UserName/`
    *   **Stats Sheet**:
        *   Locates or Creates a specific Google Sheet for the project inside `stats data/`.
        *   Appends row: [Task ID, User, Email, Type, Start, End, Duration, Video Link].
    *   **Drive**: Upload to `Root/ProjectName/video data/UserName/TaskID.mp4`.

### 3. Background Services
*   **Queue System**: A threaded queue manager. UI remains responsive while heavy lifting happens in background threads.
*   **Concurrency**: Uses API retry logic (exponential backoff) to handle multiple users.

## Data Structure

### Google Drive Hierarchy
```
Root_Folder/
  ├── Project_A/
  │    ├── video data/
  │    │    ├── User_John_Doe/
  │    │    │    └── TASK-101.mp4
  │    │    └── User_Jane_Smith/
  │    └── stats data/
  │         └── Project_A_Stats.gsheet (Google Sheet)
  └── Project_B/
       ├── video data/
       └── stats data/
```

### Google Sheet (Project_Stats.gsheet)
| Task ID | User Name | Email | Task Type | Start Time | End Time | Duration | Video Link | Upload Status |
|---------|-----------|-------|-----------|------------|----------|----------|------------|---------------|

## Technical Requirements
*   **OS**: Windows & MacOS compatible.
*   **Python Dependencies**:
    *   `opencv-python` (Video)
    *   `pillow` (Screenshots)
    *   `google-api-python-client`, `google-auth` (Cloud)
    *   `requests` (Network)

## Development Phases
1.  **Phase 1: Foundation**: Setup project structure, credential management, and basic UI shell.
2.  **Phase 2: Recorder & Video**: Implement screenshot loop and video generation.
3.  **Phase 3: Cloud Integration**: Implement Drive upload and Sheets logging.
4.  **Phase 4: Concurrency & Async**: Wire up the background queue so the UI is responsive.
5.  **Phase 5: Validation & Polish**: Add name/email regex, project dropdown fetching.

## Questions for User
*   Do you have the `credentials.json` (Service Account Key) ready?
*   Do you have a specific Google Sheet ID created, or should the app create one?
