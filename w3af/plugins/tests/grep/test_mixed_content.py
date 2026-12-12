"""
test_mixed_content.py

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
from w3af.plugins.grep.mixed_content import mixed_content


class TestMixedContent(unittest.TestCase):

    def setUp(self):
        create_temp_dir()
        kb.kb.cleanup()
        self.plugin = mixed_content()

    def tearDown(self):
        self.plugin.end()
        kb.kb.cleanup()

    def _grep(self, body, url='https://www.w3af.com/'):
        url = URL(url)
        headers = Headers([('content-type', 'text/html')])
        response = HTTPResponse(200, body, headers, url, url, _id=1)
        request = FuzzableRequest(url, method='GET')
        self.plugin.grep(request, response)
        self.plugin.end()
        return kb.kb.get('mixed_content', 'mixed_content')

    @pytest.mark.deprecated
    def test_active_script_mixed_content(self):
        body = '<script src="http://cdn.example.com/app.js"></script>'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Active mixed content')

    @pytest.mark.deprecated
    def test_passive_image_mixed_content(self):
        body = '<img src="http://cdn.example.com/logo.png">'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Passive mixed content')

    @pytest.mark.deprecated
    def test_stylesheet_is_active_mixed_content(self):
        body = '<link rel="stylesheet" href="http://cdn.example.com/a.css">'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Active mixed content')

    @pytest.mark.deprecated
    def test_https_resource_not_reported(self):
        body = '<script src="https://cdn.example.com/app.js"></script>' \
               '<img src="https://cdn.example.com/logo.png">'
        findings = self._grep(body)
        self.assertEqual(len(findings), 0)

    @pytest.mark.deprecated
    def test_relative_and_protocol_relative_ignored(self):
        body = '<script src="/js/app.js"></script>' \
               '<script src="//cdn.example.com/app.js"></script>' \
               '<img src="images/logo.png">'
        findings = self._grep(body)
        self.assertEqual(len(findings), 0)

    @pytest.mark.deprecated
    def test_http_page_ignored(self):
        body = '<script src="http://cdn.example.com/app.js"></script>'
        findings = self._grep(body, url='http://www.w3af.com/')
        self.assertEqual(len(findings), 0)

    @pytest.mark.deprecated
    def test_css_background_url(self):
        body = '<div style="background: url(http://cdn.example.com/bg.png)">'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Passive mixed content')

    @pytest.mark.deprecated
    def test_style_tag_url(self):
        body = '<style>body { background-image: url("http://cdn.example.com/bg.png"); }</style>'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Passive mixed content')

    @pytest.mark.deprecated
    def test_srcset_mixed_content(self):
        body = '<img srcset="http://cdn.example.com/a.png 1x, http://cdn.example.com/b.png 2x">'
        findings = self._grep(body)

        self.assertEqual(len(findings), 2)
        self.assertTrue(all(f.get_name() == 'Passive mixed content'
                            for f in findings))

    @pytest.mark.deprecated
    def test_anchor_href_not_mixed_content(self):
        # Navigation links are not mixed content
        body = '<a href="http://www.example.com/page">click</a>'
        findings = self._grep(body)
        self.assertEqual(len(findings), 0)

    @pytest.mark.deprecated
    def test_icon_is_passive(self):
        body = '<link rel="icon" href="http://cdn.example.com/favicon.ico">'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Passive mixed content')

    @pytest.mark.deprecated
    def test_iframe_is_active(self):
        body = '<iframe src="http://evil.example.com/frame.html"></iframe>'
        findings = self._grep(body)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].get_name(), 'Active mixed content')
