"""
Tool: Task Tracker
Category: Project Management and HR
Description: A component of the Task Tracker tool.
"""

import cv2
import os
import shutil
import glob
from config import FPS, VIDEO_SCALE

def create_video_from_frames(source_folder, output_path, fps=FPS):
    """
    Stitches images from source_folder into an MP4 video at output_path.
    Returns True if successful, False otherwise.
    """
    try:
        images = sorted(glob.glob(os.path.join(source_folder, "*.jpg")))
        if not images:
            print("No images found to process.")
            return False

        # Read first frame to get dimensions
        frame = cv2.imread(images[0])
        height, width, layers = frame.shape
        
        # Apply scaling if needed
        if VIDEO_SCALE != 1.0:
            width = int(width * VIDEO_SCALE)
            height = int(height * VIDEO_SCALE)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        for image_file in images:
            frame = cv2.imread(image_file)
            if VIDEO_SCALE != 1.0:
                frame = cv2.resize(frame, (width, height))
            video.write(frame)

        video.release()
        cv2.destroyAllWindows()
        
        return True
    except Exception as e:
        print(f"Error creating video: {e}")
        return False

def cleanup_temp_folder(folder_path):
    """Deletes the temp folder and its contents."""
    try:
        shutil.rmtree(folder_path)
    except Exception as e:
        print(f"Error cleaning up {folder_path}: {e}")
