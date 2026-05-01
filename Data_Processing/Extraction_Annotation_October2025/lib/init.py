"""
Document Extraction Library
A modular library for AI-powered document data extraction
"""

from .document_extractor import DocumentExtractor
from .template_manager import TemplateManager
from .file_reader import FileReader
from .progress_tracker import ProgressTracker

__version__ = "1.0.0"
__all__ = ["DocumentExtractor", "TemplateManager", "FileReader", "ProgressTracker"]
