"""
Tool: Medical Pool
Category: Computer Vision and Annotation
Description: A component of the Medical Pool tool.
"""

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os

base_path = "c:/Users/Henry/Desktop/Medical Pool"

def create_jd():
    doc = Document()
    
    # Title
    heading = doc.add_heading('Role: Clinical AI Consultant (Remote / Flexible)', 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Table for metadata
    table = doc.add_table(rows=4, cols=2)
    table.style = 'Table Grid'
    
    data = [
        ("Department:", "Medical AI Operations"),
        ("Reports To:", "Medical Operations Lead"),
        ("Location:", "Remote (Ghana-based)"),
        ("Contract Type:", "Freelance / Project-Based Consultant")
    ]
    
    for row, (key, value) in zip(table.rows, data):
        row.cells[0].text = key
        row.cells[1].text = value
        # Bold keys
        for paragraph in row.cells[0].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    doc.add_paragraph("\n")

    # The Mission
    doc.add_heading('🚀 The Mission', level=1)
    p = doc.add_paragraph(
        "Artificial Intelligence is transforming healthcare globally, but current models often fail in African contexts "
        "due to a lack of diverse, high-quality medical data. "
    )
    p.add_run("Aya Data").bold = True
    p.add_run(" is building the foundational dataset to change this.")
    
    doc.add_paragraph(
        "We are seeking "
    ).add_run("Medical Doctors, Residents, and Senior Nurses").bold = True
    doc.add_paragraph(
        " to join our "
    ).add_run("Medical Expert Network").bold = True
    doc.add_paragraph(
        ". You will not just be labeling data; you will be the "
    ).add_run("clinical authority").bold = True
    doc.add_paragraph(
        " defining \"Ground Truth\" for next-generation AI diagnostic tools."
    )

    # The Role
    doc.add_heading('🩺 The Role', level=1)
    doc.add_paragraph(
        "As a Clinical AI Consultant, you will apply your medical expertise to validate, annotate, and adjudicate complex medical datasets. "
        "You will teach AI models to \"see\" pathology with the same precision as a human expert."
    )
    
    doc.add_heading('Key Responsibilities:', level=2)
    responsibilities = [
        ("Clinical Annotation & Segmentation:", "Historically accurate marking of regions of interest (ROI) in medical imaging (X-ray, CT, MRI, Pathology slides) using proprietary tools."),
        ("Ground Truth Definition:", "Reviewing pre-labeled data to correct errors and establish the \"Gold Standard\" for model training."),
        ("Edge Case Adjudication:", "Consulting on ambiguous cases where AI models differ from human consensus."),
        ("Medical Ontology:", "Assisting in the classification and tagging of medical reports and clinical notes.")
    ]
    for title, desc in responsibilities:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(title).bold = True
        p.add_run(" " + desc)

    # Requirements
    doc.add_heading('🎓 Requirements', level=1)
    requirements = [
        ("Medical Degree:", "(MBChB, MD, or equivalent) or active Nursing License (RGN/Midwifery) from a recognized institution."),
        ("Active Registration:", "Must be in good standing with the Medical and Dental Council (MDC) or N&J Council of Ghana."),
        ("Clinical Experience:", "Minimum 1 year of post-housemanship clinical practice (Residents and Specialists preferred)."),
        ("Tech Savviness:", "Comfortable learning new software tools. Must have access to a laptop/PC and reliable internet (Tasks cannot be performed on a phone)."),
        ("Attention to Detail:", "A fanatic for precision. In AI, a millimeter of error in segmentation is a failure.")
    ]
    for title, desc in requirements:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(title).bold = True
        p.add_run(" " + desc)

    # Why Join
    doc.add_heading('💎 Why Join the Aya Medical Network?', level=1)
    benefits = [
        ("Prestige & Impact:", "Be a pioneer in African Medical AI. Your work directly contributes to reducing bias in global healthcare algorithms."),
        ("Flexible Income:", "Earn a competitive, USD-pegged hourly rate or project fee. Work on your own schedule (evenings/weekends)."),
        ("Professional Development:", "Gain exposure to the cutting edge of HealthTech and AI. Receive a \"Certificate of Contribution to Medical AI\" for your CV upon project completion."),
        ("Networking:", "Join an exclusive community of forward-thinking medical professionals.")
    ]
    for title, desc in benefits:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(title).bold = True
        p.add_run(" " + desc)

    # Process
    doc.add_heading('📝 Application Process', level=1)
    steps = [
        "Submit CV & MDC Number.",
        "Complete the \"Medical AI Readiness\" Micro-Course (2 hours online).",
        "Pass the \"Gold Standard\" Qualification Assessment (>90% accuracy required)."
    ]
    for step in steps:
        doc.add_paragraph(step, style='List Number')

    doc.add_paragraph("\n")
    footer = doc.add_paragraph("Aya Data is an Equal Opportunity Employer and deeply values the contribution of Ghanaian medical professionals to the global AI ecosystem.")
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in footer.runs:
        run.font.italic = True
    
    path = os.path.join(base_path, "Aya_Medical_Consultant_JD.docx")
    doc.save(path)
    print(f"Created {path}")

def create_outreach():
    doc = Document()
    doc.add_heading('Medical Expert Outreach Pack', 0)
    
    # Section 1: LinkedIn DMs
    doc.add_heading('1. LinkedIn Direct Message Templates', level=1)
    
    doc.add_heading('Template A: For Residents/Specialists (High Prestige)', level=2)
    p = doc.add_paragraph("Subject: Invitation to Consult on Medical AI Initiative in Ghana")
    p.runs[0].bold = True
    doc.add_paragraph(
        "Dr. [Name],\n\n"
        "I'm reaching out from Aya Data. We are building a dedicated Medical Expert Network to guide our AI development in Ghana. "
        "Unlike standard annotation, we need clinical insights to validate ground truth for diagnostic tools.\n\n"
        "Your background in [Specialty] would be invaluable for defining the standards these models learn from. "
        "This is a paid, flexible consultancy role designed to fit around housemanship/residency hours.\n\n"
        "Would you be open to a 10-min chat about how you can contribute to African Medical AI?"
    )

    doc.add_heading('Template B: For Medical Students (High Energy)', level=2)
    p = doc.add_paragraph("Subject: Paid Opportunity: Medical AI Training & Resume Builder")
    p.runs[0].bold = True
    doc.add_paragraph(
        "Hi [Name],\n\n"
        "I noticed you're a final year student at [University]. Aya Data is launching a 'Medical AI Pioneer' program. "
        "We're hiring top students to help validate AI datasets. It's paid, fully remote, and looks incredible on a CV for residency applications.\n\n"
        "Are you interested in learning more?"
    )

    # Section 2: WhatsApp Messages
    doc.add_heading('2. WhatsApp Group Blast (Short & Punchy)', level=1)
    doc.add_paragraph(
        "🚨 *Call for Medical Consultants: Shape the Future of AI*\n\n"
        "Aya Data is hiring 20 Doctors & Senior Nurses for a paid Medical AI project.\n"
        "✅ **Role:** Validate medical imaging data (X-ray, CT, MRI).\n"
        "✅ **Pay:** USD-pegged hourly rates.\n"
        "✅ **Flexibility:** 100% remote, work on your own time.\n\n"
        "We need experts to ensure AI diagnostic tools work for *African* patients. Don't let AI be built without our input.\n\n"
        "👉 **Apply here:** [Link]\n"
        "*(Note: You must have a laptop and MDC registration)*"
    )

    # Section 3: Email to Associations
    doc.add_heading('3. Official Email to Medical Associations (FGMSA/GMA)', level=1)
    p = doc.add_paragraph("Subject: Partnership Proposal: Upskilling Ghanaian Doctors for the AI Era")
    p.runs[0].bold = True
    doc.add_paragraph(
        "Dear Executive Committee,\n\n"
        "I am writing to propose a partnership between [Association Name] and Aya Data. "
        "As AI begins to integrate into healthcare, it is critical that Ghanaian doctors are not just consumers of this technology, but architects of it.\n\n"
        "We are launching a 'Medical AI Readiness' program that offers:\n"
        "1. Paid consulting opportunities for your members.\n"
        "2. Training on how AI models are built and validated.\n"
        "3. A chance to reduce bias in global healthcare algorithms.\n\n"
        "Could we schedule a brief call to discuss how we can present this opportunity to your members?\n\n"
        "Best regards,\n"
        "[Your Name]"
    )

    path = os.path.join(base_path, "Medical_Outreach_Pack.docx")
    doc.save(path)
    print(f"Created {path}")

def create_guide():
    doc = Document()
    doc.add_heading('Standard Operating Procedure: "Gold Standard" Validation', 0)

    doc.add_heading('1. The Objective', level=1)
    doc.add_paragraph(
        "To objectively measure a medical professional's ability to annotate data accurately. "
        "Clinical knowledge does not always translate to annotation precision."
    )

    doc.add_heading('2. Creating the Test Set', level=1)
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Asset Type'
    hdr_cells[1].text = 'Description'
    
    data = [
        ("X-Ray (Chest)", "5 images. 3 varying pathologies (Pneumonia, TB, Nodule) + 2 Normals. Focus: Bounding Box precision."),
        ("CT Scan (Brain)", "3 slices. Focus: Segmentation of a hemorrhage or tumor. Requires tracing."),
        ("Histology Slide", "1 high-res crop. Focus: Point annotation (counting cells).")
    ]
    for row_data in data:
        row_cells = table.add_row().cells
        row_cells[0].text = row_data[0]
        row_cells[1].text = row_data[1]

    doc.add_heading('3. The "Gold Standard" Creation', level=1)
    doc.add_paragraph(
        "Before testing candidates, a Lead Expert (or your best current annotator validated by a doctor) must label these 9 assets perfectly. "
        "This version is locked as the 'Truth'."
    )

    doc.add_heading('4. Scoring Methodology', level=1)
    doc.add_paragraph(
        "We use Intersection over Union (IoU) to grade pixel-perfect accuracy."
    )
    
    grading_table = doc.add_table(rows=1, cols=3)
    grading_table.style = 'Table Grid'
    hdr = grading_table.rows[0].cells
    hdr[0].text = 'Score (IoU)'
    hdr[1].text = 'Rating'
    hdr[2].text = 'Action'
    
    grades = [
        ("> 0.9", "Expert", "Immediate Hire. Fast-track to QA role."),
        ("0.7 - 0.9", "Competent", "Hire, but requires 1 week probation/monitoring."),
        ("< 0.7", "Fail", "Reject. Provide specific feedback (e.g., 'You consistently over-segmented the tumors').")
    ]
    for g in grades:
        row = grading_table.add_row().cells
        row[0].text = g[0]
        row[1].text = g[1]
        row[2].text = g[2]

    doc.add_heading('5. Feedback Loop', level=1)
    doc.add_paragraph("If a doctor fails, do not say 'You were wrong.'")
    doc.add_paragraph("Say: 'Your clinical diagnosis was likely correct, but for AI training purposes, the model requires a tighter boundary on the ROI. Please review the Gold Standard example attached.'")

    path = os.path.join(base_path, "Gold_Standard_Validation_Protocol.docx")
    doc.save(path)
    print(f"Created {path}")

def create_strategy():
    doc = Document()
    
    # Title
    heading = doc.add_heading('Operational Blueprint: Aya Medical Expert Network (MEN)', 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph("Confidential - Internal Strategy Document")
    doc.add_paragraph("\n")

    # Mission
    doc.add_heading('Mission', level=1)
    doc.add_paragraph(
        "Create a pre-vetted, on-demand bench of 50-100 medical professionals in Ghana "
        "who can deliver high-quality ground truth for AI models within 24 hours."
    )

    # Pillar 1
    doc.add_heading('Pillar 1: Sourcing Strategy & "The Prestige Pitch"', level=1)
    doc.add_heading('1. Specific Channels in Ghana', level=2)
    
    p = doc.add_paragraph(style='List Bullet')
    p.add_run("Teaching Hospitals (The Hubs):").bold = True
    p.add_run(" Focus on residents/house officers at Korle Bu (KBTH) and Komfo Anokye (KATH).")
    
    p = doc.add_paragraph(style='List Bullet')
    p.add_run("Medical Schools:").bold = True
    p.add_run(" Final-year students at UG Medical School and KNUST for Tier 1 tasks. Partner with FGMSA.")
    
    p = doc.add_paragraph(style='List Bullet')
    p.add_run("Professional WhatsApp Groups:").bold = True
    p.add_run(" Infiltrate alumni year groups with a 'Call for Specialists'.")

    doc.add_heading('2. The Pitch (The "Why")', level=2)
    doc.add_paragraph("Do not sell 'bounding boxes'. Sell 'Medical AI Consulting'.")
    points = [
        ("The Narrative:", "Help us build the dataset that ensures AI works for *our* demographic."),
        ("The Status Signal:", "Title: 'Medical AI Consultant'."),
        ("The Financials:", "Consulting fees paid per validated case.")
    ]
    for key, val in points:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(key).bold = True
        p.add_run(f" {val}")

    # Pillar 2
    doc.add_heading('Pillar 2: Training & Onboarding ("The White Coat Academy")', level=1)
    doc.add_heading('1. The Curriculum: "Medical AI Readiness Course"', level=2)
    doc.add_paragraph("Mandatory 2-hour async course.")
    
    modules = [
        ("Module A (The Why):", "Show models failing due to bad data vs succeeding with good data."),
        ("Module B (The Tools):", "Teach core mechanics (Segmentation = tracing)."),
        ("Module C (The Truth):", "How to handle ambiguity. 'If unsure, flag it.'")
    ]
    for key, val in modules:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(key).bold = True
        p.add_run(f" {val}")
        
    doc.add_heading('2. Assessment: "The Gold Standard Gauntlet"', level=2)
    doc.add_paragraph("Pass >0.9 IoU on 20 pre-labeled 'Gold Standard' images. 3 attempts max.")

    # Pillar 3
    doc.add_heading('Pillar 3: Engagement & Retention', level=1)
    doc.add_heading('1. Compensation Model', level=2)
    
    tiers = [
        ("Tier 1 (Students/Nurses):", "Per task/hour. High volume, lower complexity."),
        ("Tier 2 (Residents/GPs):", "Hourly. QA and definition."),
        ("Tier 3 (Specialists):", "Retainer Model ($100-200/mo) for availability.")
    ]
    for key, val in tiers:
        p = doc.add_paragraph(style='List Bullet')
        p.add_run(key).bold = True
        p.add_run(f" {val}")

    doc.add_heading('2. Community Building', level=2)
    doc.add_paragraph("Monthly 'Grand Rounds' newsletter, annual 'AI in Medicine' summit, and branded merchandise (scrub caps).")

    # Accelerators
    doc.add_heading('🚀 "Out of the Box" Accelerators', level=1)
    accelerators = [
        ("The 'Scribe' Model:", "Senior doctor dictates, junior annotator clicks."),
        ("Data Annotation Elective:", "Official 2-week rotation for med students."),
        ("Bounty Hunter Mode:", "Bonuses for rare pathology slides.")
    ]
    for key, val in accelerators:
        p = doc.add_paragraph(style='List Number')
        p.add_run(key).bold = True
        p.add_run(f" {val}")

    # Risks
    doc.add_heading('Risk Mitigation', level=1)
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    hdr[0].text = 'Risk'
    hdr[1].text = 'Mitigation'
    
    risks = [
        ("Data Privacy", "Strict VPN usage, disable screenshots."),
        ("God Complex", "Frame feedback as 'Model Calibration'."),
        ("Churn", "Non-competes for other AI companies only.")
    ]
    for r, m in risks:
        row = table.add_row().cells
        row[0].text = r
        row[1].text = m

    path = os.path.join(base_path, "Aya_Medical_Network_Strategy_Blueprint.docx")
    doc.save(path)
    print(f"Created {path}")

def create_framework():
    doc = Document()
    
    # Title
    heading = doc.add_heading('Aya Medical Expert Framework', 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph("Competency, Operations & Performance System")
    doc.add_paragraph("\n")

    # Section 1: Taxonomy of Expertise
    doc.add_heading('1. Taxonomy of Expertise (Classification System)', level=1)
    doc.add_paragraph(
        "A formal hierarchy defining roles, entry criteria, and responsibilities. "
        "This ensures the right level of medical expertise is applied to the right task complexity."
    )

    table = doc.add_table(rows=1, cols=4)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Level'
    hdr_cells[1].text = 'Role Title'
    hdr_cells[2].text = 'Typical Profile'
    hdr_cells[3].text = 'Core Responsibility'
    
    # Bold header
    for cell in hdr_cells:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    taxonomy_data = [
        ("Level 1", "Medical Annotator", "Medical Students (Final Year), Junior Nurses", "Bulk Labeling & First-Pass Annotation"),
        ("Level 2", "Medical Validator", "House Officers, Senior Nurses", "QA, Correction, & Review of Level 1 Output"),
        ("Level 3", "Clinical Adjudicator", "Residents (Specialist Trainees), GPs", "Edge Case Resolution & Disagreement Arbitration"),
        ("Level 4", "Principal Consultant", "Attendants, Consultants, Specialists", "Gold Standard Definition & Protocol Design")
    ]

    for level, title, profile, resp in taxonomy_data:
        row_cells = table.add_row().cells
        row_cells[0].text = level
        row_cells[1].text = title
        row_cells[2].text = profile
        row_cells[3].text = resp

    doc.add_paragraph("\n")

    # Section 2: Vetting Scorecard
    doc.add_heading('2. Medical Vetting Scorecard (Weighted Scoring)', level=1)
    doc.add_paragraph(
        "Applicants are not just 'hired'; they are graded. A minimum weighted score of 70/100 is required to join the network."
    )
    
    score_table = doc.add_table(rows=1, cols=3)
    score_table.style = 'Table Grid'
    hdr = score_table.rows[0].cells
    hdr[0].text = 'Dimension (Weight)'
    hdr[1].text = 'Criteria'
    hdr[2].text = 'Max Points'

    # Bold header
    for cell in hdr:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    score_data = [
        ("Clinical Expertise (40%)", "Years of Practice + Qualification Level (e.g., Specialist = 40, Student = 10)", "40"),
        ("Technical Precision (40%)", "'Gold Standard' Assessment Score (IoU). IoU 0.9 = 40pts, IoU 0.7 = 20pts.", "40"),
        ("Availability & Comms (20%)", "Response time to test invite (<24hrs = 10pts) + Wkly Capacity (>10hrs = 10pts)", "20")
    ]

    for dim, crit, pts in score_data:
        row = score_table.add_row().cells
        row[0].text = dim
        row[1].text = crit
        row[2].text = pts

    doc.add_paragraph("\n")

    # Section 3: Operational Matrix
    doc.add_heading('3. Operational Matrix (Rules of Engagement)', level=1)
    doc.add_paragraph("Strict protocols for how tasks are assigned and escalated.")

    ops_table = doc.add_table(rows=1, cols=2)
    ops_table.style = 'Table Grid'
    
    ops_data = [
        ("Gold Standard Creation", "ONLY Level 4 (Principal Consultants) can create the Ground Truth against which all others are measured."),
        ("Standard Workflow", "Level 1 (Annotator) -> Level 2 (Validator) -> Final Dataset."),
        ("Escalation Trigger", "If Level 2 disagrees with Level 1 by >15% variance (IoU < 0.85), the task is automatically routed to Level 3 (Adjudicator)."),
        ("Probationary Gate", "New entrants (Level 1) must have 100% of tasks reviewed by Level 2 for their first 50 tasks (Probation Period)."),
        ("Conflict Resolution", "If Level 3 is unsure, the case is flagged for the Monthly 'Grand Rounds' (Level 4 Consensus Meeting).")
    ]

    for rule, desc in ops_data:
        row = ops_table.add_row().cells
        row[0].text = rule
        row[1].text = desc
        # Bold the rule name
        for paragraph in row[0].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    doc.add_paragraph("\n")

    # Section 4: Performance & Rewards
    doc.add_heading('4. Performance & Rewards Framework', level=1)
    doc.add_paragraph("Incentivizing precision over speed.")

    reward_table = doc.add_table(rows=1, cols=2)
    reward_table.style = 'Table Grid'

    reward_data = [
        ("Base Rate", "Set per Level (e.g., L1: $X/hr, L4: $4X/hr)."),
        ("Precision Multiplier", "Consultants maintaining a rolling average IoU > 0.95 receive a 1.2x multiplier on their hourly rate for the next pay period."),
        ("Calibration Loop", "Consultants dropping below 0.75 IoU are suspended from 'Active Duty' and must retake the 'Gold Standard Gauntlet' (re-training)."),
        ("Referral Bounty", "Existing L3/L4 consultants receive a bonus for referring specialists who pass the Vetting Scorecard with >80 points.")
    ]

    for mech, detail in reward_data:
        row = reward_table.add_row().cells
        row[0].text = mech
        row[1].text = detail
        # Bold the mechanism
        for paragraph in row[0].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True

    path = os.path.join(base_path, "Aya_Medical_Expert_Framework.docx")
    doc.save(path)
    print(f"Created {path}")

if __name__ == "__main__":
    create_jd()
    create_outreach()
    create_guide()
    create_strategy()
    create_framework()
    
    # Remove the markdown file if it exists
    md_path = os.path.join(base_path, "Aya_Data_Medical_AI_Consultant_JD.md")
    if os.path.exists(md_path):
        os.remove(md_path)
        print(f"Removed {md_path}")
