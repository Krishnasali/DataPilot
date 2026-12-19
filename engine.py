"""Recover invoice fields and flag arithmetic inconsistencies for review."""
from decimal import Decimal
from io import BytesIO
import re
import subprocess

from PIL import Image, ImageOps

CONFIG = dict(name='VisionOCR', title='Invoice review', action='Extract fields',
              description='Read invoices, inspect source lines and reconcile subtotal, tax and total.',
              accept='.pdf,.jpg,.jpeg,.png,.txt',prompt='Invoice text · uploads take precedence',
              modes=['Automatic','High contrast'],
              query="""ORCHARD SUPPLY
Invoice No: INV-0218
Date: 2026-09-12
Packing material   2 x 450.00
Labels             1 x 300.00
Subtotal: 1,200.00
Tax: 216.00
Grand Total: 1,416.00""")


def ocr(image, contrast):
    if image.width*image.height>18000000:
        raise ValueError('Use images below 18 megapixels.')
    mono=ImageOps.autocontrast(ImageOps.exif_transpose(image).convert('L'))
    if contrast:
        mono=mono.point(lambda p: 255 if p>155 else 0)
    buffer=BytesIO()
    mono.save(buffer,'PNG')
    result=subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm','6'],
                          input=buffer.getvalue(), capture_output=True,check=True,timeout=35)
    return result.stdout.decode('utf-8')


def read(name,data,contrast):
    if name.lower().endswith('.txt'):
        return data.decode('utf-8-sig')
    if not name.lower().endswith('.pdf'):
        return ocr(Image.open(BytesIO(data),formats=['JPEG','PNG']),contrast)
    import pypdfium2 as pdfium
    doc=pdfium.PdfDocument(data)
    try:
        if len(doc)>6:
            raise ValueError('Upload a single invoice with up to six pages.')
        pieces=[]
        for page in doc:
            width,height=page.get_size()
            scale=min(3,3000/max(width,height))
            pieces.append(ocr(page.render(scale=scale).to_pil(),contrast))
        return '\n'.join(pieces)
    finally:
        doc.close()


RULES={
    'Invoice':r'^(?:invoice|bill)\s*(?:number|no\.?|#|id)?\s*[:#-]?\s*([a-z0-9][a-z0-9/-]{2,})$',
    'Date':r'^(?:invoice\s+)?date\s*:?\s*(\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4})$',
    'Subtotal':r'^sub[\s-]*total\b',
    'Tax':r'^(?:sales tax|tax|gst|vat|igst)\b',
    'Total':r'^(?:grand total|total(?: due| amount)?|amount due)\b'
}


def extract(text):
    fields={}
    for line in text.splitlines():
        line=line.strip()
        for key,pattern in RULES.items():
            match=re.search(pattern,line,re.I)
            if not match:
                continue
            if key in ('Invoice','Date'):
                value=match[1]
            else:
                money=re.search(r'(?<![\d.])(-?\d[\d,]*(?:\.\d{1,2})?)\s*(?:INR|USD)?$',line,re.I)
                if not money:
                    continue
                value=Decimal(money[1].replace(',',''))
                if abs(value)>10**12:
                    raise ValueError('Amount outside demo range.')
            fields.setdefault(key,[]).append((value,line))
    return fields


def analyze(files,query,mode):
    text=read(*files[0],mode=='High contrast') if files else query
    if not text.strip():
        raise ValueError('No readable text. Try high contrast or paste the invoice.')
    fields=extract(text)
    rows, amounts=[],{}
    for key in RULES:
        found=fields.get(key,[])
        if len(found)==1:
            value,line=found[0]
            rows.append([key,str(value),'Read',line])
            if isinstance(value,Decimal):
                amounts[key]=value
        else:
            rows.append([key,'—','Ambiguous' if found else 'Missing',' | '.join(v[1] for v in found[:3])])
    status='Incomplete'
    summary='A unique subtotal, tax and total are required to reconcile this invoice.'
    if len(amounts)==3:
        diff=amounts['Total']-amounts['Subtotal']-amounts['Tax']
        status='Balanced' if not diff else 'Mismatch'
        summary=f'Total minus subtotal and tax equals {diff:.2f}. Confirm the source lines before using these amounts.'
    return dict(heading='Amount reconciliation',summary=summary, detail=text[:3500],
                metrics={'Read fields':f'{sum(len(v)==1 for v in fields.values())}/5','Check':status,
                         'Total':str(amounts.get('Total','—'))},
                columns=['Field','Value','Status','Source line'],rows=rows,
                chart=[[k,float(v)] for k,v in amounts.items()],
                note='One invoice per upload. Discounts, split taxes and currency conversions require manual reconciliation.')
