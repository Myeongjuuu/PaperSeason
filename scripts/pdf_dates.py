"""Explicit deadline extraction for registered official author PDFs."""
from io import BytesIO
import re
from pypdf import PdfReader

def extract_pdf_dates(content,c,url,parse):
    reader=PdfReader(BytesIO(content));text=re.sub(r'\s+',' ',' '.join(p.extract_text() or '' for p in reader.pages[:3]))
    if c['name']!='OHBM' or not re.search(r'OHBM\s+'+str(c['year']),text,re.I) or 'Abstract Submission' not in text:return []
    found=re.search(r'\bDeadline\s*:?\s*(?:[A-Za-z]+,?\s+)?([A-Za-z]+\s+\d{1,2},?\s+20\d{2},?\s+(?:at\s+)?\d{1,2}:\d{2}\s*[ap]\.?m\.?\s+EST)',text,re.I)
    if not found:return []
    value=parse(found[1])
    return [('abstract',value,url,'OHBM Abstract Submission Deadline | '+found[1])] if value else []
