"""Isolated tests for EduAsset local authentication and role permissions."""
import sqlite3, tempfile, unittest
from pathlib import Path
import auth

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=sqlite3.connect(str(Path(self.tmp.name)/'auth-test.sqlite'))
        self.db.row_factory=sqlite3.Row
        auth.ensure_schema(self.db)
        salt,digest=auth.hash_password('CorrectHorseBattery!42')
        self.db.execute("INSERT INTO users(username,display_name,password_hash,salt,role) VALUES(?,?,?,?,?)",('admin','Test Admin',digest,salt,'admin'))
        self.db.commit()
    def tearDown(self):
        self.db.close(); self.tmp.cleanup()
    def test_password_hash_and_verification(self):
        self.assertTrue(auth.verify_password('CorrectHorseBattery!42',self.db.execute('SELECT salt FROM users').fetchone()[0],self.db.execute('SELECT password_hash FROM users').fetchone()[0]))
        self.assertFalse(auth.verify_password('wrong-password',self.db.execute('SELECT salt FROM users').fetchone()[0],self.db.execute('SELECT password_hash FROM users').fetchone()[0]))
    def test_role_permissions(self):
        self.assertTrue(auth.allowed({'role':'admin'},'anything.write'))
        self.assertTrue(auth.allowed({'role':'asset_manager'},'assets.write'))
        self.assertFalse(auth.allowed({'role':'viewer'},'assets.write'))
        self.assertTrue(auth.allowed({'role':'auditor'},'audit.read'))
        self.assertTrue(auth.allowed({'role':'storekeeper'},'parts.write'))
        self.assertTrue(auth.allowed({'role':'procurement'},'purchases.create'))
        self.assertTrue(auth.allowed({'role':'school_manager'},'approvals.write'))
        self.assertFalse(auth.allowed({'role':'storekeeper'},'assets.write'))
    def test_login_and_lockout(self):
        self.assertIsNone(auth.authenticate(self.db,'admin','wrong-password'))
        for _ in range(4): auth.authenticate(self.db,'admin','wrong-password')
        row=self.db.execute('SELECT failed_attempts,locked_until FROM users').fetchone()
        self.assertEqual(row[0],0); self.assertTrue(row[1])
        self.assertIsNone(auth.authenticate(self.db,'admin','CorrectHorseBattery!42'))
    def test_user_management_create_edit_and_password_reset(self):
        user_id=auth.create_user(self.db,'store1','انباردار اول','StrongPassword!123','storekeeper')
        row=self.db.execute('SELECT username,display_name,role FROM users WHERE id=?',(user_id,)).fetchone()
        self.assertEqual(tuple(row),('store1','انباردار اول','storekeeper'))
        auth.update_user(self.db,user_id,'مسئول انبار','procurement','NewPassword!456')
        row=self.db.execute('SELECT display_name,role,salt,password_hash FROM users WHERE id=?',(user_id,)).fetchone()
        self.assertEqual(row[0],'مسئول انبار'); self.assertEqual(row[1],'procurement')
        self.assertTrue(auth.verify_password('NewPassword!456',row[2],row[3]))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM auth_events WHERE user_id=? AND event='user_updated_password'",(user_id,)).fetchone()[0],1)

    def test_last_admin_and_self_disable_protection(self):
        with self.assertRaises(ValueError): auth.update_user(self.db,1,'Test Admin','viewer')
        with self.assertRaises(ValueError): auth.set_user_active(self.db,1,False,1)
        second=auth.create_user(self.db,'admin2','مدیر دوم','AnotherPassword!123','admin')
        auth.set_user_active(self.db,1,False,second)
        with self.assertRaises(ValueError): auth.set_user_active(self.db,second,False,second)

    def test_role_permissions_are_least_privilege(self):
        self.assertTrue(auth.allowed({'role':'procurement'},'purchases.create'))
        self.assertFalse(auth.allowed({'role':'procurement'},'assets.write'))
        self.assertFalse(auth.allowed({'role':'auditor'},'parts.write'))
        self.assertTrue(auth.allowed({'role':'school_manager'},'approvals.write'))

    def test_disabled_or_role_changed_user_session_is_invalidated(self):
        user=auth.authenticate(self.db,'admin','CorrectHorseBattery!42')
        self.assertTrue(auth.session_is_valid(self.db,user))
        auth.create_user(self.db,'admin2','Second Admin','AnotherSecurePassword!456','admin')
        auth.update_user(self.db,user['id'],'Test Admin','viewer')
        self.assertFalse(auth.session_is_valid(self.db,user))

    def test_user_can_change_own_password_only_after_current_password_check(self):
        user=auth.authenticate(self.db,'admin','CorrectHorseBattery!42')
        with self.assertRaises(ValueError): auth.change_own_password(self.db,user,'wrong-current','NewSecurePassword!789')
        auth.change_own_password(self.db,user,'CorrectHorseBattery!42','NewSecurePassword!789')
        self.assertIsNone(auth.authenticate(self.db,'admin','CorrectHorseBattery!42'))
        self.assertIsNotNone(auth.authenticate(self.db,'admin','NewSecurePassword!789'))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM auth_events WHERE event='password_changed'").fetchone()[0],1)

    def test_successful_login(self):
        user=auth.authenticate(self.db,'admin','CorrectHorseBattery!42')
        self.assertEqual(user['role'],'admin')
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM auth_events WHERE event='login_success'").fetchone()[0],1)

if __name__=='__main__': unittest.main(verbosity=2)
