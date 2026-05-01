# Document Extractor - Claude Code Skill

A comprehensive Claude Code skill for AI-powered extraction of structured data from unstructured documents (PDFs, Excel files).

## Overview

This skill automates the extraction of structured data from supply chain and logistics documents using Claude's AI capabilities. It processes documents in batches, applies JSON schema templates, and organizes outputs by document type.

### Current Project Status
- **Total Documents**: 150
- **Completed**: 86 (57.3%)
- **Remaining**: 64 (42.7%)
- **Document Types**: 5 (Bill of Lading, Commercial Invoice, Customs Document, Packing List, Purchase Order)

## Features

- **AI-Powered Extraction**: Uses Claude Sonnet 4 to intelligently extract data
- **Template-Based**: Guided extraction using JSON schema templates
- **Multi-Format**: Supports PDF and Excel files
- **Type-Safe**: Preserves type annotations for missing data
- **Batch Processing**: Process documents in configurable batches
- **Auto-Organization**: Automatically organizes by document type
- **Progress Tracking**: Real-time status and completion tracking
- **Modular Design**: Clean, reusable Python library

## Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Verify installation
python test_skill.py
```

### 2. Configuration

Ensure `.env` file exists with your API key:
```
ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Using the Skill

Simply ask Claude in natural language:

```
Show me the extraction status
```

```
Process the next 10 documents
```

```
Extract all remaining Purchase Orders
```

## Project Structure

```
.
├── .claude/
│   └── skills/
│       └── document-extractor.md    # Skill definition
├── lib/                             # Python extraction library
│   ├── __init__.py
│   ├── document_extractor.py        # Main orchestrator
│   ├── file_reader.py               # PDF/Excel reader
│   ├── template_manager.py          # Template manager
│   └── progress_tracker.py          # Progress tracking
├── files/
│   └── original/                    # Source PDFs and Excel files
├── template/                        # JSON schema templates
├── output/                          # Extracted JSON files
│   ├── Bill of Lading/
│   ├── Commercial Invoice/
│   ├── Customs Document/
│   ├── Packing List/
│   └── Purchase Order/
├── filetType to fileID - October 2025.xlsx  # File mapping
├── test_skill.py                    # Test suite
├── requirements.txt                 # Python dependencies
├── config.example.json              # Configuration example
├── SKILL_USAGE_GUIDE.md             # Detailed usage guide
└── README.md                        # This file
```

## Python API

### Basic Usage

```python
from lib import DocumentExtractor

# Initialize
extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx"
)

# Check status
extractor.print_status()

# Process batch
results = extractor.process_batch(batch_size=10)

# Process specific type
results = extractor.process_batch(batch_size=5, doc_type="Purchase Order")

# Organize by type
extractor.organize_by_type()
```

### Component Usage

```python
from lib import TemplateManager, FileReader, ProgressTracker

# Template management
template_mgr = TemplateManager("template")
template = template_mgr.get_template("Bill of Lading", subtype="ocean")

# File reading
file_reader = FileReader("files/original")
content, ext, path = file_reader.get_file_content("abc-123-def-456")

# Progress tracking
progress = ProgressTracker("filetType to fileID - October 2025.xlsx")
status = progress.get_status()
next_batch = progress.get_next_batch(batch_size=10)
```

## Supported Document Types

- **Bill of Lading** (Ocean, Ground, Air, Rail)
- **Commercial Invoice** (Logistics, Export, etc.)
- **Customs Document** (Mexican Pedimento, DODA, Simplified)
- **Packing List**
- **Purchase Order**
- **Proforma Invoice**
- **Carta Porte** (Mexican, Guatemalan)

## Extraction Rules

### Data Formatting
- **Dates**: `YYYY-MM-DD HH:MM:SS`
- **Country Codes**: ISO 3166-1 Alpha-2 (US, MX, CA, etc.)
- **Weights**: Kilograms preferred
- **Numbers**: No commas (1000 not 1,000)

### Missing Data Handling
- **Correct**: `"field": str` (preserve type annotation)
- **Incorrect**: `"field": null` or `""` or `[]`

Example:
```json
{
    "documentNumber": "PO-12345",  // Data found
    "documentDate": str,            // Data missing - type preserved
    "items": [
        {"name": "Widget", "quantity": int}  // Partial data
    ]
}
```

## Testing

Run the test suite to verify everything is working:

```bash
python test_skill.py
```

Expected output:
```
================================================================================
DOCUMENT EXTRACTOR SKILL - TEST SUITE
================================================================================
[OK] PASS: Project Structure
[OK] PASS: Imports
[OK] PASS: TemplateManager
[OK] PASS: FileReader
[OK] PASS: ProgressTracker
[OK] PASS: DocumentExtractor

Result: 6/6 tests passed
[SUCCESS] All tests passed! Skill is ready to use.
```

## Common Commands

### Check Status
```
What's the extraction status?
Show me progress by document type
How many files are left?
```

### Process Files
```
Process the next 10 files
Extract all remaining documents
Process 5 Bills of Lading
Continue extraction where we left off
```

### Organization
```
Organize extracted files by document type
Move completed files to their folders
```

### Troubleshooting
```
Which files failed extraction?
Show files without templates
List the next batch to process
```

## Documentation

- **[SKILL_USAGE_GUIDE.md](SKILL_USAGE_GUIDE.md)**: Complete usage guide with examples
- **[.claude/skills/document-extractor.md](.claude/skills/document-extractor.md)**: Skill definition
- **[config.example.json](config.example.json)**: Configuration example

## Library Modules

### DocumentExtractor
Main orchestrator that coordinates extraction workflow.

### TemplateManager
Manages JSON schema templates and handles document type/subtype mapping.

### FileReader
Reads content from PDFs and Excel files.

### ProgressTracker
Tracks completion status and generates progress reports.

## Requirements

- Python 3.8+
- pandas
- openpyxl
- PyPDF2
- anthropic
- python-dotenv

See [requirements.txt](requirements.txt) for specific versions.

## Best Practices

1. **Start Small**: Test with 1-5 files before batch processing
2. **Verify Templates**: Ensure templates match document structure
3. **Monitor Progress**: Check status regularly
4. **Quality Review**: Review first 10-20 extractions manually
5. **Batch Sizing**: Use 10-20 files per batch
6. **Save Progress**: Progress tracked automatically
7. **Backup Data**: Keep original files safe

## Troubleshooting

### Template Not Found
- Verify template filename matches document type
- Check template directory path
- Review subtype matching logic

### File Not Found
- Verify file ID matches actual filename
- Check file extension (.pdf, .xlsx, .xls)
- Ensure files are in correct directory

### API Errors
- Verify API key is valid
- Check rate limits
- Reduce batch size if needed

### Poor Extraction Quality
- Review template accuracy
- Increase `max_pages` for PDFs
- Verify document is readable
- Check prompt instructions

## Advanced Usage

See [SKILL_USAGE_GUIDE.md](SKILL_USAGE_GUIDE.md) for:
- Custom prompts
- Custom template mapping
- Progress callbacks
- Debug mode
- Advanced workflows

## Version History

### v1.0.0 (October 2025)
- Initial release
- Support for 7 document types
- Modular Python library
- Claude Code skill integration
- Comprehensive test suite
- Complete documentation

## License

Internal use - AUBA Information Extraction Project

## Contact

For questions or issues:
- Review documentation files
- Check skill definition
- Examine library code
- Ask Claude for help

---

**Status**: Production Ready ✓
**Version**: 1.0.0
**Last Updated**: October 2025
