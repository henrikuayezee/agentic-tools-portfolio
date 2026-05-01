# Document Extractor Skill

A Claude skill for AI-powered extraction of structured data from unstructured documents (PDFs, Excel files).

## Overview

This skill enables Claude to automatically extract structured data from business documents using JSON schema templates. It processes documents in batches, tracks progress, and organizes outputs by document type.

## Quick Start

### Installation

1. **Upload to Claude Code**:
   - Copy the entire `document-extractor/` folder to your project
   - Or place in `.claude/skills/` directory

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup your project**:
   ```bash
   mkdir -p files/original template output
   echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
   ```

4. **Test installation**:
   ```bash
   python test_skill.py
   ```

### Usage

Simply use natural language:
```
"Show extraction status"
"Process the next 10 documents"
"Extract all Purchase Orders"
```

## What's Included

```
document-extractor/
├── SKILL.md              # Main skill definition (required)
├── README.md             # This file
├── requirements.txt      # Python dependencies
├── test_skill.py         # Test suite
└── lib/                  # Python extraction library
    ├── __init__.py
    ├── document_extractor.py
    ├── template_manager.py
    ├── file_reader.py
    └── progress_tracker.py
```

## Features

- ✅ AI-powered extraction using Claude API
- ✅ Batch processing with progress tracking
- ✅ Type-safe extraction (preserves type annotations)
- ✅ Auto-organization by document type
- ✅ Support for PDFs and Excel files
- ✅ Comprehensive error handling
- ✅ Natural language interface

## Requirements

### Project Structure
```
your-project/
├── files/original/       # Source documents
├── template/             # JSON schema templates
├── output/               # Extracted JSON files
├── [mapping].xlsx        # File type mapping
└── .env                  # API key
```

### Mapping File Columns
- `FILE_TYPE`: Document type (e.g., "Purchase Order")
- `FILE_SUBTYPE`: Optional subtype
- `FILE_ID`: UUID without extension

## Supported Document Types

- Bill of Lading (Ocean, Ground, Air, Rail)
- Commercial Invoice
- Customs Documents (Mexican Pedimento, DODA, Simplified)
- Packing List
- Purchase Order
- Proforma Invoice
- Carta Porte (Mexican, Guatemalan)

Easily extensible for any document type.

## Documentation

See `SKILL.md` for complete documentation including:
- Detailed usage instructions
- Template format
- Extraction rules
- API reference
- Troubleshooting guide
- Best practices

## Example Session

```
User: "Show me the extraction status"

Claude: Current extraction progress:
- Total: 150 documents
- Completed: 86 (57.3%)
- Remaining: 64 (42.7%)

By type:
- Purchase Order: 10/50 (20%)
- Bill of Lading: 19/25 (76%)
- ...

User: "Process the next 10 files"

Claude: Processing...
[Shows progress for each file]
Batch complete: 10/10 successful
```

## Testing

Run the test suite:
```bash
python test_skill.py
```

Expected output:
```
[OK] PASS: Project Structure
[OK] PASS: Imports
[OK] PASS: TemplateManager
[OK] PASS: FileReader
[OK] PASS: ProgressTracker
[OK] PASS: DocumentExtractor

Result: 6/6 tests passed
```

## Version

**Version**: 1.0.0
**Status**: Production Ready ✓
**Created**: October 2025

## License

Internal Use - AUBA Information Extraction Project

## Support

For issues or questions:
1. Check `SKILL.md` documentation
2. Run test suite
3. Review error messages
4. Ask Claude for help
