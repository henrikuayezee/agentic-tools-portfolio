"""
Tool: RCA Template
Category: Project Management and HR
Description: A component of the RCA Template tool.
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

for section in doc.sections:
    section.top_margin    = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin   = Cm(2.5)
    section.right_margin  = Cm(2.5)

# All colors as HEX strings (6 chars, no #)
DARK_BLUE  = "1B3A6B"
MID_BLUE   = "265AA5"
LIGHT_BLUE = "D6E4F7"
ACC_RED    = "C0392B"
ACC_ORG    = "E67E22"
ACC_GRY    = "F2F4F8"
WHITE      = "FFFFFF"
TEXT_DARK  = "1A1A2E"
HEADER_BG  = "1B3A6B"
PURPLE     = "6C358B"
TEAL       = "177A6B"
BROWN      = "5D4E37"
GRAY       = "5B5B5B"

def hex_to_rgb(h):
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd  = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  hex_color)
    tcPr.append(shd)

def add_run(para, text, bold=False, italic=False, size=11, color=TEXT_DARK, font='Calibri'):
    run = para.add_run(text)
    run.bold       = bold
    run.italic     = italic
    run.font.name  = font
    run.font.size  = Pt(size)
    run.font.color.rgb = hex_to_rgb(color)
    return run

def heading(doc, text, size=16, color=DARK_BLUE, space_before=14, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    add_run(p, text, bold=True, size=size, color=color)
    return p

def body(doc, text, size=10.5, space_after=4, italic=False, color=TEXT_DARK):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    add_run(p, text, size=size, italic=italic, color=color)
    return p

def bullet(doc, text, size=10.5, color=TEXT_DARK):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Inches(0.3)
    add_run(p, text, size=size, color=color)
    return p

def divider(doc):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pb  = OxmlElement('w:pBdr')
    bot = OxmlElement('w:bottom')
    bot.set(qn('w:val'),   'single')
    bot.set(qn('w:sz'),    '6')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), DARK_BLUE)
    pb.append(bot)
    pPr.append(pb)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)

def make_table(doc, headers, rows, col_widths=None, hdr_color=HEADER_BG):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    # header
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        set_cell_bg(cell, hdr_color)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after  = Pt(3)
        add_run(p, h, bold=True, size=9.5, color=WHITE)
    # data
    for r_idx, row_data in enumerate(rows):
        bg = ACC_GRY if r_idx % 2 == 0 else WHITE
        for c_idx, txt in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            set_cell_bg(cell, bg)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after  = Pt(2)
            add_run(p, txt, size=9.5)
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    return table

def section_label(doc, number, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after  = Pt(2)
    add_run(p, f"SECTION {number}  |  ", bold=True, size=9, color=MID_BLUE)
    add_run(p, title.upper(), bold=True, size=13, color=DARK_BLUE)
    divider(doc)

# ═══════════════════════════════════════════════════════
#  COVER PAGE
# ═══════════════════════════════════════════════════════
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(60)
add_run(p, "ROOT CAUSE ANALYSIS (RCA) REPORT", bold=True, size=26, color=DARK_BLUE)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(p, "Annotation Workflow Issues", bold=True, size=18, color=MID_BLUE)

doc.add_paragraph()

cover_rows = [
    ("RCA Reference ID",    "[AUTO-GENERATED / MANUAL ID]"),
    ("Project / Task Name", ""),
    ("Date of Incident",    ""),
    ("Date RCA Initiated",  ""),
    ("RCA Owner",           ""),
    ("Report Version",      "v1.0"),
    ("Classification",      "\u2610 Critical   \u2610 High   \u2610 Medium   \u2610 Low"),
    ("Status",              "\u2610 Draft   \u2610 Under Review   \u2610 Approved   \u2610 Closed"),
]
tbl = doc.add_table(rows=len(cover_rows), cols=2)
tbl.style = 'Table Grid'
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (label, val) in enumerate(cover_rows):
    bg = LIGHT_BLUE if i % 2 == 0 else WHITE
    c0, c1 = tbl.rows[i].cells[0], tbl.rows[i].cells[1]
    set_cell_bg(c0, HEADER_BG)
    set_cell_bg(c1, bg)
    for p in [c0.paragraphs[0], c1.paragraphs[0]]:
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after  = Pt(3)
    add_run(c0.paragraphs[0], label, bold=True, size=10, color=WHITE)
    add_run(c1.paragraphs[0], val,   size=10)
    c0.width = Inches(2.4)
    c1.width = Inches(4.0)

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(p, "Prepared by: Aya Data Quality & Operations Team", italic=True, size=9.5, color=MID_BLUE)

doc.add_page_break()

# ═══════════════════════════════════════════════════════
#  SECTION 1 — EXECUTIVE SUMMARY
# ═══════════════════════════════════════════════════════
section_label(doc, "1", "Executive Summary")

fields = [
    ("Brief Description of Issue",   "[One-paragraph description of what happened, when detected, and the immediate impact on the annotation workflow.]"),
    ("Impact Scope",                  "\u2610 Single Annotator   \u2610 Sub-team   \u2610 Full Project   \u2610 Cross-project"),
    ("Volume Affected",               "Approximate # of tasks / items impacted: ___________"),
    ("Detection Method",              "\u2610 QA Review   \u2610 Client Complaint   \u2610 Internal Audit   \u2610 Automated Flag   \u2610 Annotator Self-Report"),
    ("Immediate Action Taken",        "[Describe any containment or interim measures applied immediately.]"),
    ("Overall Root Cause Category",   "\u2610 Annotator Negligence   \u2610 Platform / Tool   \u2610 Guideline   \u2610 Process / Workflow   \u2610 Data / Task Quality   \u2610 Management / Communication   \u2610 External Factor"),
]
tbl = doc.add_table(rows=len(fields), cols=2)
tbl.style = 'Table Grid'
for i, (label, val) in enumerate(fields):
    bg = ACC_GRY if i % 2 == 0 else WHITE
    c0, c1 = tbl.rows[i].cells[0], tbl.rows[i].cells[1]
    set_cell_bg(c0, LIGHT_BLUE)
    set_cell_bg(c1, bg)
    for p in [c0.paragraphs[0], c1.paragraphs[0]]:
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after  = Pt(3)
    add_run(c0.paragraphs[0], label, bold=True, size=9.5, color=DARK_BLUE)
    add_run(c1.paragraphs[0], val,   size=9.5)
    c0.width = Inches(2.5)
    c1.width = Inches(4.0)

doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 2 — ISSUE CATEGORIZATION FRAMEWORK
# ═══════════════════════════════════════════════════════
section_label(doc, "2", "Issue Categorization Framework")
body(doc, "Select ALL categories that apply. For each chosen category, check the relevant sub-cause(s) and provide evidence in the notes field.", italic=True, color=MID_BLUE)

categories = [
    {
        "num": "2.1", "color": ACC_RED,
        "title": "Annotator Negligence / Human Error",
        "sub": [
            "Failure to read or follow provided guidelines",
            "Skipping or rushing through tasks (low effort)",
            "Copy-paste errors / repetitive patterns without review",
            "Misunderstanding task instructions despite being trained",
            "Annotation done outside agreed working hours / session limits",
            "Intentional shortcuts or gaming the system",
            "Failure to escalate ambiguous or unclear tasks",
            "Fatigue-related errors (session length > threshold)",
            "Bias introduced by annotator's personal perspective",
            "Ignoring QA feedback / repeat errors from prior feedback",
        ],
    },
    {
        "num": "2.2", "color": ACC_ORG,
        "title": "Platform / Tool Failure",
        "sub": [
            "Annotation tool unresponsive, slow, or crashing",
            "Incorrect task assignment or routing by platform",
            "UI layout causing confusion (label placement, button errors)",
            "Auto-save failure or data loss in the platform",
            "Bugs in platform logic (incorrect task counts, faulty timers)",
            "Platform not displaying media (images, audio, video) correctly",
            "Broken or missing keyboard shortcuts",
            "API or integration errors with downstream systems",
            "Version mismatch between platform and expected workflow",
            "Platform access / permission issues causing blocked tasks",
        ],
    },
    {
        "num": "2.3", "color": MID_BLUE,
        "title": "Guideline / Instruction Failure",
        "sub": [
            "Guidelines absent for the task type in question",
            "Guidelines ambiguous or contradictory",
            "Guidelines outdated (not reflecting current client requirements)",
            "Guidelines inaccessible to annotators during task execution",
            "Guideline version mismatch (annotators on older version)",
            "Insufficient examples or edge cases in guidelines",
            "Guideline language/terminology not clear to target annotators",
            "Guidelines not localized for language/regional annotators",
            "Change in client requirements not reflected in guideline update",
            "Guideline not tested / validated before rollout",
        ],
    },
    {
        "num": "2.4", "color": PURPLE,
        "title": "Process / Workflow Design Failure",
        "sub": [
            "Insufficient onboarding or training for new task type",
            "QA sampling rate too low to catch systematic errors",
            "Absence of a pilot/gold batch stage before production",
            "No rework or correction workflow defined",
            "Lack of clear Definition of Done (DoD) for the task",
            "Poor task batching leading to context switching errors",
            "Ambiguous escalation path (annotator did not know who to ask)",
            "Missing inter-annotator agreement (IAA) check before launch",
            "No documented contingency for tool downtime",
            "Review / approval flow not enforced before delivery",
        ],
    },
    {
        "num": "2.5", "color": TEAL,
        "title": "Data / Task Quality Issues",
        "sub": [
            "Source data is corrupted, incomplete, or unreadable",
            "Mislabeled or inconsistent metadata in task payload",
            "Out-of-scope or irrelevant tasks mixed into batch",
            "Duplicate tasks assigned to multiple annotators undetected",
            "Extremely edge-case or ambiguous data not filtered/flagged",
            "Inconsistent data format across batch (resolution, language, etc.)",
            "Too high a ratio of low-quality or borderline data in one batch",
            "Gold / ground truth labels used for QA are themselves incorrect",
        ],
    },
    {
        "num": "2.6", "color": BROWN,
        "title": "Management / Communication Failure",
        "sub": [
            "Requirement changes not communicated to annotators in time",
            "Team lead did not relay updated instructions",
            "Unclear task prioritization causing misallocation of effort",
            "Inadequate feedback loop from QA to annotators",
            "Overloading annotators beyond capacity leading to errors",
            "Poor handoff between shifts or sub-teams",
            "Insufficient manager monitoring of real-time quality signals",
            "KPI / target pressure causing quality trade-off",
        ],
    },
    {
        "num": "2.7", "color": GRAY,
        "title": "External / Environmental Factor",
        "sub": [
            "Internet connectivity issues on annotator side",
            "Power outage affecting session continuity",
            "Client-side delay in providing clarification or feedback",
            "Force majeure or emergency disrupting team availability",
            "Third-party vendor downtime (cloud storage, APIs)",
        ],
    },
]

for cat in categories:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(2)
    add_run(p, f"{cat['num']}  {cat['title']}", bold=True, size=11, color=cat['color'])

    headers  = ["#", "Sub-Cause / Indicator", "Applies? (\u2713 / \u2717)", "Notes / Evidence"]
    rows     = [(str(i+1), sc, "          ", "                        ")
                for i, sc in enumerate(cat['sub'])]
    tbl = make_table(doc, headers, rows, col_widths=[0.3, 3.2, 0.9, 2.1], hdr_color=cat['color'])
    doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 3 — INCIDENT TIMELINE
# ═══════════════════════════════════════════════════════
section_label(doc, "3", "Incident Timeline")
body(doc, "Reconstruct the full sequence of events. Be specific with dates, times, and responsible actors.")

tl_headers = ["Date & Time", "Event / Observation", "Actor / System", "Evidence / Source"]
tl_rows = [
    ("DD/MM/YYYY  HH:MM", "Task batch released to annotators",    "Platform / PM",   ""),
    ("DD/MM/YYYY  HH:MM", "First annotations submitted",          "Annotators",       ""),
    ("DD/MM/YYYY  HH:MM", "QA review cycle initiated",            "QA Analyst",       ""),
    ("DD/MM/YYYY  HH:MM", "Issue first detected",                 "QA / Auto-flag",   ""),
    ("DD/MM/YYYY  HH:MM", "Issue escalated to Team Lead",         "QA Analyst",       ""),
    ("DD/MM/YYYY  HH:MM", "Containment action applied",           "Team Lead / PM",   ""),
    ("DD/MM/YYYY  HH:MM", "Client notified (if applicable)",      "PM",               ""),
    ("DD/MM/YYYY  HH:MM", "Rework / correction started",          "Annotators",       ""),
    ("DD/MM/YYYY  HH:MM", "RCA initiated",                        "RCA Owner",        ""),
    ("DD/MM/YYYY  HH:MM", "[Add more rows as needed]",            "",                 ""),
]
make_table(doc, tl_headers, tl_rows, col_widths=[1.6, 2.8, 1.5, 1.5])
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 4 — IMPACT ASSESSMENT
# ═══════════════════════════════════════════════════════
section_label(doc, "4", "Impact Assessment")

imp_headers = ["Impact Dimension", "Details", "Severity (1-5)"]
imp_rows = [
    ("Volume of Affected Tasks",   "# tasks affected out of total: _____ / _____",            ""),
    ("Quality Score Delta",        "Pre-issue QA score -> post-issue score: _____ -> _____",   ""),
    ("Rework Hours Required",      "Estimated annotator hours for correction: _____",           ""),
    ("Client / Downstream Impact", "Was the client impacted? Describe:",                        ""),
    ("SLA / Deadline Impact",      "Was a delivery deadline missed or at risk?",                ""),
    ("Financial Impact",           "Estimated cost of rework / penalties: $____",               ""),
    ("Reputation / Trust Impact",  "Was client confidence affected? Describe:",                 ""),
    ("Team Morale Impact",         "Any noted morale impact on the team?",                      ""),
]
make_table(doc, imp_headers, imp_rows, col_widths=[2.0, 3.8, 0.9])
doc.add_paragraph()
body(doc, "Severity Scale:  1 = Negligible  |  2 = Minor  |  3 = Moderate  |  4 = Significant  |  5 = Critical", italic=True, size=9, color=MID_BLUE)

# ═══════════════════════════════════════════════════════
#  SECTION 5 — 5 WHYS + FISHBONE
# ═══════════════════════════════════════════════════════
section_label(doc, "5", "Root Cause Analysis - 5 Whys Method")
body(doc, "Start from the observed problem and ask 'Why?' at least 5 times until a systemic root cause is reached.")

fw_headers = ["Why Level", "Question", "Answer / Finding"]
fw_rows = [
    ("Problem Statement", "What is the specific observable issue?",            ""),
    ("Why #1",            "Why did this problem occur?",                        ""),
    ("Why #2",            "Why did that happen?",                               ""),
    ("Why #3",            "Why did that happen?",                               ""),
    ("Why #4",            "Why did that happen?",                               ""),
    ("Why #5",            "Why did that happen?",                               ""),
    ("Root Cause",        "What is the deepest systemic cause identified?",     ""),
]
make_table(doc, fw_headers, fw_rows, col_widths=[1.5, 2.8, 2.4])
doc.add_paragraph()

heading(doc, "Fishbone / Ishikawa Summary", size=11, color=MID_BLUE, space_before=8)
body(doc, "List contributing factors under each bone:")

bones = [
    ("People (Annotators / Staff)", ["Training gaps", "Motivation / attention", "Experience level", "Language / cultural barriers"]),
    ("Process / Methods",           ["Workflow design", "QA sampling approach", "Escalation paths", "Feedback loops"]),
    ("Technology / Platform",       ["Tool reliability", "UX / UI design", "Integration issues", "Version control"]),
    ("Guidelines / Standards",      ["Clarity & completeness", "Accessibility", "Version management", "Example coverage"]),
    ("Data / Tasks",                ["Data quality", "Task complexity", "Batch composition", "Ground truth accuracy"]),
    ("Management / Environment",    ["Communication", "Capacity planning", "KPI pressure", "External dependencies"]),
]
for bone_name, factors in bones:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after  = Pt(1)
    add_run(p, f">>  {bone_name}", bold=True, size=10, color=DARK_BLUE)
    for f in factors:
        bullet(doc, f"[ ] {f}  -- Contributing detail: ________________________________")
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 6 — CONTRIBUTING FACTORS
# ═══════════════════════════════════════════════════════
section_label(doc, "6", "Contributing Factors Analysis")

cf_headers = ["Factor ID", "Description", "Category Link (Sec 2)", "Weight (H/M/L)"]
cf_rows = [
    ("CF-01", "", "Section 2.__", ""),
    ("CF-02", "", "Section 2.__", ""),
    ("CF-03", "", "Section 2.__", ""),
    ("CF-04", "", "Section 2.__", ""),
    ("CF-05", "", "Section 2.__", ""),
]
make_table(doc, cf_headers, cf_rows, col_widths=[0.7, 3.5, 1.6, 0.9])
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 7 — CAPA
# ═══════════════════════════════════════════════════════
section_label(doc, "7", "Corrective & Preventive Actions (CAPA)")
body(doc, "For every identified root cause and contributing factor, define a concrete, measurable corrective or preventive action.")

capa_headers = ["CAPA ID", "Type", "Action Description", "Root Cause Addressed", "Owner", "Due Date", "Success Metric", "Status"]
capa_rows = [
    ("CAPA-01", "Corrective",  "", "RC-01", "", "DD/MM/YY", "", "Open"),
    ("CAPA-02", "Preventive",  "", "RC-01", "", "DD/MM/YY", "", "Open"),
    ("CAPA-03", "Corrective",  "", "RC-02", "", "DD/MM/YY", "", "Open"),
    ("CAPA-04", "Preventive",  "", "RC-02", "", "DD/MM/YY", "", "Open"),
    ("CAPA-05", "Preventive",  "", "RC-03", "", "DD/MM/YY", "", "Open"),
]
make_table(doc, capa_headers, capa_rows, col_widths=[0.7, 0.9, 2.0, 1.1, 0.8, 0.8, 1.1, 0.7])
doc.add_paragraph()
body(doc, "Types:  Corrective = fixes the existing problem  |  Preventive = prevents recurrence", italic=True, size=9, color=MID_BLUE)

# ═══════════════════════════════════════════════════════
#  SECTION 8 — VERIFICATION
# ═══════════════════════════════════════════════════════
section_label(doc, "8", "Verification & Effectiveness Check")

ve_headers = ["CAPA ID", "Verification Method", "Target Date", "Verified By", "Outcome", "Closed?"]
ve_rows = [
    ("CAPA-01", "Re-audit of corrected tasks",         "DD/MM/YY", "", "", "\u2610 Yes  \u2610 No"),
    ("CAPA-02", "QA score trend (4-week window)",      "DD/MM/YY", "", "", "\u2610 Yes  \u2610 No"),
    ("CAPA-03", "Annotator re-test score >= 85%",      "DD/MM/YY", "", "", "\u2610 Yes  \u2610 No"),
    ("CAPA-04", "Platform incident log review",        "DD/MM/YY", "", "", "\u2610 Yes  \u2610 No"),
    ("CAPA-05", "Guideline acknowledgement log",       "DD/MM/YY", "", "", "\u2610 Yes  \u2610 No"),
]
make_table(doc, ve_headers, ve_rows, col_widths=[0.7, 2.2, 0.9, 1.2, 1.4, 1.0])
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  SECTION 9 — LESSONS LEARNED
# ═══════════════════════════════════════════════════════
section_label(doc, "9", "Lessons Learned & Knowledge Capture")

ll_headers = ["#", "Lesson Learned", "Applies To", "Recommended Standard Change"]
ll_rows = [
    ("LL-01", "", "Guidelines / Training / Platform / Process", ""),
    ("LL-02", "", "Guidelines / Training / Platform / Process", ""),
    ("LL-03", "", "Guidelines / Training / Platform / Process", ""),
    ("LL-04", "", "Guidelines / Training / Platform / Process", ""),
]
make_table(doc, ll_headers, ll_rows, col_widths=[0.5, 2.8, 2.0, 2.1])
doc.add_paragraph()
body(doc, "Will this RCA be added to the Organizational Learning Repository?  \u2610 Yes   \u2610 No\nIf Yes, assign Knowledge Item ID: ___________", size=10)

# ═══════════════════════════════════════════════════════
#  SECTION 10 — SIGN-OFF
# ═══════════════════════════════════════════════════════
section_label(doc, "10", "Approvals & Sign-Off")

so_headers = ["Role", "Name", "Signature", "Date", "Decision"]
so_rows = [
    ("RCA Owner / Lead",      "", "", "", "\u2610 Approved  \u2610 Rejected  \u2610 Hold"),
    ("Quality Manager",       "", "", "", "\u2610 Approved  \u2610 Rejected  \u2610 Hold"),
    ("Project / Ops Manager", "", "", "", "\u2610 Approved  \u2610 Rejected  \u2610 Hold"),
    ("Head of Operations",    "", "", "", "\u2610 Approved  \u2610 Rejected  \u2610 Hold"),
    ("Client (if required)",  "", "", "", "\u2610 Approved  \u2610 Rejected  \u2610 N/A"),
]
make_table(doc, so_headers, so_rows, col_widths=[1.8, 1.5, 1.5, 1.0, 1.7])
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  APPENDIX A — Severity & Priority Matrix
# ═══════════════════════════════════════════════════════
doc.add_page_break()
heading(doc, "APPENDIX A — Severity & Priority Matrix", size=13, color=DARK_BLUE, space_before=10)
divider(doc)
body(doc, "Use this matrix to determine RCA priority and urgency of CAPA implementation.")

spm_headers = ["Severity > / Likelihood v", "1 - Negligible", "2 - Minor", "3 - Moderate", "4 - Significant", "5 - Critical"]
spm_rows = [
    ("5 - Almost Certain", "Medium", "High",   "High",   "Critical", "Critical"),
    ("4 - Likely",         "Low",    "Medium",  "High",   "High",     "Critical"),
    ("3 - Possible",       "Low",    "Medium",  "Medium", "High",     "High"),
    ("2 - Unlikely",       "Low",    "Low",     "Medium", "Medium",   "High"),
    ("1 - Rare",           "Low",    "Low",     "Low",    "Medium",   "Medium"),
]
make_table(doc, spm_headers, spm_rows, col_widths=[1.8, 1.1, 1.1, 1.1, 1.1, 1.1])
doc.add_paragraph()
body(doc, "Critical = within 24 hrs  |  High = within 3 days  |  Medium = within 1 week  |  Low = within 1 month", italic=True, size=9, color=MID_BLUE)

# ═══════════════════════════════════════════════════════
#  APPENDIX B — Annotator Error Classification Rubric
# ═══════════════════════════════════════════════════════
heading(doc, "APPENDIX B — Annotator Error Classification Rubric", size=13, color=DARK_BLUE, space_before=14)
divider(doc)

aecr_headers = ["Error Code", "Error Type", "Definition", "Example", "Corrective Action"]
aecr_rows = [
    ("E-01", "Guideline Violation",  "Label contradicts a clear guideline rule",          "Labeling 'positive' when guideline says 'ambiguous'",  "Re-annotation + refresher training"),
    ("E-02", "Omission",             "Required field or label left blank",                "Bounding box not drawn around detected object",        "Rework + checklist enforcement"),
    ("E-03", "Format Error",         "Correct intent but wrong format used",              "Text entered in numeric field",                        "Tool fix or reminder"),
    ("E-04", "Labeling Ambiguity",   "Label applied to edge case without escalation",     "Rare class annotated without consultant review",       "Escalation protocol training"),
    ("E-05", "Duplicate / Overlap",  "Same region or item labeled multiple times",        "Two bounding boxes on one object",                     "QA detection + rework"),
    ("E-06", "Speed-Quality Trade",  "Pattern shows speed prioritized over accuracy",     "Uniform labels across diverse items",                  "Performance review + PIP if repeat"),
    ("E-07", "Out-of-Scope Label",   "Label not in task ontology used",                  "Using a deprecated class name",                        "Guideline update + re-training"),
    ("E-08", "Contextual Error",     "Label correct in isolation but wrong in context",   "Sentiment flip due to irony not caught",               "IAA check + senior review"),
]
make_table(doc, aecr_headers, aecr_rows, col_widths=[0.7, 1.3, 2.0, 1.8, 1.7])
doc.add_paragraph()

# ═══════════════════════════════════════════════════════
#  APPENDIX C — RCA Tracking Log
# ═══════════════════════════════════════════════════════
heading(doc, "APPENDIX C — RCA Tracking Log (Organization Master)", size=13, color=DARK_BLUE, space_before=14)
divider(doc)
body(doc, "Maintain this log across all RCA reports to identify systemic patterns over time.")

log_headers = ["RCA ID", "Date", "Project", "Category (Sec 2)", "Root Cause Summary", "Severity", "CAPA Status", "Recurrence?"]
log_rows = [
    ("RCA-001", "DD/MM/YY", "", "2.1 - Annotator", "", "High",    "Closed",       "No"),
    ("RCA-002", "DD/MM/YY", "", "2.3 - Guideline", "", "Medium",  "In Progress",  "Yes"),
    ("RCA-003", "DD/MM/YY", "", "2.2 - Platform",  "", "Critical", "Open",        "No"),
    ("RCA-004", "DD/MM/YY", "", "",                 "", "",        "",             ""),
]
make_table(doc, log_headers, log_rows, col_widths=[0.7, 0.8, 1.0, 1.4, 1.8, 0.8, 1.0, 0.8])
doc.add_paragraph()

# footer
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(p, "CONFIDENTIAL  |  For Internal Use Only  |  Aya Data Quality & Operations  |  Version 1.0  |  March 2026",
        italic=True, size=8.5, color=MID_BLUE)

# ── Save ──────────────────────────────────────────────────────────────────────
output_path = r"C:\Users\Henry\Desktop\Agentic Tools\RCA Template\RCA_Annotation_Workflow_Template.docx"
doc.save(output_path)
print(f"Saved: {output_path}")
