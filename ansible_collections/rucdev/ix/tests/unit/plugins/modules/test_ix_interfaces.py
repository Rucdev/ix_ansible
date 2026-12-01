# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_interfaces module."""

from __future__ import annotations

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_interfaces
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule


class TestIxInterfacesModule(TestIxModule):
    """Unit tests of the ix_interfaces module."""

    module = ix_interfaces

    def setUp(self) -> None:
        """Patch the connection used by the facts."""
        super().setUp()

        self.mock_get_resource_connection_facts = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.get_resource_connection_facts = (
            self.mock_get_resource_connection_facts.start()
        )

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()

    def test_ix_interfaces_parsed_full_running_config(self) -> None:
        """Parsed reads only the interface blocks of a full running-config."""
        running_config = dedent("""\
            hostname router
            !
            device USB0
              shutdown
            !
            interface GigaEthernet0.0
              description uplink
              ip mtu 1400
              no shutdown
            !
            interface GigaEthernet1.0
              shutdown
            !
            ip route default 192.0.2.254
            !
            ipv6 router ospf 1
              description not-an-interface
            !
            """)
        set_module_args({"running_config": running_config, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "name": "GigaEthernet0.0",
                "description": "uplink",
                "mtu": 1400,
                "enabled": True,
            },
            {"name": "GigaEthernet1.0", "enabled": False},
        ]

    def test_ix_interfaces_parsed_device_shutdown_only(self) -> None:
        """A shutdown under a device block alone gives no interface."""
        set_module_args(
            {"running_config": "device USB0\n  shutdown\n", "state": "parsed"},
        )
        result = self.execute_module(changed=False)
        assert not result["parsed"]
