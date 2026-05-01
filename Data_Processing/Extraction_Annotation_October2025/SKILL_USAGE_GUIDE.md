# Document Extractor Skill - Usage Guide

## Overview

The Document Extractor Skill is a Claude Code skill that automates extraction of structured data from unstructured documents (PDFs, Excel files) using AI-powered extraction with Claude API.

## Installation

### 1. Skill Setup

The skill is already installed at:
```
.claude/skills/document-extractor.md
```

### 2. Python Library

Install required dependencies:
```bash
pip install -r requirements.txt
```

### 3. Environment Setup

Create a `.env` file with your API key:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Project Structure

Your project should follow this structure:

```
project-root/
├── .claude/
│   └── skills/
│       └── document-extractor.md    # Skill definition
├── lib/                             # Extraction library
│   ├── __init__.py
│   ├── document_extractor.py        # Main orchestrator
│   ├── file_reader.py               # PDF/Excel reader
│   ├── template_manager.py          # Template loader
│   └── progress_tracker.py          # Progress tracking
├── files/
│   └── original/                    # Source documents (UUID.pdf, UUID.xlsx)
├── template/                        # JSON schema templates
│   ├── Bill of Lading.json
│   ├── Purchase Order.json
│   └── ...
├── output/                          # Extracted JSON files
│   ├── Bill of Lading/
│   ├── Purchase Order/
│   └── completed/                   # Moved source files
├── filetType to fileID - [Date].xlsx  # File mapping
├── .env                             # API key
├── config.example.json              # Configuration example
└── requirements.txt                 # Python dependencies
```

## Using the Skill

### Activating the Skill

Simply tell Claude what you want to do in natural language:

```
Extract data from the next 10 documents
```

```
Process all Purchase Orders
```

```
Show me the extraction status
```

Claude will automatically use the Document Extractor skill to handle these requests.

### Common Commands

#### 1. Check Status
```
Show extraction progress
What's the current extraction status?
How many files are completed?
```

#### 2. Process Files
```
Process the next 5 files
Extract data from all remaining documents
Process 20 Bills of Lading
```

#### 3. Single File Processing
```
Extract data from file abc-123-def-456
Process file [FILE_ID]
```

#### 4. Organization
```
Organize extracted files by document type
Move completed files to their type folders
```

#### 5. Troubleshooting
```
Check which files failed extraction
Show files without templates
List files that need processing
```

## Python API Usage

You can also use the library directly in Python:

### Basic Usage

```python
from lib.document_extractor import DocumentExtractor

# Initialize
extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx",
    template_dir="template",
    input_dir="files/original",
    output_dir="output"
)

# Check status
extractor.print_status()

# Process single file
result = extractor.process_file("abc-123-def-456")
print(result)

# Process batch
results = extractor.process_batch(batch_size=10)

# Process specific document type
results = extractor.process_batch(batch_size=5, doc_type="Purchase Order")

# Organize files by type
extractor.organize_by_type()
```

### Advanced Usage

```python
from lib import DocumentExtractor, TemplateManager, FileReader, ProgressTracker

# Initialize components separately
template_mgr = TemplateManager("template")
file_reader = FileReader("files/original")
progress = ProgressTracker("filetType to fileID - October 2025.xlsx")

# Check templates
templates = template_mgr.list_templates()
print(templates)

# Get template for specific type
template = template_mgr.get_template("Bill of Lading", subtype="ocean")

# Read file content
content, ext, path = file_reader.get_file_content("abc-123")

# Get progress
status = progress.get_status()
print(f"Completed: {status['completed']}/{status['total']}")

# Get next batch
next_batch = progress.get_next_batch(batch_size=10)
```

## Configuration

### File Mapping (Excel/CSV)

Required columns:
- `FILE_TYPE`: Document type (e.g., "Bill of Lading")
- `FILE_SUBTYPE`: Optional subtype (e.g., "ocean", "ground")
- `FILE_ID`: UUID of the file (without extension)

Example:
```
FILE_TYPE          | FILE_SUBTYPE | FILE_ID
-------------------|--------------|----------------------------------
Bill of Lading     | ocean        | abc-123-def-456
Purchase Order     |              | xyz-789-ghi-012
Customs Document   | DODA         | lmn-345-opq-678
```

### Templates

Templates are JSON files with schema structure:

```json
{
    "documentNumber": str,
    "documentDate": str,
    "shipper": {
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
    ]
}
```

**Key Points:**
- Use type annotations (`str`, `int`, `bool`, `list[str]`) for schema definition
- These annotations are preserved when data is missing
- When data exists, they're replaced with actual values

## Extraction Rules

### Data Formatting

1. **Dates**: `YYYY-MM-DD HH:MM:SS`
   - Use `00:00:00` if time not specified
   - Example: `2025-10-16 00:00:00`

2. **Country Codes**: ISO 3166-1 Alpha-2
   - Examples: `US`, `MX`, `CA`, `UK`, `CN`

3. **Weights**: Prioritize kilograms
   - Convert other units when possible
   - Include unit: `"1000 kg"`

4. **Numbers**: No commas
   - Correct: `1000`
   - Incorrect: `1,000`

### Missing Data Handling (CRITICAL)

**When data is missing:**
```json
{
    "field": str     // ✅ CORRECT - Keep type annotation
}
```

**DO NOT use:**
```json
{
    "field": null,   // ❌ WRONG
    "field": "",     // ❌ WRONG
    "field": []      // ❌ WRONG
}
```

**When data exists:**
```json
{
    "field": "actual value"  // ✅ CORRECT
}
```

## Example Workflows

### Workflow 1: Process New Project

```bash
# 1. Setup project structure
mkdir -p files/original template output

# 2. Add your files
cp /path/to/documents/*.pdf files/original/
cp /path/to/mapping.xlsx ./

# 3. Add templates
cp /path/to/templates/*.json template/

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure API key
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env

# 6. Ask Claude to start extraction
# In Claude Code:
"Show me the extraction status"
"Process the next 10 files"
```

### Workflow 2: Continue Existing Project

```bash
# In Claude Code:
"What's the current status?"
"Process remaining Purchase Orders"
"Organize completed files by type"
```

### Workflow 3: Quality Check

```python
from lib import DocumentExtractor

extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx"
)

# Get status
status = extractor.get_status()
print(f"Progress: {status['percentage']}%")

# Review specific type
next_batch = extractor.progress_tracker.get_next_batch(
    batch_size=5,
    doc_type="Bill of Lading"
)

for file_info in next_batch:
    print(f"Next: {file_info['FILE_ID']} - {file_info['FILE_TYPE']}")
```

## Troubleshooting

### Common Issues

**1. Template Not Found**
- Check template filename matches document type
- Verify template directory path
- Check subtype matching logic

**2. File Not Found**
- Verify file ID in mapping matches actual filename
- Check file extension (.pdf, .xlsx, .xls)
- Ensure files are in correct directory

**3. API Errors**
- Verify API key is valid
- Check rate limits
- Ensure sufficient token budget
- Try reducing batch size

**4. Invalid JSON Response**
- Check template structure is valid JSON
- Review extraction prompt
- Verify document is readable

**5. Poor Extraction Quality**
- Review template accuracy
- Increase `max_pages` for PDFs
- Check document content is readable
- Verify prompt instructions are clear

### Debug Mode

```python
from lib import DocumentExtractor

extractor = DocumentExtractor(
    mapping_file="filetType to fileID - October 2025.xlsx"
)

# Test single file with detailed output
file_id = "abc-123-def-456"

# Check file info
info = extractor.progress_tracker.get_file_info(file_id)
print(f"File info: {info}")

# Check template
template = extractor.template_manager.get_template(
    info['doc_type'],
    info['subtype']
)
print(f"Template length: {len(template) if template else 'NOT FOUND'}")

# Check file content
content, ext, path = extractor.file_reader.get_file_content(file_id)
print(f"Content length: {len(content) if content else 'NOT FOUND'}")
print(f"File extension: {ext}")
print(f"File path: {path}")
```

## Best Practices

1. **Start Small**: Test with 1-5 files before batch processing
2. **Verify Templates**: Ensure templates match document structure
3. **Monitor Progress**: Check status regularly during processing
4. **Quality Review**: Manually review first 10-20 extractions
5. **Batch Sizing**: Use 10-20 files per batch for manageable processing
6. **Save Progress**: Progress is tracked automatically
7. **Backup Data**: Keep original files safe
8. **Error Handling**: Review failed extractions and fix templates

## Advanced Features

### Custom Prompts

Modify extraction prompt in `lib/document_extractor.py`:

```python
def create_extraction_prompt(self, template, file_content, doc_type, subtype):
    # Add custom instructions here
    custom_instructions = "..."

    prompt = f"""...{custom_instructions}..."""
    return prompt
```

### Custom Template Mapping

Modify template mapping in `lib/template_manager.py`:

```python
self.template_mapping = {
    'Your Document Type': 'your-template.json',
    # ...
}
```

### Progress Callbacks

```python
def on_file_complete(result):
    print(f"Completed: {result['file_id']}")

# Process with callback
for file_info in batch:
    result = extractor.process_file(file_info['FILE_ID'])
    on_file_complete(result)
```

## Support

For questions or issues:
1. Check this usage guide
2. Review the skill definition: `.claude/skills/document-extractor.md`
3. Examine the library code in `lib/`
4. Ask Claude for help with specific issues

---

**Version**: 1.0.0
**Last Updated**: October 2025
