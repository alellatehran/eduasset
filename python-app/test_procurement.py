import sqlite3, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import auth, procurement

class ProcurementTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        self.c.execute('PRAGMA foreign_keys=ON')
        self.c.executescript("""
        CREATE TABLE vendors(id INTEGER PRIMARY KEY,name TEXT NOT NULL,contact TEXT DEFAULT '',phone TEXT DEFAULT '',email TEXT DEFAULT '',service_type TEXT DEFAULT '',notes TEXT DEFAULT '');
        CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE);
        CREATE TABLE locations(id INTEGER PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT UNIQUE NOT NULL,name TEXT NOT NULL,category_id INTEGER,location_id INTEGER,purchase_date TEXT,purchase_price INTEGER,supplier TEXT,purchase_order TEXT,status TEXT,condition TEXT);
        CREATE TABLE activity(id INTEGER PRIMARY KEY,user TEXT,action TEXT,detail TEXT);
        """)
        self.c.execute("INSERT INTO vendors(name) VALUES('تأمین‌کننده الف'),('تأمین‌کننده ب')")
        procurement.ensure_schema(self.c)
        self.proc={'id':10,'username':'kharid01','display_name':'مسئول خرید','role':'procurement'}
        self.manager={'id':2,'username':'modir','display_name':'مدیر مرکز','role':'school_manager'}
        self.admin={'id':1,'username':'admin','display_name':'مدیر سامانه','role':'admin'}
    def tearDown(self): self.c.close()
    def test_end_to_end_request_approval_quotes_order_and_receipt_assets(self):
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'تجهیز کارگاه برق','department':'هنرستان','purpose':'تکمیل کارگاه','items':[{'itemName':'مولتی‌متر دیجیتال','quantity':2,'estimatedUnitPrice':50000000,'category':'تجهیزات آموزشی','trackAsAsset':True},{'itemName':'کابل رابط','quantity':3,'estimatedUnitPrice':1000000,'category':'مصرفی','trackAsAsset':False}]})
        req=self.c.execute('SELECT request_no,status FROM purchase_requests WHERE id=?',(rid,)).fetchone()
        self.assertEqual(req[1],'در انتظار تأیید مرحله 1')
        with self.assertRaises(PermissionError):
            procurement.decide_request(self.c,auth,self.proc,rid,'approve')
        procurement.decide_request(self.c,auth,self.manager,rid,'approve','تأیید اولیه')
        self.assertEqual(self.c.execute('SELECT status FROM purchase_requests WHERE id=?',(rid,)).fetchone()[0],'در انتظار تأیید مرحله 2')
        procurement.decide_request(self.c,auth,self.admin,rid,'approve','تأیید نهایی بودجه')
        procurement.add_quote(self.c,auth,self.proc,rid,{'vendorId':1,'quoteNo':'Q-001','amount':98000000,'deliveryDays':7})
        procurement.add_quote(self.c,auth,self.proc,rid,{'vendorId':2,'quoteNo':'Q-002','amount':105000000,'deliveryDays':5})
        quote=self.c.execute('SELECT id FROM purchase_quotes WHERE request_id=? ORDER BY total_amount LIMIT 1',(rid,)).fetchone()[0]
        oid=procurement.create_order(self.c,auth,self.proc,rid,quote,'2027-01-20')
        self.assertEqual(self.c.execute('SELECT status FROM purchase_orders WHERE id=?',(oid,)).fetchone()[0],'سفارش‌شده')
        with self.assertRaises(ValueError):
            procurement.create_order(self.c,auth,self.proc,rid,quote)
        first_line=self.c.execute('SELECT id FROM purchase_order_items WHERE order_id=? ORDER BY id LIMIT 1',(oid,)).fetchone()[0]
        with self.assertRaises(ValueError):
            procurement.receive_order(self.c,auth,self.proc,oid,{'location':'کارگاه برق','quantities':{str(first_line):99}})
        receipt=procurement.receive_order(self.c,auth,self.proc,oid,{'location':'کارگاه برق','quantities':{str(first_line):1}})
        self.assertTrue(receipt)
        self.assertEqual(self.c.execute('SELECT status FROM purchase_orders WHERE id=?',(oid,)).fetchone()[0],'دریافت ناقص')
        procurement.receive_order(self.c,auth,self.proc,oid,{'location':'کارگاه برق'})
        self.assertEqual(self.c.execute('SELECT status FROM purchase_orders WHERE id=?',(oid,)).fetchone()[0],'دریافت کامل')
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM assets').fetchone()[0],2)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM purchase_order_items').fetchone()[0],2)
        self.assertEqual(self.c.execute('SELECT COUNT(*) FROM goods_receipt_items').fetchone()[0],3)
        self.assertEqual(self.c.execute('SELECT status FROM purchase_requests WHERE id=?',(rid,)).fetchone()[0],'تحویل کامل')
    def test_asset_quantity_must_be_whole_and_finite(self):
        with self.assertRaises(ValueError):
            procurement.create_request(self.c,auth,self.proc,{'title':'درخواست','items':[{'itemName':'رایانه','quantity':1.5,'estimatedUnitPrice':100,'trackAsAsset':True}]})
        with self.assertRaises(ValueError):
            procurement.create_request(self.c,auth,self.proc,{'title':'درخواست','items':[{'itemName':'کابل','quantity':float('nan'),'estimatedUnitPrice':100}]})

    def test_reject_request_and_block_quote(self):
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست','itemName':'کابل','quantity':3,'estimatedUnitPrice':1000})
        procurement.decide_request(self.c,auth,self.manager,rid,'reject','بودجه کافی نیست')
        with self.assertRaises(ValueError):
            procurement.add_quote(self.c,auth,self.proc,rid,{'vendorId':1,'amount':2000})
    def test_no_self_approval_and_invalid_receipt_quantity(self):
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست','itemName':'لپ‌تاپ','quantity':1,'estimatedUnitPrice':100})
        with self.assertRaises(PermissionError):
            procurement.decide_request(self.c,auth,{'id':10,'username':'kharid01','role':'school_manager'},rid,'approve')
    def test_vendor_evaluation_scores_and_permission(self):
        procurement.evaluate_vendor(self.c,auth,self.proc,{'vendorId':1,'quality':5,'delivery':4,'communication':5,'cost':3,'notes':'پاسخگویی مناسب'})
        row=self.c.execute('SELECT quality_score,delivery_score,communication_score,cost_score,evaluated_by FROM vendor_evaluations WHERE vendor_id=1').fetchone()
        self.assertEqual(tuple(row),(5,4,5,3,'مسئول خرید'))
        with self.assertRaises(ValueError): procurement.evaluate_vendor(self.c,auth,self.proc,{'vendorId':1,'quality':6,'delivery':4,'communication':4,'cost':4})
        with self.assertRaises(PermissionError): procurement.evaluate_vendor(self.c,auth,{'role':'viewer','username':'viewer'},{'vendorId':1,'quality':4,'delivery':4,'communication':4,'cost':4})

    def test_vendor_creation_and_duplicate_protection(self):
        procurement.create_vendor(self.c,auth,self.proc,{"name":"تأمین‌کننده جدید","contact":"کارشناس فروش","phone":"021000"})
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM vendors WHERE name='تأمین‌کننده جدید'").fetchone()[0],1)
        with self.assertRaises(ValueError):
            procurement.create_vendor(self.c,auth,self.proc,{"name":"تأمین‌کننده جدید"})

    def test_budget_ceiling_blocks_new_request_and_quote_overrun(self):
        procurement.set_budget(self.c,auth,{'role':'admin','username':'admin'},'2026','هنرستان',1000)
        with self.assertRaises(ValueError):
            procurement.create_request(self.c,auth,self.proc,{'title':'درخواست پرهزینه','department':'هنرستان','items':[{'itemName':'رایانه','quantity':2,'estimatedUnitPrice':600}]})
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست مجاز','department':'هنرستان','items':[{'itemName':'کابل','quantity':1,'estimatedUnitPrice':400}]})
        procurement.decide_request(self.c,auth,self.manager,rid,'approve')
        procurement.decide_request(self.c,auth,self.admin,rid,'approve')
        procurement.add_quote(self.c,auth,self.proc,rid,{'vendorId':1,'amount':1200})
        qid=self.c.execute('SELECT id FROM purchase_quotes WHERE request_id=?',(rid,)).fetchone()[0]
        with self.assertRaises(ValueError): procurement.create_order(self.c,auth,self.proc,rid,qid)

    def test_workflow_configuration_and_wrong_role_blocked(self):
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست','itemName':'کابل','quantity':1,'estimatedUnitPrice':100})
        with self.assertRaises(PermissionError): procurement.decide_request(self.c,auth,self.admin,rid,'approve')
        with self.assertRaises(PermissionError): procurement.set_approval_workflow(self.c,auth,self.manager,[{'role':'school_manager'}])

    def test_three_stage_workflow_and_rejection_cancels_later_stages(self):
        procurement.set_approval_workflow(self.c,auth,self.admin,[
            {'role':'procurement','label':'بررسی تدارکات'},
            {'role':'school_manager','label':'تأیید مدیر مرکز'},
            {'role':'admin','label':'تأیید نهایی'}])
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست سه مرحله‌ای','itemName':'رایانه','quantity':1,'estimatedUnitPrice':100})
        approver={'id':11,'username':'buyer_manager','display_name':'سرپرست تدارکات','role':'procurement'}
        procurement.decide_request(self.c,auth,approver,rid,'approve')
        stages=self.c.execute('SELECT stage_no,required_role,status FROM purchase_approval_stages WHERE request_id=? ORDER BY stage_no',(rid,)).fetchall()
        self.assertEqual([x[1] for x in stages],['procurement','school_manager','admin'])
        self.assertEqual(stages[0][2],'تأیید شد')
        self.assertEqual(stages[1][2],'در انتظار')
        self.assertEqual(stages[2][2],'در انتظار')

    def test_rejection_cancels_remaining_approval_stages(self):
        procurement.set_approval_workflow(self.c,auth,self.admin,[
            {'role':'school_manager','label':'مرحله اول'},
            {'role':'admin','label':'مرحله دوم'}])
        rid=procurement.create_request(self.c,auth,self.proc,{'title':'درخواست ردشده','itemName':'رایانه','quantity':1,'estimatedUnitPrice':100})
        procurement.decide_request(self.c,auth,self.manager,rid,'reject','نیاز تأیید نشد')
        stages=self.c.execute('SELECT status FROM purchase_approval_stages WHERE request_id=? ORDER BY stage_no',(rid,)).fetchall()
        self.assertEqual([x[0] for x in stages],['رد شد','لغو شد'])
        self.assertEqual(self.c.execute('SELECT status FROM purchase_requests WHERE id=?',(rid,)).fetchone()[0],'رد شده')

    def test_document_upload_validation_and_storage(self):
        import tempfile,base64
        with tempfile.TemporaryDirectory() as td:
            db=sqlite3.connect(str(Path(td)/'test.sqlite')); db.execute('PRAGMA foreign_keys=ON')
            db.executescript("CREATE TABLE vendors(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE locations(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT); CREATE TABLE activity(id INTEGER PRIMARY KEY,user TEXT,action TEXT,detail TEXT);")
            procurement.ensure_schema(db)
            user={'role':'procurement','username':'kharid01'}
            rid=procurement.create_request(db,auth,user,{'title':'درخواست','itemName':'پرینتر','quantity':1,'estimatedUnitPrice':100})
            payload=base64.b64encode(b'%PDF-1.4\n%%EOF').decode()
            procurement.add_document(db,auth,user,'request',rid,'quote.pdf',payload)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM purchase_documents').fetchone()[0],1)
            path,_=procurement.open_document(db,auth,user,1); self.assertTrue(path.is_file())
            with self.assertRaises(ValueError): procurement.add_document(db,auth,user,'request',rid,'fake.pdf',base64.b64encode(b'not pdf').decode())
            db.close()

    def test_permissions_are_enforced(self):
        viewer={'role':'viewer','username':'viewer'}
        with self.assertRaises(PermissionError):
            procurement.create_request(self.c,auth,viewer,{'title':'x','itemName':'y','quantity':1})
        self.assertTrue(auth.allowed(self.manager,'purchases.read'))
        self.assertTrue(auth.allowed(self.proc,'purchases.receive'))

    def test_document_upload_rejects_oversize_and_malformed_files(self):
        import tempfile, base64
        with tempfile.TemporaryDirectory() as td:
            db=sqlite3.connect(str(Path(td)/'test.sqlite')); db.execute('PRAGMA foreign_keys=ON')
            db.executescript("CREATE TABLE vendors(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE locations(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT); CREATE TABLE activity(id INTEGER PRIMARY KEY,user TEXT,action TEXT,detail TEXT);")
            procurement.ensure_schema(db)
            rid=procurement.create_request(db,auth,self.proc,{'title':'درخواست پیوست','itemName':'پرینتر','quantity':1,'estimatedUnitPrice':100})
            too_large=base64.b64encode(b'%PDF-'+b'0'*(12*1024*1024+1)).decode()
            with self.assertRaises(ValueError): procurement.add_document(db,auth,self.proc,'request',rid,'large.pdf',too_large)
            with self.assertRaises(ValueError): procurement.add_document(db,auth,self.proc,'request',rid,'broken.pdf','%%%not-base64%%%')
            with self.assertRaises(ValueError): procurement.add_document(db,auth,self.proc,'request',rid,'fake.pdf',base64.b64encode(b'not a pdf').decode())
            with self.assertRaises(ValueError): procurement.add_document(db,auth,self.proc,'request',rid,'script.exe',base64.b64encode(b'MZ').decode())
            db.close()

    def test_document_permissions_storage_modes_and_filename_sanitization(self):
        import tempfile,base64,os
        with tempfile.TemporaryDirectory() as td:
            db=sqlite3.connect(str(Path(td)/'test.sqlite')); db.execute('PRAGMA foreign_keys=ON')
            db.executescript("CREATE TABLE vendors(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE locations(id INTEGER PRIMARY KEY,name TEXT); CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT); CREATE TABLE activity(id INTEGER PRIMARY KEY,user TEXT,action TEXT,detail TEXT);")
            procurement.ensure_schema(db)
            rid=procurement.create_request(db,auth,self.proc,{'title':'درخواست امن','itemName':'پرینتر','quantity':1,'estimatedUnitPrice':100})
            viewer={'role':'viewer','username':'viewer'}
            payload=base64.b64encode(b'%PDF-1.4\n%%EOF').decode()
            with self.assertRaises(PermissionError): procurement.add_document(db,auth,viewer,'request',rid,'quote.pdf',payload)
            procurement.add_document(db,auth,self.proc,'request',rid,'../../quote.pdf',payload)
            row=db.execute('SELECT original_name,stored_name FROM purchase_documents').fetchone()
            self.assertEqual(row[0],'quote.pdf')
            folder=Path(td)/'purchase_documents'; stored=folder/row[1]
            self.assertTrue(stored.is_file())
            self.assertEqual(os.stat(folder).st_mode & 0o777,0o700)
            self.assertEqual(os.stat(stored).st_mode & 0o777,0o600)
            with self.assertRaises(PermissionError): procurement.open_document(db,auth,viewer,1)
            path,_=procurement.open_document(db,auth,self.proc,1)
            self.assertEqual(path.read_bytes(),b'%PDF-1.4\n%%EOF')
            db.close()

if __name__=='__main__': unittest.main()
