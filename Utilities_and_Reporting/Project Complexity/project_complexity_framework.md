# Data Annotation Project Complexity Framework

## Purpose
This framework provides a systematic approach to grade data annotation projects as **Easy**, **Mid**, or **Hard** based on multiple complexity dimensions. It is designed for pre-project assessment after scoping is completed to ensure fair performance evaluation and appropriate resource allocation.

---

## Framework Overview

### Primary Principle
**Time per task** is the most predictive indicator of project complexity and serves as the primary anchor for classification. All other dimensions modulate or validate this core metric.

### Complexity Tiers
- **Easy**: Routine projects with straightforward requirements and quick completion times
- **Mid**: Moderate complexity requiring balanced skill and time investment
- **Hard**: Challenging projects demanding significant time, expertise, or cognitive load

---

## Scoring Dimensions

Each project is evaluated across the following dimensions. Each dimension receives a score (1-5 scale), and dimensions are weighted based on their impact on annotator performance.

### 1. **Time per Task** (Weight: 40%)
> **Primary predictor** - This dimension carries the highest weight as it most directly correlates with annotator performance and project difficulty.

| Score | Criteria | Examples |
|-------|----------|----------|
| 1 | < 30 seconds per task | Simple image classification, basic tagging |
| 2 | 30 sec - 2 minutes | Single bounding box, simple polygon |
| 3 | 2 - 5 minutes | Multiple objects, moderate precision polygons |
| 4 | 5 - 15 minutes | Dense scenes, complex polygons, basic 3D annotations |
| 5 | > 15 minutes per task | Highly detailed segmentation, complex 3D point cloud annotation, medical imaging |

**Measurement**: Use median time per task from scoping/pilot phase.

---

### 2. **Technical Tool Complexity** (Weight: 20%)
The annotation tools and techniques required.

| Score | Tool Type | Complexity Rationale |
|-------|-----------|---------------------|
| 1 | Classification, tagging | Click-based, minimal precision needed |
| 2 | Bounding boxes, lines | Simple geometric shapes, forgiving placement |
| 3 | Polygons, polylines | Vertex-level precision, multiple points |
| 4 | Cuboids, keypoints, semantic segmentation | 3D reasoning or anatomical precision required |
| 5 | 3D point clouds, sensor fusion, dense pixel-wise annotation | Advanced spatial reasoning, multiple data streams |

---

### 3. **Data Type & Dimensionality** (Weight: 15%)
The format and complexity of source data.

| Score | Data Type | Complexity Factors |
|-------|-----------|-------------------|
| 1 | High-quality single images | Clear visibility, good lighting, static |
| 2 | Standard images, simple video clips | Minor quality variations |
| 3 | Video sequences, image series | Temporal consistency required |
| 4 | Poor quality images, LiDAR, multi-sensor | Occlusions, noise, 3D visualization |
| 5 | Sensor fusion, medical imaging, satellite imagery | Specialized visualization, domain expertise needed |

---

### 4. **Ontology & Cognitive Complexity** (Weight: 15%)
The classification system and decision-making burden.

| Score | Characteristics | Examples |
|-------|----------------|----------|
| 1 | 1-5 classes, binary attributes (0-1 per class), clear definitions | "Dog" vs "Cat" |
| 2 | 6-15 classes, simple attributes (2-3 per class) | Vehicle types with 2-3 attributes |
| 3 | 16-30 classes, moderate attributes (4-6 per class), some ambiguity | Retail products with color/size/state/brand |
| 4 | 31-50 classes, complex attributes (7-10 per class or conditional logic), nested hierarchy | Detailed scene understanding, action recognition |
| 5 | 50+ classes, deep hierarchy, relationship annotations, >10 attributes, high ambiguity | Medical diagnosis categories, fine-grained species classification |

---

### 5. **Data Quality & Scene Complexity** (Weight: 10%)
Environmental factors affecting annotation difficulty.

| Score | Scene Characteristics | Complexity Factors |
|-------|----------------------|-------------------|
| 1 | Clean, isolated objects, optimal conditions | **0-1 objects** (Empty frame or single object), clear background |
| 2 | Minimal clutter, **2-3 objects** | Low occlusion, straightforward scenes |
| 3 | Moderate density, 4-10 objects per scene | Some overlap, varied lighting |
| 4 | Dense scenes, 10-30 objects, frequent occlusions | Crowded environments, partial visibility |
| 5 | Extreme density (30+ objects), severe quality issues | Heavy occlusion, motion blur, poor resolution, tiny objects |

---

## Complexity Tier Classification

### Calculation Method

1. **Score each dimension** (1-5 scale)
2. **Apply weights** to calculate weighted score:
   ```
   Total Score = (Time × 0.40) + (Tool × 0.20) + (Data Type × 0.15) + 
                 (Ontology × 0.15) + (Scene Quality × 0.10)
   ```
3. **Map to tier** using thresholds below

### Classification Thresholds

| Weighted Score | Complexity Tier | Typical Characteristics |
|----------------|-----------------|------------------------|
| 1.0 - 2.0 | **Easy** | Quick tasks, simple tools, clear guidelines, minimal ambiguity |
| 2.1 - 3.5 | **Mid** | Moderate time investment, balanced complexity across dimensions |
| 3.6 - 5.0 | **Hard** | Significant time per task, advanced tools, or specialized knowledge required |

---

## Edge Case Handling

Projects may exhibit unusual complexity profiles that don't fit standard patterns. Use these guidelines:

### Rule 1: Time Per Task Override
> **If median time per task is:**
> - **< 1 minute**: Cannot be classified as Hard (max: Mid)
> - **> 10 minutes**: Cannot be classified as Easy (min: Mid)
> - **> 20 minutes**: Strong indicator of Hard, regardless of other factors

### Rule 2: Critical Dimension Elevation
> **Automatic tier elevation if ANY dimension scores 5:**
> - Project cannot be classified as Easy (minimum: Mid)
> - Consider Hard classification if time per task also scores 4+

### Rule 3: Domain Expertise Gate
> **Specialized knowledge requirement:**
> - Medical, legal, scientific domains requiring expert annotators → minimum Mid, likely Hard
> - Add +1 to Ontology score if domain expertise is mandatory

### Rule 4: Quality Threshold Impact
> **QA requirements:**
> - Accuracy requirement ≥ 98% → consider elevating one tier
> - Multi-stage review process → add +0.5 to final weighted score
> - Consensus annotation (multiple annotators per task) → consider elevating one tier

### Rule 5: Dimensional Conflict Resolution
> **When dimensions give conflicting signals:**
> - If Time per Task indicates one tier, but 3+ other dimensions indicate different tier → use Time per Task tier but flag for review
> - If scores cluster at tier boundaries (e.g., 1.9, 2.1, 3.4, 3.6) → round up to provide buffer for annotators

---

## Project Scoring Worksheet

Use this template to evaluate new projects:

### Project Information
- **Project Name**: _________________
- **Client**: _________________
- **Date Assessed**: _________________
- **Assessed By**: _________________

### Dimension Scoring

| Dimension | Raw Score (1-5) | Weight | Weighted Score |
|-----------|----------------|--------|----------------|
| Time per Task | __ | 0.40 | __ |
| Technical Tool Complexity | __ | 0.20 | __ |
| Data Type & Dimensionality | __ | 0.15 | __ |
| Ontology & Cognitive Complexity | __ | 0.15 | __ |
| Data Quality & Scene Complexity | __ | 0.10 | __ |
| **TOTAL** | | | **____** |

### Edge Case Checks
- [ ] Time per task override applicable? (< 1 min or > 10 min)
- [ ] Any dimension scores 5?
- [ ] Domain expertise required?
- [ ] Special QA requirements (≥ 98% accuracy, multi-stage, consensus)?
- [ ] Dimensional conflict present?

### Classification
- **Base Tier** (from score): ___________
- **Adjusted Tier** (after edge cases): ___________
- **Final Classification**: ☐ Easy  ☐ Mid  ☐ Hard

### Notes & Rationale
```
[Document any special considerations, edge case applications, or factors 
that informed the final classification]
```

---

## Example Classifications

### Example 1: Basic Image Classification
- **Task**: Classify images as "Indoor" or "Outdoor"
- **Time per task**: 20 seconds (Score: 1)
- **Tool**: Simple classification (Score: 1)
- **Data**: High-quality images (Score: 1)
- **Ontology**: 2 classes (Score: 1)
- **Scene**: Clear scenes (Score: 1)
- **Weighted Score**: 1.0
- **Classification**: **Easy**

---

### Example 2: Vehicle Detection with Attributes
- **Task**: Draw bounding boxes around vehicles, tag type (car/truck/bus) and color
- **Time per task**: 3 minutes (Score: 3)
- **Tool**: Bounding boxes (Score: 2)
- **Data**: Standard traffic camera footage (Score: 2)
- **Ontology**: 3 vehicle types, 8 colors (Score: 2)
- **Scene**: 5-8 vehicles per frame, some occlusion (Score: 3)
- **Weighted Score**: (3×0.4) + (2×0.2) + (2×0.15) + (2×0.15) + (3×0.1) = 2.4
- **Classification**: **Mid**

---

### Example 3: Medical Image Segmentation
- **Task**: Segment tumor boundaries in MRI scans
- **Time per task**: 25 minutes (Score: 5)
- **Tool**: Precise pixel-wise segmentation (Score: 5)
- **Data**: Medical imaging (Score: 5)
- **Ontology**: 12 tissue types, requires medical knowledge (Score: 4)
- **Scene**: Complex anatomical structures (Score: 4)
- **Weighted Score**: (5×0.4) + (5×0.2) + (5×0.15) + (4×0.15) + (4×0.1) = 4.75
- **Edge Cases**: Domain expertise required, >20 min per task
- **Classification**: **Hard**

---

### Example 4: LiDAR 3D Bounding Box (Edge Case)
- **Task**: Place 3D cuboids around vehicles in LiDAR point clouds
- **Time per task**: 8 minutes (Score: 4)
- **Tool**: 3D cuboids (Score: 4)
- **Data**: LiDAR point clouds (Score: 4)
- **Ontology**: 5 vehicle classes (Score: 1)
- **Scene**: 3-5 vehicles, some occlusion (Score: 3)
- **Weighted Score**: (4×0.4) + (4×0.2) + (4×0.15) + (1×0.15) + (3×0.1) = 3.35
- **Edge Cases**: Multiple dimensions score 4, specialized 3D visualization skills
- **Classification**: **Mid** → Elevated to **Hard** (due to technical complexity and time threshold)

---

## Implementation Guidelines

### Using the Framework
1. **Complete scoping phase** with client to understand all requirements
2. **Run pilot annotations** (20-50 tasks) to establish baseline time per task
3. **Score all dimensions** using the worksheet
4. **Check edge cases** systematically
5. **Document rationale** for classification
6. **Review borderline cases** with team lead

### Best Practices
- **Calibrate regularly**: Update time estimates based on actual project data
- **Track accuracy**: Monitor if complexity tier correlates with annotator performance
- **Iterate**: Adjust weights and thresholds based on historical data
- **Be consistent**: Use the same evaluator for similar project types when possible
- **Document exceptions**: Create a log of edge cases for future reference

### Performance & Rewards Alignment
Use complexity tiers to:
- Set appropriate **performance expectations** (tasks/hour targets)
- Determine **fair compensation rates** (Easy/Mid/Hard pay scales)
- Assign **appropriate annotators** (junior vs. senior)
- Establish **realistic timelines** for project completion
- Create **fair performance reviews** (comparing within same complexity tier)

---

## Revision History
| Version | Date | Changes | Author |
|---------|------|---------|--------|
| 1.0 | 2026-01-26 | Initial framework creation | - |

---

## Next Steps

This framework is designed to be refined through actual use. Consider:

1. **Pilot testing**: Apply to 10-15 recent projects to validate scoring
2. **Calibration**: Adjust weights and thresholds based on real data
3. **Annotator feedback**: Gather input on whether classifications feel fair
4. **Performance correlation**: Track if complexity tier predicts annotator success rates
5. **Client communication**: Decide if/how to share complexity ratings with clients
