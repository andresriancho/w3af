"""
test_referer_response_depends.py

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
from w3af.plugins.audit.referer_response_depends import referer_response_depends


class MockUriOpener(object):

    def __init__(self, responses):
        """
        :param responses: Iterable of HTTPResponse objects returned in order
                          by successive send_mutant() calls.
        """
        self.responses = list(responses)
        self.sent_mutants = []
        self._idx = 0

    def send_mutant(self, mutant, debugging_id=None, **kwargs):
        self.sent_mutants.append(mutant)
        response = self.responses[self._idx]
        self._idx += 1
        return response


class TestRefererResponseDepends(unittest.TestCase):

    def setUp(self):
        create_temp_dir()
        kb.kb.cleanup()
        self.plugin = referer_response_depends()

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
        self.assertEqual(self.plugin.get_name(), 'referer_response_depends')

    @pytest.mark.deprecated
    def test_reports_when_body_changes(self):
        url = URL('http://target.example/')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('ignored original',
                                   url='http://target.example/',
                                   response_id=1)
        no_ref = self._make_response('content without referer',
                                     url='http://target.example/',
                                     response_id=2)
        with_ref = self._make_response('content with www referer only',
                                       url='http://target.example/',
                                       response_id=3)

        opener = MockUriOpener([no_ref, with_ref])
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test')

        infos = kb.kb.get('referer_response_depends',
                          'referer_response_depends')
        self.assertEqual(len(infos), 1)
        self.assertEqual(infos[0].get_name(), 'Response depends on Referer')

        self.assertEqual(len(opener.sent_mutants), 2)
        no_ref_headers = opener.sent_mutants[0].get_headers()
        with_ref_headers = opener.sent_mutants[1].get_headers()

        self.assertFalse(no_ref_headers.icontains('Referer'))
        self.assertEqual(with_ref_headers['Referer'],
                         'http://www.target.example/')

    @pytest.mark.deprecated
    def test_no_report_when_body_equal(self):
        url = URL('http://www.w3af.com/')
        freq = FuzzableRequest(url, method='GET')
        body = 'same body with or without referer'
        orig = self._make_response(body, response_id=1)
        r1 = self._make_response(body, response_id=2)
        r2 = self._make_response(body, response_id=3)

        self.plugin.set_url_opener(MockUriOpener([r1, r2]))
        self.plugin.audit(freq, orig, debugging_id='test')

        infos = kb.kb.get('referer_response_depends',
                          'referer_response_depends')
        self.assertEqual(len(infos), 0)

    @pytest.mark.deprecated
    def test_skips_non_text_responses(self):
        url = URL('http://www.w3af.com/logo.png')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('\x00\x01\x02',
                                   content_type='image/png',
                                   response_id=1)

        opener = MockUriOpener([])
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test')

        self.assertEqual(len(opener.sent_mutants), 0)
        infos = kb.kb.get('referer_response_depends',
                          'referer_response_depends')
        self.assertEqual(len(infos), 0)

    @pytest.mark.deprecated
    def test_tests_each_url_once(self):
        url = URL('http://www.w3af.com/')
        freq = FuzzableRequest(url, method='GET')
        orig = self._make_response('original', response_id=1)
        r1 = self._make_response('without referer body aaa', response_id=2)
        r2 = self._make_response('with referer body bbbbbb', response_id=3)

        opener = MockUriOpener([r1, r2])
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test-1')
        self.plugin.audit(freq, orig, debugging_id='test-2')

        infos = kb.kb.get('referer_response_depends',
                          'referer_response_depends')
        self.assertEqual(len(infos), 1)
        self.assertEqual(len(opener.sent_mutants), 2)

    @pytest.mark.deprecated
    def test_strips_existing_referer_for_baseline(self):
        url = URL('http://app.example/')
        headers = Headers([('Referer', 'http://other.example/page')])
        freq = FuzzableRequest(url, method='GET', headers=headers)
        orig = self._make_response('orig',
                                   url='http://app.example/',
                                   response_id=1)
        r1 = self._make_response('no referer response text',
                                 url='http://app.example/',
                                 response_id=2)
        r2 = self._make_response('www referer response text',
                                 url='http://app.example/',
                                 response_id=3)

        opener = MockUriOpener([r1, r2])
        self.plugin.set_url_opener(opener)
        self.plugin.audit(freq, orig, debugging_id='test')

        no_ref_headers = opener.sent_mutants[0].get_headers()
        self.assertFalse(no_ref_headers.icontains('Referer'))
