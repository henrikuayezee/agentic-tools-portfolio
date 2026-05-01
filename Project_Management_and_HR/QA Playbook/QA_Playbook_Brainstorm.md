# Aya Data - QA Playbook Brainstorm

## 1. Introduction to QA at Aya Data
* **The QA Mission:** As a QA Analyst, you are the final line of defense before data reaches our clients. Your goal is not just to "find mistakes," but to ensure we deliver high-quality datasets that power robust AI models.
* **The Golden Rule:** Objective evaluation over subjective opinion. Always tie feedback directly back to a specific page, rule, or example in the client guidelines.

## 2. Key QA Metrics: First Pass Yield (FPY)
Before diving into sampling, every QA must understand our core quality target: **First Pass Yield (FPY)**.
* **The FPY Goal:** After the *first* QA review of a batch/project, **90% of our annotators must achieve a QA score of 95% or higher.**
* **Why FPY Matters:** High FPY means the team understood the task the first time, minimizing bottleneck reworks. 
* **QA Action Plan for FPY:** 
  * If the FPY drops below 90% (e.g., many annotators are scoring 80%), **STOP**. Do not just keep rejecting tasks. This indicates a systemic issue: confusing guidelines, poor initial training, or ambiguous edge cases. 
  * The QA must immediately flag this to the Team Lead to halt production, conduct a swift root-cause analysis, and issue clarifications to the entire team.

## 3. The QA Lifecycle & Dynamic Sampling Strategy
Instead of a flat QA rate, we employ a dynamic, performance-based sampling strategy.

### Phase 1: The Calibration Phase (100% QA)
* **Duration:** Typically the first 3-5 days of a new project (or for any newly onboarded annotator).
* **Objective:** Establish a baseline understanding of the guidelines, catch recurring misunderstandings early, and hit our FPY target.
* **Action:** 100% of annotations are reviewed. Detailed, actionable feedback is provided to every annotator daily.

### Phase 2: Transition to Tiered Sampling
Once baseline quality (FPY) is established, we shift from 100% coverage to a targeted sampling approach based on annotator trust and accuracy scores.
* **Tier 1 (Gold/Trusted):** Consistently >95% accuracy. 
  * *Sampling Rate:* Reduced to 20-30%. These annotators have proven they understand the task.
* **Tier 2 (Silver/Developing):** 85-95% accuracy.
  * *Sampling Rate:* 50-70%. Still closely monitored, with feedback focused on pushing them to Tier 1.
* **Tier 3 (Bronze/Probationary):** <85% accuracy.
  * *Sampling Rate:* Remains at 100%. If an annotator stays in this tier after a defined period (e.g., 3 days), they are removed from the project or put through retraining.

### Phase 3: Targeted (Risk-Based) Sampling
Even for trusted annotators, QA shouldn't be entirely random. QAs will prioritize:
* **Edge Cases:** Specific classes or scenarios known to be difficult (e.g., highly occluded objects or ambiguous text).
* **Speed Outliers:** Annotators working suspiciously fast or extremely slow for the batch size. 

## 4. Reworks and Client Rejection Thresholds
A single rejected asset from a client does not mean we rework the entire batch. Reworks are resource-intensive and must be data-driven.

* **Understanding the AQL (Acceptable Quality Level):** Every project has a predefined SLA/Accuracy target (e.g., 96%).
* **The Rework Decision Matrix:**
  * **Threshold Breached:** We only initiate a rework if a client's sample rejection rate approaches or breaches the agreed-upon threshold (e.g., they reject 5% of a batch when the maximum acceptable is 4%).
  * **Systemic Error Discovery:** If a single rejection highlights a fatal misunderstanding of the guidelines that applies to the entire dataset (e.g., annotating shadows when the client explicitly asked not to), a targeted rework is triggered solely for that issue.
* **The Rework Workflow:**
  1. **Halt & Align:** Pause production/QA. Confirm the guideline clarification with the PM/Client.
  2. **Isolate:** Identify exactly which assets are affected. Only rework those, rather than everything.
  3. **Communicate:** Alert the annotation team immediately about the updated guideline.

## 5. Error Categorization & The Feedback Loop
How QAs should evaluate and score errors to keep annotators motivated and improving:
* **Critical Errors:** Completely invalidates the asset (e.g., wrong label on the primary object, missing a mandatory object). Heavily penalizes the annotator's quality score.
* **Non-Critical Errors:** Minor bounding box tightness issues, slight typos. Addressed, but less penalizing.
* **Constructive Feedback is Mandatory:** "This is wrong" is unacceptable feedback. "The bounding box is too loose on the left side, please refer to page 5 of the guidelines for the required tightness" is how Aya Data QAs communicate.

## 6. Escalation & Edge Case Management
* **"When in doubt, flag it out."** New QAs shouldn't guess. If the guideline doesn't cover a scenario, escalate it to the Team Lead or PM to get formal client clarification. Don't invent rules.
* **Dispute Resolution:** Sometimes an annotator will disagree with a QA's rejection. A clear process for a third-party review (by a Team Lead) must be in place to ensure fairness.

## 7. Daily Habits of a Highly Effective QA
* **Morning Briefing:** Check for any guideline updates overnight. Read the PM's notes.
* **Pacing vs. Perfection:** Find the right balance between reviewing enough assets to unblock the pipeline and reviewing them accurately to catch all errors.
* **Trend Spotting:** Proactively notice if *multiple* annotators are making the exact same mistake. Tell the Team Lead immediately so they can broadcast a clarification.
