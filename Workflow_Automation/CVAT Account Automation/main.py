"""
Tool: CVAT Account Automation
Category: Workflow Automation
Description: A component of the CVAT Account Automation tool.
"""

#!/usr/bin/env python3
"""
CVAT Email Automation Tool

Automatically adds email addresses from Google Sheets to CVAT workspace.
"""

import argparse
import sys
from config import Config
from sheets_reader import SheetsReader
from cvat_client import CVATClient
from email_tracker import EmailTracker
from audit_logger import AuditLogger

def print_banner():
    """Print application banner"""
    print("=" * 60)
    print("  CVAT Email Automation Tool")
    print("=" * 60)
    print()

def print_summary(results: dict):
    """Print execution summary"""
    print("\n" + "=" * 60)
    print("  SUMMARY")
    print("=" * 60)
    print(f"✓ Successfully added: {len(results['success'])}")
    print(f"⚠ Skipped (already exists): {len(results['skipped'])}")
    print(f"✗ Failed: {len(results['failed'])}")

    if results['success']:
        print("\nSuccessfully added:")
        for email in results['success']:
            print(f"  • {email}")

    if results['skipped']:
        print("\nSkipped (already exists):")
        for email in results['skipped']:
            print(f"  • {email}")

    if results['failed']:
        print("\nFailed:")
        for item in results['failed']:
            print(f"  • {item['email']}: {item['error']}")

    print("=" * 60)

def run_automation(force_all: bool = False, dry_run: bool = False, worksheet: str = None):
    """
    Run the automation process

    Args:
        force_all: Process all emails, ignoring tracking
        dry_run: Preview changes without making them
        worksheet: Specific worksheet name to use
    """
    try:
        print_banner()

        # Validate configuration
        print("Validating configuration...")
        Config.validate()
        print("✓ Configuration validated\n")

        # Initialize components
        print("Initializing components...")
        sheets_reader = SheetsReader()
        cvat_client = CVATClient()
        audit_logger = AuditLogger()
        print()

        # Get emails from spreadsheet
        print("Reading emails from Google Sheets...")
        all_emails = sheets_reader.get_emails(worksheet_name=worksheet)

        if not all_emails:
            print("\n⚠ No emails found in spreadsheet")
            return

        print()

        # Filter new emails (unless force_all is True)
        if force_all:
            print("ℹ Force mode: Processing ALL emails from spreadsheet")
            emails_to_process = all_emails
        else:
            print("Filtering for new emails only...")
            emails_to_process = audit_logger.filter_new_emails(all_emails)

        if not emails_to_process:
            print("\n✓ All emails have already been processed!")
            stats = audit_logger.get_statistics()
            print(f"ℹ Total successfully invited: {stats['successful']}")
            print(f"ℹ Total attempts: {stats['total_attempts']}")
            return

        # Show what will be processed
        print(f"\nEmails to process ({len(emails_to_process)}):")
        for email in emails_to_process:
            print(f"  • {email}")
        print()

        # Dry run mode
        if dry_run:
            print("=" * 60)
            print("  DRY RUN MODE - No changes will be made")
            print("=" * 60)
            print(f"\nWould process {len(emails_to_process)} email(s)")
            return

        # Confirm before proceeding (if not forced)
        if not force_all and len(emails_to_process) > 5:
            response = input(f"\nProceed with adding {len(emails_to_process)} email(s) to CVAT? (y/N): ")
            if response.lower() != 'y':
                print("Cancelled by user")
                return

        # Process emails
        results = cvat_client.bulk_invite_users(emails_to_process, role=Config.DEFAULT_ROLE)

        # Note: Tracking is now handled automatically by audit_logger in cvat_client
        # No need to manually mark as processed

        # Print summary
        print_summary(results)

    except KeyboardInterrupt:
        print("\n\n⚠ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)

def list_worksheets():
    """List all available worksheets in the spreadsheet"""
    try:
        print_banner()
        print("Connecting to Google Sheets...\n")

        sheets_reader = SheetsReader()
        worksheets = sheets_reader.list_worksheets()

        print(f"Available worksheets ({len(worksheets)}):")
        for idx, ws in enumerate(worksheets, 1):
            print(f"  {idx}. {ws}")

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)

def show_stats():
    """Show tracking statistics"""
    try:
        print_banner()
        tracker = EmailTracker()
        stats = tracker.get_stats()

        print("Tracking Statistics:")
        print(f"  Total processed: {stats['total_processed']}")
        print(f"  Last updated: {stats['last_updated'] or 'Never'}")

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)

def show_audit_log():
    """Show audit log report"""
    try:
        print_banner()
        audit_logger = AuditLogger()
        print(audit_logger.generate_report())

        # Ask if user wants to export
        response = input("\nExport report to file? (y/N): ")
        if response.lower() == 'y':
            filename = audit_logger.export_report()
            if filename:
                print(f"✓ Report saved to: {filename}")

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='CVAT Email Automation Tool - Add emails from Google Sheets to CVAT',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Process new emails only
  %(prog)s --force-all        # Process all emails (ignore tracking)
  %(prog)s --dry-run          # Preview what would be processed
  %(prog)s --worksheet "Sheet2"  # Use specific worksheet
  %(prog)s --list-worksheets  # Show available worksheets
  %(prog)s --stats            # Show tracking statistics
        """
    )

    parser.add_argument(
        '--force-all',
        action='store_true',
        help='Process all emails from spreadsheet (ignore tracking)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview changes without making them'
    )

    parser.add_argument(
        '--worksheet',
        type=str,
        help='Specific worksheet name to use (default: first sheet)'
    )

    parser.add_argument(
        '--list-worksheets',
        action='store_true',
        help='List all available worksheets'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show tracking statistics'
    )

    parser.add_argument(
        '--audit-log',
        action='store_true',
        help='Show detailed audit log of all invitations'
    )

    args = parser.parse_args()

    # Handle special commands
    if args.list_worksheets:
        list_worksheets()
        return

    if args.stats:
        show_stats()
        return

    if args.audit_log:
        show_audit_log()
        return

    # Run main automation
    run_automation(
        force_all=args.force_all,
        dry_run=args.dry_run,
        worksheet=args.worksheet
    )

if __name__ == '__main__':
    main()
