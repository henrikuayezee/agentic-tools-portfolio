# QA Report - Classification Validation
**Date:** October 4, 2025
**Dataset:** main_data_classification.csv
**Total Rows:** 3,193
**Unique Files:** 1,198

---

## Executive Summary

The classification QA process identified **1 critical issue** and **2 areas requiring attention**:

1. ✅ **CRITICAL:** 482 rows (15.1%) use "Bill of Lading" instead of the correct "Bill of Lading / Waybills"
2. ⚠️ **WARNING:** 287 files (24%) entirely classified as "Other" - needs manual review
3. ℹ️ **INFO:** 110 files contain multiple documents - appears reasonable based on spot checks

---

## Detailed Findings

### 1. File Type Validation

**Status:** ❌ FAILED

**Issue:** 482 rows use incorrect file type name "Bill of Lading" instead of "Bill of Lading / Waybills"

**Files Affected:**
- 02ad5efb-de05-41bb-a125-a09ca125efb2
- 02af9290-4237-46ce-8fe0-9437f8e09c1e
- 03f4f5c2-2b54-4197-aabf-f76bd53151cd
- ... and 479 more files

**Recommendation:** Automated fix required - replace "Bill of Lading" with "Bill of Lading / Waybills" in File Type column

**Manual Verification:** Spot-checked file 02ad5efb-de05-41bb-a125-a09ca125efb2.pdf - confirmed it is indeed a Bill of Lading (rail/ground transportation). Classification is correct, only naming needs fixing.

---

### 2. File Type Distribution

| File Type | Count | Percentage |
|-----------|-------|------------|
| Other | 1,350 | 42.3% |
| Commercial Invoice | 955 | 29.9% |
| Bill of Lading* | 482 | 15.1% |
| Customs Document | 273 | 8.5% |
| Proforma Invoice | 44 | 1.4% |
| Packing List | 35 | 1.1% |
| Certificate of Origin | 32 | 1.0% |
| Labels | 9 | 0.3% |
| Purchase Order | 5 | 0.2% |
| Advice of Shipment | 3 | 0.1% |
| Bill of Lading / Waybills | 3 | 0.1% |
| Payment Receipts | 2 | 0.1% |

*Needs to be renamed to "Bill of Lading / Waybills"

**Analysis:**
- "Other" at 42.3% is high - suggests either:
  - Many files don't fit standard categories (expected in real-world data)
  - Potential misclassifications that need review
- After combining "Bill of Lading" variants: ~485 rows (15.2%) total
- Commercial Invoice is properly the second most common at 29.9%

---

### 3. Subtype Distribution

#### Bill of Lading / Waybills
| Subtype | Count |
|---------|-------|
| Ocean, Other country | 311 |
| Ground, Other country | 158 |
| Air, IATA | 10 |
| Air, Other | 5 |
| Ground, Mexico | 1 |

**Status:** ✅ All subtypes valid

#### Commercial Invoice
| Subtype | Count |
|---------|-------|
| Logistics | 339 |
| Other | 311 |
| Goods | 199 |
| Customs | 106 |

**Status:** ✅ All subtypes valid

#### Customs Document
| Subtype | Count |
|---------|-------|
| Mexican Pedimento | 257 |
| DODA | 16 |

**Status:** ⚠️ No "Simplified Mexican Pedimento" found - may be legitimate or missed classifications

#### Certificate of Origin
| Subtype | Count |
|---------|-------|
| Other | 21 |
| China | 9 |
| USMCA | 2 |

**Status:** ✅ Valid, but low count of USMCA certificates (expected more for US-Mexico-Canada trade)

---

### 4. Page Number Sequencing

**Status:** ✅ PASSED

All 1,198 files have sequential page numbering starting from 1.

---

### 5. Document Numbering

**Status:** ✅ PASSED

- **Files with single document:** 1,088 (90.8%)
- **Files with multiple documents:** 110 (9.2%)

**Top files by document count:**
- 7 files with 10 documents each (1 page per document)
- 17 files with 8+ documents
- Maximum: 10 documents in single file

**Analysis:** The multi-document files appear reasonable. These likely represent files containing multiple invoices, payment receipts, or similar bundled documents.

---

### 6. Files Classified as "Other"

**Status:** ⚠️ REQUIRES REVIEW

**Count:** 287 files (24% of total files) entirely classified as "Other"

**Sample files for manual review:**
1. e1d87e2d-8f08-46c2-8c7d-7ed11049eedb
2. 3ce5c4a5-03c2-496e-a9d0-eae51be94113
3. 7d0b976a-e96b-42c1-b62e-ddd30d7c9327
4. 7c9826e5-2417-464b-a16c-eadeb55f697c
5. a6b3540f-fcaf-4e1a-acc6-c7f693fabbe1
6. adb4df2b-e9ab-46de-a20e-a57329bbd5aa
7. afe1c8f0-c830-456a-b2d2-528b57bb6c38
8. cfd33df6-f83b-4541-9a02-54361894fcea
9. 1e91ec82-55f5-418c-b56e-2046e2087ad0
10. d1bfed55-dc3f-414a-9c71-1ce8084ed8a5

**Recommendation:** Manual review of sample files to determine if:
- They are legitimately "Other" (environmental licenses, letters, etc.)
- They could be reclassified into existing categories
- Pattern exists (e.g., specific document types not in current taxonomy)

---

### 7. JSON Structure Validation

**Status:** ✅ PASSED

- All FileSubtype fields contain valid JSON
- Empty JSON ({}) found in 1,413 rows - expected for file types like "Other", "Proforma Invoice", etc.
- All subtypes match expected format for their file type

---

## Critical Issues Requiring Immediate Fix

### Issue #1: Incorrect File Type Name
**Severity:** Critical
**Count:** 482 rows
**Fix:** Replace "Bill of Lading" with "Bill of Lading / Waybills"
**Can be automated:** Yes

---

## Recommendations

### Immediate Actions
1. ✅ **Fix file type naming:** Automated replacement of "Bill of Lading" → "Bill of Lading / Waybills"

### Short-term Actions (Manual Review)
2. ⚠️ **Review "Other" classifications:** Sample and manually review 20-30 files classified as "Other" to identify:
   - Legitimate "Other" documents
   - Documents that should be reclassified
   - Missing document types in taxonomy

3. ⚠️ **Review Customs Documents:** Verify if "Simplified Mexican Pedimento" exists in dataset or if all were classified as standard "Mexican Pedimento"

### Long-term Actions
4. ℹ️ **Edge case review:** Spot-check files with 8+ documents to ensure document boundaries are correct
5. ℹ️ **Certificate of Origin review:** Low count of USMCA certificates - verify if this reflects actual data or potential misclassification

---

## Quality Metrics

| Metric | Result | Status |
|--------|--------|--------|
| Valid file type names | 84.9% | ❌ Needs fix |
| Valid JSON structure | 100% | ✅ |
| Sequential page numbers | 100% | ✅ |
| Subtype compliance | 100% | ✅ |
| Files requiring review | ~24% | ⚠️ |

**Overall Assessment:** Good quality with one systematic naming issue requiring automated fix, and moderate percentage of "Other" classifications requiring manual spot-checking.

---

## Next Steps

1. Run automated fix for "Bill of Lading" naming issue
2. Generate random sample of 20 "Other" files for manual review
3. Create updated classification file with corrections
4. Re-run QA validation to confirm fixes
