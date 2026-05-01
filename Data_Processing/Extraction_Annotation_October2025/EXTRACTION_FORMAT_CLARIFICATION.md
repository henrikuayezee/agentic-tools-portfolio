# Extraction Format Clarification

## ✅ CORRECT FORMAT

When extracting data from documents:

### If Data Exists:
```json
{
    "purchaseOrderNumber": "PO-12345",
    "purchaseOrderDate": "2025-10-16 00:00:00"
}
```

### If Data Does NOT Exist:
```json
{
    "purchaseOrderNumber": str,
    "purchaseOrderDate": str
}
```

### Mixed Example (Some Data, Some Missing):
```json
{
    "pedimentoNumber": "25 47 3426 5002453",
    "operationType": "EXP",
    "modeOfTransport": int,
    "oceanTransport": {
        "idNumbers": ["621-02394221", "YMX00102384"],
        "sealNumbers": list[str],
        "containerNumbers": list[str]
    }
}
```

## ❌ INCORRECT FORMAT (What Was Done Before)

### DO NOT replace missing data with:
- `null` ❌
- `""` (empty string) ❌
- `[]` (empty array) ❌
- `0` (zero) ❌
- `{}` (empty object) ❌

### These are WRONG:
```json
{
    "purchaseOrderNumber": null,     // ❌ Should be: str
    "purchaseOrderDate": "",         // ❌ Should be: str
    "items": [],                     // ❌ Should be: list[str] or full structure
    "totalValue": {
        "amount": null,              // ❌ Should be: str
        "currency": ""               // ❌ Should be: str
    }
}
```

## 📊 Current Status

### Completed Files: 35 (in output/completed/)
- These files were extracted with incorrect format (using null, "", [])
- Will remain as-is for now
- Future extraction will use correct format

### Remaining Files: 115
- **40 Purchase Orders**
- **25 Packing Lists**
- **25 Bills of Lading**
- **25 Commercial Invoices**

## 🎯 Going Forward

All remaining 115 files will be extracted with:
1. **Actual data filled** where document contains the information
2. **Type annotations preserved** (`str`, `int`, `bool`, `list[str]`, `dict[str, str | list]`) where data is missing

---

**Date:** October 16, 2025
**Status:** Format clarified, ready to continue with correct extraction
