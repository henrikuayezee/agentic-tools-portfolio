"""
Tool: Project Complexity
Category: Utilities and Reporting
Description: A component of the Project Complexity tool.
"""

import csv
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml

def create_executive_summary(csv_file, output_file):
    doc = Document()
    
    # Title
    title = doc.add_heading('Executive Summary: Project Complexity & Incentive Framework', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Introduction
    doc.add_paragraph('This document outlines the finalized incentive structure designed to reward high performance based on project complexity tiers (Easy, Mid, Hard) and key performance indicators (KPIs).')
    
    # General Rules / Notes Section
    doc.add_heading('General Incentive Rules', level=1)
    
    rules = [
        "Top 2-3 performers awarded based on their combined KPI scores (QA Score, TPT, Throughput).",
        "Incentives apply only to projects valued at +$4000.00.",
        "Payout rates are fixed based on the tier and performance level.",
        "QA/TL roles are rewarded only when the project is completed successfully (on-time delivery, met quality expectations)."
    ]
    
    for rule in rules:
        p = doc.add_paragraph(rule, style='List Bullet')
    
    doc.add_paragraph() # Add spacing

    # Function to create formatted table
    def create_incentive_table(role_title, base_income, data_rows):
        doc.add_heading(role_title, level=2)
        if base_income:
            p = doc.add_paragraph()
            run = p.add_run(f"Base Gross Income: {base_income}")
            run.bold = True
            run.font.color.rgb = RGBColor(0, 102, 204) # Dark Blue
        
        table = doc.add_table(rows=1, cols=4)
        table.style = 'Light Grid Accent 1'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Header Row
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'KPI Score (QA, TPT, Throughput)'
        hdr_cells[1].text = 'Easy Project'
        hdr_cells[2].text = 'Mid Project'
        hdr_cells[3].text = 'Hard Project'
        
        # Bold Header
        for cell in hdr_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
        
        # Data Rows
        for row_data in data_rows:
            row_cells = table.add_row().cells
            row_cells[0].text = row_data[0]
            row_cells[1].text = row_data[1]
            row_cells[2].text = row_data[2]
            row_cells[3].text = row_data[3]
            
        doc.add_paragraph() # Spacing after table

    # Percentage Table Data
    percentage_rows = [
        ("≥ 95%", "3%", "5%", "7%"),
        ("≥ 97%", "5%", "7%", "9%"),
        ("≥ 99%", "7%", "9%", "11%")
    ]
    create_incentive_table("Incentive Percentage Structure", None, percentage_rows)

    # L2 Annotator Table
    l2_rows = [
        ("≥ 95%", "GHS 81", "GHS 136", "GHS 190"),
        ("≥ 97%", "GHS 136", "GHS 190", "GHS 244"),
        ("≥ 99%", "GHS 190", "GHS 244", "GHS 298")
    ]
    create_incentive_table("L2 Annotator Incentives", "GHS 2,712.00", l2_rows)

    # QA Table
    qa_rows = [
        ("≥ 95%", "GHS 126", "GHS 211", "GHS 295"),
        ("≥ 97%", "GHS 211", "GHS 295", "GHS 379"),
        ("≥ 99%", "GHS 295", "GHS 379", "GHS 464")
    ]
    create_incentive_table("QA Role Incentives", "GHS 4,213.84", qa_rows)

    # TL Table
    tl_rows = [
        ("≥ 95%", "GHS 200", "GHS 333", "GHS 466"),
        ("≥ 97%", "GHS 333", "GHS 466", "GHS 599"),
        ("≥ 99%", "GHS 466", "GHS 599", "GHS 733")
    ]
    create_incentive_table("Team Lead (TL) Incentives", "GHS 6,659.62", tl_rows)

    # Methodology Section
    doc.add_heading('METHODOLOGY NOTE', level=1)
    doc.add_paragraph('The incentive amounts are calculated based on the percentage of the gross income for each role, applied according to the project complexity and performance tier.')
    
    doc.save(output_file)
    print(f"Document saved to: {output_file}")

if __name__ == "__main__":
    csv_path = r"C:\Users\Henry\Desktop\Project Complexity\20260126_AYA_OPS_Project-Complexity-Scoring-Sheet-v1.0 - FINAL.csv"
    output_path = r"C:\Users\Henry\Desktop\Project Complexity\Executive_Summary_Incentives.docx"
    create_executive_summary(csv_path, output_path)
