# Two-Pass Keypoint Matching Explained

The keypoint tool now uses **Two-Pass Matching** to give you deeper insights into annotation quality.

## What is Two-Pass Matching?

Instead of just saying "this keypoint is wrong," we now distinguish between THREE types of errors:

### Pass 1: Strict Matching (Exact Label)
Matches keypoints with **exact same label** (e.g., "Left Ankle" to "Left Ankle")

### Pass 2: Spatial Matching (Close Position)
For remaining unmatched keypoints, finds **any nearby keypoint** within 50 pixels

---

## New CSV Columns Explained

### Summary CSV (Per-Image)

**`exact_label_matches`**
- Number of keypoints with **correct label AND position**
- Example: Benchmark has "Left Ankle" at (100, 200), submission has "Left Ankle" at (105, 203)
- ✅ This is PERFECT - right label, close position

**`label_mismatches`**
- Number of keypoints with **wrong label but correct position**
- Example: Benchmark has "Left Ankle" at (100, 200), submission has "Right Ankle" at (105, 203)
- ⚠️ Annotator found the keypoint but used WRONG LABEL
- Common causes:
  - Confused left/right
  - Used wrong keypoint name
  - Mislabeled by mistake

**`missing_keypoints`**
- Number of keypoints **completely missing** (no keypoint nearby)
- Example: Benchmark has "Left Ankle" at (100, 200), submission has nothing within 50 pixels
- ❌ Annotator MISSED this keypoint entirely

**`extra_keypoints`**
- Number of keypoints **that shouldn't be there**
- Example: Submission has "Right Ankle" at (500, 600), but no benchmark keypoint within 50 pixels
- ❌ Annotator added a keypoint where there shouldn't be one
- Could be:
  - False positive detection
  - Duplicate keypoint
  - Hallucinated annotation

### Aggregate CSV (Per-Submission)

**`total_exact_label_matches`**
- Sum of exact matches across all images
- Higher = better accuracy

**`total_label_mismatches`**
- Sum of mislabeled keypoints across all images
- Higher = annotator has labeling issues

**`total_missing_keypoints`**
- Sum of missing keypoints across all images
- Higher = annotator is missing many keypoints

**`total_extra_keypoints`**
- Sum of extra keypoints across all images
- Higher = annotator is over-annotating

---

## Example Scenarios

### Scenario 1: Good Annotator
```
exact_label_matches: 280  ✅
label_mismatches: 5       ⚠️ (minor)
missing_keypoints: 10     ⚠️ (minor)
extra_keypoints: 2        ⚠️ (minor)
```
**Interpretation:** Excellent work! 280 perfect matches, very few errors.

---

### Scenario 2: Label Confusion
```
exact_label_matches: 150
label_mismatches: 80      ❌ HIGH!
missing_keypoints: 15
extra_keypoints: 5
```
**Interpretation:** Annotator is FINDING keypoints but using WRONG LABELS. Needs training on left/right distinction or keypoint names.

---

### Scenario 3: Incomplete Work
```
exact_label_matches: 120
label_mismatches: 10
missing_keypoints: 120    ❌ HIGH!
extra_keypoints: 5
```
**Interpretation:** Annotator is MISSING many keypoints. Either lazy, rushed, or needs better instructions about which keypoints to mark.

---

### Scenario 4: Over-Annotating
```
exact_label_matches: 200
label_mismatches: 15
missing_keypoints: 20
extra_keypoints: 100      ❌ HIGH!
```
**Interpretation:** Annotator is adding TOO MANY keypoints. Might be marking multiple people when they should only mark one, or marking occluded keypoints.

---

## How to Use This Information

### 1. **Identify Training Needs**
- **High label_mismatches** → Need training on keypoint names/left-right
- **High missing_keypoints** → Need training on completeness
- **High extra_keypoints** → Need training on when NOT to annotate

### 2. **Quality Control**
- Set thresholds:
  - `label_mismatches > 20` → Flag for review
  - `missing_keypoints > 30` → Flag as incomplete
  - `extra_keypoints > 10` → Flag as over-annotated

### 3. **Compare Annotators**
```
Annotator A:
  exact: 250, mislabeled: 5, missing: 10, extra: 3
  → EXCELLENT

Annotator B:
  exact: 180, mislabeled: 40, missing: 25, extra: 15
  → NEEDS IMPROVEMENT (label confusion)

Annotator C:
  exact: 120, mislabeled: 10, missing: 100, extra: 5
  → NEEDS IMPROVEMENT (incomplete)
```

---

## Technical Details

### Distance Threshold
- Default: **50 pixels**
- Adjustable in code: `distance_threshold` parameter in `two_pass_keypoint_matching()`
- Consider image resolution when setting:
  - High-res images (4K): Maybe 100 pixels
  - Low-res images (720p): Maybe 30 pixels

### Matching Priority
1. **Exact label match** always takes priority
2. **Spatial matching** only for remaining unmatched keypoints
3. Each keypoint can only match ONCE

### What Counts as "Close Enough"?
- Euclidean distance: `sqrt((x1-x2)² + (y1-y2)²)`
- Example: (100, 200) to (120, 210) = distance of 22.4 pixels → MATCH
- Example: (100, 200) to (160, 250) = distance of 78.1 pixels → NO MATCH (> 50)

---

## Limitations

1. **Spatial threshold is fixed**
   - Doesn't account for instance size
   - Small people vs large people use same threshold
   - Future: Could use scale-adaptive threshold

2. **No partial credit**
   - Mislabeled keypoint gets 0 credit in main metrics
   - Only shown in separate column

3. **Greedy matching**
   - First match wins, might not be globally optimal
   - Usually good enough in practice

---

## Questions?

If you want to adjust the distance threshold or matching behavior, let me know!
