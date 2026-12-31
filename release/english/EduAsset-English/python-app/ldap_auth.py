"""Optional, TLS-only LDAP/Active Directory authentication adapter.

This adapter is deliberately separate from local desktop authentication until
an organization's directory, role mapping, and account lifecycle are configured.
"""
import os
from urllib.parse import urlparse


def _directory_endpoint(uri):
    parsed = urlparse((uri or '').strip())
    if parsed.scheme.lower() != 'ldaps' or not parsed.hostname:
        raise ValueError('LDAP must use an ldaps:// endpoint with certificate validation.')
    if parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
        raise ValueError('LDAP endpoint must contain only an LDAPS host and optional port.')
    port = parsed.port or 636
    if port != 636:
        raise ValueError('Only the standard LDAPS port 636 is allowed.')
    return parsed.hostname, port


def _escape(value):
    """Escape LDAP filter metacharacters per RFC 4515."""
    slash = chr(92)
    special = {chr(0): slash+'00', '(': slash+'28', ')': slash+'29',
               '*': slash+'2a', slash: slash+'5c'}
    return ''.join(special.get(ch, ch) for ch in str(value))


def authenticate(username, password):
    if not username or not password:
        return False, 'Username and password are required.'
    uri = os.getenv('EDUASSET_LDAP_URI', '').strip()
    base = os.getenv('EDUASSET_LDAP_BASE_DN', '').strip()
    bind_dn = os.getenv('EDUASSET_LDAP_BIND_DN', '').strip()
    bind_password = os.getenv('EDUASSET_LDAP_BIND_PASSWORD', '')
    if not uri or not base:
        return False, 'EDUASSET_LDAP_URI and EDUASSET_LDAP_BASE_DN are required.'
    try:
        host, port = _directory_endpoint(uri)
        from ldap3 import Server, Connection, Tls, SUBTREE, ALL
        import ssl
        tls = Tls(validate=ssl.CERT_REQUIRED,
                  ca_certs_file=os.getenv('EDUASSET_LDAP_CA', '') or None,
                  version=ssl.PROTOCOL_TLS_CLIENT)
        server = Server(host, port=port, get_info=ALL, use_ssl=True, tls=tls, connect_timeout=5)
        if bind_dn:
            admin = Connection(server, user=bind_dn, password=bind_password,
                               auto_bind=True, receive_timeout=8)
        else:
            admin = Connection(server, auto_bind=True, receive_timeout=8)
        attr = os.getenv('EDUASSET_LDAP_LOGIN_ATTRIBUTE', 'sAMAccountName').strip()
        if not attr or any(ch not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-;' for ch in attr):
            admin.unbind()
            return False, 'LDAP login attribute is invalid.'
        admin.search(base, f'({attr}={_escape(username)})', search_scope=SUBTREE,
                     attributes=['distinguishedName', 'displayName', 'mail'])
        if len(admin.entries) != 1:
            admin.unbind()
            return False, 'Directory user was not found or the result was not unique.'
        dn = admin.entries[0].entry_dn
        admin.unbind()
        user = Connection(server, user=dn, password=password, auto_bind=True, receive_timeout=8)
        user.unbind()
        return True, {'dn': dn}
    except ImportError:
        return False, 'The ldap3 library is not installed.'
    except Exception:
        return False, 'LDAP authentication failed; check the LDAPS endpoint, certificate, and credentials.'
