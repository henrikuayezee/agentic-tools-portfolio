"""
Tool: Project Complexity
Category: Utilities and Reporting
Description: A component of the Project Complexity tool.
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re

def add_markdown_to_docx(md_file, docx_file):
    """Convert markdown file to Word document with formatting"""
    
    # Read markdown file
    with open(md_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Create document
    doc = Document()
    
    # Process line by line
    lines = content.split('\n')
    i = 0
    in_table = False
    table_data = []
    in_code_block = False
    code_lines = []
    
    while i < len(lines):
        line = lines[i]
        
        # Handle code blocks
        if line.strip().startswith('```'):
            if not in_code_block:
                in_code_block = True
                code_lines = []
            else:
                # End of code block
                in_code_block = False
                if code_lines:
                    p = doc.add_paragraph()
                    run = p.add_run('\n'.join(code_lines))
                    run.font.name = 'Courier New'
                    run.font.size = Pt(9)
                    p.paragraph_format.left_indent = Inches(0.5)
            i += 1
            continue
        
        if in_code_block:
            code_lines.append(line)
            i += 1
            continue
        
        # Handle tables
        if '|' in line and not line.strip().startswith('#'):
            if not in_table:
                in_table = True
                table_data = []
            
            # Parse table row
            cells = [cell.strip() for cell in line.split('|')]
            cells = [c for c in cells if c]  # Remove empty cells
            
            # Skip separator rows
            if all(set(cell.strip()) <= {'-', ':'} for cell in cells if cell.strip()):
                i += 1
                continue
            
            table_data.append(cells)
            i += 1
            continue
        else:
            # End of table
            if in_table and table_data:
                # Create table
                table = doc.add_table(rows=len(table_data), cols=len(table_data[0]))
                table.style = 'Light Grid Accent 1'
                
                for row_idx, row_data in enumerate(table_data):
                    for col_idx, cell_data in enumerate(row_data):
                        if col_idx < len(table.rows[row_idx].cells):
                            cell = table.rows[row_idx].cells[col_idx]
                            cell.text = cell_data
                            # Bold header row
                            if row_idx == 0:
                                cell.paragraphs[0].runs[0].bold = True
                
                doc.add_paragraph()  # Add space after table
                in_table = False
                table_data = []
        
        # Handle headings
        if line.startswith('#'):
            level = len(re.match(r'^#+', line).group())
            text = line.lstrip('#').strip()
            
            if level == 1:
                p = doc.add_heading(text, level=1)
            elif level == 2:
                p = doc.add_heading(text, level=2)
            elif level == 3:
                p = doc.add_heading(text, level=3)
            else:
                p = doc.add_heading(text, level=4)
        
        # Handle horizontal rules
        elif line.strip() == '---':
            p = doc.add_paragraph()
            p.add_run('_' * 80)
        
        # Handle blockquotes
        elif line.startswith('>'):
            text = line.lstrip('>').strip()
            # Remove markdown bold markers
            text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            p = doc.add_paragraph(text)
            p.paragraph_format.left_indent = Inches(0.5)
            run = p.runs[0]
            run.italic = True
            run.font.color.rgb = RGBColor(100, 100, 100)
        
        # Handle bullet points
        elif line.strip().startswith('- ') or line.strip().startswith('* '):
            text = re.sub(r'^[\s\-\*]+', '', line).strip()
            # Handle checkboxes
            if text.startswith('[x]'):
                text = '✓ ' + text[3:].strip()
            elif text.startswith('[ ]'):
                text = '☐ ' + text[3:].strip()
            
            # Remove markdown formatting
            text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            text = re.sub(r'`(.+?)`', r'\1', text)
            
            doc.add_paragraph(text, style='List Bullet')
        
        # Handle numbered lists
        elif re.match(r'^\d+\.', line.strip()):
            text = re.sub(r'^\d+\.\s*', '', line).strip()
            text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            doc.add_paragraph(text, style='List Number')
        
        # Handle regular paragraphs
        elif line.strip():
            if not in_table:
                text = line.strip()
                # Handle inline formatting
                p = doc.add_paragraph()
                
                # Split by bold markers
                parts = re.split(r'(\*\*.*?\*\*)', text)
                for part in parts:
                    if part.startswith('**') and part.endswith('**'):
                        run = p.add_run(part[2:-2])
                        run.bold = True
                    else:
                        # Handle inline code
                        code_parts = re.split(r'(`.*?`)', part)
                        for code_part in code_parts:
                            if code_part.startswith('`') and code_part.endswith('`'):
                                run = p.add_run(code_part[1:-1])
                                run.font.name = 'Courier New'
                                run.font.size = Pt(10)
                            else:
                                p.add_run(code_part)
        
        # Handle empty lines
        else:
            if not in_table:
                doc.add_paragraph()
        
        i += 1
    
    # Save document
    doc.save(docx_file)
    print(f"Document saved to: {docx_file}")

if __name__ == "__main__":
    md_file = r"C:\Users\Henry\Desktop\Project Complexity\project_complexity_framework.md"
    docx_file = r"C:\Users\Henry\Desktop\Project Complexity\project_complexity_framework.docx"
    
    add_markdown_to_docx(md_file, docx_file)
