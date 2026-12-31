import unittest
from unittest.mock import patch
import ldap_auth

class LDAPSecurityTests(unittest.TestCase):
    def test_requires_ldaps_and_standard_port(self):
        for uri in ('ldap://directory.example.org', 'ldaps://user:pass@directory.example.org',
                    'ldaps://directory.example.org:1389', 'ldaps://directory.example.org/path'):
            with self.subTest(uri=uri), self.assertRaises(ValueError):
                ldap_auth._directory_endpoint(uri)
        self.assertEqual(ldap_auth._directory_endpoint('ldaps://directory.example.org'),
                         ('directory.example.org', 636))

    def test_filter_value_escaping(self):
        slash = chr(92)
        expected = 'a'+slash+'2a'+slash+'29'+slash+'28b'+slash+'5cc'+slash+'00'
        self.assertEqual(ldap_auth._escape('a*)(b'+slash+'c'+chr(0)), expected)
        self.assertEqual(ldap_auth._escape('user'), 'user')

    @patch.dict('os.environ', {'EDUASSET_LDAP_URI':'ldap://directory.example.org',
                               'EDUASSET_LDAP_BASE_DN':'dc=example,dc=org'}, clear=False)
    def test_plain_ldap_is_rejected_before_connection(self):
        ok, message = ldap_auth.authenticate('user', 'password')
        self.assertFalse(ok)
        self.assertIn('LDAPS', message)

if __name__ == '__main__':
    unittest.main(verbosity=2)
