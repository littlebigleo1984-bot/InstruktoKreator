import os
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def export_to_docx(data, output_path):
    doc = Document()
    
    title = doc.add_heading('Instrukcja krok po kroku', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    for i, (img_path, comment) in enumerate(data, start=1):
        doc.add_heading(f'Krok {i}', level=2)
        
        if os.path.exists(img_path):
            doc.add_picture(img_path, width=Inches(6.5))
        
        p = doc.add_paragraph()
        if comment:
            run = p.add_run(f"{comment}")
            run.font.size = Pt(12)
        else:
            ...
            
        doc.add_page_break()
            
    doc.save(output_path)
    print(f"Instrukcja pomyślnie wygenerowana: {output_path}")
