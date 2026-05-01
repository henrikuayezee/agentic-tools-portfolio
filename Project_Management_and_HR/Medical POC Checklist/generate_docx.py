"""
Tool: Medical POC Checklist
Category: Project Management and HR
Description: A component of the Medical POC Checklist tool.
"""

import sys
import subprocess
import os
import re

try:
    from docx import Document
    from docx.shared import Pt
except ImportError:
    print("Installing python-docx...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document
    from docx.shared import Pt

doc = Document()
for style in doc.styles:
    if style.name == 'Normal':
        style.font.name = 'Arial'
        style.font.size = Pt(11)

doc.add_heading('Medical Data Annotation Operations Checklist', 0)

checklist_text = """
### Pre-Sales & Feasibility Validation
**Objective:** Validate that the client’s request aligns with technical capabilities, clinical reality, and operational constraints before committing resources.

[ ] Confirm medical data format compatibility (DICOM, NIfTI, etc.) and volumetric dimensions via a sample data drop.
- **Owner:** Tech Lead
- **Evidence required:** Parsed sample files loaded successfully into staging environment without data loss or corruption.
- **Deadline:** T-minus 21 days to project launch
- **Go/No-Go criteria:** Files load completely, render correctly in 3D/2D views, and metadata is intact without manual intervention.

[ ] Identify embedded medical authority for clinical edge-case resolution.
- **Owner:** Project Lead
- **Evidence required:** Signed agreement or formal Slack/email confirmation from a designated Clinical Lead outlining their availability SLA.
- **Deadline:** T-minus 14 days to project launch
- **Go/No-Go criteria:** A named medical professional is officially assigned and has confirmed their SLA for answering clinical queries.

### Executive Alignment & Governance
**Objective:** Establish definitive single points of accountability and lock in structural decision-making frameworks.

[ ] Institute the "Single Point of Accountability" (SPOA) enforcement mechanism for the project.
- **Owner:** Project Manager
- **Evidence required:** Documented RACI matrix with exactly one "Accountable" person per major project phase.
- **Deadline:** T-minus 14 days to project launch
- **Go/No-Go criteria:** RACI is signed off by all stakeholders with zero shared accountability cells.

[ ] Define commercial and operational guardrails differentiating POC from Production.
- **Owner:** Operations Director
- **Evidence required:** Completed Medical POC vs Production Risk Differentiation Table signed by the client.
- **Deadline:** T-minus 10 days to project launch
- **Go/No-Go criteria:** Client explicitly acknowledges POC throughput and accuracy expectations differ from scaled production.

### Clinical Scope Definition & Definition of Done
**Objective:** Remove all ambiguous segmentation, bounding box, or classification logic by formalizing exact start/stop parameters.

[ ] Draft and lock the anatomical or pathological segmentation instruction set.
- **Owner:** Clinical Lead
- **Evidence required:** Comprehensive instruction document with visual "do" and "do not" examples for every edge case.
- **Deadline:** T-minus 10 days to project launch
- **Go/No-Go criteria:** Zero ambiguous terms (e.g., "annotate the lesion" replaced with "segment boundary at defined Hounsfield Unit threshold").

[ ] Finalize the Definition of Done (DoD) Validation Matrix with the client.
- **Owner:** QA Lead
- **Evidence required:** Complete DoD matrix defining exact pixel-level tolerances, inclusion/exclusion rules, and metadata tagging accuracy.
- **Deadline:** T-minus 7 days to project launch
- **Go/No-Go criteria:** Client signature on the exact metrics that constitute a 100% acceptable annotation.

### Tooling & Technical Readiness Validation
**Objective:** Stress test out-of-the-box and custom annotation platforms against realistic volumetric and hardware constraints.

[ ] Execute the Environment Readiness Stress Test across all annotator workstations.
- **Owner:** Tech Lead
- **Evidence required:** Completed environment checklist proving stable RAM/GPU utilization and internet bandwidth during max-load rendering.
- **Deadline:** T-minus 7 days to project launch
- **Go/No-Go criteria:** No application crashes, freezing >2 seconds, or rendering artifacts when loading the largest possible DICOM series.

[ ] Conduct Tool Failure Contingency drill.
- **Owner:** Tech Lead
- **Evidence required:** Execution of the Tool Failure Contingency Decision Tree during a simulated platform outage.
- **Deadline:** T-minus 5 days to project launch
- **Go/No-Go criteria:** Team successfully transitions to backup workflows or halts production seamlessly according to protocol within 15 minutes.

### Data Access & Security Verification
**Objective:** Enforce irreversible, compliant access controls to PHI/PII before any dataset scaling.

[ ] Audit data permissions and de-identification checks.
- **Owner:** Security Lead
- **Evidence required:** Audit log showing verification of zero unauthorized access permissions and successful scrubbing of patient metadata.
- **Deadline:** T-minus 7 days to project launch
- **Go/No-Go criteria:** Datasets are 100% anonymized per HIPAA/GDPR standards, and only assigned team members possess minimum-viable access rights.

[ ] Test VPN and network-level blocks.
- **Owner:** Tech Lead
- **Evidence required:** Screen recording of a failed attempt to download or screenshot data outside the protected environment.
- **Deadline:** T-minus 5 days to project launch
- **Go/No-Go criteria:** Data cannot be exfiltrated practically from the annotation environment.

### Throughput Benchmarking & Capacity Planning
**Objective:** Establish empirical Time Per Task (TPT) baselines to prevent inaccurate timeline commitments.

[ ] Measure TPT baseline on 5 representative tasks.
- **Owner:** Project Manager
- **Evidence required:** Completed Throughput Validation Worksheet documenting min, max, and median task times.
- **Deadline:** T-minus 3 days to project launch
- **Go/No-Go criteria:** Timings are empirical, not estimated, and have been signed off by the Operations Director before any delivery date is locked.

[ ] Map baseline throughput to project timelines and staffing.
- **Owner:** Operations Director
- **Evidence required:** Capacity model reflecting baseline TPT multiplied by available FTE hours, accounting for 20% QA overhead.
- **Deadline:** T-minus 3 days to project launch
- **Go/No-Go criteria:** Required throughput mathematically fits within available staffing and timeline constraints.

### Onboarding & Live Certification Gate
**Objective:** Prevent clinical execution by any team member lacking verified proficiency on the specific pathology/anatomy.

[ ] Administer annotation certification test to all annotators and QA staff.
- **Owner:** Training Lead
- **Evidence required:** Graded subset of 3 non-production scans per user.
- **Deadline:** T-minus 2 days to project launch
- **Go/No-Go criteria:** 100% of the team scores above the predefined accuracy threshold; failures are benched or retrained.

[ ] Confirm medical authority onboarding.
- **Owner:** Project Lead
- **Evidence required:** Clinical Lead has successfully logged into the platform and tested the review/escalation path.
- **Deadline:** T-minus 2 days to project launch
- **Go/No-Go criteria:** Clinical Lead can see edge cases, comment directly on slices, and send feedback to annotators.

### Communication Architecture & Ownership Lock
**Objective:** Prevent multi-channel miscommunication by physically constraining operational dialogue to singular, defined owners.

[ ] Execute the Communication Channel Lock Agreement.
- **Owner:** Project Manager
- **Evidence required:** Signed template explicitly naming the sole channel for clinical questions, tooling issues, and deliverable handoffs.
- **Deadline:** T-minus 1 day to project launch
- **Go/No-Go criteria:** All stakeholders agree to ignore emails/messages outside the locked channels.

[ ] Assign Slack/Teams channel monitors and SLA response times.
- **Owner:** Project Lead
- **Evidence required:** Channel descriptions updated with owner links and required "time to acknowledge" metrics.
- **Deadline:** T-minus 1 day to project launch
- **Go/No-Go criteria:** Escalation paths are clearly visible at the top of every communication channel.

### Gold Sample Validation Gate
**Objective:** Halt all parallel scaling until exactly one scan is fully annotated, QA’d, and client-approved.

[ ] Annotate, QC, and submit 1 full standard scan (The Gold Scan).
- **Owner:** Senior Annotator & QA Lead
- **Evidence required:** Submitted scan returned from client with zero requested changes.
- **Deadline:** Day 1 of execution
- **Go/No-Go criteria:** Client explicitly approves the Gold Scan in writing. NO parallel scaling occurs until this is achieved.

[ ] Inject Gold Scan rules into training matrix.
- **Owner:** QA Lead
- **Evidence required:** Client feedback from the Gold Scan mapped into the instruction set and shared to the team.
- **Deadline:** Day 2 of execution
- **Go/No-Go criteria:** Feedback is documented in instructions, not just verbally communicated.

### Production Operating Rhythm
**Objective:** Force daily visibility into blockages, throughput dips, and quality degradation.

[ ] Initiate the Daily Operating Rhythm.
- **Owner:** Project Manager
- **Evidence required:** Execution of the Daily Operating Rhythm template (Standup, Mid-Day TPT Check, End-of-Day QA review).
- **Deadline:** Day 2 of execution (ongoing)
- **Go/No-Go criteria:** Standup occurs daily, identifying blockers within the first 15 minutes of shift.

[ ] Execute the Structured Early QC Gate for the first 10% of scale.
- **Owner:** QA Lead
- **Evidence required:** QC logs proving the specific pipeline order: Structure Validation -> Label Validation -> Pixel Accuracy Validation.
- **Deadline:** First week of scaling
- **Go/No-Go criteria:** No datasets bypass the structure-first gating mechanism during early scale.

### Quality Control & Escalation Framework
**Objective:** Neutralize accuracy drift and force hard stops before systematic errors compound.

[ ] Implement the Hard Escalation Trigger Matrix.
- **Owner:** QA Lead
- **Evidence required:** Matrix governing exactly when a batch is rejected vs when a project is paused entirely.
- **Deadline:** Day 1 of execution (ongoing)
- **Go/No-Go criteria:** Escalations happen automatically based on metrics (e.g., error rate > 5%), bypassing human hesitation.

[ ] Route clinical edge cases to medical authority.
- **Owner:** Clinical Lead
- **Evidence required:** Closed ticket log of annotator-submitted clinical uncertainties resolved within the defined SLA.
- **Deadline:** Ongoing
- **Go/No-Go criteria:** Zero guessing; annotators must escalate ambiguous pathology.

### Automation & Tool Optimization Layer
**Objective:** Safely integrate AI-assist or interpolation tools without compromising clinical accuracy.

[ ] Validate automation usage with a rigid QC protocol.
- **Owner:** Tech Lead / QA Lead
- **Evidence required:** Comparison test of 5 scans manually segmented vs 5 scans auto-segmented and manually corrected.
- **Deadline:** Day 3 of execution
- **Go/No-Go criteria:** Auto-assist tools do not introduce systemic artifacts or reduce the final QA score below baseline.

[ ] Continual feedback loop for model retraining.
- **Owner:** Tech Lead
- **Evidence required:** Weekly ingest of corrected annotations back into the pre-labeling model (if applicable).
- **Deadline:** Weekly iteration
- **Go/No-Go criteria:** Automated pre-labels mathematically improve in accuracy frame-over-frame.

### Risk Management & Contingency Planning
**Objective:** Pre-map recovery protocols for the ultimate failure points (attrition, platform crashes, scope creep).

[ ] Audit buffer capacity and redundancy.
- **Owner:** Operations Director
- **Evidence required:** Staffing roster indicating at least 15% cross-trained bench capacity.
- **Deadline:** Weekly
- **Go/No-Go criteria:** Project does not lose throughput if the top 2 annotators fall ill or turn over.

[ ] Validate scope creep against the Definition of Done.
- **Owner:** Project Manager
- **Evidence required:** Change Order log for any client requests that alter the original DoD validation matrix.
- **Deadline:** Ongoing
- **Go/No-Go criteria:** Zero new annotation classes or layers are added without a corresponding timeline and budget adjustment.

### Milestone Commitment Gate
**Objective:** Lock delivery batches with absolute confidence in quality and completeness.

[ ] Export and validate the data payload structure.
- **Owner:** Tech Lead
- **Evidence required:** Automated script output verifying folder hierarchy, naming conventions, and JSON/DICOM-SEG formatting match client requirements perfectly.
- **Deadline:** 48 hours before batch delivery
- **Go/No-Go criteria:** Payload structure executes flawlessly with 0 skipped files and 0 fatal errors.

[ ] Final QA sign-off on the batch deliverable.
- **Owner:** QA Lead
- **Evidence required:** Final QA dashboard showing all tasks in the batch transitioned to "Approved" status.
- **Deadline:** 24 hours before batch delivery
- **Go/No-Go criteria:** Zero pending, rejected, or disputed tasks remain in the delivery queue.

### Documentation & Knowledge Capture
**Objective:** Force the preservation of newly discovered edge cases and technical workarounds.

[ ] Update the master instruction set.
- **Owner:** Clinical Lead / QA Lead
- **Evidence required:** Version-controlled document showing the addition of all edge cases encountered during the sprint.
- **Deadline:** Post-batch delivery
- **Go/No-Go criteria:** No edge-case rulings exist purely in Slack/Teams; all are migrated to the master document.

[ ] Finalize the Throughput vs. Estimate variance log.
- **Owner:** Project Manager
- **Evidence required:** Spreadsheet comparing baseline TPT against actual TPT at scale.
- **Deadline:** Post-batch delivery
- **Go/No-Go criteria:** Variances > 10% are analyzed and flagged for operations reporting.

### Post-Project Retrospective Framework
**Objective:** Extract ruthless, mathematical operational truths from the concluded project to protect future margins.

[ ] Conduct the Blameless Post-Mortem.
- **Owner:** Operations Director
- **Evidence required:** Completed root-cause analysis for any breached SLAs, missed deliveries, or high-reject batches.
- **Deadline:** 7 days post-project completion
- **Go/No-Go criteria:** Actionable workflow changes are drafted; "try harder next time" is rejected as a solution.

[ ] Archive anonymized tooling configs and workflow architectures.
- **Owner:** Tech Lead
- **Evidence required:** Tech repository updated with the exact platform configurations and automation scripts used.
- **Deadline:** 7 days post-project completion
- **Go/No-Go criteria:** Workflows can be duplicated with exactly 1 click for the next identical modality request.

---

### ADDITIONAL REQUIREMENTS (MANDATORY APPENDICES)

#### 1. Environment Readiness Stress Test Checklist
[ ] **Hardware Check:** Ensure target workstations possess minimum 32GB RAM, dedicated GPU (e.g., RTX 3060+ for 3D render).
[ ] **Network Check:** Perform sustained 100Mbps down / 50Mbps up ping validation to annotation server.
[ ] **Heavy Render Test:** Load a 2,000+ slice CT series simultaneously; drag/pan/zoom to verify framerates do not drop below 20 FPS.
[ ] **Save/Sync Test:** Measure the exact latency for saving a massive volumetric mask back to the cloud (Threshold: < 5 seconds).

#### 2. Single Point of Accountability (SPOA) Enforcement Mechanism
**Rule:** For any specific phase or failure point, pointing fingers is structurally impossible.
- **Clinical Quality:** Clinical Lead
- **Throughput & Delivery:** Project Manager
- **Uptime & Tooling:** Tech Lead
- **Platform Integrity & Security:** Security Lead
- **Enforcement:** If an SLA is missed, the SPOA is immediately engaged. If a task requires cross-functional input, the SPOA designates the driver.

#### 3. Medical POC vs Production Risk Differentiation Table
| Metric | Proof-of-Concept (POC) Phase | Production Phase |
| :--- | :--- | :--- |
| **Volume Limit** | < 100 Scans | Uncapped |
| **QA Requirement** | 100% Core Review by Medical Authority | 10%-20% Random Sampling after baseline achieved |
| **Tooling Used** | Base platform / minimal custom logic | Fully integrated automation, API handoffs |
| **Edge Cases** | High frequency, instruction manual is fluid | Low frequency, manual is locked |
| **TPT** | Volatile, exploratory | Locked, predictable margin |

#### 4. Daily Operating Rhythm Template
* **09:00 AM:** Auto-report sent indicating previous day's output and current outstanding backlog.
* **09:15 AM (15 Min):** Triage Standup (Blockers only. Format: "I am blocked on X by Y person").
* **01:00 PM (5 Min):** Mid-Day TPT Check (Is the team on pace to hit the daily quota?).
* **04:30 PM (30 Min):** Clinical Edge Case Review (Clinical Lead resolves all flagged items in a batch response).
* **05:00 PM:** End of Day (EOD) metrics locked.

#### 5. Hard Escalation Trigger Matrix
| Trigger Event | Immediate Action | Escalation Owner | Allowed Time to Fix |
| :--- | :--- | :--- | :--- |
| **Tool Outage (>10 mins)** | Halt Production Shift to Contingency | Tech Lead | 30 Mins |
| **Batch Reject > 15%** | Halt scaling, isolate specific annotators | QA Lead | 4 Hours |
| **Unresolved Pathology** | Flag task as "Blocked", ping Clinic Channel | Clinical Lead | 24 Hours |
| **TPT increases > 30%** | Audit hardware, assess new edge cases | Project Manager | 8 Hours |

#### 6. Tool Failure Contingency Decision Tree
* **Condition:** Application crashes / fails to load scans.
  * **Phase 1 (0-15 Mins):** Tech Lead runs diagnostic script. Annotators remain on standby.
  * **Phase 2 (15-60 Mins):** If unresolved, shift team to secondary/offline tasks (e.g., training review, manual QA plotting) or trigger early break.
  * **Phase 3 (>60 Mins):** Trigger disaster recovery; route traffic to backup staging servers or delay delivery timelines officially via Ops Director.

#### 7. Throughput Validation Worksheet Template
* **Task Type:** (e.g., Liver Segmentation CT)
* **Annotator TPT:** [Task 1: X mins] [Task 2: Y mins] [Task 3: Z mins]
* **Averaged Base TPT:** ___ mins
* **Add 20% QA Overhead:** ___ mins
* **Add 10% Technical Overhead (Load/Save):** ___ mins
* **Final Empirical TPT:** ___ mins/scan -> Commit this number to the client.

#### 8. Definition of Done (DoD) Validation Matrix
* **Completeness:** 100% of target anatomy exists inside the mask, 0% of external structures are included.
* **Slice Continuity:** No skipped slices in the z-axis (interpolations manually verified).
* **Taxonomy:** All tags, sub-classes, and metadata drop-downs are populated correctly.
* **Formatting:** Exported files load correctly back into the client's localized viewer (e.g., pure DICOM-SEG).

#### 9. Communication Channel Lock Agreement Template
"I, [Client Name], agree that all clinical questions will be answered exclusively in the `#proj-medical-qa` Slack channel, and all operational blockers will be handled in `#proj-ops`. Emails sent outside these channels regarding annotation instructions will be ignored to prevent undocumented scope changes. Authorized by: ________"

#### 10. Structured Early QC Gate (Structure > Labels > Accuracy order)
To prevent wasted QA time during early scale, force a strict sequential review:
1. **Gate 1 (Structure):** Did they annotate the right thing? (e.g., Right lung instead of Left). *If Fail -> immediate reject. Do not check borders.*
2. **Gate 2 (Labels):** Are the taxonomic classes correct? (e.g., Labeled 'Tumor' instead of 'Cyst'). *If Fail -> immediate reject. Do not check borders.*
3. **Gate 3 (Accuracy):** Are the pixel boundaries precise within the DoD tolerance? *If Fail -> Reject.*
"""

def add_paragraph_with_bold(container, text, style=None):
    if style:
        p = container.add_paragraph(style=style)
    else:
        p = container.add_paragraph()
        
    # Handle italic blocks if present - purely optionally if *Text* is used
    # But mainly split **
    parts = re.split(r'\*\*(.*?)\*\*', text)
    for index, part in enumerate(parts):
        if part:
            run = p.add_run(part)
            if index % 2 != 0: # This is inside ** **
                run.bold = True
    return p

lines = checklist_text.splitlines()
i = 0
while i < len(lines):
    line = lines[i].strip()
    i += 1
    if not line:
        continue
        
    if line.startswith('### '):
        doc.add_heading(line[4:], level=2)
    elif line.startswith('#### '):
        doc.add_heading(line[5:], level=3)
    elif line.startswith('[ ]'):
        # Checkbox style
        p = add_paragraph_with_bold(doc, "☐  " + line[3:])
        p.paragraph_format.left_indent = Pt(12)
        p.paragraph_format.space_after = Pt(2)
    elif line.startswith('- '):
        # Nested list
        p = add_paragraph_with_bold(doc, line[2:])
        p.style = 'List Bullet'
        p.paragraph_format.left_indent = Pt(36)
        p.paragraph_format.space_after = Pt(2)
    elif line.startswith('* '):
        # Regular list
        p = add_paragraph_with_bold(doc, line[2:])
        p.style = 'List Bullet'
        p.paragraph_format.left_indent = Pt(18)
    elif line.startswith('| :---'):
        continue
    elif line.startswith('|'):
        # Table parsing
        columns = [x.strip() for x in line.split('|')[1:-1]]
        table_rows = [columns]
        while i < len(lines) and lines[i].strip().startswith('|'):
            next_line = lines[i].strip()
            if not next_line.startswith('| :---') and not next_line.startswith('|---'):
                row_cols = [x.strip() for x in next_line.split('|')[1:-1]]
                table_rows.append(row_cols)
            i += 1
            
        table = doc.add_table(rows=1, cols=len(columns))
        table.style = 'Light Grid' # 'Table Grid' looks plain, Light Grid is nice. But 'Table Grid' is safer. Let's stick to 'Table Grid'
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        for j, val in enumerate(table_rows[0]):
            hdr_cells[j].text = "" # Clear default text
            add_paragraph_with_bold(hdr_cells[j], val)
            if len(hdr_cells[j].paragraphs) > 1 and hdr_cells[j].paragraphs[0].text == "":
                p_element = hdr_cells[j].paragraphs[0]._element
                p_element.getparent().remove(p_element)
                hdr_cells[j].paragraphs[0]._p = hdr_cells[j].paragraphs[0]._element = None
            
        for r_data in table_rows[1:]:
            row_cells = table.add_row().cells
            for j, val in enumerate(r_data):
                if j < len(row_cells):
                    row_cells[j].text = ""
                    add_paragraph_with_bold(row_cells[j], val)
                    if len(row_cells[j].paragraphs) > 1 and row_cells[j].paragraphs[0].text == "":
                        p_element = row_cells[j].paragraphs[0]._element
                        p_element.getparent().remove(p_element)
                        row_cells[j].paragraphs[0]._p = row_cells[j].paragraphs[0]._element = None
    elif line == '---':
        doc.add_page_break()
    else:
        add_paragraph_with_bold(doc, line)

output_path = r'c:\Users\Henry\Desktop\Agentic Tools\Medical POC Checklist\Medical_Data_Annotation_Checklist.docx'
doc.save(output_path)
print(f"Document saved to {output_path}")
