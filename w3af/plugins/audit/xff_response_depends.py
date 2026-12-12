"""
xff_response_depends.py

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
import copy

from w3af.core.controllers.plugins.audit_plugin import AuditPlugin
from w3af.core.controllers.misc.fuzzy_string_cmp import fuzzy_equal
from w3af.core.data.bloomfilter.scalable_bloom import ScalableBloomFilter
from w3af.core.data.dc.headers import Headers
from w3af.core.data.kb.info import Info


class xff_response_depends(AuditPlugin):
    """
    Detect if the HTTP response body depends on the X-Forwarded-For header.

    :author: Alex Bieber (https://github.com/alexbieber)
    """

    XFF_HEADER = 'X-Forwarded-For'
    XFF_VALUE = '127.0.0.1'
    EQUAL_LIMIT = 0.90

    def __init__(self):
        AuditPlugin.__init__(self)
        self._already_tested = ScalableBloomFilter()

    def audit(self, freq, orig_response, debugging_id):
        """
        Send the same request with X-Forwarded-For: 127.0.0.1 and compare
        the response body against the original.

        :param freq: A FuzzableRequest
        :param orig_response: The HTTP response associated with the fuzzable request
        :param debugging_id: A unique identifier for this call to audit()
        """
        if not orig_response.is_text_or_html():
            return

        url = freq.get_url()
        if url in self._already_tested:
            return

        self._already_tested.add(url)

        mutant = copy.deepcopy(freq)
        headers = Headers(list(mutant.get_headers().items()))
        headers[self.XFF_HEADER] = self.XFF_VALUE
        mutant.set_headers(headers)

        mutant_response = self._uri_opener.send_mutant(mutant,
                                                       debugging_id=debugging_id)

        if fuzzy_equal(orig_response.get_body(),
                       mutant_response.get_body(),
                       self.EQUAL_LIMIT):
            return

        desc = ('The response body for "%s" changes when the request includes'
                ' an "%s: %s" header. The application may be using the client'
                ' IP address (taken from X-Forwarded-For) for authentication'
                ' or authorization decisions.')
        desc %= (url, self.XFF_HEADER, self.XFF_VALUE)

        i = Info.from_fr('Response depends on X-Forwarded-For',
                         desc,
                         [orig_response.id, mutant_response.id],
                         self.get_name(),
                         freq)

        self.kb_append_uniq(self, 'xff_response_depends', i)

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin detects whether the HTTP response body depends on the
        value of the X-Forwarded-For request header.

        Some applications retrieve the client IP from X-Forwarded-For and use
        it for authentication or authorization. The plugin re-sends each unique
        text/HTML URL with "X-Forwarded-For: 127.0.0.1" and reports an
        informational finding when the response body differs from the original.
        """
