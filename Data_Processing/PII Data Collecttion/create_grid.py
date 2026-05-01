"""
Tool: PII Data Collecttion
Category: Data Processing
Description: A component of the PII Data Collecttion tool.
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader, PdfWriter
import io

def create_grid_pdf(output_filename):
    c = canvas.Canvas(output_filename, pagesize=A4)
    width, height = A4
    c.setFont("Helvetica", 8)
    # Draw vertical lines
    for x in range(0, int(width), 50):
        c.line(x, 0, x, height)
        c.drawString(x, 10, str(x))
        c.drawString(x, height-10, str(x))
        for y in range(0, int(height), 50):
             c.drawString(x, y, f"{x},{y}")

    # Draw horizontal lines
    for y in range(0, int(height), 50):
        c.line(0, y, width, y)
        c.drawString(10, y, str(y))
        c.drawString(width-20, y, str(y))
    
    c.save()

def overlay_grid_on_pdf(input_pdf, output_pdf):
    # Create the grid
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)
    width, height = A4
    c.setFont("Helvetica", 6)
    c.setStrokeColorRGB(1, 0, 0) # Red
    c.setFillColorRGB(1, 0, 0)
    
    # Grid steps
    step = 40
    for x in range(0, int(width), step):
        c.line(x, 0, x, height)
        for y in range(0, int(height), step):
            if x == 0:
                c.line(0, y, width, y)
            c.drawString(x + 2, y + 2, f"{x},{y}")
            
    c.save()
    packet.seek(0)
    grid_pdf = PdfReader(packet)
    
    original_pdf = PdfReader(input_pdf)
    writer = PdfWriter()
    
    # Overlay on second page (index 1) for inspection
    page = original_pdf.pages[1]
    page.merge_page(grid_pdf.pages[0])
    writer.add_page(page)
    
    with open(output_pdf, "wb") as fstream:
        writer.write(fstream)

if __name__ == "__main__":
    overlay_grid_on_pdf("241123-Common Deposit Account Opening Form_ English.pdf", "sbi_grid.pdf")
    overlay_grid_on_pdf("download.pdf", "hdfc_grid.pdf")
