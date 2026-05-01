"""
Progress Tracker Module
Tracks extraction progress and completion status
"""
import pandas as pd
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict


class ProgressTracker:
    """Tracks document extraction progress"""

    def __init__(self, mapping_file: str, output_dir: str = "output"):
        """
        Initialize ProgressTracker

        Args:
            mapping_file: Path to file mapping Excel/CSV
            output_dir: Output directory for JSON files
        """
        self.mapping_file = mapping_file
        self.output_dir = Path(output_dir)
        self.df = pd.read_excel(mapping_file)

    def get_completed_files(self) -> Set[str]:
        """
        Get set of completed file IDs

        Returns:
            Set of file IDs that have been completed
        """
        completed = set()

        # Check main output directory and subdirectories
        for json_file in self.output_dir.rglob("*.json"):
            file_id = json_file.stem
            # Verify it's a valid extraction (not just a template)
            if self._is_extracted(json_file):
                completed.add(file_id)

        return completed

    def _is_extracted(self, json_path: Path) -> bool:
        """
        Check if JSON file contains extracted data (not just template)

        Args:
            json_path: Path to JSON file

        Returns:
            True if file contains extracted data
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                content = f.read()
                # Simple heuristic: if file contains actual string values (quoted)
                # and not just type annotations, it's extracted
                has_quotes = '"' in content and '": "' in content
                is_small_template = len(content) < 500  # Templates are usually small
                return has_quotes and not is_small_template
        except:
            return False

    def get_status(self) -> Dict:
        """
        Get overall extraction status

        Returns:
            Dictionary with progress statistics
        """
        completed = self.get_completed_files()
        total = len(self.df)

        # Count by document type
        by_type = defaultdict(lambda: {'total': 0, 'completed': 0, 'remaining': 0})

        for _, row in self.df.iterrows():
            file_id = row['FILE_ID']
            doc_type = row['FILE_TYPE']

            by_type[doc_type]['total'] += 1

            if file_id in completed:
                by_type[doc_type]['completed'] += 1
            else:
                by_type[doc_type]['remaining'] += 1

        return {
            'total': total,
            'completed': len(completed),
            'remaining': total - len(completed),
            'percentage': round(len(completed) / total * 100, 1) if total > 0 else 0,
            'by_type': dict(by_type)
        }

    def get_next_batch(self, batch_size: int = 10, doc_type: str = None) -> List[Dict]:
        """
        Get next batch of files to process

        Args:
            batch_size: Number of files to include
            doc_type: Optional filter by document type

        Returns:
            List of file info dictionaries
        """
        completed = self.get_completed_files()

        # Filter remaining files
        remaining = self.df[~self.df['FILE_ID'].isin(completed)]

        if doc_type:
            remaining = remaining[remaining['FILE_TYPE'] == doc_type]

        # Get batch
        batch = remaining.head(batch_size)

        return batch.to_dict('records')

    def get_file_info(self, file_id: str) -> Dict:
        """
        Get information about a specific file

        Args:
            file_id: File UUID

        Returns:
            Dictionary with file information
        """
        row = self.df[self.df['FILE_ID'] == file_id]

        if len(row) == 0:
            return {'error': 'File ID not found'}

        row = row.iloc[0]
        completed = self.get_completed_files()

        return {
            'file_id': file_id,
            'doc_type': row['FILE_TYPE'],
            'subtype': row.get('FILE_SUBTYPE', None),
            'completed': file_id in completed
        }

    def print_status(self):
        """Print formatted status report"""
        status = self.get_status()

        print("=" * 80)
        print("EXTRACTION PROGRESS STATUS")
        print("=" * 80)
        print(f"\nOverall Progress:")
        print(f"  Total files: {status['total']}")
        print(f"  Completed: {status['completed']}")
        print(f"  Remaining: {status['remaining']}")
        print(f"  Progress: {status['percentage']}%")

        print(f"\nProgress by Document Type:")
        for doc_type, stats in status['by_type'].items():
            pct = round(stats['completed'] / stats['total'] * 100, 1) if stats['total'] > 0 else 0
            print(f"  {doc_type}:")
            print(f"    Completed: {stats['completed']}/{stats['total']} ({pct}%)")
            print(f"    Remaining: {stats['remaining']}")

        print("=" * 80)

    def save_progress(self, output_path: str = "extraction_progress.csv"):
        """
        Save progress to CSV file

        Args:
            output_path: Path to save progress CSV
        """
        completed = self.get_completed_files()

        progress_df = self.df.copy()
        progress_df['completed'] = progress_df['FILE_ID'].isin(completed)

        progress_df.to_csv(output_path, index=False)
        print(f"Progress saved to: {output_path}")
