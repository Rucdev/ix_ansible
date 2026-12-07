# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_interfaces module."""

from __future__ import annotations

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_interfaces
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    LITERAL_LIKE_NAMES,
    set_module_args,
)

from .ix_module import TestIxModule

# GigaEthernet2.0 with a description that ends with two spaces. IX keeps
# trailing spaces in the running-config (verified on IX2215 10.11.18).
RUNNING_CONFIG = (
    "interface GigaEthernet2.0\n"
    "  description trail  \n"
    "  no ip address\n"
    "  shutdown\n"
    "!\n"
)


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

        self.mock_get_data = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.interfaces.interfaces."
            "InterfacesFacts.get_interfaces_data",
        )
        self.get_data = self.mock_get_data.start()
        self.get_data.return_value = RUNNING_CONFIG

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_get_data.stop()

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

    def test_ix_interfaces_description_leading_space_fails(self) -> None:
        """A description that starts with a space is rejected in every state that takes config.

        IX removes the leading spaces, so the module would send it on every run.
        """
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for description in ("  lead", " pad ", " "):
                with self.subTest(state=state, description=description):
                    set_module_args(
                        {
                            "config": [
                                {
                                    "name": "GigaEthernet2.0",
                                    "description": description,
                                    "enabled": False,
                                },
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "description of GigaEthernet2.0 starts with a space, "
                        "which IX removes; remove the leading spaces"
                    )

    def test_ix_interfaces_description_trailing_space_idempotent(self) -> None:
        """A description that ends with spaces is accepted and matches the running-config."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "description": "trail  ",
                        "enabled": False,
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_interfaces_merged_description(self) -> None:
        """Merged replaces the description, which IX has only one of."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "description": "lead",
                        "enabled": False,
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.0", "description lead"],
            sort=False,
        )

    def test_ix_interfaces_description_literal_like(self) -> None:
        """A description that Python reads as a value is read as written (#150)."""
        for description in (
            *LITERAL_LIKE_NAMES,
            "10, 20",
            '"uplink"',
            "1 # to core",
        ):
            with self.subTest(description=description):
                config = f"interface GigaEthernet2.0\n  description {description}\n!\n"
                set_module_args({"running_config": config, "state": "parsed"})
                result = self.execute_module(changed=False)
                assert result["parsed"] == [
                    {
                        "name": "GigaEthernet2.0",
                        "description": description,
                        "enabled": True,
                    },
                ]

                self.get_data.return_value = config
                set_module_args(
                    {
                        "config": [
                            {"name": "GigaEthernet2.0", "description": description},
                        ],
                        "state": "merged",
                    },
                )
                self.execute_module(changed=False, commands=[])
