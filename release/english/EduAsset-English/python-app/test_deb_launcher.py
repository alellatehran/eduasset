import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
LAUNCHER = ROOT / 'packaging' / 'eduasset'

class DebianLauncherTests(unittest.TestCase):
    def test_first_run_and_upgrade_keep_each_users_database(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            source=base/'opt'/'eduasset'
            source.mkdir(parents=True)
            (source/'python-app').mkdir()
            (source/'python-app'/'webview_app.py').write_text('# app placeholder',encoding='utf-8')
            (source/'VERSION').write_text('1.3.25-python',encoding='utf-8')
            (source/'data').mkdir()
            db=sqlite3.connect(source/'data'/'eduasset.sqlite')
            db.execute('CREATE TABLE marker(value TEXT)')
            db.execute("INSERT INTO marker VALUES('demo-seed')")
            db.commit(); db.close()
            home=base/'home'; user_data=home/'.local'/'share'/'eduasset'
            env=os.environ.copy(); env.update({'HOME':str(home),'EDUASSET_APP_SOURCE':str(source),'EDUASSET_USER_DIR':str(user_data)})
            subprocess.run([str(LAUNCHER),'--prepare-only'],env=env,check=True,capture_output=True,text=True)
            self.assertTrue((user_data/'python-app'/'webview_app.py').is_file())
            self.assertEqual(user_data.stat().st_mode & 0o777,0o700)
            self.assertEqual((user_data/'data').stat().st_mode & 0o777,0o700)
            self.assertEqual((user_data/'data'/'eduasset.sqlite').stat().st_mode & 0o777,0o600)
            conn=sqlite3.connect(user_data/'data'/'eduasset.sqlite')
            self.assertEqual(conn.execute('SELECT value FROM marker').fetchone()[0],'demo-seed')
            conn.execute("INSERT INTO marker VALUES('user-record')"); conn.commit(); conn.close()
            (source/'VERSION').write_text('1.3.25-python-updated',encoding='utf-8')
            subprocess.run([str(LAUNCHER),'--prepare-only'],env=env,check=True,capture_output=True,text=True)
            conn=sqlite3.connect(user_data/'data'/'eduasset.sqlite')
            self.assertEqual({r[0] for r in conn.execute('SELECT value FROM marker')},{'demo-seed','user-record'})
            conn.close()
            self.assertEqual((user_data/'VERSION').read_text(), '1.3.25-python-updated')

if __name__=='__main__': unittest.main()
