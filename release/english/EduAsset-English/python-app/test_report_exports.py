import sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import report_exports

class ReportExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name);self.db=self.root/'test.sqlite';self.out=self.root/'exports'
        c=sqlite3.connect(self.db)
        c.executescript("""
        CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT);
        CREATE TABLE locations(id INTEGER PRIMARY KEY,name TEXT);
        CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT,category_id INTEGER,location_id INTEGER,assigned_to TEXT,status TEXT,condition TEXT,serial_number TEXT,purchase_date TEXT,purchase_price INTEGER,supplier TEXT,purchase_order TEXT,warranty_expiry TEXT,funding_source TEXT,expected_life_months INTEGER,archived INTEGER DEFAULT 0);
        INSERT INTO categories VALUES(1,'تجهیزات رایانه‌ای');
        INSERT INTO locations VALUES(1,'آزمایشگاه رایانه');
        INSERT INTO assets VALUES(1,'EDU-001','رایانه رومیزی آزمایشگاه ۱',1,1,'مسئول آزمایشگاه رایانه','فعال','سالم','SN-001','2026-01-01',125000000,'تأمین‌کننده نمونه','PO-001','2027-01-01','بودجه آموزشی',60,0);
        """);c.commit();c.close()
    def tearDown(self):self.tmp.cleanup()
    def test_xlsx_export_contains_register_and_summary(self):
        path=report_exports.export_xlsx(self.db,self.out)
        self.assertTrue(path.is_file());self.assertEqual(path.stat().st_mode & 0o777,0o600)
        from openpyxl import load_workbook
        wb=load_workbook(path,data_only=True)
        self.assertEqual(wb['فهرست تجهیزات']['A4'].value,'EDU-001')
        self.assertEqual(wb['خلاصه']['B2'].value,1)
        self.assertTrue(wb['فهرست تجهیزات'].sheet_view.rightToLeft)

    def test_english_xlsx_export_uses_ltr_and_usd_labels(self):
        path=report_exports.export_xlsx(self.db,self.out,language="en")
        from openpyxl import load_workbook
        wb=load_workbook(path,data_only=True)
        self.assertEqual(wb.sheetnames,["Asset Register","Summary"])
        self.assertEqual(wb["Asset Register"]["A3"].value,"Asset Code")
        self.assertEqual(wb["Asset Register"]["J3"].value,"Purchase Price (USD)")
        self.assertEqual(wb["Asset Register"]["C4"].value,"Computers & Peripherals")
        self.assertEqual(wb["Asset Register"]["B4"].value,"Laboratory Desktop Computer 1")
        self.assertEqual(wb["Asset Register"]["D4"].value,"Computer Lab")
        self.assertEqual(wb["Asset Register"]["E4"].value,"Computer Lab Manager")
        self.assertEqual(wb["Asset Register"]["F4"].value,"Active")
        self.assertEqual(wb["Asset Register"]["G4"].value,"Good")
        self.assertEqual(wb["Asset Register"]["J4"].number_format,"$#,##0.00")
        self.assertFalse(wb["Asset Register"].sheet_view.rightToLeft)
        self.assertEqual(wb["Summary"]["A1"].value,"Metric")
        self.assertEqual(wb["Summary"]["A3"].value,"Total purchase value (USD)")

    def test_english_pdf_export(self):
        path=report_exports.export_pdf(self.db,self.out,language="en")
        self.assertTrue(path.is_file())
        self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
        self.assertGreater(path.stat().st_size,3000)

    def test_persian_pdf_export(self):
        path=report_exports.export_pdf(self.db,self.out)
        self.assertTrue(path.is_file())
        self.assertTrue(path.read_bytes().startswith(b'%PDF-'))
        self.assertGreater(path.stat().st_size,3000)

if __name__=='__main__':unittest.main()
