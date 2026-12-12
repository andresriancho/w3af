"""
incorrect_content_type.py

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
import json

from w3af.core.data.kb.info import Info
from w3af.core.data.kb.info_set import InfoSet
from w3af.core.controllers.plugins.grep_plugin import GrepPlugin


JSON_CONTENT_TYPES = set([
    'application/json',
    'text/json',
])

XML_CONTENT_TYPES = set([
    'application/xml',
    'text/xml',
    'application/xhtml+xml',
])


class incorrect_content_type(GrepPlugin):
    """
    Detect HTTP responses where the Content-Type header does not match the body.

    :author: Alex Bieber (https://github.com/alexbieber)
    """
    def __init__(self):
        super(incorrect_content_type, self).__init__()

    def grep(self, request, response):
        """
        Compare the declared Content-Type with a fast guess from the body.

        :param request: The HTTP request object.
        :param response: The HTTP response object
        :return: None, all results are saved in the kb.
        """
        if not response.is_text_or_html():
            return

        body = response.get_body()
        if not body:
            return

        guessed = self._guess_mime_type(body)
        if guessed is None:
            return

        declared = response.content_type
        if self._content_type_matches(guessed, declared):
            return

        desc = ('The URL "%s" returned an HTTP response with Content-Type'
                ' "%s", but the response body appears to be "%s".')
        desc %= (response.get_url(), declared, guessed)

        i = Info('Incorrect Content-Type header', desc,
                 response.id, self.get_name())
        i.set_url(response.get_url())
        i[IncorrectContentTypeInfoSet.ITAG] = response.get_url().get_domain()

        self.kb_append_uniq_group(self, 'incorrect_content_type', i,
                                  group_klass=IncorrectContentTypeInfoSet)

    def _guess_mime_type(self, body):
        """
        Fast MIME guess based on body content. Prefers zero false positives.

        :param body: The HTTP response body
        :return: A MIME type string or None when the type cannot be guessed
        """
        stripped = body.lstrip()
        if not stripped:
            return None

        if stripped.startswith('{') or stripped.startswith('['):
            try:
                json.loads(stripped)
            except (ValueError, TypeError):
                pass
            else:
                return 'application/json'

        if stripped.startswith('<?xml'):
            return 'application/xml'

        return None

    def _content_type_matches(self, guessed, declared):
        """
        :return: True when the declared Content-Type is compatible with the guess
        """
        if not declared:
            return False

        if guessed == declared:
            return True

        if guessed == 'application/json':
            if declared in JSON_CONTENT_TYPES or declared.endswith('+json'):
                return True

        if guessed == 'application/xml':
            if declared in XML_CONTENT_TYPES or 'xml' in declared:
                return True

        return False

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin detects HTTP responses where the Content-Type header does
        not match the actual response body. For example, a response that
        declares text/html but contains JSON.

        An incorrect Content-Type can cause browsers to process the response in
        unexpected ways and, when user-controllable data is present, may lead
        to client-side vulnerabilities such as XSS.
        """


class IncorrectContentTypeInfoSet(InfoSet):
    ITAG = 'domain'
    TEMPLATE = (
        'The remote web application sent {{ uris|length }} HTTP responses'
        ' with an incorrect Content-Type header. The first ten URLs which'
        ' sent an incorrect Content-Type are:\n'
        ''
        '{% for url in uris[:10] %}'
        ' - {{ url }}\n'
        '{% endfor %}'
    )
