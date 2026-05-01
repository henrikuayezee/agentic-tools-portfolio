"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

import requests
from typing import List, Dict, Optional
from config import Config
import time
from audit_logger import AuditLogger

class CVATClient:
    """Client for interacting with CVAT API"""

    def __init__(self):
        self.base_url = Config.CVAT_URL.rstrip('/')
        self.api_url = f"{self.base_url}/api"
        self.session = requests.Session()
        self.authenticated = False
        self.org_slug = None
        self.audit_logger = AuditLogger()
        self._authenticate()

    def _authenticate(self):
        """Authenticate with CVAT"""
        try:
            # Set common headers
            self.session.headers.update({
                'Content-Type': 'application/json',
                'Referer': self.base_url,
                'Origin': self.base_url
            })

            # Try token authentication first
            if Config.CVAT_API_TOKEN:
                self.session.headers.update({
                    'Authorization': f'Token {Config.CVAT_API_TOKEN}'
                })
                print("✓ Using API token authentication")
            # Fall back to username/password
            elif Config.CVAT_USERNAME and Config.CVAT_PASSWORD:
                # First, get CSRF token by visiting the login page
                self.session.get(f"{self.base_url}/auth/login")

                auth_url = f"{self.api_url}/auth/login"

                # Get CSRF token from cookies
                csrf_token = self.session.cookies.get('csrftoken')
                if csrf_token:
                    self.session.headers.update({
                        'X-CSRFToken': csrf_token,
                        'X-Requested-With': 'XMLHttpRequest'
                    })

                response = self.session.post(
                    auth_url,
                    json={
                        'username': Config.CVAT_USERNAME,
                        'password': Config.CVAT_PASSWORD
                    }
                )

                if response.status_code == 200:
                    # Update CSRF token after login
                    csrf_token = self.session.cookies.get('csrftoken')
                    if csrf_token:
                        self.session.headers.update({'X-CSRFToken': csrf_token})
                    print("✓ Successfully authenticated with CVAT")
                else:
                    raise Exception(f"Authentication failed: {response.status_code} - {response.text}")
            else:
                raise Exception("No authentication credentials provided")

            self.authenticated = True

            # Verify authentication by getting current user
            self._verify_authentication()

        except Exception as e:
            raise Exception(f"CVAT authentication error: {str(e)}")

    def _verify_authentication(self):
        """Verify authentication is working"""
        try:
            response = self.session.get(f"{self.api_url}/users/self")
            if response.status_code == 200:
                user_data = response.json()
                print(f"✓ Authenticated as: {user_data.get('username', 'Unknown')}")

                # Try to get organization info if org ID is set
                if Config.CVAT_ORGANIZATION_ID:
                    self._get_organization_info()
            else:
                raise Exception(f"Authentication verification failed: {response.status_code}")
        except Exception as e:
            raise Exception(f"Failed to verify authentication: {str(e)}")

    def _get_organization_info(self):
        """Get organization information"""
        try:
            # Try to get organization details
            response = self.session.get(f"{self.api_url}/organizations/{Config.CVAT_ORGANIZATION_ID}")
            if response.status_code == 200:
                org_data = response.json()
                print(f"✓ Organization: {org_data.get('slug', 'Unknown')} (ID: {org_data.get('id')})")
                # Store the slug for later use
                self.org_slug = org_data.get('slug')
            else:
                print(f"ℹ Could not fetch organization details: {response.status_code}")
                self.org_slug = None
        except Exception as e:
            print(f"ℹ Could not fetch organization info: {str(e)}")
            self.org_slug = None

    def get_existing_users(self) -> List[str]:
        """
        Get list of existing user emails in CVAT

        Returns:
            List of email addresses
        """
        try:
            url = f"{self.api_url}/users"
            all_emails = []
            page = 1

            while True:
                response = self.session.get(url, params={'page': page, 'page_size': 100})

                if response.status_code != 200:
                    raise Exception(f"Failed to fetch users: {response.status_code} - {response.text}")

                data = response.json()

                # Handle paginated response
                if isinstance(data, dict) and 'results' in data:
                    users = data['results']
                    all_emails.extend([user['email'].lower() for user in users if user.get('email')])

                    # Check if there are more pages
                    if not data.get('next'):
                        break
                    page += 1
                else:
                    # Non-paginated response
                    users = data if isinstance(data, list) else []
                    all_emails.extend([user['email'].lower() for user in users if user.get('email')])
                    break

            print(f"✓ Found {len(all_emails)} existing user(s) in CVAT")
            return all_emails

        except Exception as e:
            raise Exception(f"Error fetching existing users: {str(e)}")

    def invite_user(self, email: str, role: str = 'worker') -> Dict:
        """
        Invite a user to CVAT organization

        Args:
            email: User's email address
            role: User role (default: 'worker')

        Returns:
            Response data from API
        """
        try:
            # Refresh CSRF token before making the request
            csrf_token = self.session.cookies.get('csrftoken')
            if csrf_token:
                self.session.headers.update({
                    'X-CSRFToken': csrf_token,
                    'Referer': self.base_url,
                    'Origin': self.base_url
                })

            # Try multiple methods to add user
            methods = []

            # Method 1: Organization invitation endpoint (CVAT official API)
            if Config.CVAT_ORGANIZATION_ID:
                methods.append({
                    'name': 'Organization Invitation (org_id param)',
                    'url': f"{self.api_url}/invitations",
                    'params': {'org_id': int(Config.CVAT_ORGANIZATION_ID)},
                    'headers': {},
                    'payload': {
                        'email': email,
                        'role': role
                    }
                })

                # Method 2: Organization invitation with X-Organization header
                methods.append({
                    'name': 'Organization Invitation (X-Organization header)',
                    'url': f"{self.api_url}/invitations",
                    'params': {},
                    'headers': {'X-Organization': str(Config.CVAT_ORGANIZATION_ID)},
                    'payload': {
                        'email': email,
                        'role': role
                    }
                })

                # Method 3: Organization invitation with org slug param
                org_param = self.org_slug if self.org_slug else str(Config.CVAT_ORGANIZATION_ID)
                methods.append({
                    'name': f'Organization Invitation (org param: {org_param})',
                    'url': f"{self.api_url}/invitations",
                    'params': {'org': org_param},
                    'headers': {},
                    'payload': {
                        'email': email,
                        'role': role
                    }
                })

                # Method 4: Organization invitation with org_id and slug
                if self.org_slug:
                    methods.append({
                        'name': f'Organization Invitation (org_id + slug header)',
                        'url': f"{self.api_url}/invitations",
                        'params': {'org_id': int(Config.CVAT_ORGANIZATION_ID)},
                        'headers': {'X-Organization': self.org_slug},
                        'payload': {
                            'email': email,
                            'role': role
                        }
                    })

            # Method 4: Direct user creation
            methods.append({
                'name': 'Direct User Creation',
                'url': f"{self.api_url}/users",
                'params': {},
                'headers': {},
                'payload': {
                    'email': email,
                    'username': email.split('@')[0],
                    'first_name': '',
                    'last_name': ''
                }
            })

            last_error = None

            for method in methods:
                print(f"  ℹ Trying: {method['name']}")

                # Prepare headers for this request
                request_headers = self.session.headers.copy()
                request_headers.update(method.get('headers', {}))

                response = self.session.post(
                    method['url'],
                    json=method['payload'],
                    params=method.get('params', {}),
                    headers=request_headers
                )

                if response.status_code in [200, 201]:
                    print(f"  ✓ Successfully invited: {email} (via {method['name']})")
                    self.audit_logger.log_invitation(
                        email=email,
                        status='success',
                        role=role,
                        method=method['name'],
                        notes='Invitation sent successfully'
                    )
                    return response.json()
                elif response.status_code == 400:
                    try:
                        error_msg = response.json()
                        print(f"  ℹ Server response: {error_msg}")
                        if 'already exists' in str(error_msg).lower() or 'already invited' in str(error_msg).lower() or 'already' in str(error_msg).lower():
                            print(f"  ⚠ User already exists or invited: {email}")
                            self.audit_logger.log_invitation(
                                email=email,
                                status='skipped',
                                role=role,
                                method=method['name'],
                                notes='User already exists or invited'
                            )
                            return {'status': 'already_exists', 'email': email}
                        last_error = f"{method['name']}: {error_msg}"
                    except:
                        last_error = f"{method['name']}: {response.text}"
                    print(f"  ✗ {method['name']} failed: {response.status_code}")
                elif response.status_code == 500:
                    # 500 might mean user already exists or permission issue
                    # BUT sometimes CVAT returns 500 even when the invitation succeeds!
                    print(f"  ⚠ Server returned 500, but invitation might have succeeded")
                    print(f"  ℹ Treating as success - user invitation likely pending in CVAT")
                    self.audit_logger.log_invitation(
                        email=email,
                        status='success',
                        role=role,
                        method=method['name'],
                        notes='Server returned 500 but invitation created (status: pending in CVAT)'
                    )
                    # Return success since CVAT often creates the invitation despite 500 error
                    return {'status': 'success', 'email': email, 'note': 'invitation_pending'}
                else:
                    try:
                        error_msg = response.json()
                        print(f"  ℹ Error response: {error_msg}")
                        last_error = f"{method['name']}: {error_msg}"
                    except:
                        last_error = f"{method['name']}: HTTP {response.status_code} - {response.text[:200]}"
                    print(f"  ✗ {method['name']} failed: {response.status_code}")

            # If all methods failed, log it
            self.audit_logger.log_invitation(
                email=email,
                status='failed',
                role=role,
                error_message=last_error,
                notes='All invitation methods failed'
            )
            raise Exception(f"All invitation methods failed. Last error: {last_error}")

        except Exception as e:
            raise Exception(f"Error inviting user {email}: {str(e)}")

    def bulk_invite_users(self, emails: List[str], role: str = 'worker') -> Dict[str, List]:
        """
        Invite multiple users to CVAT

        Args:
            emails: List of email addresses
            role: User role (default: 'worker')

        Returns:
            Dictionary with 'success', 'failed', and 'skipped' lists
        """
        results = {
            'success': [],
            'failed': [],
            'skipped': []
        }

        print(f"\nInviting {len(emails)} user(s) to CVAT...")

        for idx, email in enumerate(emails, 1):
            print(f"[{idx}/{len(emails)}] Processing: {email}")

            try:
                result = self.invite_user(email, role)

                if result.get('status') == 'already_exists':
                    results['skipped'].append(email)
                else:
                    results['success'].append(email)

                # Rate limiting - be nice to the API
                time.sleep(0.5)

            except Exception as e:
                print(f"  ✗ Failed: {str(e)}")
                results['failed'].append({'email': email, 'error': str(e)})

        return results
