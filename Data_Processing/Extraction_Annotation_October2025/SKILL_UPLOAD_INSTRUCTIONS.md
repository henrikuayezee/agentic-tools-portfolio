# Document Extractor Skill - Upload Instructions

## Files to Share

### 1. Skill File (Required)
**File**: `document-extractor-skill.md` (556 lines)
**Purpose**: The main skill definition to upload to Claude
**Upload to**: Claude Code as a skill or use in conversations

### 2. Python Library (Required)
**Directory**: `lib/`
**Files**:
- `__init__.py` - Package initialization
- `document_extractor.py` - Main orchestrator (269 lines)
- `template_manager.py` - Template management (131 lines)
- `file_reader.py` - PDF/Excel reader (97 lines)
- `progress_tracker.py` - Progress tracking (167 lines)

**Purpose**: Core extraction functionality
**Installation**: Copy to project's `lib/` directory

### 3. Dependencies (Required)
**File**: `requirements.txt`
**Installation**: `pip install -r requirements.txt`

### 4. Documentation (Optional but Recommended)
- `README.md` - Project overview
- `SKILL_USAGE_GUIDE.md` - Complete usage guide
- `QUICK_REFERENCE.md` - Quick reference card

## How to Upload to Claude

### Option 1: Claude Code (Recommended)
1. Copy `document-extractor-skill.md` to `.claude/skills/` in your project
2. Claude will automatically detect and use the skill
3. No manual upload needed

### Option 2: Upload to Claude.ai
1. Go to Claude.ai conversation
2. Upload `document-extractor-skill.md` as an attachment
3. Say: "Use this skill for document extraction"

### Option 3: Share as Project Template
Package all files:
```bash
zip -r document-extractor-skill.zip \
  document-extractor-skill.md \
  lib/ \
  requirements.txt \
  README.md \
  SKILL_USAGE_GUIDE.md \
  QUICK_REFERENCE.md \
  test_skill.py
```

## Using the Skill

Once uploaded, simply use natural language:
```
"Show extraction status"
"Process next 10 documents"
"Extract all Purchase Orders"
```

## Project Setup (For New Projects)

1. **Install Library**
   ```bash
   pip install -r requirements.txt
   ```

2. **Copy Library Files**
   ```bash
   mkdir lib
   cp lib/*.py your-project/lib/
   ```

3. **Setup Project Structure**
   ```bash
   mkdir -p files/original template output
   ```

4. **Configure Environment**
   ```bash
   echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
   ```

5. **Add Your Data**
   - Place documents in `files/original/`
   - Add templates to `template/`
   - Create mapping file (Excel/CSV)

6. **Test Installation**
   ```bash
   python test_skill.py
   ```

## Verification

After setup, verify with:
```
"Test the document extractor"
"Show project structure"
"Check if skill is ready"
```

Claude will verify all requirements are met.

---

**Ready to Use**: Yes ✓
**All Tests Passing**: Yes ✓  
**Documentation Complete**: Yes ✓
