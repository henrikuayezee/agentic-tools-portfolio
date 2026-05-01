# Document Extractor - Quick Reference

## Installation
```bash
pip install -r requirements.txt
python test_skill.py  # Verify installation
```

## Natural Language Commands

### Status
- "Show extraction status"
- "What's the progress?"
- "How many files are completed?"

### Processing
- "Process next 10 documents"
- "Extract all Purchase Orders"
- "Continue extraction"

### Organization
- "Organize files by type"
- "Move completed files"

## Python API

### Quick Start
```python
from lib import DocumentExtractor

extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx"
)

# Status
extractor.print_status()

# Process
results = extractor.process_batch(batch_size=10)

# Organize
extractor.organize_by_type()
```

### Process Single File
```python
result = extractor.process_file("abc-123-def-456")
print(result)
```

### Filter by Type
```python
results = extractor.process_batch(
    batch_size=5,
    doc_type="Bill of Lading"
)
```

### Get Status
```python
status = extractor.get_status()
print(f"Progress: {status['percentage']}%")
print(f"Completed: {status['completed']}/{status['total']}")
```

## Component APIs

### TemplateManager
```python
from lib import TemplateManager

template_mgr = TemplateManager("template")

# List templates
templates = template_mgr.list_templates()

# Get template
template = template_mgr.get_template("Purchase Order")

# With subtype
template = template_mgr.get_template("Bill of Lading", subtype="ocean")
```

### FileReader
```python
from lib import FileReader

file_reader = FileReader("files/original")

# Read file
content, ext, path = file_reader.get_file_content("abc-123")

# Check existence
exists = file_reader.file_exists("abc-123")
```

### ProgressTracker
```python
from lib import ProgressTracker

progress = ProgressTracker("filetType to fileID - October 2025.xlsx")

# Get status
status = progress.get_status()

# Next batch
batch = progress.get_next_batch(batch_size=10)

# File info
info = progress.get_file_info("abc-123")

# Print report
progress.print_status()

# Save progress
progress.save_progress("progress.csv")
```

## Extraction Rules

### Dates
```json
"date": "2025-10-16 00:00:00"  // YYYY-MM-DD HH:MM:SS
```

### Country Codes
```json
"country": "US"  // ISO 3166-1 Alpha-2
```

### Missing Data
```json
{
    "found": "actual value",  // ✓ Data exists
    "missing": str            // ✓ Data missing - keep type
}
```

### Never Use
```json
{
    "field": null,   // ✗ WRONG
    "field": "",     // ✗ WRONG
    "field": [],     // ✗ WRONG
    "field": 0       // ✗ WRONG
}
```

## File Mapping (Excel)

Required columns:
- `FILE_TYPE`: Document type
- `FILE_SUBTYPE`: Optional subtype
- `FILE_ID`: UUID (no extension)

Example:
```
FILE_TYPE          | FILE_SUBTYPE | FILE_ID
Bill of Lading     | ocean        | abc-123-def
Purchase Order     |              | xyz-789-ghi
```

## Template Structure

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
            "quantity": int
        }
    ]
}
```

## Project Structure

```
.
├── .claude/skills/document-extractor.md  # Skill
├── lib/                                  # Library
├── files/original/                       # Source
├── template/                             # Templates
├── output/                               # Outputs
│   ├── Bill of Lading/
│   ├── Purchase Order/
│   └── ...
└── filetType to fileID - [Date].xlsx     # Mapping
```

## Testing

```bash
python test_skill.py
```

## Troubleshooting

### Template Not Found
1. Check template directory: `ls template/`
2. Verify document type matches template filename
3. Check subtype matching

### File Not Found
1. Check files directory: `ls files/original/`
2. Verify file ID in mapping matches filename
3. Check file extension (.pdf, .xlsx)

### API Error
1. Check `.env` has `ANTHROPIC_API_KEY`
2. Verify API key is valid
3. Check rate limits

### Poor Quality
1. Review template structure
2. Check document is readable
3. Increase `max_pages` for PDFs
4. Review extraction prompt

## Common Patterns

### Process All Remaining
```python
status = extractor.get_status()
remaining = status['remaining']

while remaining > 0:
    extractor.process_batch(batch_size=10)
    status = extractor.get_status()
    remaining = status['remaining']
    print(f"Remaining: {remaining}")
```

### Process by Type
```python
doc_types = ["Purchase Order", "Bill of Lading", "Packing List"]

for doc_type in doc_types:
    print(f"\nProcessing {doc_type}...")
    extractor.process_batch(batch_size=10, doc_type=doc_type)
```

### Quality Check Loop
```python
# Process 5 at a time for quality review
for i in range(5):
    results = extractor.process_batch(batch_size=5)

    print("\nReview these files before continuing:")
    for r in results:
        if r['status'] == 'success':
            print(f"  {r['output_path']}")

    input("Press Enter to continue...")
```

## Environment Variables

`.env` file:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Configuration

`config.example.json`:
```json
{
  "extraction": {
    "mapping_file": "filetType to fileID - October 2025.xlsx",
    "batch_size": 10
  },
  "api": {
    "model": "claude-sonnet-4-20250514",
    "max_tokens": 8000
  }
}
```

## Documentation Files

- `README.md` - Overview and getting started
- `SKILL_USAGE_GUIDE.md` - Complete usage guide
- `QUICK_REFERENCE.md` - This file
- `.claude/skills/document-extractor.md` - Skill definition

## Support

1. Check documentation files
2. Run test suite: `python test_skill.py`
3. Review library code in `lib/`
4. Ask Claude for help

---

**Version**: 1.0.0
