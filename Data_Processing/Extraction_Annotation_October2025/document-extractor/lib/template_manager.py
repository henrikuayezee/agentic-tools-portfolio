"""
Template Manager Module
Handles loading and managing JSON schema templates
"""
import os
import json
from pathlib import Path
from typing import Optional, Dict


class TemplateManager:
    """Manages document schema templates"""

    def __init__(self, template_dir: str = "template"):
        """
        Initialize TemplateManager

        Args:
            template_dir: Directory containing template files
        """
        self.template_dir = Path(template_dir)
        self.template_cache = {}
        self._load_template_mapping()

    def _load_template_mapping(self):
        """Load template mapping configuration"""
        self.template_mapping = {
            'Customs Document': {
                'Mexican Pedimento': 'Customs Document -  {customsDocumentSubtype Mexican Pedimento}.json',
                'Simplified Mexican Pedimento': 'Customs Document -  {customsDocumentSubtype Simplified Mexican Pedimento}.json',
                'DODA': 'Customs Document - {customsDocumentSubtype doda} .json'
            },
            'Purchase Order': 'Purchase Order.json',
            'Packing List': 'Packing List.json',
            'Bill of Lading': {
                'ocean': 'Bill of Lading  Waybill  - {modeOfTransport ocean, country Other}.json',
                'ground': 'Bill of Lading  Waybill  - {modeOfTransport ground, country MX}.json',
                'air': 'Air Bill of Lading Air Waybill  - {modeOfTransport air, country Other, airWaybillSubtype iata}.json'
            },
            'Commercial Invoice': 'Commercial Invoice.json',
            'Proforma Invoice': 'Proforma Invoice.json',
            'Carta Porte': 'Carta Porte.json'
        }

    def get_template(self, doc_type: str, subtype: Optional[str] = None) -> Optional[str]:
        """
        Get template content for a document type

        Args:
            doc_type: Document type (e.g., "Bill of Lading")
            subtype: Optional subtype information

        Returns:
            Template content as string, or None if not found
        """
        # Check cache first
        cache_key = f"{doc_type}:{subtype}"
        if cache_key in self.template_cache:
            return self.template_cache[cache_key]

        template_path = self._resolve_template_path(doc_type, subtype)

        if template_path and template_path.exists():
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.template_cache[cache_key] = content
                return content

        return None

    def _resolve_template_path(self, doc_type: str, subtype: Optional[str]) -> Optional[Path]:
        """
        Resolve template file path based on document type and subtype

        Args:
            doc_type: Document type
            subtype: Optional subtype

        Returns:
            Path to template file, or None
        """
        if doc_type not in self.template_mapping:
            return None

        mapping = self.template_mapping[doc_type]

        # Simple mapping (just a filename)
        if isinstance(mapping, str):
            return self.template_dir / mapping

        # Complex mapping (dict with subtypes)
        if isinstance(mapping, dict) and subtype:
            subtype_str = str(subtype).lower()

            # Try to match subtype
            for key, filename in mapping.items():
                if key.lower() in subtype_str:
                    return self.template_dir / filename

            # Default to first available template
            return self.template_dir / list(mapping.values())[0]

        return None

    def list_templates(self) -> Dict[str, str]:
        """
        List all available templates

        Returns:
            Dictionary of document type to template filename
        """
        templates = {}
        for doc_type, mapping in self.template_mapping.items():
            if isinstance(mapping, str):
                templates[doc_type] = mapping
            else:
                templates[doc_type] = f"Multiple variants: {list(mapping.keys())}"
        return templates

    def validate_template(self, template_content: str) -> bool:
        """
        Validate template is valid JSON

        Args:
            template_content: Template content string

        Returns:
            True if valid JSON
        """
        try:
            json.loads(template_content)
            return True
        except json.JSONDecodeError:
            return False
