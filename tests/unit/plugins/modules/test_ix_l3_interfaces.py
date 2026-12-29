# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_l3_interfaces module."""

from __future__ import annotations

from itertools import product
from textwrap import dedent
from typing import ClassVar
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_l3_interfaces
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule

RUNNING_CONFIG = dedent("""\
    interface GigaEthernet1.0
      ip address 192.0.2.1/24
      ipv6 address 2001:db8::1/64
    !
    """)

STATES = ("rendered", "merged", "replaced", "overridden", "deleted")

# "ip address" without an address (CRM 10.11 p159) and "ipv6 address autoconfig"
# (p210), next to address lines. IX2215 10.11.18 showed the ipcp, dhcp and
# autoconfig lines like this; the v6pv and map-e lines are written from the CRM.
ADDRESS_FORMS_CONFIG = dedent("""\
    interface BRI0.0
      encapsulation ppp
      ip address ipcp
    !
    interface GigaEthernet1.0
      ip address dhcp receive-default distance 10 metric 5
    !
    interface GigaEthernet1.1
      ip address dhcp
    !
    interface GigaEthernet2.0
      ip address v6pv lan GigaEthernet1.0
      ipv6 address autoconfig
    !
    interface Loopback1.0
      ip address 192.0.2.1/32
      ip address 192.0.2.2/32 secondary
      ipv6 address 2001:db8::/64 eui-64
      ipv6 address 2001:db8:1::1/64 anycast
    !
    interface Tunnel0.0
      ip address map-e
    !
    """)

# IX shows "ip mtu" after the addresses (IX2215 10.11.18).
MTU_CONFIG = dedent("""\
    interface GigaEthernet1.0
      ip address 192.0.2.1/24
      ip address 192.0.2.2/24 secondary
      ip mtu 1400
    !
    interface GigaEthernet2.0
      no ip address
      ip mtu 1300
    !
    """)

MTU_PARSED = [
    {
        "name": "GigaEthernet1.0",
        "ipv4": [
            {"address": "192.0.2.1/24"},
            {"address": "192.0.2.2/24", "secondary": True},
            {"mtu": 1400},
        ],
    },
    {"name": "GigaEthernet2.0", "ipv4": [{"mtu": 1300}]},
]


class TestIxL3InterfacesModule(TestIxModule):
    """Unit tests of the ix_l3_interfaces module."""

    module = ix_l3_interfaces

    def setUp(self) -> None:
        """Patch the connection and the function that returns the device config."""
        super().setUp()

        self.mock_get_resource_connection_facts = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.get_resource_connection_facts = (
            self.mock_get_resource_connection_facts.start()
        )

        self.mock_execute_show_command = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.l3_interfaces.l3_interfaces."
            "L3InterfacesFacts.get_l3_interfaces_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    def test_ix_l3_interfaces_rendered_valid_addresses(self) -> None:
        """Rendered gives the commands for valid IPv4 and IPv6 addresses."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [{"address": "198.51.100.1/24"}],
                        "ipv6": [{"address": "2001:db8:1::1/64"}],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == [
            "interface GigaEthernet1.0",
            "ip address 198.51.100.1/24",
            "ipv6 address 2001:db8:1::1/64",
        ]

    def test_ix_l3_interfaces_invalid_addresses(self) -> None:
        """Each invalid address fails with a message that names the problem."""
        for afi, address, message in (
            ("ipv4", "192.0.2.1", "address format is <ipv4 address>/<mask>"),
            ("ipv4", "192.0.2.1/33", "mask should be in range 0-32"),
            ("ipv4", "192.0.2.1/abc", "invalid value for mask: abc"),
            ("ipv4", "192.0.2.1/024", "invalid value for mask: 024"),
            ("ipv4", "192.0.2.1/08", "invalid value for mask: 08"),
            ("ipv4", "not-an-ip/24", "address should be an IPv4 address"),
            ("ipv4", "2001:db8::1/24", "address should be an IPv4 address"),
            ("ipv6", "2001:db8::1", "address format is <ipv6 address>/<mask>"),
            ("ipv6", "2001:db8::1/0", "mask should be in range 1-128"),
            ("ipv6", "2001:db8::1/129", "mask should be in range 1-128"),
            ("ipv6", "2001:db8::1/abc", "invalid value for mask: abc"),
            ("ipv6", "2001:db8::1/0064", "invalid value for mask: 0064"),
            ("ipv6", "2001:db8::1/064", "invalid value for mask: 064"),
            ("ipv6", "zzzz/64", "address should be an IPv6 address"),
            ("ipv6", "192.0.2.1/64", "address should be an IPv6 address"),
        ):
            with self.subTest(afi=afi, address=address):
                set_module_args(
                    {
                        "config": [
                            {"name": "GigaEthernet1.0", afi: [{"address": address}]},
                        ],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(failed=True)
                assert message in result["msg"]

    def test_ix_l3_interfaces_interface_name_case_fails(self) -> None:
        """A name whose type is not written as IX shows it is rejected in every state that takes config (#125)."""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {"name": "bri0.0", "ipv4": [{"address": "10.99.0.1/30"}]},
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "name: bri0.0 has the type bri, which IX shows as BRI; write BRI0.0"
                )

    def test_ix_l3_interfaces_ipv4_removal_order(self) -> None:
        """IPv4 addresses are removed so that IX keeps what want has and rejects nothing.

        IX replaces the primary when another one is set, removes the
        secondaries with the primary, and finds an address by its IP address
        alone, whatever the prefix length (verified on IX2215 10.11.18).
        """
        two = dedent("""\
            interface BRI0.0
              ip address 10.99.0.1/30
              ip address 10.99.0.5/30 secondary
            !
            """)
        three = dedent("""\
            interface BRI0.0
              ip address 10.99.0.1/30
              ip address 10.99.0.5/30 secondary
              ip address 10.99.0.9/30 secondary
            !
            """)
        prefix_length = dedent("""\
            interface BRI0.0
              ip address 10.99.0.9/30
              ip address 10.99.0.1/29 secondary
            !
            """)
        for running_config, args, commands in (
            # primary and secondary swapped: nothing is removed
            (
                two,
                {
                    "config": [
                        {
                            "name": "BRI0.0",
                            "ipv4": [
                                {"address": "10.99.0.5/30"},
                                {"address": "10.99.0.1/30", "secondary": True},
                            ],
                        },
                    ],
                    "state": "replaced",
                },
                [
                    "interface BRI0.0",
                    "ip address 10.99.0.5/30",
                    "ip address 10.99.0.1/30 secondary",
                ],
            ),
            # a new primary replaces the old one, which is not removed; the
            # secondary that want does not have is removed first
            (
                two,
                {
                    "config": [
                        {"name": "BRI0.0", "ipv4": [{"address": "10.99.0.9/30"}]},
                    ],
                    "state": "replaced",
                },
                [
                    "interface BRI0.0",
                    "no ip address 10.99.0.5/30 secondary",
                    "ip address 10.99.0.9/30",
                ],
            ),
            # a secondary becomes the primary, and the other secondary stays
            (
                three,
                {
                    "config": [
                        {
                            "name": "BRI0.0",
                            "ipv4": [
                                {"address": "10.99.0.5/30"},
                                {"address": "10.99.0.9/30", "secondary": True},
                            ],
                        },
                    ],
                    "state": "replaced",
                },
                ["interface BRI0.0", "ip address 10.99.0.5/30"],
            ),
            # the secondaries are removed before the primary
            (
                three,
                {"config": [{"name": "BRI0.0"}], "state": "deleted"},
                [
                    "interface BRI0.0",
                    "no ip address 10.99.0.5/30 secondary",
                    "no ip address 10.99.0.9/30 secondary",
                    "no ip address 10.99.0.1/30",
                ],
            ),
            (
                three,
                {
                    "config": [
                        {"name": "Loopback0.0", "ipv4": [{"address": "192.0.2.1/32"}]},
                    ],
                    "state": "overridden",
                },
                [
                    "interface BRI0.0",
                    "no ip address 10.99.0.5/30 secondary",
                    "no ip address 10.99.0.9/30 secondary",
                    "no ip address 10.99.0.1/30",
                    "interface Loopback0.0",
                    "ip address 192.0.2.1/32",
                ],
            ),
            # only the prefix length of a secondary changes: IX replaces it,
            # and "no ip address 10.99.0.1/29" would remove the new one
            (
                prefix_length,
                {
                    "config": [
                        {
                            "name": "BRI0.0",
                            "ipv4": [
                                {"address": "10.99.0.9/30"},
                                {"address": "10.99.0.1/30", "secondary": True},
                            ],
                        },
                    ],
                    "state": "replaced",
                },
                ["interface BRI0.0", "ip address 10.99.0.1/30 secondary"],
            ),
            # only the prefix length of the primary changes: IX replaces it and
            # keeps the secondary, so nothing is removed
            (
                two,
                {
                    "config": [
                        {
                            "name": "BRI0.0",
                            "ipv4": [
                                {"address": "10.99.0.1/31"},
                                {"address": "10.99.0.5/30", "secondary": True},
                            ],
                        },
                    ],
                    "state": "replaced",
                },
                ["interface BRI0.0", "ip address 10.99.0.1/31"],
            ),
            # a secondary becomes the primary with another prefix length: IX
            # rejects "no ip address 10.99.0.1/29 secondary" for the primary
            (
                prefix_length,
                {
                    "config": [
                        {"name": "BRI0.0", "ipv4": [{"address": "10.99.0.1/30"}]},
                    ],
                    "state": "replaced",
                },
                ["interface BRI0.0", "ip address 10.99.0.1/30"],
            ),
        ):
            with self.subTest(args=args):
                self.execute_show_command.return_value = running_config
                set_module_args(args)
                self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_l3_interfaces_ipv6_removal_first(self) -> None:
        """IPv6 addresses that want does not have are removed before the new ones are set.

        IX rejects an IPv6 address while the interface has the same address
        with another prefix length or written another way, and stores the
        address in its own form (verified on IX2215 10.11.18).
        """
        running_config = dedent("""\
            interface BRI0.0
              ipv6 address 2001:db8:99::1/64
            !
            """)
        for args, commands in (
            # another prefix length
            (
                {
                    "config": [
                        {"name": "BRI0.0", "ipv6": [{"address": "2001:db8:99::1/48"}]},
                    ],
                    "state": "replaced",
                },
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:99::1/64",
                    "ipv6 address 2001:db8:99::1/48",
                ],
            ),
            (
                {
                    "config": [
                        {"name": "BRI0.0", "ipv6": [{"address": "2001:db8:99::1/48"}]},
                    ],
                    "state": "overridden",
                },
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:99::1/64",
                    "ipv6 address 2001:db8:99::1/48",
                ],
            ),
            # the same address written another way is compared as written
            (
                {
                    "config": [
                        {
                            "name": "BRI0.0",
                            "ipv6": [{"address": "2001:db8:99:0::1/64"}],
                        },
                    ],
                    "state": "replaced",
                },
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:99::1/64",
                    "ipv6 address 2001:db8:99:0::1/64",
                ],
            ),
            # merged only adds; IX rejects the address
            (
                {
                    "config": [
                        {"name": "BRI0.0", "ipv6": [{"address": "2001:db8:99::1/48"}]},
                    ],
                    "state": "merged",
                },
                ["interface BRI0.0", "ipv6 address 2001:db8:99::1/48"],
            ),
        ):
            with self.subTest(args=args):
                self.execute_show_command.return_value = running_config
                set_module_args(args)
                self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_l3_interfaces_ipv6_anycast_change(self) -> None:
        """A change of anycast removes the address and sets it again.

        IX rejects the address while the interface has it, and "no ipv6
        address" removes it only with the same anycast (verified on IX2215
        10.11.18). Merged removes nothing, so it sends the line for IX to
        reject.
        """
        plain = "interface BRI0.0\n  ipv6 address 2001:db8:99::1/64\n!\n"
        anycast = "interface BRI0.0\n  ipv6 address 2001:db8:99::1/64 anycast\n!\n"
        for running_config, entry, state, commands in (
            (
                plain,
                {"address": "2001:db8:99::1/64", "anycast": True},
                "replaced",
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:99::1/64",
                    "ipv6 address 2001:db8:99::1/64 anycast",
                ],
            ),
            (
                anycast,
                {"address": "2001:db8:99::1/64"},
                "overridden",
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:99::1/64 anycast",
                    "ipv6 address 2001:db8:99::1/64",
                ],
            ),
            (
                plain,
                {"address": "2001:db8:99::1/64", "anycast": True},
                "merged",
                ["interface BRI0.0", "ipv6 address 2001:db8:99::1/64 anycast"],
            ),
        ):
            with self.subTest(entry=entry, state=state):
                self.execute_show_command.return_value = running_config
                set_module_args(
                    {"config": [{"name": "BRI0.0", "ipv6": [entry]}], "state": state},
                )
                self.execute_module(changed=True, commands=commands, sort=False)
        # anycast false is the same as no anycast, and merged keeps the
        # anycast of the device when want leaves it out
        for running_config, entry, state in (
            (plain, {"address": "2001:db8:99::1/64", "anycast": False}, "replaced"),
            (plain, {"address": "2001:db8:99::1/64", "anycast": False}, "merged"),
            (anycast, {"address": "2001:db8:99::1/64"}, "merged"),
        ):
            with self.subTest(entry=entry, state=state):
                self.execute_show_command.return_value = running_config
                set_module_args(
                    {"config": [{"name": "BRI0.0", "ipv6": [entry]}], "state": state},
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_ipv6_eui_change(self) -> None:
        """A change of eui removes the address and sets it again (#178).

        IX rejects the address while the interface has it, and "no ipv6
        address" without eui-64 removes nothing (verified on IX2215 10.11.17).
        Merged removes nothing, so it sends the line for IX to reject.
        """
        plain = "interface GigaEthernet2.0\n  ipv6 address 2001:db8:88::1/64\n!\n"
        eui = "interface GigaEthernet2.0\n  ipv6 address 2001:db8:88::1/64 eui-64\n!\n"
        anycast = (
            "interface GigaEthernet2.0\n  ipv6 address 2001:db8:88::1/64 anycast\n!\n"
        )
        for running_config, entry, state, commands in (
            (
                eui,
                {"address": "2001:db8:88::1/64"},
                "replaced",
                [
                    "interface GigaEthernet2.0",
                    "no ipv6 address 2001:db8:88::1/64 eui-64",
                    "ipv6 address 2001:db8:88::1/64",
                ],
            ),
            (
                eui,
                {"address": "2001:db8:88::1/64", "eui": False},
                "overridden",
                [
                    "interface GigaEthernet2.0",
                    "no ipv6 address 2001:db8:88::1/64 eui-64",
                    "ipv6 address 2001:db8:88::1/64",
                ],
            ),
            (
                plain,
                {"address": "2001:db8:88::1/64", "eui": True},
                "replaced",
                [
                    "interface GigaEthernet2.0",
                    "no ipv6 address 2001:db8:88::1/64",
                    "ipv6 address 2001:db8:88::1/64 eui-64",
                ],
            ),
            # anycast and eui changed together
            (
                anycast,
                {"address": "2001:db8:88::1/64", "eui": True},
                "replaced",
                [
                    "interface GigaEthernet2.0",
                    "no ipv6 address 2001:db8:88::1/64 anycast",
                    "ipv6 address 2001:db8:88::1/64 eui-64",
                ],
            ),
            (
                eui,
                {"address": "2001:db8:88::1/64", "eui": False},
                "merged",
                ["interface GigaEthernet2.0", "ipv6 address 2001:db8:88::1/64"],
            ),
            (
                plain,
                {"address": "2001:db8:88::1/64", "eui": True},
                "merged",
                ["interface GigaEthernet2.0", "ipv6 address 2001:db8:88::1/64 eui-64"],
            ),
        ):
            with self.subTest(running_config=running_config, entry=entry, state=state):
                self.execute_show_command.return_value = running_config
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet2.0", "ipv6": [entry]}],
                        "state": state,
                    },
                )
                self.execute_module(changed=True, commands=commands, sort=False)
        # eui false is the same as no eui, and merged keeps the eui of the
        # device when want leaves it out
        for running_config, entry, state in (
            (eui, {"address": "2001:db8:88::1/64", "eui": True}, "replaced"),
            (eui, {"address": "2001:db8:88::1/64", "eui": True}, "overridden"),
            (eui, {"address": "2001:db8:88::1/64", "eui": True}, "merged"),
            (eui, {"address": "2001:db8:88::1/64"}, "merged"),
            (plain, {"address": "2001:db8:88::1/64", "eui": False}, "replaced"),
            (plain, {"address": "2001:db8:88::1/64", "eui": False}, "merged"),
        ):
            with self.subTest(running_config=running_config, entry=entry, state=state):
                self.execute_show_command.return_value = running_config
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet2.0", "ipv6": [entry]}],
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_ipv6_eui_deleted(self) -> None:
        """Deleted removes an eui-64 address with eui-64, the only form IX takes."""
        self.execute_show_command.return_value = (
            "interface GigaEthernet2.0\n  ipv6 address 2001:db8:88::1/64 eui-64\n!\n"
        )
        set_module_args(
            {"config": [{"name": "GigaEthernet2.0"}], "state": "deleted"},
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet2.0",
                "no ipv6 address 2001:db8:88::1/64 eui-64",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_ipv6_anycast_with_eui(self) -> None:
        """Anycast true with eui true fails in every state before anything is sent.

        IX takes "ipv6 address A anycast eui-64" but keeps only anycast
        (IX2215 10.11.17), so the address would never match the device.
        """
        self.execute_show_command.return_value = (
            "interface GigaEthernet2.0\n  ipv6 address 2001:db8:88::1/64 anycast\n!\n"
        )
        for state in STATES:
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2.0",
                                "ipv6": [
                                    {
                                        "address": "2001:db8:88::1/64",
                                        "anycast": True,
                                        "eui": True,
                                    },
                                ],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "ipv6 address 2001:db8:88::1/64 of GigaEthernet2.0 has anycast: true"
                    " with eui: true; IX does not keep eui-64 on an anycast address,"
                    " set only one of them"
                )
                assert "commands" not in result

    def test_ix_l3_interfaces_merged_invalid_address(self) -> None:
        """Merged rejects an invalid address before it sends any command."""
        self.execute_show_command.return_value = RUNNING_CONFIG
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet1.0", "ipv6": [{"address": "zzzz/64"}]},
                ],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "address should be an IPv6 address" in result["msg"]

    def test_ix_l3_interfaces_merged_idempotent(self) -> None:
        """Merged with the addresses that the device has changes nothing."""
        self.execute_show_command.return_value = RUNNING_CONFIG
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [{"address": "192.0.2.1/24"}],
                        "ipv6": [{"address": "2001:db8::1/64"}],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    SECONDARY_CONFIG = dedent("""\
        interface GigaEthernet2.0
          ip address 10.99.0.1/30
          ip address 10.99.0.5/30 secondary
        !
        """)

    SECONDARY_TO_PRIMARY_WARNING = (
        "GigaEthernet2.0: 10.99.0.5/30 is a secondary on the device and becomes the"
        " primary because secondary is left out and IX drops the primary 10.99.0.1/30;"
        " set secondary: true to keep it a secondary"
    )

    def test_ix_l3_interfaces_merged_secondary_omitted(self) -> None:
        """Merged makes an address without secondary the primary (#135).

        Only a left-out secondary is warned about; false is taken as meant.
        """
        self.execute_show_command.return_value = self.SECONDARY_CONFIG
        for secondary, expected in (
            ({}, [self.SECONDARY_TO_PRIMARY_WARNING]),
            ({"secondary": False}, []),
        ):
            with self.subTest(secondary=secondary):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2.0",
                                "ipv4": [{"address": "10.99.0.5/30", **secondary}],
                            },
                        ],
                        "state": "merged",
                    },
                )
                # IX makes the secondary the primary and drops the old primary
                result = self.execute_module_with_warnings(
                    changed=True,
                    commands=["interface GigaEthernet2.0", "ip address 10.99.0.5/30"],
                )
                assert result["warnings"] == expected

    def test_ix_l3_interfaces_replaced_secondary_omitted_no_warning(self) -> None:
        """Replaced makes a left-out secondary the primary without a warning, as before #135."""
        self.execute_show_command.return_value = self.SECONDARY_CONFIG
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "ipv4": [{"address": "10.99.0.5/30"}],
                    },
                ],
                "state": "replaced",
            },
        )
        result = self.execute_module_with_warnings(
            changed=True,
            commands=["interface GigaEthernet2.0", "ip address 10.99.0.5/30"],
        )
        assert result["warnings"] == []

    def test_ix_l3_interfaces_secondary_omitted_primary_idempotent(self) -> None:
        """Without secondary, merged, replaced and overridden change nothing for the primary (#135)."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet2.0
              ip address 10.99.0.5/30
            !
            """)
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2.0",
                                "ipv4": [{"address": "10.99.0.5/30"}],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module_with_warnings(changed=False, commands=[])
                assert result["warnings"] == []

    def test_ix_l3_interfaces_merged_secondary_true_kept(self) -> None:
        """Merged with secondary true for a secondary changes nothing (#135)."""
        self.execute_show_command.return_value = self.SECONDARY_CONFIG
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "ipv4": [{"address": "10.99.0.5/30", "secondary": True}],
                    },
                ],
                "state": "merged",
            },
        )
        result = self.execute_module_with_warnings(changed=False, commands=[])
        assert result["warnings"] == []

    def test_ix_l3_interfaces_multiple_primaries(self) -> None:
        """More than one IPv4 address without secondary true fails in every state (#135)."""
        self.execute_show_command.return_value = self.SECONDARY_CONFIG
        for secondary in ({}, {"secondary": False}):
            for state in STATES:
                with self.subTest(secondary=secondary, state=state):
                    set_module_args(
                        {
                            "config": [
                                {
                                    "name": "GigaEthernet2.0",
                                    "ipv4": [
                                        {"address": "10.99.0.1/30"},
                                        {"address": "10.99.0.5/30", **secondary},
                                    ],
                                },
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "ipv4 of GigaEthernet2.0 has more than one primary address"
                        " (10.99.0.1/30, 10.99.0.5/30); set secondary: true on all but one"
                    )

    def test_ix_l3_interfaces_parsed_address_forms(self) -> None:
        """Only address lines are read as addresses; autoconfig is read as autoconfig."""
        set_module_args({"running_config": ADDRESS_FORMS_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {"name": "BRI0.0"},
            {"name": "GigaEthernet1.0"},
            {"name": "GigaEthernet1.1"},
            {"name": "GigaEthernet2.0", "ipv6": [{"autoconfig": {"enable": True}}]},
            {
                "name": "Loopback1.0",
                "ipv4": [
                    {"address": "192.0.2.1/32"},
                    {"address": "192.0.2.2/32", "secondary": True},
                ],
                "ipv6": [
                    {"address": "2001:db8::/64", "eui": True},
                    {"address": "2001:db8:1::1/64", "anycast": True},
                ],
            },
            {"name": "Tunnel0.0"},
        ]

    def test_ix_l3_interfaces_other_interface_with_address_forms(self) -> None:
        """Lines without an address on other interfaces do not fail the module."""
        self.execute_show_command.return_value = ADDRESS_FORMS_CONFIG
        loopback = [
            "interface Loopback0.0",
            "ip address 198.51.100.1/32",
            "ipv6 address 2001:db8:2::1/64",
        ]
        config = [
            {
                "name": "Loopback0.0",
                "ipv4": [{"address": "198.51.100.1/32"}],
                "ipv6": [{"address": "2001:db8:2::1/64"}],
            },
        ]
        removed = [
            "interface GigaEthernet2.0",
            "no ipv6 address autoconfig",
            "interface Loopback1.0",
            "no ip address 192.0.2.2/32 secondary",
            "no ip address 192.0.2.1/32",
            "no ipv6 address 2001:db8::/64 eui-64",
            "no ipv6 address 2001:db8:1::1/64 anycast",
        ]
        for state, args, commands in (
            ("merged", {"config": config}, loopback),
            ("replaced", {"config": config}, loopback),
            ("overridden", {"config": config}, removed + loopback),
            ("deleted", {"config": [{"name": "Loopback0.0"}]}, []),
            ("deleted", {}, removed),
        ):
            with self.subTest(state=state, args=args):
                set_module_args({**args, "state": state})
                self.execute_module(changed=bool(commands), commands=commands)

    def test_ix_l3_interfaces_autoconfig_idempotent(self) -> None:
        """Autoconfig that the device has changes nothing."""
        for line, autoconfig in (
            ("ipv6 address autoconfig", {"enable": True}),
            (
                "ipv6 address autoconfig receive-default",
                {"enable": True, "default": True},
            ),
        ):
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(line=line, state=state):
                    self.execute_show_command.return_value = (
                        f"interface GigaEthernet2.0\n  {line}\n!\n"
                    )
                    set_module_args(
                        {
                            "config": [
                                {
                                    "name": "GigaEthernet2.0",
                                    "ipv6": [{"autoconfig": autoconfig}],
                                },
                            ],
                            "state": state,
                        },
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_autoconfig_disabled(self) -> None:
        """Autoconfig with enable false removes the configured autoconfig."""
        for line, state in product(
            ("ipv6 address autoconfig", "ipv6 address autoconfig receive-default"),
            ("merged", "replaced", "overridden"),
        ):
            with self.subTest(line=line, state=state):
                self.execute_show_command.return_value = (
                    f"interface GigaEthernet2.0\n  {line}\n!\n"
                )
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2.0",
                                "ipv6": [{"autoconfig": {"enable": False}}],
                            },
                        ],
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    commands=["interface GigaEthernet2.0", f"no {line}"],
                )

    def test_ix_l3_interfaces_autoconfig_disabled_without_autoconfig(self) -> None:
        """Autoconfig with enable false changes nothing when the device has none."""
        self.execute_show_command.return_value = RUNNING_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet1.0",
                                "ipv4": [{"address": "192.0.2.1/24"}],
                                "ipv6": [
                                    {"address": "2001:db8::1/64"},
                                    {"autoconfig": {"enable": False}},
                                ],
                            },
                        ],
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_autoconfig_disabled_with_default(self) -> None:
        """Autoconfig with enable false and default true fails in every state."""
        self.execute_show_command.return_value = RUNNING_CONFIG
        for state in STATES:
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet1.0",
                                "ipv6": [
                                    {"autoconfig": {"enable": False, "default": True}},
                                ],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "ipv6 autoconfig of GigaEthernet1.0 has enable: false with default: true;"
                    " remove default to remove autoconfig, or set enable: true"
                )

    def test_ix_l3_interfaces_mtu_parsed(self) -> None:
        """An "ip mtu" line is read as an ipv4 entry with mtu (#85)."""
        set_module_args({"running_config": MTU_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == MTU_PARSED

    def test_ix_l3_interfaces_mtu_idempotent(self) -> None:
        """The gathered config, or mtu in an address entry, changes nothing."""
        self.execute_show_command.return_value = MTU_CONFIG
        in_address_entry = [
            {
                "name": "GigaEthernet1.0",
                "ipv4": [
                    {"address": "192.0.2.1/24", "mtu": 1400},
                    {"address": "192.0.2.2/24", "secondary": True},
                ],
            },
            {"name": "GigaEthernet2.0", "ipv4": [{"mtu": 1300}]},
        ]
        for config in (MTU_PARSED, in_address_entry):
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(config=config, state=state):
                    set_module_args({"config": config, "state": state})
                    self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_mtu_merged(self) -> None:
        """Merged sets ip mtu and keeps the addresses, with or without an address in want."""
        self.execute_show_command.return_value = MTU_CONFIG
        cases = (
            (
                [{"name": "GigaEthernet1.0", "ipv4": [{"mtu": 1500}]}],
                ["interface GigaEthernet1.0", "ip mtu 1500"],
            ),
            (
                [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [
                            {"address": "192.0.2.3/24", "secondary": True, "mtu": 1500},
                        ],
                    },
                ],
                [
                    "interface GigaEthernet1.0",
                    "ip address 192.0.2.3/24 secondary",
                    "ip mtu 1500",
                ],
            ),
            (
                [{"name": "Loopback0.0", "ipv4": [{"mtu": 1400}]}],
                ["interface Loopback0.0", "ip mtu 1400"],
            ),
            # merged removes nothing: mtu left out keeps the device value
            (
                [{"name": "GigaEthernet2.0", "ipv4": [{"address": "198.51.100.1/24"}]}],
                ["interface GigaEthernet2.0", "ip address 198.51.100.1/24"],
            ),
        )
        for config, commands in cases:
            with self.subTest(config=config):
                set_module_args({"config": config, "state": "merged"})
                self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_l3_interfaces_mtu_removed(self) -> None:
        """Replaced, overridden and deleted remove an ip mtu that want does not give.

        The removal does not depend on the addresses of want, and comes
        after them.
        """
        self.execute_show_command.return_value = MTU_CONFIG
        addresses = [
            {"address": "192.0.2.1/24"},
            {"address": "192.0.2.2/24", "secondary": True},
        ]
        cases = (
            (
                "replaced",
                [{"name": "GigaEthernet1.0", "ipv4": addresses}],
                ["interface GigaEthernet1.0", "no ip mtu 1400"],
            ),
            (
                "replaced",
                [{"name": "GigaEthernet1.0", "ipv4": [{"address": "192.0.2.9/24"}]}],
                [
                    "interface GigaEthernet1.0",
                    "no ip address 192.0.2.2/24 secondary",
                    "ip address 192.0.2.9/24",
                    "no ip mtu 1400",
                ],
            ),
            (
                "replaced",
                [{"name": "GigaEthernet2.0"}],
                ["interface GigaEthernet2.0", "no ip mtu 1300"],
            ),
            (
                "overridden",
                [{"name": "GigaEthernet1.0", "ipv4": [*addresses, {"mtu": 1400}]}],
                ["interface GigaEthernet2.0", "no ip mtu 1300"],
            ),
            (
                "deleted",
                [{"name": "GigaEthernet1.0"}],
                [
                    "interface GigaEthernet1.0",
                    "no ip address 192.0.2.2/24 secondary",
                    "no ip address 192.0.2.1/24",
                    "no ip mtu 1400",
                ],
            ),
        )
        for state, config, commands in cases:
            with self.subTest(state=state, config=config):
                set_module_args({"config": config, "state": state})
                self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_l3_interfaces_mtu_rendered(self) -> None:
        """Rendered gives ip mtu after the addresses."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [{"mtu": 1400}, {"address": "192.0.2.1/24"}],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet1.0",
            "ip address 192.0.2.1/24",
            "ip mtu 1400",
        ]

    def test_ix_l3_interfaces_mtu_different_values(self) -> None:
        """Entries of an interface with different mtu values fail; the same value twice does not."""
        self.execute_show_command.return_value = MTU_CONFIG
        for state in STATES:
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet1.0",
                                "ipv4": [
                                    {"mtu": 1500},
                                    {"address": "192.0.2.1/24", "mtu": 1400},
                                ],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "ipv4 mtu of GigaEthernet1.0 is given with different values "
                    "(1400, 1500); IX has one ip mtu for an interface"
                )
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "ipv4": [{"mtu": 1300}, {"mtu": 1300}],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_autoconfig_and_address(self) -> None:
        """Autoconfig and an IPv6 address replace each other with the old one removed first.

        IX rejects an IPv6 address while the interface has autoconfig, and
        autoconfig while it has an address (verified on IX2215 10.11.18).
        """
        autoconfig = "interface BRI0.0\n  ipv6 address autoconfig\n!\n"
        address = "interface BRI0.0\n  ipv6 address 2001:db8:97::1/64\n!\n"
        for running_config, ipv6, state, commands in (
            (
                autoconfig,
                [{"address": "2001:db8:97::1/64"}],
                "replaced",
                [
                    "interface BRI0.0",
                    "no ipv6 address autoconfig",
                    "ipv6 address 2001:db8:97::1/64",
                ],
            ),
            (
                autoconfig,
                [{"address": "2001:db8:97::1/64"}],
                "overridden",
                [
                    "interface BRI0.0",
                    "no ipv6 address autoconfig",
                    "ipv6 address 2001:db8:97::1/64",
                ],
            ),
            # merged removes autoconfig only with enable false
            (
                autoconfig,
                [{"autoconfig": {"enable": False}}, {"address": "2001:db8:97::1/64"}],
                "merged",
                [
                    "interface BRI0.0",
                    "no ipv6 address autoconfig",
                    "ipv6 address 2001:db8:97::1/64",
                ],
            ),
            # otherwise IX rejects the address
            (
                autoconfig,
                [{"address": "2001:db8:97::1/64"}],
                "merged",
                ["interface BRI0.0", "ipv6 address 2001:db8:97::1/64"],
            ),
            (
                address,
                [{"autoconfig": {"enable": True}}],
                "replaced",
                [
                    "interface BRI0.0",
                    "no ipv6 address 2001:db8:97::1/64",
                    "ipv6 address autoconfig",
                ],
            ),
            # IX rejects autoconfig
            (
                address,
                [{"autoconfig": {"enable": True}}],
                "merged",
                ["interface BRI0.0", "ipv6 address autoconfig"],
            ),
        ):
            with self.subTest(running_config=running_config, ipv6=ipv6, state=state):
                self.execute_show_command.return_value = running_config
                set_module_args(
                    {"config": [{"name": "BRI0.0", "ipv6": ipv6}], "state": state},
                )
                self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_l3_interfaces_empty_entry(self) -> None:
        """An ipv4 or ipv6 entry with no value fails in every state."""
        self.execute_show_command.return_value = RUNNING_CONFIG
        for afi, entry, state in product(
            ("ipv4", "ipv6"),
            ({}, {"address": ""}, {"address": None}),
            STATES,
        ):
            with self.subTest(afi=afi, entry=entry, state=state):
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet1.0", afi: [entry]}],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                keys = {"ipv4": "address or source_interface", "ipv6": "address"}[afi]
                assert result["msg"] == (
                    f"an {afi} entry of GigaEthernet1.0 has no value,"
                    f" set {keys} or remove the entry"
                )

    def test_ix_l3_interfaces_empty_entry_with_valid_entry(self) -> None:
        """An entry with no value fails even when the list also has a valid entry."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [{"address": "198.51.100.1/24"}, {"address": ""}],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(failed=True)
        assert "an ipv4 entry of GigaEthernet1.0 has no value" in result["msg"]

    def test_ix_l3_interfaces_entry_without_address(self) -> None:
        """An entry with a value other than address is not rejected."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv6": [{"autoconfig": {"enable": True}}],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == [
            "interface GigaEthernet1.0",
            "ipv6 address autoconfig",
        ]

    # The lines are in the form IX2215 10.11.18 shows them (BRI0.0 and
    # Tunnel0.0 were seen on the device). IX holds either ip unnumbered or
    # addresses on an interface, never both.
    UNNUMBERED_CONFIG = dedent("""\
        interface BRI0.0
          encapsulation ppp
          no auto-connect
          ip unnumbered Loopback0.0
          shutdown
        !
        interface Tunnel0.0
          ip unnumbered
        !
        interface USB-Serial0.0
          encapsulation ppp
          ip address 192.0.2.1/30
          ip address 198.51.100.1/30 secondary
        !
        """)

    UNNUMBERED_FACTS: ClassVar[list] = [
        {"name": "BRI0.0", "ipv4": [{"source_interface": {"name": "Loopback0.0"}}]},
        {"name": "Tunnel0.0", "ipv4": [{"source_interface": {"set": True}}]},
        {
            "name": "USB-Serial0.0",
            "ipv4": [
                {"address": "192.0.2.1/30"},
                {"address": "198.51.100.1/30", "secondary": True},
            ],
        },
    ]

    def _set_unnumbered(self, config: list, state: str) -> None:
        self.execute_show_command.return_value = self.UNNUMBERED_CONFIG
        set_module_args({"config": config, "state": state})

    def test_ix_l3_interfaces_unnumbered_parsed(self) -> None:
        """Parsed reads ip unnumbered with the borrowed interface, and set without one."""
        set_module_args(
            {"running_config": self.UNNUMBERED_CONFIG, "state": "parsed"},
        )
        result = self.execute_module(changed=False)
        assert result["parsed"] == self.UNNUMBERED_FACTS

    def test_ix_l3_interfaces_unnumbered_gathered_idempotent(self) -> None:
        """Merged, replaced and overridden with the gathered config change nothing."""
        self.execute_show_command.return_value = self.UNNUMBERED_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == self.UNNUMBERED_FACTS
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self._set_unnumbered(self.UNNUMBERED_FACTS, state)
                self.execute_module(changed=False, commands=[])

    def test_ix_l3_interfaces_unnumbered_over_addresses(self) -> None:
        """Sending ip unnumbered alone replaces the addresses, with no "no ip address" lines."""
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                self._set_unnumbered(
                    [
                        {
                            "name": "USB-Serial0.0",
                            "ipv4": [{"source_interface": {"name": "Loopback0.0"}}],
                        },
                    ],
                    state,
                )
                result = self.execute_module_with_warnings(
                    changed=True,
                    commands=["interface USB-Serial0.0", "ip unnumbered Loopback0.0"],
                    sort=False,
                )
                assert result["warnings"] == []

    def test_ix_l3_interfaces_unnumbered_replaced_by_address(self) -> None:
        """Replaced removes ip unnumbered before it sets the addresses."""
        self._set_unnumbered(
            [
                {
                    "name": "BRI0.0",
                    "ipv4": [
                        {"address": "203.0.113.1/30"},
                        {"address": "203.0.113.5/30", "secondary": True},
                    ],
                },
            ],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface BRI0.0",
                "no ip unnumbered Loopback0.0",
                "ip address 203.0.113.1/30",
                "ip address 203.0.113.5/30 secondary",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_unnumbered_merged_address(self) -> None:
        """Merged sends only the address, which replaces ip unnumbered on IX."""
        self._set_unnumbered(
            [{"name": "BRI0.0", "ipv4": [{"address": "203.0.113.1/30"}]}],
            "merged",
        )
        result = self.execute_module_with_warnings(
            changed=True,
            commands=["interface BRI0.0", "ip address 203.0.113.1/30"],
            sort=False,
        )
        assert result["warnings"] == []

    def test_ix_l3_interfaces_unnumbered_name_left_to_ix(self) -> None:
        """Names that IX shows as written, or rejects itself, are sent as given."""
        for source in ("GigaEthernet1.0", "USB-Serial0.0", "BVI0", "lo0.0", "Foo0.0"):
            with self.subTest(source=source):
                self._set_unnumbered(
                    [
                        {
                            "name": "Tunnel0.0",
                            "ipv4": [{"source_interface": {"name": source}}],
                        },
                    ],
                    "merged",
                )
                self.execute_module(
                    changed=True,
                    commands=["interface Tunnel0.0", f"ip unnumbered {source}"],
                    sort=False,
                )

    def test_ix_l3_interfaces_unnumbered_merged_change(self) -> None:
        """Merged sends ip unnumbered again to change the form, with no "no" first.

        set gives the form without an interface, so it replaces a configured
        interface instead of keeping it.
        """
        self._set_unnumbered(
            [
                {"name": "BRI0.0", "ipv4": [{"source_interface": {"set": True}}]},
                {
                    "name": "Tunnel0.0",
                    "ipv4": [{"source_interface": {"name": "GigaEthernet1.0"}}],
                },
            ],
            "merged",
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface BRI0.0",
                "ip unnumbered",
                "interface Tunnel0.0",
                "ip unnumbered GigaEthernet1.0",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_unnumbered_replaced_change(self) -> None:
        """Replaced sends ip unnumbered again to change the form, with no "no" first."""
        self._set_unnumbered(
            [
                {"name": "BRI0.0", "ipv4": [{"source_interface": {"set": True}}]},
                {
                    "name": "Tunnel0.0",
                    "ipv4": [{"source_interface": {"name": "Loopback0.0"}}],
                },
            ],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface BRI0.0",
                "ip unnumbered",
                "interface Tunnel0.0",
                "ip unnumbered Loopback0.0",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_unnumbered_deleted(self) -> None:
        """Deleted removes ip unnumbered."""
        self._set_unnumbered(
            [{"name": "BRI0.0"}, {"name": "Tunnel0.0"}],
            "deleted",
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface BRI0.0",
                "no ip unnumbered Loopback0.0",
                "interface Tunnel0.0",
                "no ip unnumbered",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_unnumbered_overridden(self) -> None:
        """Overridden removes ip unnumbered from the interfaces that are not given."""
        self._set_unnumbered(
            [
                {
                    "name": "USB-Serial0.0",
                    "ipv4": [{"source_interface": {"name": "Loopback0.0"}}],
                },
            ],
            "overridden",
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface BRI0.0",
                "no ip unnumbered Loopback0.0",
                "interface Tunnel0.0",
                "no ip unnumbered",
                "interface USB-Serial0.0",
                "ip unnumbered Loopback0.0",
            ],
            sort=False,
        )

    def test_ix_l3_interfaces_unnumbered_with_mtu(self) -> None:
        """The mtu in the entry of ip unnumbered is the ip mtu of the interface (#85)."""
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                self._set_unnumbered(
                    [
                        {
                            "name": "BRI0.0",
                            "ipv4": [
                                {
                                    "source_interface": {"name": "Loopback0.0"},
                                    "mtu": 1400,
                                },
                            ],
                        },
                    ],
                    state,
                )
                self.execute_module(
                    changed=True,
                    commands=["interface BRI0.0", "ip mtu 1400"],
                    sort=False,
                )

    def test_ix_l3_interfaces_unnumbered_rendered(self) -> None:
        """Rendered writes ip unnumbered with and without the interface."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "BRI0.0",
                        "ipv4": [{"source_interface": {"name": "Loopback0.0"}}],
                    },
                    {
                        "name": "Tunnel0.0",
                        "ipv4": [{"source_interface": {"set": True}}],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface BRI0.0",
            "ip unnumbered Loopback0.0",
            "interface Tunnel0.0",
            "ip unnumbered",
        ]

    def test_ix_l3_interfaces_unnumbered_rejects(self) -> None:
        """An ip unnumbered that IX cannot hold as given fails the module in every state."""
        cases = [
            (
                [{"address": "192.0.2.1/30"}, {"source_interface": {"set": True}}],
                "cannot be given with an ipv4 address",
            ),
            (
                [{"address": "192.0.2.1/30", "source_interface": {"set": True}}],
                "cannot be given with an ipv4 address",
            ),
            (
                [
                    {"source_interface": {"name": "Loopback0.0"}},
                    {"source_interface": {"set": True}},
                ],
                "more than once",
            ),
            (
                [{"source_interface": {"name": "Loopback0.0"}, "secondary": False}],
                "cannot be given with secondary in the same entry",
            ),
            ([{"source_interface": {"set": False}}], "set: false"),
            (
                [{"source_interface": {"name": "loopback0.0"}}],
                (
                    "BRI0.0 ipv4 source_interface name: loopback0.0 has the type loopback, "
                    "which IX shows as Loopback; write Loopback0.0"
                ),
            ),
            (
                [{"source_interface": {"name": "usb-serial0.0"}}],
                "which IX shows as USB-Serial; write USB-Serial0.0",
            ),
            (
                [{"source_interface": {"name": "Loopback0.0 "}}],
                "starts or ends with a space",
            ),
            (
                [{"source_interface": {"name": "Loopback0.0", "set": True}}],
                "both name and set",
            ),
            ([{"source_interface": {}}], "set address or source_interface"),
        ]
        for ipv4, message in cases:
            for state in STATES:
                with self.subTest(ipv4=ipv4, state=state):
                    self._set_unnumbered([{"name": "BRI0.0", "ipv4": ipv4}], state)
                    result = self.execute_module(failed=True)
                    assert message in result["msg"]

    # The lines are in the form and the order IX2215 10.11.17 shows them.
    MSS_CONFIG = dedent("""\
        interface GigaEthernet1.0
          ip address 192.0.2.1/24
          ip mtu 1400
          ip tcp adjust-mss auto
          ipv6 address 2001:db8::1/64
          ipv6 tcp adjust-mss 1380
        !
        interface GigaEthernet2.0
          no ip address
          ip tcp adjust-mss 1400
        !
        """)

    MSS_FACTS: ClassVar[list] = [
        {
            "name": "GigaEthernet1.0",
            "ipv4": [
                {"address": "192.0.2.1/24"},
                {"mtu": 1400},
                {"tcp_adjust_mss": "auto"},
            ],
            "ipv6": [{"address": "2001:db8::1/64"}, {"tcp_adjust_mss": "1380"}],
        },
        {"name": "GigaEthernet2.0", "ipv4": [{"tcp_adjust_mss": "1400"}]},
    ]

    def _run_mss(self, config: list, state: str, commands: list) -> None:
        """Run the module against MSS_CONFIG and check the commands in order."""
        self.execute_show_command.return_value = self.MSS_CONFIG
        set_module_args({"config": config, "state": state})
        self.execute_module(changed=bool(commands), commands=commands, sort=False)

    def test_ix_l3_interfaces_mss_parsed(self) -> None:
        """Parsed reads the MSS of IPv4 and IPv6, a number or auto (#88)."""
        set_module_args({"running_config": self.MSS_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == self.MSS_FACTS

    def test_ix_l3_interfaces_mss_idempotent(self) -> None:
        """The gathered config, or the MSS as an int in an address entry, changes nothing (#88)."""
        self.execute_show_command.return_value = self.MSS_CONFIG
        set_module_args({"state": "gathered"})
        gathered = self.execute_module(changed=False)["gathered"]
        assert gathered == self.MSS_FACTS
        in_address_entry = [
            {
                "name": "GigaEthernet1.0",
                "ipv4": [
                    {"address": "192.0.2.1/24", "mtu": 1400, "tcp_adjust_mss": "auto"},
                ],
                "ipv6": [{"address": "2001:db8::1/64", "tcp_adjust_mss": 1380}],
            },
            {"name": "GigaEthernet2.0", "ipv4": [{"tcp_adjust_mss": 1400}]},
        ]
        for config in (gathered, in_address_entry):
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(config=config, state=state):
                    self._run_mss(config, state, [])

    def test_ix_l3_interfaces_mss_changed(self) -> None:
        """The MSS is set, changed without a "no" first, or removed (#88)."""
        ge1 = {
            "name": "GigaEthernet1.0",
            "ipv4": [{"address": "192.0.2.1/24", "mtu": 1400}],
            "ipv6": [{"address": "2001:db8::1/64"}],
        }
        cases = (
            (
                "merged",
                [
                    {
                        "name": "GigaEthernet1.0",
                        "ipv4": [{"tcp_adjust_mss": 64}],
                        "ipv6": [{"tcp_adjust_mss": "auto"}],
                    },
                ],
                [
                    "interface GigaEthernet1.0",
                    "ip tcp adjust-mss 64",
                    "ipv6 tcp adjust-mss auto",
                ],
            ),
            # merged removes nothing: the MSS left out keeps the device value
            ("merged", [ge1], []),
            (
                "replaced",
                [ge1],
                [
                    "interface GigaEthernet1.0",
                    "no ip tcp adjust-mss auto",
                    "no ipv6 tcp adjust-mss 1380",
                ],
            ),
            (
                "overridden",
                [
                    {
                        **ge1,
                        "ipv4": [*ge1["ipv4"], {"tcp_adjust_mss": 65495}],
                        "ipv6": [*ge1["ipv6"], {"tcp_adjust_mss": 65475}],
                    },
                ],
                [
                    "interface GigaEthernet2.0",
                    "no ip tcp adjust-mss 1400",
                    "interface GigaEthernet1.0",
                    "ip tcp adjust-mss 65495",
                    "ipv6 tcp adjust-mss 65475",
                ],
            ),
            (
                "deleted",
                [{"name": "GigaEthernet1.0"}],
                [
                    "interface GigaEthernet1.0",
                    "no ip address 192.0.2.1/24",
                    "no ipv6 address 2001:db8::1/64",
                    "no ip mtu 1400",
                    "no ip tcp adjust-mss auto",
                    "no ipv6 tcp adjust-mss 1380",
                ],
            ),
        )
        for state, config, commands in cases:
            with self.subTest(state=state, config=config):
                self._run_mss(config, state, commands)

    def test_ix_l3_interfaces_mss_rendered_with_unnumbered(self) -> None:
        """Rendered gives the MSS, also from the entry of source_interface (#88)."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "ipv4": [
                            {"source_interface": {"set": True}, "tcp_adjust_mss": 1300},
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        assert self.execute_module(changed=False)["rendered"] == [
            "interface Tunnel0.0",
            "ip unnumbered",
            "ip tcp adjust-mss 1300",
        ]

    def test_ix_l3_interfaces_mss_rejects(self) -> None:
        """An MSS that IX does not take or rewrites fails; the range depends on the family (#88)."""
        highest = {"ipv4": 65495, "ipv6": 65475}
        for state, afi in product(STATES, highest):
            for value in ("63", str(highest[afi] + 1), "0100", "Auto", "-1", "1e3"):
                with self.subTest(state=state, afi=afi, value=value):
                    set_module_args(
                        {
                            "config": [
                                {
                                    "name": "GigaEthernet1.0",
                                    afi: [{"tcp_adjust_mss": value}],
                                },
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        f"{afi} tcp_adjust_mss of GigaEthernet1.0 is {value}; "
                        f"set auto or a number from 64 to {highest[afi]}"
                    )

    def test_ix_l3_interfaces_mss_different_values(self) -> None:
        """Entries of an interface with different MSS values fail (#88)."""
        for afi, command in (("ipv4", "ip"), ("ipv6", "ipv6")):
            with self.subTest(afi=afi):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet1.0",
                                afi: [
                                    {"tcp_adjust_mss": "auto"},
                                    {"tcp_adjust_mss": 1300},
                                ],
                            },
                        ],
                        "state": "merged",
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    f"{afi} tcp_adjust_mss of GigaEthernet1.0 is given with different "
                    f"values (1300, auto); IX has one {command} tcp adjust-mss for an "
                    "interface"
                )
