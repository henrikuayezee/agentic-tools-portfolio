---
name: document-extractor
description: Extract structured data from unstructured documents (PDFs, Excel files) using AI-powered extraction with JSON schema templates. Processes documents in batches, tracks progress, and organizes outputs by document type.
---

# Document Extractor

Extract structured data from unstructured documents (PDFs, Excel files) using AI-powered extraction with JSON schema templates.

**Version**: 1.0.0

## Requirements

This skill requires the following Python packages:
- pandas>=2.0.0
- openpyxl>=3.1.0
- PyPDF2>=3.0.0
- anthropic>=0.39.0
- python-dotenv>=1.0.0

Install with: `pip install -r requirements.txt`

## When to Use This Skill

This skill activates when you need to:
- Extract data from business documents (bills of lading, invoices, purchase orders, customs documents)
- Process documents in batches
- Convert unstructured documents to structured JSON
- Track extraction progress
- Organize extracted data by document type

## How It Works

When you ask me to extract documents, I will:

1. **Analyze the project structure** to locate:
   - File mapping Excel/CSV (with FILE_TYPE, FILE_SUBTYPE, FILE_ID columns)
   - JSON schema templates in `template/` directory
   - Source documents in `files/original/`
   - Output directory for extracted JSON files

2. **Load configuration**:
   - Read file-to-type mapping
   - Load appropriate templates based on document type
   - Initialize progress tracker
   - Verify API key exists in `.env`

3. **Process documents** by:
   - Reading PDF text or Excel data
   - Loading appropriate JSON schema template
   - Creating extraction prompt with formatting rules
   - Calling Claude API to extract structured data
   - Validating and saving JSON output
   - Organizing by document type

4. **Track progress**:
   - Count completed vs remaining files
   - Show breakdown by document type
   - Identify next files to process
   - Report any errors

## Project Structure Requirements

```
project/
├── files/
│   └── original/          # Source PDFs/Excel files (named {UUID}.pdf or {UUID}.xlsx)
├── template/              # JSON schema templates (e.g., "Purchase Order.json")
├── output/                # Extracted JSON files organized by type
│   ├── Bill of Lading/
│   ├── Purchase Order/
│   └── ...
├── lib/                   # Python extraction library
│   ├── __init__.py
│   ├── document_extractor.py
│   ├── template_manager.py
│   ├── file_reader.py
│   └── progress_tracker.py
├── [mapping-file].xlsx    # Excel file with FILE_TYPE, FILE_SUBTYPE, FILE_ID
└── .env                   # ANTHROPIC_API_KEY
```

## File Mapping Format

The Excel/CSV mapping file must contain these columns:

| Column | Description | Example |
|--------|-------------|---------|
| FILE_TYPE | Document type | "Bill of Lading" |
| FILE_SUBTYPE | Optional subtype | "ocean" or JSON string |
| FILE_ID | UUID without extension | "abc-123-def-456" |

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
            "country": str
        }
    },
    "items": [
        {
            "description": str,
            "quantity": int,
            "weight": str
        }
    ]
}
```

## Extraction Rules

### Data Formatting Standards

When extracting data, I follow these rules:

1. **Dates**: Format as `YYYY-MM-DD HH:MM:SS` (use 00:00:00 if time not specified)
2. **Country Codes**: Use ISO 3166-1 Alpha-2 (US, MX, CA, etc.)
3. **Weights**: Prioritize kilograms when multiple units available
4. **Numbers**: Extract without commas (1000 not 1,000)
5. **Addresses**: Extract both structured fields AND rawAddress
6. **Line Items**: Extract ALL items, not just first few

### Type Preservation (CRITICAL)

**When data is MISSING or NOT FOUND:**
```json
{
    "field": str,              // ✓ KEEP type annotation
    "nestedField": int,        // ✓ KEEP type annotation
    "arrayField": list[str]    // ✓ KEEP type annotation
}
```

**When data EXISTS:**
```json
{
    "field": "actual value",   // ✓ Fill with actual data
    "nestedField": 42,         // ✓ Fill with actual data
    "arrayField": ["item1"]    // ✓ Fill with actual data
}
```

**NEVER use for missing data:**
- ❌ `null`
- ❌ `""` (empty string)
- ❌ `[]` (empty array)
- ❌ `0` (zero)
- ❌ `{}` (empty object)

## Usage Examples

### Check Status
```
"Show extraction status"
"How many documents are completed?"
"What's the progress by document type?"
```

### Process Documents
```
"Process the next 10 documents"
"Extract all Purchase Orders"
"Continue extraction where we left off"
"Process remaining documents"
```

### Organize Files
```
"Organize extracted files by document type"
"Move completed files to their folders"
```

## Python Library Usage

I use the `lib/` Python library to perform extractions:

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
status = extractor.get_status()
print(f"Progress: {status['percentage']}%")

# Process batch
results = extractor.process_batch(batch_size=10)

# Process specific type
results = extractor.process_batch(
    batch_size=5,
    doc_type="Purchase Order"
)

# Organize by type
extractor.organize_by_type()
```

## Supported Document Types

Default support for:
- **Bill of Lading** (Ocean, Ground, Air, Rail)
- **Commercial Invoice**
- **Customs Documents** (Mexican Pedimento, DODA, Simplified)
- **Packing List**
- **Purchase Order**
- **Proforma Invoice**
- **Carta Porte** (Mexican, Guatemalan)

Can be extended for any document type with appropriate templates.

## Extraction Workflow

For each document I process:

1. **Read metadata** from mapping file (FILE_TYPE, FILE_SUBTYPE, FILE_ID)
2. **Load template** based on document type and subtype
3. **Extract content**:
   - PDFs: Extract text from first 5 pages (configurable)
   - Excel: Read all sheets with first 100 rows per sheet (configurable)
4. **Create prompt** with template, content, and extraction rules
5. **Call Claude API** to extract structured data
6. **Validate JSON** response and clean markdown formatting if present
7. **Save output** to `output/{DocumentType}/{FILE_ID}.json`
8. **Update progress** tracker

## Error Handling

I handle these scenarios gracefully:

- **Missing template**: Report and skip, suggest template creation
- **Missing source file**: Report file ID and skip
- **API errors**: Retry with exponential backoff
- **Invalid JSON**: Clean response and retry once
- **Rate limits**: Pause and resume processing

## Quality Assurance

To ensure quality extractions:

1. **Start small**: Process 1-5 test files first
2. **Review samples**: Manually check first 10 extractions
3. **Verify templates**: Ensure templates match document structure
4. **Monitor progress**: Check status after each batch
5. **Batch sizing**: Use 10-20 files per batch for manageability

## Example Session

```
User: "Show me the extraction status"
Claude: Let me check the extraction progress...

Using DocumentExtractor to analyze status:
- Total Documents: 150
- Completed: 86 (57.3%)
- Remaining: 64 (42.7%)

By Document Type:
- Bill of Lading: 19/25 (76%)
- Commercial Invoice: 20/25 (80%)  
- Customs Document: 22/25 (88%)
- Packing List: 15/25 (60%)
- Purchase Order: 10/50 (20%)

You have 64 files remaining to process.

User: "Process the next 10 documents"

Claude: Processing next 10 documents...

[1/10] Processing Purchase Order (abc-123...)
  - Template: Purchase Order.json
  - File type: .xlsx
  - Content length: 3,456 chars
  - Extracting with Claude API...
  ✓ Saved to: output/Purchase Order/abc-123-def.json

[2/10] Processing Bill of Lading (xyz-789...)
  - Template: Bill of Lading (ocean).json
  - File type: .pdf
  - Content length: 8,921 chars
  - Extracting with Claude API...
  ✓ Saved to: output/Bill of Lading/xyz-789-ghi.json

... [continues for all 10 files]

BATCH COMPLETE: 10/10 successful
Remaining files: 54
```

## Common Issues & Solutions

### Template Not Found
**Problem**: "Template not found for document type"
**Solution**: 
- Check `template/` directory has appropriate JSON file
- Verify filename matches document type
- Review template_manager.py mapping

### File Not Found
**Problem**: "Source file not found"
**Solution**:
- Verify FILE_ID in mapping matches actual filename
- Check file extension (.pdf, .xlsx, .xls)
- Ensure files are in `files/original/` directory

### API Key Error
**Problem**: "ANTHROPIC_API_KEY not found"
**Solution**:
- Create `.env` file in project root
- Add: `ANTHROPIC_API_KEY=sk-ant-...`
- Verify API key is valid

### Poor Extraction Quality
**Problem**: Extracted data incomplete or incorrect
**Solution**:
- Review template structure matches document
- Increase `max_pages` parameter for PDFs
- Check document is text-based (not scanned image)
- Verify template field names are clear

## Advanced Configuration

### Custom Template Mapping

Edit `lib/template_manager.py` to add new document types:

```python
self.template_mapping = {
    'Your Document Type': 'your-template.json',
    'Complex Type': {
        'subtype1': 'template1.json',
        'subtype2': 'template2.json'
    }
}
```

### Custom Extraction Prompts

Modify `lib/document_extractor.py` in `create_extraction_prompt()`:

```python
custom_rules = """
11. Your custom extraction rule
12. Another custom instruction
"""
```

### Batch Size Configuration

Adjust batch size based on:
- Document complexity: Simpler docs → larger batches
- API rate limits: Stay within limits
- Review capacity: Smaller batches for manual review

## Library Components

### DocumentExtractor
Main orchestrator coordinating the extraction workflow.

**Key Methods:**
- `process_file(file_id)` - Extract single file
- `process_batch(batch_size, doc_type)` - Extract multiple files
- `organize_by_type()` - Organize outputs
- `get_status()` - Get progress statistics
- `print_status()` - Display formatted status

### TemplateManager
Manages JSON schema templates and document type mapping.

**Key Methods:**
- `get_template(doc_type, subtype)` - Load template
- `list_templates()` - List available templates
- `validate_template(content)` - Validate JSON

### FileReader
Reads content from PDFs and Excel files.

**Key Methods:**
- `read_pdf(file_path, max_pages)` - Extract PDF text
- `read_excel(file_path, max_rows)` - Extract Excel data
- `get_file_content(file_id)` - Get content by ID

### ProgressTracker
Tracks extraction progress and completion status.

**Key Methods:**
- `get_status()` - Get overall statistics
- `get_completed_files()` - Get completed file IDs
- `get_next_batch(batch_size, doc_type)` - Get next files
- `print_status()` - Display progress report

## Best Practices

1. **Start with test files**: Process 1-5 documents first to verify setup
2. **Review templates carefully**: Ensure they match document structure exactly
3. **Use appropriate batch sizes**: 10-20 files for most projects
4. **Monitor API usage**: Track token consumption and costs
5. **Quality check regularly**: Review extractions every 10-20 files
6. **Backup originals**: Keep source files safe before processing
7. **Version templates**: Track template changes for quality control
8. **Document subtypes**: Use FILE_SUBTYPE for document variants

## Limitations

- Requires Python 3.8 or higher
- Needs Claude API access (ANTHROPIC_API_KEY)
- PDF extraction works best with text-based documents (OCR not included)
- Excel limited to first 100 rows per sheet by default (configurable)
- API rate limits may affect batch processing speed
- Cannot install additional packages at runtime

## Security Considerations

- Never hardcode API keys in code
- Use `.env` file for sensitive credentials
- Add `.env` to `.gitignore`
- Review templates for sensitive field names
- Validate extracted data before use in production
- Keep original documents secure

## Version History

**v1.0.0** (October 2025)
- Initial release
- Support for 7 document types
- Batch processing with progress tracking
- Type-safe extraction (preserves type annotations)
- Auto-organization by document type
- Comprehensive error handling
- Full test suite

## Installation & Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create project structure**:
   ```bash
   mkdir -p files/original template output lib
   ```

3. **Copy library files** to `lib/` directory

4. **Configure environment**:
   ```bash
   echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
   ```

5. **Add your data**:
   - Place documents in `files/original/`
   - Add JSON templates to `template/`
   - Create mapping Excel file

6. **Test setup**:
   ```bash
   python test_skill.py
   ```

## Support & Troubleshooting

If you encounter issues:
1. Run the test suite: `python test_skill.py`
2. Check project structure matches requirements
3. Verify all dependencies are installed
4. Review error messages for specific guidance
5. Check API key is valid and has credits

For common issues, see the "Common Issues & Solutions" section above.

---

**Created**: October 2025  
**Status**: Production Ready ✓  
**License**: Internal Use  
**Maintained by**: AUBA Information Extraction Project
