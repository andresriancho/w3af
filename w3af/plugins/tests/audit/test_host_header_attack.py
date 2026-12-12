"""
test_host_header_attack.py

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

from w3af.plugins.audit.host_header_attack import host_header_attack


class TestHostHeaderAttack(unittest.TestCase):

    @pytest.mark.deprecated
    def test_plugin_loads(self):
        plugin = host_header_attack()
        self.assertEqual(plugin.get_name(), 'host_header_attack')
        self.assertTrue(plugin.get_long_desc())
