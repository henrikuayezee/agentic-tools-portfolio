"""
Tool: RCA Template
Category: Project Management and HR
Description: A component of the RCA Template tool.
"""

from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import RGBColor

doc = Document()

# Page margins
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(2.5)
    section.right_margin  = Cm(2.5)

# Colors
DARK_BLUE = "1B3A6B"
LIGHT_BG  = "F4F6F9"
WHITE     = "FFFFFF"

def hex_to_rgb(h):
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd  = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  hex_color)
    tcPr.append(shd)

def add_run(para, text, bold=False, italic=False, size=11, color="000000"):
    run = para.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = 'Calibri'
    run.font.size = Pt(size)
    run.font.color.rgb = hex_to_rgb(color)
    return run

def create_header(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    add_run(p, text.upper(), bold=True, size=13, color=DARK_BLUE)
    
    # Add bottom border
    pPr = p._p.get_or_add_pPr()
    pb  = OxmlElement('w:pBdr')
    bot = OxmlElement('w:bottom')
    bot.set(qn('w:val'), 'single')
    bot.set(qn('w:sz'), '4')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), DARK_BLUE)
    pb.append(bot)
    pPr.append(pb)
    return p

# ── TITLE ──────────────────────────────────────────────────────────────────
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(p, "ROOT CAUSE ANALYSIS (RCA)", bold=True, size=20, color=DARK_BLUE)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(p, "Simplified Annotation RCA Tracker", bold=False, size=12, color="555555")
doc.add_paragraph()

# ── 1. REPORT DETAILS ────────────────────────────────────────────────────────
create_header(doc, "1. Incident Details")
table = doc.add_table(rows=4, cols=2)
table.style = 'Table Grid'
details = [
    ("Project / Task Name:", ""),
    ("Date of Incident:", ""),
    ("Issue Reported By:", ""),
    ("RCA Owner:", "")
]
for i, (label, val) in enumerate(details):
    cell_0 = table.rows[i].cells[0]
    cell_1 = table.rows[i].cells[1]
    set_cell_bg(cell_0, LIGHT_BG)
    cell_0.width = Inches(1.8)
    cell_1.width = Inches(4.5)
    add_run(cell_0.paragraphs[0], label, bold=True, size=10)

doc.add_paragraph()

# ── 2. RCA TRACKING TABLE ────────────────────────────────────────────────────
create_header(doc, "2. Problem Tracking & Resolution")

p = doc.add_paragraph()
add_run(p, "Log the specific issues, their impacts, identified sources, and the associated action plans to resolve them.", italic=True, size=10, color="555555")

# The user requested columns: problem descriptions, the impact, the source, the preventive action plan or corrective plan, then timelines
headers = [
    "Problem Description",
    "Impact",
    "Source / Root Cause\n(Annotator, Tool, Guideline, etc.)",
    "Corrective / Preventive Action Plan",
    "Timeline / Due Date"
]

# We will create a table with a header row + 5 empty rows for entries
table = doc.add_table(rows=6, cols=5)
table.style = 'Table Grid'

# Setup header row
for i, h in enumerate(headers):
    c = table.rows[0].cells[i]
    set_cell_bg(c, DARK_BLUE)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, h, bold=True, size=9, color=WHITE)

# Define column widths
col_widths = [Inches(1.8), Inches(1.2), Inches(1.4), Inches(2.0), Inches(1.0)]

for row_idx in range(6):
    for col_idx in range(5):
        table.rows[row_idx].cells[col_idx].width = col_widths[col_idx]
        if row_idx > 0:
            # add a bit of vertical padding for empty rows
            table.rows[row_idx].cells[col_idx].paragraphs[0].paragraph_format.space_after = Pt(12)

doc.add_paragraph()

# ── 3. SIGN-OFF & CLOSURE ────────────────────────────────────────────────────
create_header(doc, "3. Sign-off & Closure")

table = doc.add_table(rows=2, cols=3)
table.style = 'Table Grid'
headers = ["Role", "Name & Signature", "Date"]
for i, h in enumerate(headers):
    set_cell_bg(table.rows[0].cells[i], LIGHT_BG)
    add_run(table.rows[0].cells[i].paragraphs[0], h, bold=True, size=10)

table.rows[1].cells[0].text = "Reviewer / QA Manager"

# Output
output_path = r"C:\Users\Henry\Desktop\Agentic Tools\RCA Template\Simple_RCA_Template.docx"
doc.save(output_path)
print(f"Saved: {output_path}")
