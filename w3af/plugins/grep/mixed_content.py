"""
mixed_content.py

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
import re

import w3af.core.controllers.output_manager as om
import w3af.core.data.constants.severity as severity
import w3af.core.data.parsers.parser_cache as parser_cache

from w3af.core.controllers.plugins.grep_plugin import GrepPlugin
from w3af.core.data.kb.info import Info
from w3af.core.data.kb.info_set import InfoSet
from w3af.core.data.kb.vuln import Vuln
from w3af.core.data.misc.encoding import smart_str_ignore


class mixed_content(GrepPlugin):
    """
    Find HTTPS pages that include HTTP resources (mixed content).

    :author: Alex Bieber (https://github.com/alexbieber)
    """

    # Active mixed content: browsers typically block these on HTTPS pages
    ACTIVE_ATTRS = {
        'script': ('src',),
        'iframe': ('src',),
        'frame': ('src',),
        'object': ('data',),
        'embed': ('src',),
    }

    # Passive mixed content: still insecure, usually allowed with warnings
    PASSIVE_ATTRS = {
        'img': ('src',),
        'audio': ('src',),
        'video': ('src', 'poster'),
        'source': ('src',),
        'track': ('src',),
        'input': ('src',),
        'body': ('background',),
    }

    # <link rel="..."> values that cause the browser to fetch a resource
    LINK_RESOURCE_RELS = {
        'stylesheet',
        'icon',
        'shortcut icon',
        'apple-touch-icon',
        'preload',
        'prefetch',
        'manifest',
        'import',
    }

    LINK_ACTIVE_RELS = {
        'stylesheet',
        'import',
        'preload',
    }

    CSS_URL_RE = re.compile(
        r"""url\s*\(\s*['"]?(http://[^)'"\s]+)['"]?\s*\)""",
        re.IGNORECASE
    )

    SRCSET_URL_RE = re.compile(r'(http://[^\s,]+)', re.IGNORECASE)

    def grep(self, request, response):
        """
        Plugin entry point. Flag HTTPS responses that load HTTP subresources.

        :param request: The HTTP request object.
        :param response: The HTTP response object
        :return: None
        """
        if request.get_url().get_protocol() != 'https':
            return

        if not response.is_text_or_html():
            return

        # Fast path: no cleartext HTTP scheme in the body
        if 'http://' not in response.body.lower():
            return

        active_urls = set()
        passive_urls = set()

        self._collect_from_tags(response, active_urls, passive_urls)
        self._collect_from_css(response, passive_urls)

        for insecure_url in active_urls:
            self._report_active(response, insecure_url)

        for insecure_url in passive_urls - active_urls:
            self._report_passive(response, insecure_url)

    def _collect_from_tags(self, response, active_urls, passive_urls):
        tag_names = set(self.ACTIVE_ATTRS) | set(self.PASSIVE_ATTRS) | {'link'}

        for tag in parser_cache.dpc.get_tags_by_filter(response, tuple(tag_names)):
            # pylint: disable=E1101
            tag_name = tag.name.lower()
            attrib = tag.attrib
            # pylint: enable=E1101

            if tag_name == 'link':
                self._collect_from_link(response, attrib, active_urls,
                                        passive_urls)
                continue

            attrs = self.ACTIVE_ATTRS.get(tag_name)
            if attrs is not None:
                for attr in attrs:
                    self._maybe_add_http_url(response, attrib.get(attr),
                                            active_urls)

            attrs = self.PASSIVE_ATTRS.get(tag_name)
            if attrs is not None:
                for attr in attrs:
                    self._maybe_add_http_url(response, attrib.get(attr),
                                            passive_urls)

            # srcset can list multiple candidate URLs
            if tag_name in ('img', 'source'):
                srcset = attrib.get('srcset')
                if srcset:
                    for match in self.SRCSET_URL_RE.finditer(srcset):
                        passive_urls.add(match.group(1))

    def _collect_from_link(self, response, attrib, active_urls, passive_urls):
        href = attrib.get('href')
        if not href:
            return

        rel = (attrib.get('rel') or '').lower().strip()
        if not rel:
            return

        rel_tokens = set(rel.split())
        # Also support multi-word values like "shortcut icon"
        if rel in self.LINK_RESOURCE_RELS:
            rel_tokens.add(rel)

        if not (rel_tokens & self.LINK_RESOURCE_RELS):
            return

        target = active_urls if (rel_tokens & self.LINK_ACTIVE_RELS) else passive_urls
        self._maybe_add_http_url(response, href, target)

    def _collect_from_css(self, response, passive_urls):
        # Catch url(http://...) in style attributes, <style> blocks, etc.
        for match in self.CSS_URL_RE.finditer(response.body):
            passive_urls.add(match.group(1))

    def _maybe_add_http_url(self, response, candidate, bucket):
        if not candidate:
            return

        candidate = candidate.strip()
        # Relative and protocol-relative URLs inherit HTTPS — not mixed content
        if not candidate.lower().startswith('http://'):
            return

        try:
            full_url = response.get_url().url_join(candidate)
        except ValueError:
            msg = 'Invalid URL found by mixed_content: "%s"'
            om.out.debug(msg % candidate)
            return

        if full_url.get_protocol() == 'http':
            bucket.add(full_url.url_string)

    def _report_active(self, response, insecure_url):
        response_url = response.get_url()
        desc = ('The HTTPS URL: "%s" includes the HTTP resource: "%s".'
                ' This is active mixed content and may be blocked by modern'
                ' browsers, or expose users to network attackers who can'
                ' modify the cleartext resource.')
        desc %= (smart_str_ignore(response_url),
                 smart_str_ignore(insecure_url))

        v = Vuln('Active mixed content', desc, severity.MEDIUM,
                 response.id, self.get_name())
        v.set_url(response_url)
        v.add_to_highlight(insecure_url)
        v[MixedContentInfoSet.ITAG] = insecure_url

        self.kb_append_uniq_group(self, 'mixed_content', v,
                                  group_klass=MixedContentInfoSet)

    def _report_passive(self, response, insecure_url):
        response_url = response.get_url()
        desc = ('The HTTPS URL: "%s" includes the HTTP resource: "%s".'
                ' This is passive mixed content: the cleartext resource can'
                ' be observed or modified by a network attacker.')
        desc %= (smart_str_ignore(response_url),
                 smart_str_ignore(insecure_url))

        i = Info('Passive mixed content', desc, response.id, self.get_name())
        i.set_url(response_url)
        i.add_to_highlight(insecure_url)
        i[MixedContentInfoSet.ITAG] = insecure_url

        self.kb_append_uniq_group(self, 'mixed_content', i,
                                  group_klass=MixedContentInfoSet)

    def get_long_desc(self):
        """
        :return: A DETAILED description of the plugin functions and features.
        """
        return """
        This plugin finds HTTPS pages that include HTTP subresources (mixed
        content). Active mixed content (scripts, stylesheets, frames, embeds)
        is reported as a vulnerability. Passive mixed content (images, media,
        CSS background URLs, icons) is reported as information.

        Relative and protocol-relative URLs are ignored because they inherit
        the page scheme and are not mixed content.
        """


class MixedContentInfoSet(InfoSet):

    ITAG = 'insecure_url'

    TEMPLATE = (
        'The application includes the insecure HTTP resource'
        ' "{{ insecure_url }}" from {{ uris|length }} different HTTPS'
        ' URL(s). Mixed content weakens transport security because a network'
        ' attacker can observe or modify the cleartext subresource. The first'
        ' {{ uris|sample_count }} HTTPS URLs where this was found are:\n'
        ''
        '{% for url in uris[:10] %}'
        ' - {{ url }}\n'
        '{% endfor %}'
    )
