import sqlite3,sys,tempfile,unittest,shutil,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import receipt_pdf

class ReceiptLocalizationTests(unittest.TestCase):
    def setUp(self):
        self.previous_root=receipt_pdf.ROOT
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name); self.db=self.root/'test.sqlite'; self.out=self.root/'receipts'; self.out.mkdir(parents=True)
        c=sqlite3.connect(self.db)
        c.executescript("""
        CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT,serial_number TEXT);
        CREATE TABLE asset_loans(id INTEGER PRIMARY KEY,asset_id INTEGER,borrower_type TEXT,borrower_name TEXT,borrower_code TEXT,purpose TEXT,checkout_at TEXT,due_date TEXT,returned_at TEXT,condition_out TEXT,condition_in TEXT,signed_by TEXT,signature_data TEXT,photo_path TEXT,status TEXT,notes TEXT);
        INSERT INTO assets VALUES(1,'EDU-001','رایانه رومیزی آزمایشگاه ۱','SN-001');
        INSERT INTO asset_loans(id,asset_id,borrower_type,borrower_name,borrower_code,purpose,checkout_at,due_date,condition_out,signed_by,status)
        VALUES(1,1,'کارمند','علی رضایی','T-001','امانت تجهیزات آموزشی','2026-12-01','2026-12-10','سالم','حسین کریمی','امانت');
        """)
        c.commit();c.close()
        receipt_pdf.DB=self.db; receipt_pdf.OUT=self.out; receipt_pdf.ROOT=self.root
        (self.root/'data'/'signatures').mkdir(parents=True)
    def tearDown(self):
        receipt_pdf.ROOT=self.previous_root
        self.tmp.cleanup()
    def test_english_receipt_is_rendered_in_english(self):
        path=receipt_pdf.receipt(1,language='en')
        self.assertTrue(path.read_bytes().startswith(b'%PDF-'))
        self.assertGreater(path.stat().st_size,1000)
        if shutil.which('pdftotext'):
            result=subprocess.run(['pdftotext',str(path),'-'],capture_output=True,text=True,check=True)
            self.assertIn('Equipment Handover',result.stdout)
            self.assertIn('Laboratory Desktop Computer 1',result.stdout)
            self.assertIn('Ali Rezaei',result.stdout)
            self.assertNotRegex(result.stdout,'[\u0600-\u06FF]')
    def test_receipt_embeds_signature_and_integrity_digest(self):
        surface=receipt_pdf.cairo.ImageSurface(receipt_pdf.cairo.FORMAT_ARGB32,24,16)
        ctx=receipt_pdf.cairo.Context(surface); ctx.set_source_rgb(0.1,0.2,0.3); ctx.paint()
        sig=self.root/'data'/'signatures'/'loan-1.png'; surface.write_to_png(str(sig))
        c=sqlite3.connect(self.db); c.execute("UPDATE asset_loans SET signature_data=? WHERE id=1",('data/signatures/loan-1.png',)); c.commit(); c.close()
        path=receipt_pdf.receipt(1,language='en')
        self.assertTrue(path.read_bytes().startswith(b'%PDF-'))
        if shutil.which('pdftotext'):
            result=subprocess.run(['pdftotext',str(path),'-'],capture_output=True,text=True,check=True)
            self.assertIn('Signature image SHA-256:',result.stdout)
            self.assertIn('not a certificate-based digital signature',result.stdout)
    def test_receipt_rejects_signature_path_outside_signature_store(self):
        c=sqlite3.connect(self.db); c.execute("UPDATE asset_loans SET signature_data=? WHERE id=1",('../../outside.png',)); c.commit(); c.close()
        path=receipt_pdf.receipt(1,language='en')
        self.assertTrue(path.read_bytes().startswith(b'%PDF-'))
        if shutil.which('pdftotext'):
            result=subprocess.run(['pdftotext',str(path),'-'],capture_output=True,text=True,check=True)
            self.assertIn('No captured',result.stdout)
    def test_persian_receipt_still_works(self):
        path=receipt_pdf.receipt(1,language='fa')
        self.assertTrue(path.read_bytes().startswith(b'%PDF-'))

if __name__=='__main__': unittest.main()
