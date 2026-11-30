"""Static guard for a reproducible proxy image; runtime is validated separately."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProxySecurityTests(unittest.TestCase):
    def test_nginx_has_explicit_version_and_sha256_digest(self):
        images = re.findall(r'image:\s+(nginx:\S+)', (ROOT / 'docker-compose.yml').read_text())
        self.assertEqual(len(images), 1)
        self.assertRegex(images[0], r'^nginx:1\.30\.8-alpine@sha256:[0-9a-f]{64}$')

    def test_login_zone_does_not_depend_on_forwarded_headers(self):
        config = (ROOT / 'nginx-proxy.conf').read_text()
        self.assertIn('map "$request_method:$uri" $myfinance_login_key', config)
        for uri in ('/login/', '/api/token/', '/o/token/'):
            self.assertIn('"POST:' + uri + '" $binary_remote_addr;', config)
        self.assertIn('default "";', config)
        self.assertIn('limit_req_status 429;', config)
        self.assertIn('limit_req zone=myfinance_login burst=10 nodelay;', config)
