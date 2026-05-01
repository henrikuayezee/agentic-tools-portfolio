# Unified CVAT Benchmark Tool - Development Plan

## Project Overview

Creating a unified application that consolidates 5 separate CVAT benchmark tools into one cohesive interface with modular architecture.

## Current Status: Phase 1 Complete ✅

### What We've Built

#### 1. Core Architecture ✅
- **`core/base_evaluator.py`** - Abstract base class for all evaluators
  - Common evaluation workflow
  - Suffix-based image matching
  - Progress callback support
  - Extensible design pattern

- **`core/annotation_types.py`** - Central registry for all annotation types
  - Configuration for each type
  - Threshold settings
  - Metrics definitions
  - Use cases documentation
  - Dynamic evaluator registration

- **`core/report_generator.py`** - Unified CSV report generation
  - Summary reports (per-image detail)
  - Aggregate reports (per-submission summary)
  - Type-aware formatting
  - Consistent structure across all types

- **`core/utils.py`** - Shared utility functions
  - Suffix matching logic
  - Path validation
  - Image name cleaning
  - Metric formatting
  - File counting utilities

#### 2. Project Structure ✅
```
unified_app/
├── core/                      ✅ Complete
│   ├── __init__.py
│   ├── base_evaluator.py
│   ├── annotation_types.py
│   ├── report_generator.py
│   └── utils.py
├── evaluators/                📦 Ready for migration
│   └── __init__.py
├── gui/                       📋 Next phase
├── requirements.txt           ✅ Complete
└── README.md                  ✅ Complete
```

---

## Phase 2: Evaluator Migration 🔨

### Next Steps

#### Step 1: Create Polyline Evaluator (Simplest - Good Starting Point)

**Why Polyline first?**
- Cleanest code structure
- Single XML input format
- No complex preprocessing
- Good reference for others

**Tasks:**
1. Create `evaluators/polyline_evaluator.py`
2. Import existing logic from `../Polyline/cvat_polyline_benchmark.py`
3. Wrap in `BaseEvaluator` structure
4. Implement abstract methods:
   - `parse_benchmark()`
   - `parse_submission()`
   - `evaluate_image()`
   - `get_default_threshold()`
   - `get_threshold_range()`
5. Register in annotation_types.py
6. Test standalone

**Code Template:**
```python
from core.base_evaluator import BaseEvaluator
from pathlib import Path

class PolylineEvaluator(BaseEvaluator):
    """Evaluator for polyline annotations."""

    def __init__(self, benchmark_path: str, submissions_folder: str):
        super().__init__(benchmark_path, submissions_folder)
        # Import existing Polyline classes
        # from ..Polyline.cvat_polyline_benchmark import CVATPolylineParser, PolylineMatcher

    def parse_benchmark(self):
        # Use existing CVATPolylineParser
        pass

    def parse_submission(self, submission_path: Path):
        # Use existing CVATPolylineParser
        pass

    def evaluate_image(self, image_name, gt_data, pred_data, threshold):
        # Use existing PolylineMatcher
        pass

    def get_default_threshold(self):
        return 50.0

    def get_threshold_range(self):
        return (10.0, 200.0, 50.0)
```

#### Step 2: Create Bounding Box Evaluator

Similar process to Polyline, but includes:
- Class-based grouping
- IoU calculations
- mAP metric

#### Step 3: Create Keypoint Evaluator

Includes:
- Skeleton parsing
- OKS calculation
- Two-pass matching
- Per-keypoint errors

#### Step 4: Create Polygon Evaluator

Includes:
- Polygon to mask conversion
- IoU calculation
- Boundary F1 score

#### Step 5: Create Segmentation Evaluator

**Most complex:**
- PNG mask loading
- Labelmap parsing
- Per-class IoU
- Dice coefficient

---

## Phase 3: GUI Development 🖥️

### Design: Single Window with Type Selector

```
┌───────────────────────────────────────────────────┐
│  CVAT Benchmark Tool - Universal Evaluator        │
├───────────────────────────────────────────────────┤
│                                                    │
│  Annotation Type: [Dropdown ▼]                    │
│   • Segmentation (Pixel Masks)                    │
│   • Bounding Box (Rectangles)                     │
│   • Polygon (Shapes)                              │
│   • Keypoint (Pose/Skeleton)                      │
│   • Polyline (Lines/Paths)                        │
│                                                    │
│  ┌─ File Selection ──────────────────────┐        │
│  │ Benchmark:    [            ] [Browse] │        │
│  │ Submissions:  [            ] [Browse] │        │
│  │ Output:       [            ] [Browse] │        │
│  └──────────────────────────────────────────┘        │
│                                                    │
│  ┌─ Settings ────────────────────────────┐        │
│  │ [Dynamic - changes based on type]     │        │
│  │                                        │        │
│  │ Polyline:   Distance: [50px] ──────   │        │
│  │ BBox:       IoU: [0.5] ────────────   │        │
│  │ Keypoint:   OKS: [0.5] ────────────   │        │
│  └──────────────────────────────────────────┘        │
│                                                    │
│  [          Run Evaluation          ] 🚀          │
│                                                    │
│  Progress: [████████░░░░] 75%                     │
│  Status: Processing annotator_1/image_5.jpg       │
│                                                    │
│  ┌─ Log ────────────────────────────────┐        │
│  │ Starting evaluation...                │        │
│  │ Loaded 100 benchmark images           │        │
│  │ Found 5 submission folders             │        │
│  │ ...                                    │        │
│  └──────────────────────────────────────────┘        │
└───────────────────────────────────────────────────┘
```

### GUI Components

#### File: `gui/main_window.py`
- Main window layout
- Type selector dropdown
- File browser dialogs
- Run button and event handling

#### File: `gui/settings_panels.py`
- Dynamic settings panel
- Rebuilds based on selected type
- Threshold sliders
- Type-specific options

#### File: `gui/progress_display.py`
- Progress bar
- Status label
- Log window with scrolling

---

## Phase 4: Integration & Testing 🧪

### Testing Plan

#### 1. Unit Tests
- Test each evaluator independently
- Verify metrics calculations
- Check edge cases

#### 2. Integration Tests
- Test GUI with each evaluator
- Verify CSV output format
- Test progress callbacks

#### 3. User Acceptance Testing
- Run on real datasets
- Compare output with individual tools
- Verify results match

### Test Data
Use existing benchmark/submission folders from individual tools:
- `Polyline/Benchmark` + `Polyline/Submissions`
- `Bounding Box/Benchmark` + `Bounding Box/submission`
- etc.

---

## Phase 5: Documentation 📚

### Documentation Plan

#### 1. User Guide
- Installation instructions
- Quick start guide
- Detailed usage for each type
- Troubleshooting

#### 2. Developer Guide
- Architecture overview
- How to add new annotation types
- API reference
- Code examples

#### 3. Migration Guide
- Differences from individual tools
- Migration checklist
- Backward compatibility notes

---

## Timeline Estimate

| Phase | Tasks | Estimated Time |
|-------|-------|----------------|
| **Phase 1: Foundation** ✅ | Core architecture | **COMPLETE** |
| **Phase 2: Evaluators** | Migrate 5 evaluators | 3-5 days |
| **Phase 3: GUI** | Build unified interface | 2-3 days |
| **Phase 4: Testing** | Integration & QA | 1-2 days |
| **Phase 5: Documentation** | User & dev docs | 1-2 days |
| **Total** | | **7-12 days** |

---

## Key Design Decisions

### 1. Inheritance over Composition
- **Decision:** Use abstract base class (BaseEvaluator)
- **Rationale:** Enforces consistent interface, easier to understand
- **Trade-off:** Less flexible than composition, but more structured

### 2. Central Registry Pattern
- **Decision:** Centralized ANNOTATION_TYPES dictionary
- **Rationale:** Single source of truth, easy to add new types
- **Trade-off:** All types must be registered, but promotes consistency

### 3. Keep Original Tools
- **Decision:** Don't delete individual tool files
- **Rationale:** Import and reuse existing logic, maintain backward compatibility
- **Trade-off:** More files, but zero risk of breaking existing workflows

### 4. Two-CSV Output Format
- **Decision:** Generate both summary and aggregate reports
- **Rationale:** Different analysis needs require different formats
- **Trade-off:** More files, but better usability

---

## Benefits of Unified Approach

### For Users 👥
1. **Single tool to learn** - consistent across all types
2. **Faster workflow** - no app switching
3. **Consistent output** - same CSV format
4. **Better UX** - polished, professional interface

### For Developers 🔧
1. **Code reuse** - shared utilities
2. **Single codebase** - easier maintenance
3. **Consistent testing** - one test suite
4. **Better documentation** - centralized docs

### For Future 🚀
1. **Easy extensibility** - add new types quickly
2. **Plugin system possible** - modular design
3. **API mode ready** - can add CLI/web interface
4. **Cross-type features** - compare different annotation types

---

## Next Immediate Actions

### Priority 1: Complete Evaluator Migration
- [ ] Create `polyline_evaluator.py` (start here!)
- [ ] Create `bbox_evaluator.py`
- [ ] Create `keypoint_evaluator.py`
- [ ] Create `polygon_evaluator.py`
- [ ] Create `segmentation_evaluator.py`

### Priority 2: Build GUI
- [ ] Create `gui/main_window.py`
- [ ] Create `gui/settings_panels.py`
- [ ] Create `unified_benchmark_tool.py` (entry point)

### Priority 3: Test & Polish
- [ ] Test each type with real data
- [ ] Fix bugs and edge cases
- [ ] Create user documentation

---

## Questions to Consider

1. **Should we support batch mode?** (Evaluate multiple types in one run)
2. **Do we need CLI interface?** (For automation/scripting)
3. **Should we add visualization?** (Charts, graphs in GUI)
4. **Do we need comparison mode?** (Compare two submissions directly)
5. **Should we support custom metrics?** (Plugin system for metrics)

---

## Success Criteria

The unified tool is ready when:
- ✅ All 5 evaluators migrated and working
- ✅ GUI functional for all types
- ✅ Output matches individual tools
- ✅ Documentation complete
- ✅ Tested on real datasets
- ✅ User feedback positive

---

## Contact & Collaboration

For questions about this development:
- Architecture decisions
- Implementation details
- Testing approach
- Timeline adjustments

---

**Status:** Phase 1 Complete - Ready for Phase 2
**Last Updated:** 2025-10-30
**Next Milestone:** Complete first evaluator (Polyline)
