import docx, os
doc = docx.Document(r'c:\Users\HP\OneDrive\Documents\AI-Academic-Project-Tracker\AI_Academic_Project_Tracker_Project_Report.docx')
shapes = doc.inline_shapes
print(f'Total inline images: {len(shapes)}')
for i, s in enumerate(shapes):
    print(f'  Image {i+1}: {s.width.inches:.2f}" x {s.height.inches:.2f}"')
size = os.path.getsize(r'c:\Users\HP\OneDrive\Documents\AI-Academic-Project-Tracker\AI_Academic_Project_Tracker_Project_Report.docx')
print(f'File size: {size/1024:.1f} KB')
print(f'Total paragraphs: {len(doc.paragraphs)}')
print(f'Total tables: {len(doc.tables)}')
