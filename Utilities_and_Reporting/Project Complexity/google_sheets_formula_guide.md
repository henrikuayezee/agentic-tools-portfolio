# Google Sheets Formula Guide
## Project Complexity Scoring Template

This guide provides all the formulas you need to set up an automated Project Complexity Scoring spreadsheet in Google Sheets.

---

## Sheet Structure

### Column Layout (Suggested)

| Column | Field Name | Type |
|--------|------------|------|
| A | Project Name | Text Input |
| B | Client | Text Input |
| C | Date Assessed | Date Input |
| D | Assessed By | Text Input |
| E | Time per Task Score (1-5) | Number Input |
| F | Time per Task Weighted Score | **Formula** |
| G | Tool Complexity Score (1-5) | Number Input |
| H | Tool Complexity Weighted Score | **Formula** |
| I | Data Type Score (1-5) | Number Input |
| J | Data Type Weighted Score | **Formula** |
| K | Ontology Complexity Score (1-5) | Number Input |
| L | Ontology Complexity Weighted Score | **Formula** |
| M | Scene Quality Score (1-5) | Number Input |
| N | Scene Quality Weighted Score | **Formula** |
| O | **Total Weighted Score** | **Formula** |
| P | Time Override? | Dropdown (Y/N) |
| Q | Any Dimension = 5? | **Formula** |
| R | Domain Expertise Required? | Dropdown (Y/N) |
| S | Special QA Requirements? | Dropdown (Y/N) |
| T | **Base Tier** | **Formula** |
| U | **Adjusted Tier** | **Formula** |
| V | **Final Classification** | Manual/Review |
| W | Notes & Rationale | Text Input |

---

## Formulas for Row 2 (First Data Row)

### Weighted Score Calculations

**Column F - Time per Task Weighted Score (Row 2)**
```
=E2*0.40
```

**Column H - Tool Complexity Weighted Score (Row 2)**
```
=G2*0.20
```

**Column J - Data Type Weighted Score (Row 2)**
```
=I2*0.15
```

**Column L - Ontology Complexity Weighted Score (Row 2)**
```
=K2*0.15
```

**Column N - Scene Quality Weighted Score (Row 2)**
```
=M2*0.10
```

### Total Weighted Score

**Column O - Total Weighted Score (Row 2)**
```
=SUM(F2,H2,J2,L2,N2)
```

Or alternatively:
```
=(E2*0.40)+(G2*0.20)+(I2*0.15)+(K2*0.15)+(M2*0.10)
```

### Edge Case Detection

**Column Q - Any Dimension = 5? (Row 2)**
```
=IF(OR(E2=5,G2=5,I2=5,K2=5,M2=5),"Y","N")
```

### Base Tier Classification

**Column T - Base Tier (Row 2)**
```
=IF(O2<=2,"Easy",IF(O2<=3.5,"Mid","Hard"))
```

### Adjusted Tier (with Edge Cases)

**Column U - Adjusted Tier (Row 2)**
This formula applies the edge case rules:
```
=IF(
  AND(E2>=5,O2>=3.6),"Hard",
  IF(E2=5,"Hard",
    IF(Q2="Y",IF(E2>=4,"Hard","Mid"),
      IF(AND(P2="Y",E2>=4),"Hard",
        IF(AND(P2="Y",E2<=1),IF(T2="Hard","Mid",T2),
          IF(R2="Y",IF(T2="Easy","Mid",T2),
            IF(S2="Y",IF(O2+0.5<=2,"Easy",IF(O2+0.5<=3.5,"Mid","Hard")),
              T2
            )
          )
        )
      )
    )
  )
)
```

**Simplified Adjusted Tier (if the above is too complex):**
```
=IF(E2=5,"Hard",
  IF(Q2="Y","Mid",
    IF(R2="Y",IF(T2="Easy","Mid",T2),
      T2
    )
  )
)
```

---

## Setup Instructions

### Step 1: Create Headers (Row 1)
Copy these headers into Row 1:

```
Project Name | Client | Date Assessed | Assessed By | Time Score | Time Weighted | Tool Score | Tool Weighted | Data Score | Data Weighted | Ontology Score | Ontology Weighted | Scene Score | Scene Weighted | Total Score | Time Override? | Any Dim=5? | Domain Expert? | Special QA? | Base Tier | Adjusted Tier | Final Class | Notes
```

### Step 2: Add Formulas to Row 2
- Add the weighted score formulas (columns F, H, J, L, N)
- Add the total score formula (column O)
- Add the edge case detection formula (column Q)
- Add the base tier formula (column T)
- Add the adjusted tier formula (column U)

### Step 3: Set Up Data Validation
Create dropdown lists for:

**Columns E, G, I, K, M (Score columns):**
- Data > Data validation
- Criteria: List of items: `1,2,3,4,5`

**Columns P, R, S (Yes/No columns):**
- Data > Data validation
- Criteria: List of items: `Y,N`

**Column V (Final Classification):**
- Data > Data validation
- Criteria: List of items: `Easy,Mid,Hard`

### Step 4: Copy Formulas Down
- Select Row 2
- Copy the formulas down to as many rows as you need (drag the fill handle or copy-paste)

### Step 5: Add Conditional Formatting (Optional)

**Highlight Final Classification:**
1. Select column V (Final Classification)
2. Format > Conditional formatting
3. Format rules:
   - **Easy**: Custom formula = `=$V2="Easy"` → Light Green background
   - **Mid**: Custom formula = `=$V2="Mid"` → Light Orange background
   - **Hard**: Custom formula = `=$V2="Hard"` → Light Red background

**Highlight Edge Cases:**
1. Select column Q (Any Dim=5?)
2. Format > Conditional formatting
3. Format rule: **Text contains** `Y` → Yellow background

---

## Quick Reference: Scoring Criteria

### Time per Task Score
| Score | Criteria |
|-------|----------|
| 1 | < 30 seconds per task |
| 2 | 30 sec - 2 minutes |
| 3 | 2 - 5 minutes |
| 4 | 5 - 15 minutes |
| 5 | > 15 minutes per task |

### Tool Complexity Score
| Score | Tool Type |
|-------|-----------|
| 1 | Classification, tagging |
| 2 | Bounding boxes, lines |
| 3 | Polygons, polylines |
| 4 | Cuboids, keypoints, semantic segmentation |
| 5 | 3D point clouds, sensor fusion |

### Data Type Score
| Score | Data Type |
|-------|-----------|
| 1 | High-quality single images |
| 2 | Standard images, simple video clips |
| 3 | Video sequences, image series |
| 4 | Poor quality images, LiDAR, multi-sensor |
| 5 | Sensor fusion, medical imaging, satellite |

### Ontology Complexity Score
| Score | Characteristics |
|-------|----------------|
| 1 | 1-5 classes, 0-1 attributes |
| 2 | 6-15 classes, 2-3 attributes |
| 3 | 16-30 classes, 4-6 attributes |
| 4 | 31-50 classes, 7-10 attributes/conditional |
| 5 | 50+ classes, >10 attributes |

### Scene Quality Score
| Score | Characteristics |
|-------|----------------|
| 1 | Clean, isolated (0-1 objects) |
| 2 | Minimal clutter, 2-3 objects |
| 3 | Moderate density, 4-10 objects |
| 4 | Dense scenes, 10-30 objects |
| 5 | Extreme density (30+ objects) |

---

## Classification Thresholds

| Total Weighted Score | Complexity Tier |
|---------------------|-----------------|
| 1.0 - 2.0 | Easy |
| 2.1 - 3.5 | Mid |
| 3.6 - 5.0 | Hard |

---

## Example Usage

### Example Project Entry:

| Field | Value |
|-------|-------|
| Project Name | Vehicle Detection Q1 2026 |
| Client | AutoDrive Inc |
| Date Assessed | 2026-01-26 |
| Assessed By | Jane Smith |
| Time Score | 3 (3 min per task) |
| Tool Score | 2 (Bounding boxes) |
| Data Score | 2 (Standard images) |
| Ontology Score | 2 (8 vehicle types) |
| Scene Score | 3 (Moderate density) |
| **Total Score** | **2.4** (Auto-calculated) |
| Time Override? | N |
| Any Dim=5? | **N** (Auto-detected) |
| Domain Expert? | N |
| Special QA? | N |
| **Base Tier** | **Mid** (Auto-classified) |
| **Adjusted Tier** | **Mid** (Auto-adjusted) |
| Final Class | Mid (Review & confirm) |

---

## Tips for Use

1. **Always fill in the Score columns (E, G, I, K, M)** - The formulas will auto-calculate everything else
2. **Check the edge case columns** - They help ensure accurate classification
3. **Review Adjusted Tier vs Base Tier** - If they differ, document why in Notes
4. **Use Final Classification for manual override** - If you disagree with auto-classification, document reasoning
5. **Keep Notes detailed** - This helps with consistency and future reference

---

## Troubleshooting

**Problem: Formulas showing #REF! error**
- Solution: Check that you're referencing the correct row numbers

**Problem: Total Score seems wrong**
- Solution: Verify all weighted score formulas are correct and using right weights

**Problem: Classification doesn't match expectations**
- Solution: Review edge case rules and adjust Final Classification manually if needed
