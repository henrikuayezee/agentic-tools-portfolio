"""
Tool: Project Complexity
Category: Utilities and Reporting
Description: A component of the Project Complexity tool.
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

def create_exec_brief_annotator_incentives(output_file):
    doc = Document()
    
    # Title
    title = doc.add_heading('Executive Brief: Annotator Incentive Implementation Strategy', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Introduction
    doc.add_paragraph("This document outlines the finalized strategy for implementing incentive pay for L2 Annotators. The focus is on a fixed-rate model based on project complexity to drive high performance and retention.")
    
    # Core Policy Framework
    doc.add_heading('1. Confirmed Incentive Policy Rules', level=1)
    
    policies = [
        "Eligibility Scope: Strictly limited to the Top 2-3 performers per project.",
        "Project Valuation Threshold: Incentives apply only to projects valued at +$4,000.00.",
        "Payout Structure: Fixed flat rates (GHS) based on project complexity tiers (Easy/Mid/Hard). No percentage-based calculations will be communicated to annotators.",
        "Performance Metrics: Composite score of Quality Assurance (QA) accuracy (>95%), Time Per Task (TPT), and Throughput."
    ]
    
    for pol in policies:
        p = doc.add_paragraph(pol, style='List Bullet')
        
    doc.add_paragraph() # Spacing

    # Financial Structure
    doc.add_heading('2. Approved Financial Structure (Fixed Rates)', level=1)
    doc.add_paragraph("The following fixed rates have been established for L2 Annotators based on performance tiers:")
    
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

    # Eligibility & Fairness Controls
    doc.add_heading('3. Eligibility & Fairness Controls', level=1)
    doc.add_paragraph("To address potential disputes regarding project duration and management-initiated transfers, the following controls will be implemented:")
    
    controls = [
        ("Minimum Duration Requirement", "Annotators must work on a project for a minimum of 5 active days (or equivalent volume) to qualify. 'One-day' contributions are ineligible."),
        ("Management Transfers (75% Rule)", "To prevent unfair 'double-dipping', an annotator must have completed at least 75% of the assigned work/duration on a project to be eligible for its incentive. If moved before 75%, eligibility transfers fully to the new project."),
        ("No Dual Incentives", "Annotators splitting time (e.g., 1 week Project A, 3 weeks Project B) will generally only be eligible for the primary project where they met the 75% threshold, ensuring fairness to full-time contributors."),
        ("Ramp-Up Periods", "Performance metrics will account for learning curves by weighting peak performance weeks more heavily than initial training days.")
    ]
    
    for title, desc in controls:
        p = doc.add_paragraph()
        run = p.add_run(f"{title}: ")
        run.bold = True
        p.add_run(desc)

    doc.add_paragraph()

    # Anticipated Annotator Questions (Risk Mitigation)
    doc.add_heading('4. Communication Strategy: Anticipated Questions & Responses', level=1)
    doc.add_paragraph("We anticipate the following questions from the annotator pool and have prepared standard responses:")
    
    faqs = [
        {
            "Risk": "Complaint about short-term work ineligibility",
            "Q": "'I worked heavily for one day, why no incentive?'",
            "Response": "Policy: Incentives reward sustained contribution. Minimum 5-day active engagement required."
        },
        {
            "Risk": "Fear of being moved by managers",
            "Q": "'If I get moved to a new project, do I lose my chance?'",
            "Response": "Policy: No penalty. We will assess your eligibility based on where you had the highest impact or pro-rate if applicable."
        },
        {
            "Risk": "Perceived unfairness of learning curves",
            "Q": "'New projects are harder to get 99% on initially.'",
            "Response": "Policy: Metrics account for ramp-up. We evaluate stability/mastery, not just day-one performance."
        },
        {
            "Risk": "Tie-Breaker Disputes",
            "Q": "'We both got 99%, why did they get the bonus?'",
            "Response": "Policy: Throughput (Volume) and Efficiency (TPT) act as the final tie-breakers for top performers."
        }
    ]
    
    for faq in faqs:
        p_risk = doc.add_paragraph()
        run_risk = p_risk.add_run(f"Issue: {faq['Risk']}")
        run_risk.bold = True
        run_risk.font.color.rgb = RGBColor(192, 0, 0) # Dark Red for internal risk note
        
        p_q = doc.add_paragraph(f"Likely Question: {faq['Q']}")
        p_q.paragraph_format.left_indent = Inches(0.25)
        
        p_a = doc.add_paragraph(f"Planned Response: {faq['Response']}")
        p_a.paragraph_format.left_indent = Inches(0.25)
        p_a.paragraph_format.space_after = Pt(12)

    doc.save(output_file)
    print(f"Document saved to: {output_file}")

if __name__ == "__main__":
    output_path = r"C:\Users\Henry\Desktop\Project Complexity\Exec_Brief_Annotator_Incentive_Strategy.docx"
    create_exec_brief_annotator_incentives(output_path)
