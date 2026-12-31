import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import webview_app

class BackupBundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        (self.root/'data').mkdir()
        self.db=self.root/'data'/'eduasset.sqlite'
        c=sqlite3.connect(self.db)
        c.execute('CREATE TABLE assets(id INTEGER PRIMARY KEY, name TEXT)')
        c.execute("INSERT INTO assets(name) VALUES('Sample asset')")
        c.commit(); c.close()
        for folder in ('attachments','purchase_documents','signatures','receipts'):
            d=self.root/'data'/folder; d.mkdir()
            (d/'sample.txt').write_text(folder+' sample')
        self.p_root=patch.object(webview_app,'ROOT',self.root); self.p_root.start()
        self.p_db=patch.object(webview_app,'DB',self.db); self.p_db.start()

    def tearDown(self):
        self.p_db.stop(); self.p_root.stop(); self.tmp.cleanup()

    def test_bundle_contains_database_and_all_document_stores(self):
        archive=self.root/'backup.zip'
        webview_app.create_backup_bundle(archive)
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            names=set(z.namelist())
            self.assertIn('database/eduasset.sqlite',names)
            for folder in ('attachments','purchase_documents','signatures','receipts'):
                self.assertIn(f'data/{folder}/sample.txt',names)
        self.assertEqual(archive.stat().st_mode & 0o777,0o600)

    def test_restore_extracts_database_and_files(self):
        archive=self.root/'backup.zip'; webview_app.create_backup_bundle(archive)
        dbfile,data=webview_app.extract_backup_bundle(archive,self.root/'stage')
        c=sqlite3.connect(dbfile)
        self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertEqual(c.execute('SELECT name FROM assets').fetchone()[0],'Sample asset')
        c.close()
        self.assertEqual((data/'attachments'/'sample.txt').read_text(),'attachments sample')
        self.assertEqual((data/'purchase_documents'/'sample.txt').read_text(),'purchase_documents sample')

    def test_legacy_sqlite_backup_remains_supported(self):
        dbfile,data=webview_app.extract_backup_bundle(self.db,self.root/'legacy')
        self.assertEqual(dbfile,self.db); self.assertIsNone(data)

    def test_path_traversal_archive_is_rejected(self):
        bad=self.root/'bad.zip'
        with zipfile.ZipFile(bad,'w') as z: z.writestr('../outside.txt','bad')
        with self.assertRaises(RuntimeError): webview_app.extract_backup_bundle(bad,self.root/'bad-stage')

if __name__=='__main__': unittest.main(verbosity=2)
