"""
test_incorrect_content_type.py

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
from w3af.core.data.url.HTTPResponse import HTTPResponse
from w3af.core.data.request.fuzzable_request import FuzzableRequest
from w3af.core.data.parsers.doc.url import URL
from w3af.core.data.dc.headers import Headers
from w3af.core.controllers.misc.temp_dir import create_temp_dir
from w3af.plugins.grep.incorrect_content_type import incorrect_content_type


class TestIncorrectContentType(unittest.TestCase):

    def setUp(self):
        create_temp_dir()
        self.plugin = incorrect_content_type()
        kb.kb.cleanup()

    def tearDown(self):
        self.plugin.end()
        kb.kb.cleanup()

    @pytest.mark.deprecated
    def test_json_body_with_text_html_content_type(self):
        body = '{"foo": "bar"}'
        url = URL('http://www.w3af.com/')
        headers = Headers([('content-type', 'text/html')])
        request = FuzzableRequest(url, method='GET')
        resp = HTTPResponse(200, body, headers, url, url, _id=1)

        self.plugin.grep(request, resp)

        findings = kb.kb.get('incorrect_content_type',
                             'incorrect_content_type')
        self.assertEquals(len(findings), 1, findings)

        info_set = findings[0]
        self.assertEqual(info_set.get_id(), [1])
        self.assertEqual(info_set.get_name(),
                         'Incorrect Content-Type header')

    @pytest.mark.deprecated
    def test_json_body_with_application_json_content_type(self):
        body = '{"foo": "bar"}'
        url = URL('http://www.w3af.com/')
        headers = Headers([('content-type', 'application/json')])
        request = FuzzableRequest(url, method='GET')
        resp = HTTPResponse(200, body, headers, url, url, _id=1)

        self.plugin.grep(request, resp)

        findings = kb.kb.get('incorrect_content_type',
                             'incorrect_content_type')
        self.assertEquals(len(findings), 0, findings)

    @pytest.mark.deprecated
    def test_html_body_with_text_html_content_type(self):
        body = '<html><body>hello</body></html>'
        url = URL('http://www.w3af.com/')
        headers = Headers([('content-type', 'text/html')])
        request = FuzzableRequest(url, method='GET')
        resp = HTTPResponse(200, body, headers, url, url, _id=1)

        self.plugin.grep(request, resp)

        findings = kb.kb.get('incorrect_content_type',
                             'incorrect_content_type')
        self.assertEquals(len(findings), 0, findings)

    @pytest.mark.deprecated
    def test_http_response_with_content_type_header(self):
        body = '[{"id": 1}]'
        url = URL('https://www.w3af.com/api')
        headers = Headers([('content-type', 'text/html; charset=utf-8')])
        request = FuzzableRequest(url, method='GET')
        resp = HTTPResponse(200, body, headers, url, url, _id=1)

        self.assertEqual(resp.content_type, 'text/html')

        self.plugin.grep(request, resp)

        findings = kb.kb.get('incorrect_content_type',
                             'incorrect_content_type')
        self.assertEquals(len(findings), 1, findings)

        info_set = findings[0]
        expected_desc = (u'The remote web application sent 1 HTTP responses'
                         u' with an incorrect Content-Type header. The first'
                         u' ten URLs which sent an incorrect Content-Type'
                         u' are:\n - https://www.w3af.com/api\n')

        self.assertEqual(info_set.get_id(), [1])
        self.assertEqual(info_set.get_desc(), expected_desc)
        self.assertEqual(info_set.get_name(),
                         'Incorrect Content-Type header')
