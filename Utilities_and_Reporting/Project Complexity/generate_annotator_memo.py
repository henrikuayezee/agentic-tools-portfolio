"""
Tool: Project Complexity
Category: Utilities and Reporting
Description: A component of the Project Complexity tool.
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

def create_annotator_memo(output_file):
    doc = Document()
    
    # Title
    title = doc.add_heading('Annotator Incentive Program: Policy & Rates', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Introduction
    doc.add_paragraph("We are pleased to announce a finalized incentive structure designed to reward high performance and dedication. This structure ensures that top performers are recognized fairly based on the complexity of the work and sustained quality output.")
    
    # Affirmed General Rules
    doc.add_heading('Official Incentive Policy', level=1)
    
    policies = [
        "Eligibility is strictly for the top 2-3 performers per project.",
        "Incentives are applicable only to projects with a value of $4,000.00 or higher.",
        "Payouts are fixed amounts based on project complexity (Easy, Mid, Hard).",
        "Performance is measured by a combination of Quality Assurance (QA) Score, Time Per Task (TPT), and Throughput."
    ]
    
    for pol in policies:
        p = doc.add_paragraph(pol, style='List Bullet')
        
    doc.add_paragraph() # Spacing

    # Eligibility & Duration (New Section)
    doc.add_heading('Eligibility & Duration Requirements', level=1)
    doc.add_paragraph("To ensure fairness and meaningful contribution, the following criteria apply:")
    
    eligibility_rules = [
        "Minimum Duration: You must be actively working on the project for a minimum of 5 active days (or equivalent task volume) to qualify.",
        "Consistent Quality: You must maintain the minimum QA score continuously during your time on the project.",
        "Project Completion: Incentives are processed upon the successful completion and client acceptance of the project."
    ]
    
    for rule in eligibility_rules:
        doc.add_paragraph(rule, style='List Number')

    doc.add_paragraph()

    # Fixed Rate Table (Annotators Only)
    doc.add_heading('Incentive Rates (Fixed Amounts)', level=1)
    
    # L2 Annotator Table (Re-using data but formatted differently)
    table = doc.add_table(rows=4, cols=4)
    table.style = 'Light Shading Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    # Header
    headers = ['KPI Target', 'Easy Project', 'Mid Project', 'Hard Project']
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.paragraphs[0].runs[0].bold = True
        
    # Data
    data = [
        ('≥ 95% QA', 'GHS 81.00', 'GHS 136.00', 'GHS 190.00'),
        ('≥ 97% QA', 'GHS 136.00', 'GHS 190.00', 'GHS 244.00'),
        ('≥ 99% QA', 'GHS 190.00', 'GHS 244.00', 'GHS 298.00')
    ]
    
    for row_idx, row_data in enumerate(data, start=1):
        for col_idx, item in enumerate(row_data):
            table.cell(row_idx, col_idx).text = item

    doc.add_paragraph()

    # FAQ Section
    doc.add_heading('Frequently Asked Questions (FAQs)', level=1)
    
    faqs = [
        {
            "Q": "If I work on a project for only one day, am I eligible?",
            "A": "No. To ensure rewards go to sustained contributors, you must have worked on the project for at least 5 active days or completed a significant portion of volume defined by the project lead."
        },
        {
            "Q": "What if I am moved to another project by management?",
            "A": "If management moves you to support a critical need, your eligibility will not be voided. Your performance on the initial project will be pro-rated, or you will be assessed based on the project where you had the highest impact, to ensure you are not penalized for flexibility."
        },
        {
            "Q": "It takes time to learn a new project. Is it fair to compare me with someone who has been on it longer?",
            "A": "We account for 'ramp-up' time. Performance metrics for incentives are typically calculated after the initial learning curve period, or heavily weighted towards your peak performance weeks."
        },
        {
            "Q": "How are the Top 3 selected if we all have 99% quality?",
            "A": "If multiple annotators achieve the same QA tier, the tie-breaker is Throughput (volume of tasks completed) and Time Per Task (efficiency). The incentive goes to the most efficient high-quality contributors."
        }
    ]
    
    for faq in faqs:
        p_q = doc.add_paragraph()
        run_q = p_q.add_run(f"Q: {faq['Q']}")
        run_q.bold = True
        run_q.font.color.rgb = RGBColor(0, 51, 102) # Dark Blue
        
        p_a = doc.add_paragraph(f"A: {faq['A']}")
        p_a.paragraph_format.space_after = Pt(12)

    doc.save(output_file)
    print(f"Document saved to: {output_file}")

if __name__ == "__main__":
    output_path = r"C:\Users\Henry\Desktop\Project Complexity\Annotator_Incentive_Memo.docx"
    create_annotator_memo(output_path)
