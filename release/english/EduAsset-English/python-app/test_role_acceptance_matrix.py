import sqlite3
import tempfile
import unittest
from pathlib import Path
import auth

class RoleAcceptanceMatrixTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=sqlite3.connect(str(Path(self.tmp.name)/'roles.sqlite'))
        self.db.row_factory=sqlite3.Row
        auth.ensure_schema(self.db)
        self.users={}
        for username,role in [('admin','admin'),('modir','school_manager'),('anbar01','storekeeper'),('kharid01','procurement'),('fanavari','maintenance')]:
            uid=auth.create_user(self.db,username,username,'Strong-Test-Password-2026',role)
            self.users[username]={'id':uid,'username':username,'role':role}
        self.db.commit()
    def tearDown(self): self.db.close(); self.tmp.cleanup()
    def test_release_demo_role_matrix(self):
        expected={
            'admin': [('assets.write',True),('purchases.create',True),('workorders.write',True),('users.write',True)],
            'modir': [('approvals.write',True),('purchases.read',True),('purchases.create',False),('vendors.write',False)],
            'anbar01': [('inventory.write',True),('parts.write',True),('assets.write',False),('purchases.create',False)],
            'kharid01': [('purchases.create',True),('vendors.write',True),('assets.write',False),('approvals.write',True)],
            'fanavari': [('workorders.write',True),('maintenance.write',True),('assets.write',False),('purchases.create',False)],
        }
        for username,checks in expected.items():
            user=self.users[username]
            for permission,allowed in checks:
                with self.subTest(username=username,permission=permission):
                    self.assertEqual(auth.allowed(user,permission),allowed)
    def test_authentication_audit_keeps_exact_usernames(self):
        for username in self.users:
            self.assertEqual(self.db.execute('SELECT username FROM users WHERE username=?',(username,)).fetchone()[0],username)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM auth_events WHERE event="user_created"').fetchone()[0],5)
    def test_password_hashes_are_not_plaintext(self):
        rows=self.db.execute('SELECT password_hash,salt FROM users').fetchall()
        self.assertEqual(len(rows),5)
        for digest,salt in rows:
            self.assertNotEqual(digest,'Strong-Test-Password-2026')
            self.assertEqual(len(digest),64)
            self.assertEqual(len(salt),32)

if __name__=='__main__': unittest.main()
