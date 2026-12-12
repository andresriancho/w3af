"""
test_varnish_purge.py

Copyright 2026 Alex Bieber

This file is part of w3af, http://w3af.org/ .

w3af is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation version 2 of the License.

w3af is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with w3af; if not, write to the Free Software
Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301  USA
"""
import pytest
import re

from w3af.plugins.tests.helper import PluginTest, PluginConfig, MockResponse


PURGED_BODY = '''<?xml version="1.0" encoding="utf-8"?>
<html>
  <head>
    <title>200 Purged.</title>
  </head>
  <body>
    <h1>Error 200 Purged.</h1>
    <p>Purged.</p>
    <p>Varnish cache server</p>
  </body>
</html>
'''


class TestVarnishPurgeEnabled(PluginTest):

    target_url = 'http://httpretty/'

    _run_configs = {
        'cfg': {
            'target': target_url,
            'plugins': {'infrastructure': (PluginConfig('varnish_purge'),)}
        }
    }

    MOCK_RESPONSES = [
        MockResponse(re.compile('.*'),
                     body='Regular response',
                     method='GET',
                     status=200),
        MockResponse(re.compile('.*'),
                     body=PURGED_BODY,
                     method='PURGE',
                     status=200,
                     headers={'Server': 'Varnish',
                              'X-Varnish': '1377390961',
                              'Via': '1.1 varnish'}),
    ]

    @pytest.mark.deprecated
    def test_varnish_purge_enabled(self):
        cfg = self._run_configs['cfg']
        self._scan(self.target_url, cfg['plugins'])

        vulns = self.kb.get('varnish_purge', 'varnish_purge')

        self.assertEqual(len(vulns), 1, vulns)
        self.assertEqual(vulns[0].get_name(), 'Varnish PURGE enabled')


class TestVarnishDetectedNoPurge(PluginTest):

    target_url = 'http://httpretty/'

    _run_configs = {
        'cfg': {
            'target': target_url,
            'plugins': {'infrastructure': (PluginConfig('varnish_purge'),)}
        }
    }

    MOCK_RESPONSES = [
        MockResponse(re.compile('.*'),
                     body='Regular response',
                     method='GET',
                     status=200),
        MockResponse(re.compile('.*'),
                     body='Method Not Allowed',
                     method='PURGE',
                     status=405,
                     headers={'Server': 'Varnish',
                              'X-Varnish': '1377390961',
                              'Via': '1.1 varnish'}),
    ]

    @pytest.mark.deprecated
    def test_varnish_detected_info(self):
        cfg = self._run_configs['cfg']
        self._scan(self.target_url, cfg['plugins'])

        vulns = self.kb.get('varnish_purge', 'varnish_purge')
        infos = self.kb.get('varnish_purge', 'varnish_detected')

        self.assertEqual(len(vulns), 0, vulns)
        self.assertEqual(len(infos), 1, infos)
        self.assertEqual(infos[0].get_name(),
                         'Varnish reverse proxy detected')


class TestNoVarnishPurge(PluginTest):

    target_url = 'http://httpretty/'

    _run_configs = {
        'cfg': {
            'target': target_url,
            'plugins': {'infrastructure': (PluginConfig('varnish_purge'),)}
        }
    }

    MOCK_RESPONSES = [
        MockResponse(re.compile('.*'),
                     body='Regular response',
                     method='GET',
                     status=200),
        MockResponse(re.compile('.*'),
                     body='Not Implemented',
                     method='PURGE',
                     status=501),
    ]

    @pytest.mark.deprecated
    def test_no_findings(self):
        cfg = self._run_configs['cfg']
        self._scan(self.target_url, cfg['plugins'])

        vulns = self.kb.get('varnish_purge', 'varnish_purge')
        infos = self.kb.get('varnish_purge', 'varnish_detected')

        self.assertEqual(len(vulns), 0, vulns)
        self.assertEqual(len(infos), 0, infos)
