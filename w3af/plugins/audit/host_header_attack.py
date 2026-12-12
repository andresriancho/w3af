"""
host_header_attack.py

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
import w3af.core.data.constants.severity as severity

from w3af.core.controllers.plugins.audit_plugin import AuditPlugin
from w3af.core.data.bloomfilter.scalable_bloom import ScalableBloomFilter
from w3af.core.data.dc.headers import Headers
from w3af.core.data.kb.info import Info
from w3af.core.data.kb.vuln import Vuln
from w3af.core.data.misc.encoding import smart_str_ignore


class host_header_attack(AuditPlugin):
    """
    Detect Host header reflection and poisoning indicators.

    :author: Alex Bieber (https://github.com/alexbieber)
    """

    EVIL_HOST = 'w3af-hostheader-attack.com'

    def __init__(self):
        super(host_header_attack, self).__init__()
        self._already_tested = ScalableBloomFilter()

    def audit(self, freq, orig_response, debugging_id):
        """
        Send the same request with a forged Host header and look for reflection
        in the response body or Location header.

        :param freq: A FuzzableRequest
        :param orig_response: The HTTP response associated with the fuzzable request
        :param debugging_id: A unique identifier for this call to audit()
        """
        url = freq.get_url()
        if url in self._already_tested:
            return
        self._already_tested.add(url)

        headers = Headers()
        headers['Host'] = self.EVIL_HOST

        try:
            response = self._uri_opener.GET(freq.get_uri(),
                                            headers=headers,
                                            cache=False,
                                            grep=False,
                                            debugging_id=debugging_id)
        except Exception:
            return

        self._analyze_reflection(freq, response)

    def _analyze_reflection(self, freq, response):
        evil = self.EVIL_HOST
        body = response.get_body() or ''
        lower_headers = response.get_lower_case_headers()
        location = lower_headers.get('location', '') or ''

        reflected_in_body = evil in body
        reflected_in_location = evil in location

        if not (reflected_in_body or reflected_in_location):
            return

        if reflected_in_location:
            desc = ('The application used the attacker-controlled Host header'
                    ' value "%s" when building the Location redirect at "%s".'
                    ' This can enable password-reset poisoning and cache'
                    ' poisoning attacks.')
            desc %= (evil, smart_str_ignore(freq.get_url()))
            v = Vuln.from_fr('Host header redirect poisoning', desc,
                             severity.MEDIUM, response.id, self.get_name(),
                             freq)
            v.add_to_highlight(evil)
            self.kb_append_uniq(self, 'host_header_attack', v)
            return

        desc = ('The application reflected the attacker-controlled Host'
                ' header value "%s" in the HTTP response body for "%s".'
                ' This may enable web cache poisoning or XSS depending on'
                ' context.')
        desc %= (evil, smart_str_ignore(freq.get_url()))
        i = Info.from_fr('Host header reflection', desc, response.id,
                         self.get_name(), freq)
        i.add_to_highlight(evil)
        self.kb_append_uniq(self, 'host_header_attack', i)

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin sends requests with a forged HTTP Host header and reports
        cases where the application reflects that value in the response body
        or uses it in a Location redirect. Those behaviors are common building
        blocks for Host header attacks (cache poisoning, password reset
        poisoning, and some XSS vectors).
        """
