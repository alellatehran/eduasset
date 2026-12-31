import sqlite3, tempfile, unittest
from pathlib import Path
import qr_labels

class QRLabelTests(unittest.TestCase):
    def test_batch_labels_are_generated_for_existing_assets_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); db=root/'test.sqlite'; c=sqlite3.connect(db)
            c.execute("CREATE TABLE assets(id INTEGER PRIMARY KEY,asset_code TEXT,name TEXT,tag_code TEXT DEFAULT '',archived INTEGER DEFAULT 0)")
            c.executemany("INSERT INTO assets(id,asset_code,name,tag_code,archived) VALUES(?,?,?,?,0)",[(1,'EQ-001','رایانه','QR-001'),(2,'EQ-002','پرینتر','QR-002')]); c.commit(); c.close()
            old_db,old_out=qr_labels.DB,qr_labels.OUT; qr_labels.DB=db; qr_labels.OUT=root/'labels'
            try:
                pdf,count=qr_labels.generate_labels([1,2,2,999])
                self.assertEqual(count,2); self.assertTrue(pdf.is_file()); self.assertGreater(pdf.stat().st_size,1000)
                self.assertEqual(pdf.stat().st_mode & 0o777,0o600)
                with self.assertRaises(ValueError): qr_labels.generate_labels([])
            finally: qr_labels.DB,qr_labels.OUT=old_db,old_out

if __name__=='__main__': unittest.main()
