"""
varnish_purge.py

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

from w3af.core.controllers.plugins.infrastructure_plugin import InfrastructurePlugin
from w3af.core.controllers.exceptions import HTTPRequestException
from w3af.core.data.bloomfilter.scalable_bloom import ScalableBloomFilter
from w3af.core.data.kb.vuln import Vuln
from w3af.core.data.kb.info import Info


class varnish_purge(InfrastructurePlugin):
    """
    Detect if the remote Varnish cache accepts unauthenticated PURGE requests.

    :author: Alex Bieber (https://github.com/alexbieber)
    """

    def __init__(self):
        InfrastructurePlugin.__init__(self)
        self._already_tested = ScalableBloomFilter()

    def discover(self, fuzzable_request, debugging_id):
        """
        Send an HTTP PURGE request once per domain path and report if the
        cache accepts it without authentication.

        :param debugging_id: A unique identifier for this call to discover()
        :param fuzzable_request: A fuzzable_request instance that contains
                                    (among other things) the URL to test.
        """
        domain_path = fuzzable_request.get_url().get_domain_path()
        if domain_path in self._already_tested:
            return

        self._already_tested.add(domain_path)

        try:
            response = self._uri_opener.PURGE(domain_path,
                                              cache=False,
                                              grep=False,
                                              error_handling=False)
        except HTTPRequestException:
            return

        if self._is_purge_success(response):
            desc = ('The remote server accepted an unauthenticated HTTP PURGE'
                    ' request for "%s". An attacker can invalidate cached'
                    ' objects at will, which may lead to denial of service or'
                    ' assist in cache poisoning attacks.' % domain_path)

            v = Vuln('Varnish PURGE enabled', desc, severity.HIGH,
                     response.id, self.get_name())
            v.set_url(response.get_url())
            v.set_method('PURGE')

            self.kb_append_uniq(self, 'varnish_purge', v)
            return

        if self._has_varnish_indicators(response):
            desc = ('The remote server appears to be running Varnish (Via /'
                    ' X-Varnish headers were present) but unauthenticated PURGE'
                    ' was not accepted for "%s".' % domain_path)

            i = Info('Varnish reverse proxy detected', desc, response.id,
                     self.get_name())
            i.set_url(response.get_url())

            self.kb_append_uniq(self, 'varnish_detected', i)

    def _is_purge_success(self, response):
        """
        :return: True when the PURGE response indicates a successful purge.
        """
        if response.get_code() != 200:
            return False

        body = response.get_body() or ''
        msg = response.get_msg() or ''

        if 'purged' in body.lower() or 'purged' in msg.lower():
            return True

        # Some Varnish configs reply 200 with Varnish markers and no body text
        if self._has_varnish_indicators(response):
            server = response.get_lower_case_headers().get('server', '')
            if 'varnish' in server.lower():
                return True

        return False

    def _has_varnish_indicators(self, response):
        """
        :return: True if response headers suggest a Varnish cache is present.
        """
        headers = response.get_lower_case_headers()

        if 'x-varnish' in headers:
            return True

        via = headers.get('via', '')
        if 'varnish' in via.lower():
            return True

        server = headers.get('server', '')
        if 'varnish' in server.lower():
            return True

        return False

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin sends an HTTP PURGE request to each domain path in order to
        detect misconfigured Varnish caches that allow unauthenticated cache
        invalidation.

        A successful PURGE (typically HTTP 200 with a "Purged" message) is
        reported as a high severity vulnerability. When Varnish indicators are
        present but PURGE fails, an informational finding is stored instead.
        """
