import unittest
from unittest.mock import patch
import api_server

class WebhookTargetSecurityTests(unittest.TestCase):
    def test_requires_https_and_rejects_credentials_and_nonstandard_ports(self):
        self.assertFalse(api_server.secure_target('http://example.com/hook'))
        self.assertFalse(api_server.secure_target('https://user:pass@example.com/hook'))
        self.assertFalse(api_server.secure_target('https://example.com:8443/hook'))
        self.assertFalse(api_server.secure_target('not-a-url'))

    @patch('api_server.socket.getaddrinfo')
    def test_rejects_loopback_private_link_local_and_mixed_dns(self, dns):
        def answer(ip): return [(None,None,None,None,(ip,443))]
        for ip in ('127.0.0.1','10.1.2.3','192.168.1.10','169.254.1.2','::1','fc00::1'):
            dns.return_value=answer(ip)
            self.assertFalse(api_server.secure_target('https://hooks.example.test/event'),ip)
        dns.return_value=answer('8.8.8.8')+answer('10.0.0.5')
        self.assertFalse(api_server.secure_target('https://hooks.example.test/event'))

    @patch('api_server.socket.getaddrinfo')
    def test_accepts_public_https_destination(self, dns):
        dns.return_value=[(None,None,None,None,('8.8.8.8',443))]
        self.assertTrue(api_server.secure_target('https://hooks.example.test/events'))

    @patch('api_server.socket.getaddrinfo', side_effect=OSError('DNS failure'))
    def test_fails_closed_when_dns_resolution_fails(self, dns):
        self.assertFalse(api_server.secure_target('https://hooks.example.test/events'))

if __name__ == '__main__': unittest.main(verbosity=2)

class RateLimitMemoryTests(unittest.TestCase):
    def test_rate_limit_blocks_after_limit(self):
        key='test-client-limit'
        api_server._RATE.pop(key,None)
        self.assertTrue(api_server.rate_ok(key,limit=2,window=60))
        self.assertTrue(api_server.rate_ok(key,limit=2,window=60))
        self.assertFalse(api_server.rate_ok(key,limit=2,window=60))
        api_server._RATE.pop(key,None)

    def test_rate_limit_evicts_stale_client_buckets(self):
        import collections
        key='test-stale-client'
        api_server._RATE[key]=collections.deque([0.0])
        with api_server._RATE_LOCK:
            api_server._RATE_CHECKS=255
        self.assertTrue(api_server.rate_ok('test-trigger-cleanup',limit=5,window=1))
        self.assertNotIn(key,api_server._RATE)
        api_server._RATE.pop('test-trigger-cleanup',None)

if __name__ == '__main__': unittest.main(verbosity=2)
