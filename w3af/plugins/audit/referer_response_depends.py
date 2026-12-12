"""
referer_response_depends.py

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


class referer_response_depends(AuditPlugin):
    """
    Detect if the HTTP response body depends on the Referer header.

    :author: Alex Bieber (https://github.com/alexbieber)
    """

    REFERER_HEADER = 'Referer'
    EQUAL_LIMIT = 0.90

    def __init__(self):
        AuditPlugin.__init__(self)
        self._already_tested = ScalableBloomFilter()

    def audit(self, freq, orig_response, debugging_id):
        """
        Compare the response with no Referer against a request that includes
        Referer: http://www.<target-domain>/ .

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

        no_referer_response = self._send_with_referer(freq, None, debugging_id)

        domain = url.get_domain()
        referer_value = 'http://www.%s/' % domain
        with_referer_response = self._send_with_referer(freq,
                                                        referer_value,
                                                        debugging_id)

        if fuzzy_equal(no_referer_response.get_body(),
                       with_referer_response.get_body(),
                       self.EQUAL_LIMIT):
            return

        desc = ('The response body for "%s" changes depending on the Referer'
                ' header. A request without Referer differs from a request'
                ' with "Referer: %s". The application may be using the Referer'
                ' value to decide which content to show.')
        desc %= (url, referer_value)

        i = Info.from_fr('Response depends on Referer',
                         desc,
                         [no_referer_response.id, with_referer_response.id],
                         self.get_name(),
                         freq)

        self.kb_append_uniq(self, 'referer_response_depends', i)

    def _send_with_referer(self, freq, referer_value, debugging_id):
        """
        :param freq: Original fuzzable request
        :param referer_value: Referer header value, or None to omit the header
        :param debugging_id: Debugging identifier for the HTTP request
        :return: HTTPResponse for the mutated request
        """
        mutant = copy.deepcopy(freq)
        headers = Headers(list(mutant.get_headers().items()))

        if headers.icontains(self.REFERER_HEADER):
            headers.idel(self.REFERER_HEADER)

        if referer_value is not None:
            headers[self.REFERER_HEADER] = referer_value

        mutant.set_headers(headers)
        return self._uri_opener.send_mutant(mutant, debugging_id=debugging_id)

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin detects whether the HTTP response body depends on the
        value of the Referer request header.

        Some applications use the Referer header to decide which response to
        show. The plugin compares a request with no Referer against one that
        sends "Referer: http://www.<target-domain>/" for each unique text/HTML
        URL, and reports an informational finding when the bodies differ.
        """
