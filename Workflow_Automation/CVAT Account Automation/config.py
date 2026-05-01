"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for CVAT automation"""

    # CVAT Settings
    CVAT_URL = os.getenv('CVAT_URL', 'https://cvat.ayadata.ai')
    CVAT_USERNAME = os.getenv('CVAT_USERNAME')
    CVAT_PASSWORD = os.getenv('CVAT_PASSWORD')
    CVAT_API_TOKEN = os.getenv('CVAT_API_TOKEN')
    CVAT_ORGANIZATION_ID = os.getenv('CVAT_ORGANIZATION_ID')

    # Google Sheets Settings
    GOOGLE_SHEET_ID = os.getenv('GOOGLE_SHEET_ID')
    GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
    EMAIL_COLUMN_NAME = os.getenv('EMAIL_COLUMN_NAME', 'Email')

    # Tracking
    PROCESSED_EMAILS_FILE = 'processed_emails.json'

    # User Role
    DEFAULT_ROLE = 'worker'

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []

        if not cls.CVAT_USERNAME and not cls.CVAT_API_TOKEN:
            errors.append("Either CVAT_USERNAME or CVAT_API_TOKEN must be set")

        if cls.CVAT_USERNAME and not cls.CVAT_PASSWORD:
            errors.append("CVAT_PASSWORD must be set when using username authentication")

        if not cls.GOOGLE_SHEET_ID:
            errors.append("GOOGLE_SHEET_ID must be set")

        if not os.path.exists(cls.GOOGLE_CREDENTIALS_FILE):
            errors.append(f"Google credentials file not found: {cls.GOOGLE_CREDENTIALS_FILE}")

        if errors:
            raise ValueError("Configuration errors:\n- " + "\n- ".join(errors))

        return True
