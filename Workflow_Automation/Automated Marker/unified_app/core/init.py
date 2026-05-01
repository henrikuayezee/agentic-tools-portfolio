"""
Core modules for unified CVAT benchmark tool.
Provides base classes and shared utilities.
"""

from .base_evaluator import BaseEvaluator
from .report_generator import UnifiedReportGenerator
from .utils import suffix_matching, validate_paths

__all__ = [
    'BaseEvaluator',
    'UnifiedReportGenerator',
    'suffix_matching',
    'validate_paths'
]
