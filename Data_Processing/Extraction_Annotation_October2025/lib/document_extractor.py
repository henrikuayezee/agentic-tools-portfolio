"""
Document Extractor Module
Main extraction orchestrator using Claude API
"""
import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional
import anthropic
from dotenv import load_dotenv

from .file_reader import FileReader
from .template_manager import TemplateManager
from .progress_tracker import ProgressTracker


class DocumentExtractor:
    """Main document extraction orchestrator"""

    def __init__(
        self,
        mapping_file: str,
        template_dir: str = "template",
        input_dir: str = "files/original",
        output_dir: str = "output",
        api_key: Optional[str] = None
    ):
        """
        Initialize DocumentExtractor

        Args:
            mapping_file: Path to file mapping Excel/CSV
            template_dir: Directory with templates
            input_dir: Directory with source files
            output_dir: Directory for extracted JSON
            api_key: Anthropic API key (or loaded from .env)
        """
        # Load environment
        load_dotenv()

        # Initialize components
        self.file_reader = FileReader(input_dir)
        self.template_manager = TemplateManager(template_dir)
        self.progress_tracker = ProgressTracker(mapping_file, output_dir)
        self.output_dir = Path(output_dir)

        # Setup API client
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment or parameters")

        self.client = anthropic.Anthropic(api_key=self.api_key)

    def create_extraction_prompt(
        self,
        template: str,
        file_content: str,
        doc_type: str,
        subtype: Optional[str] = None
    ) -> str:
        """
        Create extraction prompt for Claude

        Args:
            template: JSON template structure
            file_content: Document content
            doc_type: Document type
            subtype: Optional subtype

        Returns:
            Formatted prompt string
        """
        prompt = f"""You are extracting data from a {doc_type} document.

DOCUMENT TYPE: {doc_type}
SUBTYPE: {subtype if subtype else 'N/A'}

TEMPLATE STRUCTURE:
{template}

DOCUMENT CONTENT:
{file_content[:15000]}

INSTRUCTIONS:
1. Extract data from the document content above
2. Fill in the template with extracted values
3. Keep field names exactly as in template
4. For fields with no data, keep the type placeholder (str, int, bool, list[str], dict[str, str | list])
5. Format dates as YYYY-MM-DD HH:MM:SS (use 00:00:00 for time if not specified)
6. Use ISO 3166-1 Alpha-2 for country codes (US, MX, CA, etc.)
7. Prioritize kilograms for weights if multiple units available
8. Extract ALL line items if present
9. For addresses, extract both structured fields AND rawAddress
10. Extract all numbers without commas (e.g., 1000 not 1,000)

CRITICAL RULE FOR MISSING DATA:
- If data exists: Fill with actual value (e.g., "field": "value")
- If data is missing: Keep type annotation (e.g., "field": str)
- NEVER use null, "", [], 0, or {{}} for missing data

OUTPUT ONLY THE COMPLETED JSON, NO EXPLANATIONS OR MARKDOWN FORMATTING."""

        return prompt

    def extract_with_claude(
        self,
        prompt: str,
        model: str = "claude-sonnet-4-20250514"
    ) -> Optional[str]:
        """
        Use Claude API to extract data

        Args:
            prompt: Extraction prompt
            model: Claude model to use

        Returns:
            Extracted JSON string, or None on error
        """
        try:
            message = self.client.messages.create(
                model=model,
                max_tokens=8000,
                temperature=0,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text.strip()

            # Clean markdown code blocks if present
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]

            response_text = response_text.strip()

            # Validate JSON
            parsed = json.loads(response_text)
            return json.dumps(parsed, indent=4)

        except Exception as e:
            print(f"Error with Claude API: {str(e)}")
            return None

    def process_file(self, file_id: str, move_to_completed: bool = True) -> Dict:
        """
        Process a single file

        Args:
            file_id: File UUID
            move_to_completed: Move files after extraction

        Returns:
            Result dictionary with status and details
        """
        print(f"\nProcessing: {file_id}")

        # Get file info
        file_info = self.progress_tracker.get_file_info(file_id)
        if 'error' in file_info:
            return {'file_id': file_id, 'status': 'error', 'message': file_info['error']}

        doc_type = file_info['doc_type']
        subtype = file_info['subtype']

        print(f"  Type: {doc_type}")
        if subtype:
            print(f"  Subtype: {subtype}")

        # Get template
        template = self.template_manager.get_template(doc_type, subtype)
        if not template:
            return {'file_id': file_id, 'status': 'error', 'message': 'Template not found'}

        # Get file content
        content, file_ext, file_path = self.file_reader.get_file_content(file_id)
        if not content:
            return {'file_id': file_id, 'status': 'error', 'message': 'File not found'}

        print(f"  File type: {file_ext}")
        print(f"  Content length: {len(content)} chars")

        # Create prompt and extract
        print("  Extracting with Claude...")
        prompt = self.create_extraction_prompt(template, content, doc_type, subtype)
        extracted_json = self.extract_with_claude(prompt)

        if not extracted_json:
            return {'file_id': file_id, 'status': 'error', 'message': 'Extraction failed'}

        # Save extracted data
        output_path = self.output_dir / doc_type / f"{file_id}.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(extracted_json)

        print(f"  ✓ Saved to: {output_path}")

        # Optionally move files
        if move_to_completed and file_path:
            completed_dir = self.output_dir / "completed"
            completed_dir.mkdir(exist_ok=True)
            dest_path = completed_dir / os.path.basename(file_path)
            shutil.move(file_path, dest_path)
            print(f"  ✓ Moved source to: {dest_path}")

        return {
            'file_id': file_id,
            'status': 'success',
            'doc_type': doc_type,
            'output_path': str(output_path)
        }

    def process_batch(
        self,
        batch_size: int = 10,
        doc_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Process a batch of files

        Args:
            batch_size: Number of files to process
            doc_type: Optional filter by document type

        Returns:
            List of result dictionaries
        """
        print(f"\n{'='*80}")
        print(f"PROCESSING BATCH OF {batch_size} FILES")
        if doc_type:
            print(f"Document Type Filter: {doc_type}")
        print(f"{'='*80}")

        # Get next batch
        batch = self.progress_tracker.get_next_batch(batch_size, doc_type)

        if not batch:
            print("\nNo files to process!")
            return []

        results = []
        for i, file_info in enumerate(batch, 1):
            print(f"\n[{i}/{len(batch)}]")
            result = self.process_file(file_info['FILE_ID'])
            results.append(result)

        # Summary
        successful = len([r for r in results if r['status'] == 'success'])
        print(f"\n{'='*80}")
        print(f"BATCH COMPLETE: {successful}/{len(results)} successful")
        print(f"{'='*80}")

        return results

    def organize_by_type(self):
        """Organize extracted JSON files by document type"""
        print("\nOrganizing files by document type...")

        # Get all JSON files in output directory
        json_files = list(self.output_dir.glob("*.json"))

        if not json_files:
            print("No files to organize!")
            return

        moved = 0
        for json_file in json_files:
            file_id = json_file.stem
            file_info = self.progress_tracker.get_file_info(file_id)

            if 'error' not in file_info:
                doc_type = file_info['doc_type']
                dest_dir = self.output_dir / doc_type
                dest_dir.mkdir(exist_ok=True)
                dest_path = dest_dir / json_file.name

                shutil.move(str(json_file), str(dest_path))
                print(f"  Moved: {json_file.name} -> {doc_type}/")
                moved += 1

        print(f"\nOrganized {moved} files")

    def get_status(self) -> Dict:
        """
        Get extraction status

        Returns:
            Status dictionary
        """
        return self.progress_tracker.get_status()

    def print_status(self):
        """Print formatted status"""
        self.progress_tracker.print_status()
