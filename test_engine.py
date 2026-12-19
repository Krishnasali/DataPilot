import unittest
from PIL import Image, ImageDraw, ImageFont
from engine import CONFIG, analyze, ocr


class InvoiceTests(unittest.TestCase):
    def test_decimal_math(self):
        data='Subtotal 0.10\nTax 0.20\nTotal 0.30'
        self.assertEqual(analyze([],data,'Automatic')['metrics']['Check'],'Balanced')

    def test_mismatch(self):
        data=CONFIG['query'].replace('1,416','1,400')
        self.assertEqual(analyze([],data,'Automatic')['metrics']['Check'],'Mismatch')

    def test_repeated_total(self):
        result=analyze([],CONFIG['query']+'\nTotal 123','Automatic')
        self.assertEqual(result['rows'][-1][2],'Ambiguous')

    def test_raster_input(self):
        image=Image.new('RGB',(900,260),'white')
        font=ImageFont.truetype('DejaVuSans.ttf',46)
        ImageDraw.Draw(image).text((28,30),'Subtotal 100.00\nTax 20.00\nTotal 120.00',fill='black',font=font,spacing=20)
        self.assertIn('120.00',ocr(image,False))

    def test_pdf_reconciliation(self):
        from io import BytesIO
        image=Image.new('RGB',(960,400),'white')
        font=ImageFont.truetype('DejaVuSans.ttf',48)
        text='Invoice No: INV-2026\nDate: 2026-12-10\nSubtotal 120.00\nTax 20.00\nTotal 140.00'
        ImageDraw.Draw(image).text((50,28),text,fill='black',font=font,spacing=20)
        stream=BytesIO()
        image.save(stream,'PDF',resolution=216)
        report=analyze([('invoice.pdf',stream.getvalue())],'','Automatic')
        self.assertEqual(report['metrics']['Check'],'Balanced')
        self.assertEqual(report['metrics']['Total'],'140.00')
