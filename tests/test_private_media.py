"""Static routing contracts; these do not replace nginx -t/runtime validation."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ['nginx-proxy.conf']


def myfinance_https_server(config):
    """Select this configuration's TLS virtual host, including nested if blocks."""
    servers = []
    for match in re.finditer(r'\bserver\s*\{', config):
        start = match.end()
        depth = 1
        end = start
        while depth and end < len(config):
            depth += (config[end] == '{') - (config[end] == '}')
            end += 1
        body = config[start:end - 1]
        if (re.search(r'\blisten\s+443\s+ssl\b', body)
                and re.search(r'\bserver_name\s+myfinance\.com(?:\s|;)', body)):
            servers.append(body)
    if len(servers) != 1:
        raise AssertionError('Expected one MyFinance TLS virtual host')
    return servers[0]


def location_body(config, modifier, path):
    pattern = r'location\s+' + re.escape(modifier) + r'\s+' + re.escape(path) + r'\s*\{([^{}]*)\}'
    match = re.search(pattern, config)
    return match.group(1) if match else ''


class PrivateMediaPolicyTests(unittest.TestCase):
    def test_private_directories_and_files_are_denied_before_public_media(self):
        for name in CONFIGS:
            config = myfinance_https_server((ROOT / name).read_text())
            for directory in ('/media/uploads/dreams', '/media/uploads/dream-documents'):
                for modifier, path in (('=', directory), ('^~', directory + '/')):
                    with self.subTest(config=name, path=path):
                        body = location_body(config, modifier, path)
                        # An unconditional terminal response prevents alias/proxy delivery.
                        self.assertRegex(body, r'^\s*return\s+404\s*;\s*$')

    def test_public_media_and_authorized_application_routes_are_preserved(self):
        for name in CONFIGS:
            config = myfinance_https_server((ROOT / name).read_text())
            with self.subTest(config=name):
                self.assertRegex(config, r'location\s+/\s*\{\s*proxy_pass\s+http://')
                self.assertNotIn('alias /media/', config)


if __name__ == '__main__':
    unittest.main()
