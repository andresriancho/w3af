"""
test_xff_response_depends.py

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
import unittest

import w3af.core.data.kb.knowledge_base as kb

from w3af.core.controllers.misc.temp_dir import create_temp_dir
from w3af.core.data.dc.headers import Headers
from w3af.core.data.parsers.doc.url import URL
from w3af.core.data.request.fuzzable_request import FuzzableRequest
from w3af.core.data.url.HTTPResponse import HTTPResponse
from w3af.plugins.audit.xff_response_depends import xff_response_depends


class MockUriOpener(object):

    def __init__(self, response):
        self.response = response
        self.last_mutant = None

    def send_mutant(self, mutant, debugging_id=None, **kwargs):
        self.last_mutant = mutant
        return self.response


class TestXFFResponseDepends(unittest.TestCase):

    def setUp(self):
        create_temp_dir()
        kb.kb.cleanup()
        self.plugin = xff_response_depends()

    def tearDown(self):
        self.plugin.end()
        kb.kb.cleanup()

    def _make_response(self, body, url='http://www.w3af.com/',
                       content_type='text/html', response_id=1):
        url = URL(url)
        headers = Headers([('content-type', content_type)])
        return HTTPResponse(200, body, headers, url, url, _id=response_id)

    @pytest.mark.deprecated
    def test_plugin_imports(self):
        self.assertEqual(self.plugin.get_name(), 'xff_response_depends')

    @pytest.mark.deprecated
    def test_reports_when_body_changes(self):
        url = URL('http://www.w3af.com/')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('original body for guests', response_id=1)
        mutated = self._make_response(
            'admin panel for localhost clients only',
            response_id=2
        )

        self.plugin.set_url_opener(MockUriOpener(mutated))
        self.plugin.audit(freq, orig, debugging_id='test')

        infos = kb.kb.get('xff_response_depends', 'xff_response_depends')
        self.assertEqual(len(infos), 1)
        self.assertEqual(infos[0].get_name(),
                         'Response depends on X-Forwarded-For')

        headers = self.plugin._uri_opener.last_mutant.get_headers()
        self.assertEqual(headers['X-Forwarded-For'], '127.0.0.1')

    @pytest.mark.deprecated
    def test_no_report_when_body_equal(self):
        url = URL('http://www.w3af.com/')
        freq = FuzzableRequest(url, method='GET')
        body = 'same body content for everyone'
        orig = self._make_response(body, response_id=1)
        mutated = self._make_response(body, response_id=2)

        self.plugin.set_url_opener(MockUriOpener(mutated))
        self.plugin.audit(freq, orig, debugging_id='test')

        infos = kb.kb.get('xff_response_depends', 'xff_response_depends')
        self.assertEqual(len(infos), 0)

    @pytest.mark.deprecated
    def test_skips_non_text_responses(self):
        url = URL('http://www.w3af.com/logo.png')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('\x00\x01\x02',
                                   content_type='image/png',
                                   response_id=1)
        mutated = self._make_response('different',
                                      content_type='image/png',
                                      response_id=2)

        opener = MockUriOpener(mutated)
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test')

        self.assertIsNone(opener.last_mutant)
        infos = kb.kb.get('xff_response_depends', 'xff_response_depends')
        self.assertEqual(len(infos), 0)

    @pytest.mark.deprecated
    def test_tests_each_url_once(self):
        url = URL('http://www.w3af.com/')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('original', response_id=1)
        mutated = self._make_response('changed completely here', response_id=2)

        opener = MockUriOpener(mutated)
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test-1')
        self.plugin.audit(freq, orig, debugging_id='test-2')

        infos = kb.kb.get('xff_response_depends', 'xff_response_depends')
        self.assertEqual(len(infos), 1)
