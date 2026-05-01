# Document Extractor

Extract structured data from unstructured documents (PDFs, Excel files) using AI-powered extraction.

## Description

This skill automates document data extraction using Claude API. It processes documents in batches, applies JSON schema templates, and organizes outputs by document type. Perfect for extracting data from bills of lading, invoices, purchase orders, customs documents, and other business documents.

## Usage

Simply describe what you want to extract:

- "Extract data from the next 10 documents"
- "Process all Purchase Orders"
- "Show extraction progress"
- "Organize completed files by document type"

## Requirements

### Project Structure
```
project/
├── files/original/          # Source PDFs/Excel files (named by UUID)
├── template/                # JSON schema templates
├── output/                  # Extracted JSON files
├── [mapping-file].xlsx      # FILE_TYPE, FILE_SUBTYPE, FILE_ID columns
└── .env                     # ANTHROPIC_API_KEY
```

### Python Library
Install the extraction library in your project:
```bash
pip install pandas openpyxl PyPDF2 anthropic python-dotenv
```

Create `lib/` directory with these modules:
- `document_extractor.py` - Main orchestrator
- `template_manager.py` - Template loading
- `file_reader.py` - PDF/Excel reading
- `progress_tracker.py` - Progress tracking
- `__init__.py` - Package exports

## How It Works

When activated, I will:

1. **Analyze Project Structure**
   - Locate mapping file (Excel/CSV with FILE_TYPE, FILE_ID columns)
   - Find template directory with JSON schemas
   - Check for source files and output directory

2. **Load Configuration**
   - Read file-to-type mapping
   - Load appropriate JSON schema templates
   - Initialize progress tracker

3. **Process Documents**
   For each document:
   - Read content (PDF text or Excel data)
   - Load appropriate template based on document type
   - Create extraction prompt with formatting rules
   - Call Claude API to extract structured data
   - Validate and save JSON output

4. **Organize Output**
   - Create subfolders for each document type
   - Move extracted JSON files to type-specific folders
   - Track completion status

## Extraction Rules

### Data Formatting
- **Dates**: `YYYY-MM-DD HH:MM:SS` (use 00:00:00 if time not specified)
- **Country Codes**: ISO 3166-1 Alpha-2 (US, MX, CA, etc.)
- **Weights**: Prioritize kilograms when multiple units available
- **Numbers**: No commas (1000 not 1,000)
- **Addresses**: Extract both structured fields AND rawAddress

### Type Preservation (CRITICAL)

**When data is missing:**
```json
{
    "field": str,              // ✓ CORRECT - Keep type annotation
    "nestedField": int,        // ✓ CORRECT
    "arrayField": list[str]    // ✓ CORRECT
}
```

**When data exists:**
```json
{
    "field": "actual value",   // ✓ CORRECT - Use actual data
    "nestedField": 42,         // ✓ CORRECT
    "arrayField": ["item1"]    // ✓ CORRECT
}
```

**NEVER use for missing data:**
```json
{
    "field": null,    // ✗ WRONG
    "field": "",      // ✗ WRONG
    "field": [],      // ✗ WRONG
    "field": 0        // ✗ WRONG
}
```

## Template Format

Templates are JSON files with type annotations:

```json
{
    "documentNumber": str,
    "documentDate": str,
    "party": {
        "name": str,
        "address": {
            "street": str,
            "city": str,
            "country": str,
            "postalCode": str
        }
    },
    "items": [
        {
            "description": str,
            "quantity": int,
            "weight": str
        }
    ],
    "totalValue": {
        "amount": str,
        "currency": str
    }
}
```

## Python Usage

The skill uses a Python library. Basic usage:

```python
from lib import DocumentExtractor

# Initialize
extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx",
    template_dir="template",
    input_dir="files/original",
    output_dir="output"
)

# Check status
extractor.print_status()

# Process batch
results = extractor.process_batch(batch_size=10)

# Process specific document type
results = extractor.process_batch(batch_size=5, doc_type="Purchase Order")

# Organize by type
extractor.organize_by_type()
```

## Common Commands

### Status Checks
- "Show extraction status"
- "How many files are completed?"
- "What's the progress by document type?"

### Processing
- "Process the next 10 files"
- "Extract all Purchase Orders"
- "Process remaining documents"
- "Continue extraction where we left off"

### Organization
- "Organize files by document type"
- "Move completed files to their folders"

### Troubleshooting
- "Which files failed extraction?"
- "Show files without templates"
- "List the next batch to process"

## Supported Document Types

- **Bill of Lading** (Ocean, Ground, Air, Rail)
- **Commercial Invoice** (various subtypes)
- **Customs Documents** (Mexican Pedimento, DODA, Simplified)
- **Packing List**
- **Purchase Order**
- **Proforma Invoice**
- **Carta Porte** (Mexican, Guatemalan)

Can be extended to support any document type with appropriate templates.

## Workflow

### Initial Setup
When you first ask me to extract documents, I will:
1. Verify project structure exists
2. Check for mapping file and templates
3. Confirm API key is configured (ANTHROPIC_API_KEY in .env)
4. Create output directories if needed
5. Show current status

### Processing Files
For each file I process:
1. Read FILE_TYPE and FILE_SUBTYPE from mapping
2. Load appropriate JSON schema template
3. Extract content from PDF or Excel file
4. Create detailed extraction prompt with formatting rules
5. Call Claude API to extract structured data
6. Parse and validate JSON response
7. Save to output folder organized by document type
8. Update progress tracking

### Error Handling
I will handle:
- Missing templates (report and suggest creation)
- Missing source files (report and skip)
- API errors (retry with exponential backoff)
- Invalid JSON responses (clean and retry once)
- Rate limits (pause and resume)

## Best Practices

1. **Start Small**: Test with 1-5 files before batch processing
2. **Verify Templates**: Ensure templates match document structure exactly
3. **Batch Sizing**: Use 10-20 files per batch for manageable processing
4. **Quality Review**: Manually review first 10-20 extractions
5. **Progress Saves**: Progress is tracked automatically after each file
6. **Backup Data**: Keep original files safe (optionally moved after processing)

## Configuration

### File Mapping (Excel/CSV)
Required columns:
- `FILE_TYPE`: Document type (e.g., "Bill of Lading", "Purchase Order")
- `FILE_SUBTYPE`: Optional subtype information (JSON string or plain text)
- `FILE_ID`: UUID of the file (without extension)

Example:
```
FILE_TYPE          | FILE_SUBTYPE | FILE_ID
Bill of Lading     | ocean        | abc-123-def-456
Purchase Order     |              | xyz-789-ghi-012
Customs Document   | DODA         | lmn-345-opq-678
```

### Environment Variables
`.env` file must contain:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Extraction Prompt Template

For each document, I create a prompt like:

```
You are extracting data from a {DOCUMENT_TYPE} document.

DOCUMENT TYPE: {type}
SUBTYPE: {subtype}

TEMPLATE STRUCTURE:
{template}

DOCUMENT CONTENT:
{content}

INSTRUCTIONS:
1. Extract data from the document content above
2. Fill in the template with extracted values
3. Keep field names exactly as in template
4. For fields with no data, keep the type placeholder (str, int, bool, list[str])
5. Format dates as YYYY-MM-DD HH:MM:SS
6. Use ISO 3166-1 Alpha-2 for country codes
7. Prioritize kilograms for weights
8. Extract ALL line items if present
9. For addresses, extract both structured fields AND rawAddress
10. Extract numbers without commas

OUTPUT ONLY THE COMPLETED JSON, NO EXPLANATIONS.
```

## Output Format

Each extraction produces a JSON file named `{FILE_ID}.json`:

```json
{
    "billOfLadingNumber": "BOL-12345",
    "billOfLadingDate": "2025-10-16 00:00:00",
    "origin": {
        "name": "Acme Corp",
        "address": {
            "street": "123 Main St",
            "city": "Dallas",
            "country": "US",
            "state": "TX",
            "postalCode": "75201",
            "rawAddress": "123 Main St, Dallas, TX 75201"
        },
        "taxId": str,
        "contact": {
            "name": str,
            "email": str
        }
    },
    "items": [
        {
            "description": "Widgets",
            "quantity": 100,
            "weight": "500 kg"
        }
    ]
}
```

## Troubleshooting

### Template Not Found
- Check template directory path
- Verify filename matches document type
- Review subtype matching logic in template_manager.py

### File Not Found
- Verify FILE_ID in mapping matches actual filename
- Check file extension (.pdf, .xlsx, .xls)
- Ensure files are in input directory

### API Errors
- Verify ANTHROPIC_API_KEY is valid in .env
- Check rate limits not exceeded
- Ensure sufficient token budget

### Poor Extraction Quality
- Review template structure matches document
- Increase max_pages for PDFs (default 5)
- Check document content is readable
- Verify extraction prompt instructions

## Advanced Usage

### Custom Template Mapping
Edit `lib/template_manager.py`:
```python
self.template_mapping = {
    'Your Document Type': 'your-template.json',
    'Complex Type': {
        'subtype1': 'template1.json',
        'subtype2': 'template2.json'
    }
}
```

### Custom Extraction Rules
Modify `lib/document_extractor.py` in `create_extraction_prompt()`:
```python
custom_rules = """
11. Your custom rule here
12. Another custom instruction
"""
```

### Progress Callbacks
```python
def on_complete(result):
    print(f"Done: {result['file_id']}")
    # Custom logic here

for file_info in batch:
    result = extractor.process_file(file_info['FILE_ID'])
    on_complete(result)
```

## Library Modules

### DocumentExtractor
Main orchestrator that coordinates the entire extraction workflow.

**Key Methods:**
- `process_file(file_id)` - Extract single file
- `process_batch(batch_size, doc_type)` - Extract multiple files
- `organize_by_type()` - Organize outputs by document type
- `get_status()` - Get extraction progress
- `print_status()` - Print formatted status report

### TemplateManager
Manages JSON schema templates and document type mapping.

**Key Methods:**
- `get_template(doc_type, subtype)` - Load template for document type
- `list_templates()` - List all available templates
- `validate_template(content)` - Validate template is valid JSON

### FileReader
Reads content from PDFs and Excel files.

**Key Methods:**
- `read_pdf(file_path, max_pages)` - Extract text from PDF
- `read_excel(file_path, max_rows)` - Extract data from Excel
- `get_file_content(file_id)` - Get content by file ID
- `file_exists(file_id)` - Check if file exists

### ProgressTracker
Tracks extraction progress and completion status.

**Key Methods:**
- `get_status()` - Get overall progress statistics
- `get_completed_files()` - Get set of completed file IDs
- `get_next_batch(batch_size, doc_type)` - Get next files to process
- `print_status()` - Print formatted progress report
- `save_progress(output_path)` - Save progress to CSV

## Examples

### Example 1: Process All Remaining Files
```
User: "Extract all remaining documents"
Claude: I'll process all remaining documents.
[Checks status: 64 files remaining]
[Processes in batches of 10]
[Shows progress after each batch]
Result: All 64 files extracted successfully
```

### Example 2: Check Status
```
User: "Show extraction progress"

Claude: 
Total Documents: 150
Completed: 86 (57.3%)
Remaining: 64 (42.7%)

By Document Type:
- Bill of Lading: 19/25 (76%)
- Commercial Invoice: 20/25 (80%)
- Customs Document: 22/25 (88%)
- Packing List: 15/25 (60%)
- Purchase Order: 10/50 (20%)
```

### Example 3: Process Specific Type
```
User: "Extract all remaining Purchase Orders"

Claude: Processing Purchase Orders only...
[Processes 40 remaining POs]
[Shows results]
All Purchase Orders extracted.
```

## Installation

To use this skill:

1. **Save Skill File**
   - Save as `document-extractor.md` in your project

2. **Install Dependencies**
   ```bash
   pip install pandas openpyxl PyPDF2 anthropic python-dotenv
   ```

3. **Setup Project Structure**
   ```bash
   mkdir -p lib files/original template output
   ```

4. **Create Library Files**
   Copy the library modules to `lib/`:
   - `__init__.py`
   - `document_extractor.py`
   - `template_manager.py`
   - `file_reader.py`
   - `progress_tracker.py`

5. **Configure Environment**
   Create `.env` with your API key:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```

6. **Add Your Data**
   - Place documents in `files/original/`
   - Add templates to `template/`
   - Create mapping Excel file

7. **Upload to Claude**
   - Upload this skill file to Claude Code
   - Or place in `.claude/skills/` directory

## Testing

Verify the skill is working:

```python
# Run test suite
python test_skill.py

# Should show all tests passing
```

Or ask Claude:
```
"Test the document extractor skill"
"Verify extraction setup"
```

## Tips

1. **Template Quality**: Ensure templates accurately match document structure
2. **Clear Subtypes**: Use FILE_SUBTYPE to distinguish document variants
3. **Regular Reviews**: Check extraction quality every 10-20 files
4. **Document Variety**: Process different types to identify edge cases
5. **API Efficiency**: Use appropriate model (Sonnet 4 recommended)
6. **Batch Sizing**: 10-20 files per batch is optimal
7. **Progress Monitoring**: Check status regularly during large batches

## Limitations

- Requires Python 3.8+
- Needs Claude API access (ANTHROPIC_API_KEY)
- Works best with structured documents
- PDF extraction limited to text-based documents (OCR not included)
- Excel files limited to first 100 rows per sheet (configurable)
- API rate limits may affect batch processing speed

## Version

**Version**: 1.0.0
**Last Updated**: October 2025
**Compatible with**: Claude Code, Claude API

## Support

For issues or questions:
1. Check project documentation files
2. Review library code in `lib/`
3. Run test suite: `python test_skill.py`
4. Verify project structure matches requirements

---

**Author**: Created from AUBA document extraction project
**License**: Internal use
**Status**: Production Ready ✓
