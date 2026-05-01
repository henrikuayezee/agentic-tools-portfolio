"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

#!/usr/bin/env python3
"""
Test script for Document Extractor Skill
Verifies all components work correctly
"""
import sys
from pathlib import Path

def test_imports():
    """Test that all library modules can be imported"""
    print("Testing imports...")
    try:
        from lib import DocumentExtractor, TemplateManager, FileReader, ProgressTracker
        print("  [OK] All imports successful")
        return True
    except Exception as e:
        print(f"  [FAIL] Import failed: {e}")
        return False

def test_template_manager():
    """Test template manager functionality"""
    print("\nTesting TemplateManager...")
    try:
        from lib import TemplateManager

        template_mgr = TemplateManager("template")
        templates = template_mgr.list_templates()

        print(f"  [OK] Found {len(templates)} document types")

        # Test loading a template
        template = template_mgr.get_template("Purchase Order")
        if template:
            print(f"  [OK] Loaded Purchase Order template ({len(template)} chars)")
        else:
            print("  [WARN] Purchase Order template not found")

        return True
    except Exception as e:
        print(f"  [FAIL] TemplateManager failed: {e}")
        return False

def test_file_reader():
    """Test file reader functionality"""
    print("\nTesting FileReader...")
    try:
        from lib import FileReader

        file_reader = FileReader("files/original")

        # Check if directory exists
        if Path("files/original").exists():
            print("  [OK] Input directory exists")

            # Count files
            pdf_count = len(list(Path("files/original").glob("*.pdf")))
            xlsx_count = len(list(Path("files/original").glob("*.xlsx")))
            print(f"  [OK] Found {pdf_count} PDF files, {xlsx_count} Excel files")
        else:
            print("  [WARN] Input directory not found")

        return True
    except Exception as e:
        print(f"  [FAIL] FileReader failed: {e}")
        return False

def test_progress_tracker():
    """Test progress tracker functionality"""
    print("\nTesting ProgressTracker...")
    try:
        from lib import ProgressTracker

        # Find mapping file
        mapping_files = list(Path(".").glob("filet*.xlsx"))
        if not mapping_files:
            print("  [WARN] Mapping file not found")
            return True

        mapping_file = str(mapping_files[0])
        print(f"  [OK] Found mapping file: {mapping_file}")

        progress = ProgressTracker(mapping_file)
        status = progress.get_status()

        print(f"  [OK] Total files: {status['total']}")
        print(f"  [OK] Completed: {status['completed']} ({status['percentage']}%)")
        print(f"  [OK] Remaining: {status['remaining']}")

        return True
    except Exception as e:
        print(f"  [FAIL] ProgressTracker failed: {e}")
        return False

def test_document_extractor():
    """Test document extractor initialization"""
    print("\nTesting DocumentExtractor...")
    try:
        import os
        from dotenv import load_dotenv

        load_dotenv()

        if not os.getenv('ANTHROPIC_API_KEY'):
            print("  [WARN] ANTHROPIC_API_KEY not found in .env")
            print("  [WARN] Skipping DocumentExtractor test (requires API key)")
            return True

        from lib import DocumentExtractor

        mapping_files = list(Path(".").glob("filet*.xlsx"))
        if not mapping_files:
            print("  [WARN] Mapping file not found")
            return True

        extractor = DocumentExtractor(
            mapping_file=str(mapping_files[0]),
            template_dir="template",
            input_dir="files/original",
            output_dir="output"
        )

        print("  [OK] DocumentExtractor initialized successfully")
        print("  [OK] API client configured")

        # Test status
        status = extractor.get_status()
        print(f"  [OK] Status: {status['completed']}/{status['total']} files")

        return True
    except Exception as e:
        print(f"  [FAIL] DocumentExtractor failed: {e}")
        return False

def test_project_structure():
    """Test that required directories exist"""
    print("\nTesting Project Structure...")

    required_dirs = [
        "files/original",
        "template",
        "output",
        "lib"
    ]

    required_files = [
        ".env",
        "lib/__init__.py",
        "lib/document_extractor.py",
        "lib/template_manager.py",
        "lib/file_reader.py",
        "lib/progress_tracker.py",
        ".claude/skills/document-extractor.md"
    ]

    all_good = True

    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"  [OK] {dir_path}")
        else:
            print(f"  [FAIL] {dir_path} - NOT FOUND")
            all_good = False

    for file_path in required_files:
        if Path(file_path).exists():
            print(f"  [OK] {file_path}")
        else:
            print(f"  [FAIL] {file_path} - NOT FOUND")
            all_good = False

    return all_good

def main():
    """Run all tests"""
    print("="*80)
    print("DOCUMENT EXTRACTOR SKILL - TEST SUITE")
    print("="*80)

    tests = [
        ("Project Structure", test_project_structure),
        ("Imports", test_imports),
        ("TemplateManager", test_template_manager),
        ("FileReader", test_file_reader),
        ("ProgressTracker", test_progress_tracker),
        ("DocumentExtractor", test_document_extractor)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"\n[FAIL] {test_name} crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for test_name, success in results:
        status = "[OK] PASS" if success else "[FAIL] FAIL"
        print(f"  {status}: {test_name}")

    print(f"\nResult: {passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] All tests passed! Skill is ready to use.")
        return 0
    else:
        print("\n[WARN] Some tests failed. Check errors above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
