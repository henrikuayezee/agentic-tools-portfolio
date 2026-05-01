"""
AUBA Document Classification QA Validator
Validates document classifications against content analysis
"""

import PyPDF2
import re
import csv
import json
from pathlib import Path
from typing import Dict, List, Tuple

class DocumentClassificationQA:
    """Quality Assurance for document classification"""

    # Document type indicators (keywords that strongly indicate document type)
    INDICATORS = {
        'Commercial Invoice': {
            'required': ['invoice', 'factura comercial', 'commercial invoice'],
            'strong': ['sold to', 'ship to', 'amount', 'quantity', 'unit price', 'total'],
            'exclude': ['proforma']
        },
        'Bill of Lading': {
            'required': ['bill of lading', 'b/l', 'waybill', 'conocimiento', 'carta porte'],
            'strong': ['shipper', 'consignee', 'vessel', 'container', 'seal'],
            'exclude': []
        },
        'Packing List': {
            'required': ['packing list', 'lista de empaque'],
            'strong': ['marks', 'packages', 'gross weight', 'net weight', 'pkgs'],
            'exclude': []
        },
        'Customs Document': {
            'required': ['pedimento', 'doda', 'documento de operación'],
            'strong': ['aduana', 'customs', 'patente', 'agente aduanal'],
            'exclude': []
        },
        'Certificate of Origin': {
            'required': ['certificate of origin', 'certificado de origen'],
            'strong': ['usmca', 'nafta', 'preferential treatment', 'originating'],
            'exclude': []
        },
        'Purchase Order': {
            'required': ['purchase order', 'orden de compra', 'p.o.', 'po #'],
            'strong': ['buyer', 'vendor', 'delivery date', 'payment terms'],
            'exclude': ['invoice', 'bill']
        },
        'Proforma Invoice': {
            'required': ['proforma', 'pro forma'],
            'strong': ['invoice', 'quotation'],
            'exclude': []
        },
        'Delivery Order': {
            'required': ['delivery order', 'orden de entrega'],
            'strong': ['release', 'cargo', 'container'],
            'exclude': []
        }
    }

    def __init__(self, dataset_path: str, csv_path: str):
        self.dataset_path = Path(dataset_path)
        self.csv_path = Path(csv_path)
        self.classifications = {}
        self.load_classifications()

    def load_classifications(self):
        """Load existing classifications from CSV"""
        with open(self.csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                uuid = row['FILE UUID']
                page = int(row['Page Number'])
                if uuid not in self.classifications:
                    self.classifications[uuid] = {}
                self.classifications[uuid][page] = {
                    'file_type': row['File Type'],
                    'subtype': row['FileSubtype'],
                    'document': row['Document']
                }

    def extract_text_from_pdf(self, pdf_path: Path, page_num: int) -> str:
        """Extract text from specific PDF page"""
        try:
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                if page_num <= len(reader.pages):
                    page = reader.pages[page_num - 1]  # 0-indexed
                    return page.extract_text().lower()
        except Exception as e:
            print(f"Error reading {pdf_path} page {page_num}: {e}")
        return ""

    def calculate_confidence(self, text: str, doc_type: str) -> Tuple[float, List[str]]:
        """
        Calculate confidence score for a classification
        Returns: (confidence_score, list_of_matched_indicators)
        """
        if doc_type not in self.INDICATORS:
            return 0.0, []

        indicators = self.INDICATORS[doc_type]
        matched = []
        score = 0.0

        # Check for excluded terms (disqualifies)
        for exclude in indicators.get('exclude', []):
            if exclude in text:
                return 0.0, [f"EXCLUDED: {exclude}"]

        # Check required indicators (must have at least one)
        required_match = False
        for req in indicators['required']:
            if req in text:
                required_match = True
                matched.append(f"REQUIRED: {req}")
                score += 50.0
                break

        if not required_match:
            return 0.0, ["MISSING REQUIRED INDICATORS"]

        # Check strong indicators
        for strong in indicators['strong']:
            if strong in text:
                matched.append(f"STRONG: {strong}")
                score += 10.0

        # Cap at 100%
        score = min(score, 100.0)

        return score, matched

    def validate_classification(self, uuid: str, page: int) -> Dict:
        """Validate a single classification"""
        pdf_path = self.dataset_path / f"{uuid}.pdf"

        if not pdf_path.exists():
            return {
                'uuid': uuid,
                'page': page,
                'status': 'ERROR',
                'message': 'PDF file not found',
                'confidence': 0.0
            }

        # Get assigned classification
        if uuid not in self.classifications or page not in self.classifications[uuid]:
            return {
                'uuid': uuid,
                'page': page,
                'status': 'ERROR',
                'message': 'Classification not found in CSV',
                'confidence': 0.0
            }

        assigned = self.classifications[uuid][page]
        assigned_type = assigned['file_type']

        # Extract text
        text = self.extract_text_from_pdf(pdf_path, page)

        if not text:
            return {
                'uuid': uuid,
                'page': page,
                'status': 'WARNING',
                'message': 'Could not extract text from PDF',
                'assigned_type': assigned_type,
                'confidence': 0.0
            }

        # Calculate confidence for assigned type
        confidence, indicators = self.calculate_confidence(text, assigned_type)

        # Check alternative classifications
        alternatives = []
        for doc_type in self.INDICATORS.keys():
            if doc_type != assigned_type:
                alt_conf, alt_ind = self.calculate_confidence(text, doc_type)
                if alt_conf > confidence:
                    alternatives.append({
                        'type': doc_type,
                        'confidence': alt_conf,
                        'indicators': alt_ind
                    })

        # Sort alternatives by confidence
        alternatives.sort(key=lambda x: x['confidence'], reverse=True)

        # Determine status
        if confidence >= 70:
            status = 'PASS'
        elif confidence >= 40:
            status = 'REVIEW'
        else:
            status = 'FAIL'

        # If there's a better alternative, flag it
        if alternatives and alternatives[0]['confidence'] > confidence:
            status = 'FAIL'

        return {
            'uuid': uuid,
            'page': page,
            'status': status,
            'assigned_type': assigned_type,
            'confidence': confidence,
            'indicators': indicators,
            'alternatives': alternatives[:2],  # Top 2 alternatives
            'text_preview': text[:200]
        }

    def validate_all(self) -> List[Dict]:
        """Validate all classifications"""
        results = []

        for uuid, pages in self.classifications.items():
            for page in pages.keys():
                result = self.validate_classification(uuid, page)
                results.append(result)

        return results

    def generate_report(self, results: List[Dict], output_path: str):
        """Generate QA report"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("DOCUMENT CLASSIFICATION QA REPORT\n")
            f.write("=" * 80 + "\n\n")

            # Summary statistics
            total = len(results)
            passed = sum(1 for r in results if r['status'] == 'PASS')
            review = sum(1 for r in results if r['status'] == 'REVIEW')
            failed = sum(1 for r in results if r['status'] == 'FAIL')
            errors = sum(1 for r in results if r['status'] in ['ERROR', 'WARNING'])

            f.write(f"Total Classifications: {total}\n")
            f.write(f"PASS (≥70% confidence): {passed} ({passed/total*100:.1f}%)\n")
            f.write(f"REVIEW (40-69% confidence): {review} ({review/total*100:.1f}%)\n")
            f.write(f"FAIL (<40% confidence): {failed} ({failed/total*100:.1f}%)\n")
            f.write(f"ERRORS/WARNINGS: {errors}\n\n")

            f.write("=" * 80 + "\n")
            f.write("DETAILED RESULTS\n")
            f.write("=" * 80 + "\n\n")

            # Group by status
            for status in ['FAIL', 'REVIEW', 'ERROR', 'WARNING']:
                status_results = [r for r in results if r['status'] == status]
                if status_results:
                    f.write(f"\n{'='*80}\n")
                    f.write(f"{status} - {len(status_results)} items\n")
                    f.write(f"{'='*80}\n\n")

                    for r in status_results:
                        f.write(f"File: {r['uuid']}, Page: {r['page']}\n")
                        f.write(f"Assigned: {r.get('assigned_type', 'N/A')}\n")
                        f.write(f"Confidence: {r.get('confidence', 0):.1f}%\n")

                        if 'indicators' in r:
                            f.write(f"Matched Indicators: {', '.join(r['indicators'])}\n")

                        if 'alternatives' in r and r['alternatives']:
                            f.write("Better Alternatives:\n")
                            for alt in r['alternatives']:
                                f.write(f"  - {alt['type']}: {alt['confidence']:.1f}%\n")

                        if 'message' in r:
                            f.write(f"Message: {r['message']}\n")

                        f.write("\n" + "-" * 80 + "\n\n")

    def generate_csv_report(self, results: List[Dict], output_path: str):
        """Generate CSV report for easy review"""
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['UUID', 'Page', 'Status', 'Assigned Type', 'Confidence',
                         'Alternative 1', 'Alt1 Confidence', 'Alternative 2', 'Alt2 Confidence']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for r in results:
                row = {
                    'UUID': r['uuid'],
                    'Page': r['page'],
                    'Status': r['status'],
                    'Assigned Type': r.get('assigned_type', ''),
                    'Confidence': f"{r.get('confidence', 0):.1f}%"
                }

                if 'alternatives' in r and r['alternatives']:
                    if len(r['alternatives']) > 0:
                        row['Alternative 1'] = r['alternatives'][0]['type']
                        row['Alt1 Confidence'] = f"{r['alternatives'][0]['confidence']:.1f}%"
                    if len(r['alternatives']) > 1:
                        row['Alternative 2'] = r['alternatives'][1]['type']
                        row['Alt2 Confidence'] = f"{r['alternatives'][1]['confidence']:.1f}%"

                writer.writerow(row)


if __name__ == "__main__":
    print("Running QA validation for dataset...")

    # Validate dataset
    qa_dataset = DocumentClassificationQA(
        dataset_path="dataset",
        csv_path="main_data_oct_2025 - template.csv"
    )

    results_dataset = qa_dataset.validate_all()
    qa_dataset.generate_report(results_dataset, "qa_report_dataset.txt")
    qa_dataset.generate_csv_report(results_dataset, "qa_report_dataset.csv")

    print("Dataset QA Report generated: qa_report_dataset.txt and qa_report_dataset.csv")

    # Validate dataset1
    print("\nRunning QA validation for dataset1...")
    qa_dataset1 = DocumentClassificationQA(
        dataset_path="dataset1",
        csv_path="main_data_oct_2025_dataset1.csv"
    )

    results_dataset1 = qa_dataset1.validate_all()
    qa_dataset1.generate_report(results_dataset1, "qa_report_dataset1.txt")
    qa_dataset1.generate_csv_report(results_dataset1, "qa_report_dataset1.csv")

    print("Dataset1 QA Report generated: qa_report_dataset1.txt and qa_report_dataset1.csv")
    print("\nQA validation complete!")
