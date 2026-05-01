# Project Complexity Scoring - Quick Reference Card

## Score: 1 (< 30 seconds per task)
**Examples:** Simple image classification, basic yes/no tagging
- **Tool:** Classification buttons
- **Data:** Clear, high-quality images
- **Ontology:** 1-5 simple classes, 0-1 attributes
- **Scene:** 0-1 objects (Empty/Single), isolated

---

## Score: 2 (30 sec - 2 minutes)
**Examples:** Single bounding box, simple object detection
- **Tool:** Bounding boxes, basic lines
- **Data:** Standard quality images/video
- **Ontology:** 6-15 classes, 2-3 attributes
- **Scene:** Minimal clutter, 2-3 objects

---

## Score: 3 (2 - 5 minutes)
**Examples:** Multiple objects with attributes, moderate polygons
- **Tool:** Polygons, polylines, multiple boxes
- **Data:** Video sequences, image series
- **Ontology:** 16-30 classes, 4-6 attributes
- **Scene:** 4-10 objects, some occlusion

---

## Score: 4 (5 - 15 minutes)
**Examples:** Dense scenes, complex polygons, basic 3D
- **Tool:** Cuboids, keypoints, semantic segmentation
- **Data:** LiDAR, poor quality images, multi-sensor
- **Ontology:** 31-50 classes, 7-10 attributes or conditional logic
- **Scene:** 10-30 objects, frequent occlusions

---

## Score: 5 (> 15 minutes per task)
**Examples:** Medical imaging, complex 3D point clouds, dense segmentation
- **Tool:** 3D point clouds, sensor fusion, pixel-wise annotation
- **Data:** Medical imaging, satellite imagery, sensor fusion
- **Ontology:** 50+ classes, >10 attributes, deep hierarchy
- **Scene:** 30+ objects, extreme density, severe quality issues

---

## Weights Reference
- **Time per Task:** 40%
- **Tool Complexity:** 20%
- **Data Type:** 15%
- **Ontology Complexity:** 15%
- **Scene Quality:** 10%

## Classification Thresholds
- **Easy:** 1.0 - 2.0
- **Mid:** 2.1 - 3.5
- **Hard:** 3.6 - 5.0

## Edge Case Quick Rules
- ⚠️ Time > 20 min = Likely Hard
- ⚠️ Time < 1 min = Cannot be Hard
- ⚠️ Any dimension = 5 = Minimum Mid
- ⚠️ Domain expertise required = Minimum Mid
