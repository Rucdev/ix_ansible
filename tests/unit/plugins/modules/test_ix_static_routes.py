#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_static_routes module."""

from itertools import permutations
from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_facts, ix_static_routes
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    LITERAL_LIKE_NAMES,
    set_module_args,
)

from .ix_module import TestIxModule

# Lines exactly as IX2215 10.10.29 shows them in running-config.
RUNNING_CONFIG = dedent("""\
    hostname ix2215
    !
    ip route default 192.168.37.26
    ip route 198.51.100.0/24 192.168.37.26 distance 10 tag 7
    ip route 198.51.100.0/24 Null0.0 distance 250
    ip route 198.51.100.128/25 192.168.37.26 GigaEthernet0.0 distance 5
    ip route 203.0.113.0/24 GigaEthernet2.0 dhcp metric 3
    ip route 192.0.2.0/24 192.168.37.26 connected distance 10 metric 5 tag 7
    ip route vrf blue 198.51.100.0/24 Null0.0
    ipv6 route 2001:db8::/32 GigaEthernet2.0 dhcp tag 4
    ipv6 route 2001:db8:1::/48 GigaEthernet2.0 ra distance 9
    ipv6 route 2001:db8:2::/48 fe80::1%GigaEthernet0.0 metric 2
    !
    interface GigaEthernet0.0
      ip address 192.168.37.127/24
    !
    """)

# A device without any ip/ipv6 route line.
NO_ROUTES_CONFIG = dedent("""\
    hostname ix2215
    !
    interface GigaEthernet0.0
      ip address 192.168.37.127/24
    !
    interface Null0.0
      no ip address
    !
    """)

# Routes through the FastEthernet and Serial interfaces of IX3015. Built from
# the interface names in the appendix of the 10.11 Function Description and
# its "ip route ... FastEthernet0/0.1" example, not taken from a device: no
# IX3015 was available. Serial0/0:1.0 has a colon, so the IPv6 routes also
# check that it is not read as a gateway address.
IX3015_CONFIG = dedent("""\
    ip route 10.0.0.0/8 Null0.0
    ip route default FastEthernet0/0.1 metric 10
    ip route 192.0.2.0/24 Serial0/0:1.0
    ip route 198.51.100.0/24 192.0.2.1 FastEthernet1/0:2.3
    ipv6 route 2001:db8:100::/64 FastEthernet0/0.1
    ipv6 route 2001:db8:101::/64 Serial0/0:1.0 distance 5
    ipv6 route 2001:db8:102::/64 fe80::1%FastEthernet0/0.1
    """)

IX3015_PARSED = [
    {
        "address_families": [
            {
                "afi": "ipv4",
                "routes": [
                    {"dest": "10.0.0.0/8", "next_hops": [{"interface": "Null0.0"}]},
                    {
                        "dest": "default",
                        "next_hops": [{"interface": "FastEthernet0/0.1", "metric": 10}],
                    },
                    {
                        "dest": "192.0.2.0/24",
                        "next_hops": [{"interface": "Serial0/0:1.0"}],
                    },
                    {
                        "dest": "198.51.100.0/24",
                        "next_hops": [
                            {
                                "forward_router_address": "192.0.2.1",
                                "interface": "FastEthernet1/0:2.3",
                            },
                        ],
                    },
                ],
            },
            {
                "afi": "ipv6",
                "routes": [
                    {
                        "dest": "2001:db8:100::/64",
                        "next_hops": [{"interface": "FastEthernet0/0.1"}],
                    },
                    {
                        "dest": "2001:db8:101::/64",
                        "next_hops": [{"interface": "Serial0/0:1.0", "distance": 5}],
                    },
                    {
                        "dest": "2001:db8:102::/64",
                        "next_hops": [
                            {"forward_router_address": "fe80::1%FastEthernet0/0.1"},
                        ],
                    },
                ],
            },
        ],
    },
]

PARSED = [
    {
        "address_families": [
            {
                "afi": "ipv4",
                "routes": [
                    {
                        "dest": "default",
                        "next_hops": [{"forward_router_address": "192.168.37.26"}],
                    },
                    {
                        "dest": "198.51.100.0/24",
                        "next_hops": [
                            {
                                "forward_router_address": "192.168.37.26",
                                "distance": 10,
                                "tag": 7,
                            },
                            {"interface": "Null0.0", "distance": 250},
                        ],
                    },
                    {
                        "dest": "198.51.100.128/25",
                        "next_hops": [
                            {
                                "forward_router_address": "192.168.37.26",
                                "interface": "GigaEthernet0.0",
                                "distance": 5,
                            },
                        ],
                    },
                    {
                        "dest": "203.0.113.0/24",
                        "next_hops": [
                            {"interface": "GigaEthernet2.0", "dhcp": True, "metric": 3},
                        ],
                    },
                    {
                        "dest": "192.0.2.0/24",
                        "next_hops": [
                            {
                                "forward_router_address": "192.168.37.26",
                                "connected": True,
                                "distance": 10,
                                "metric": 5,
                                "tag": 7,
                            },
                        ],
                    },
                ],
            },
            {
                "afi": "ipv6",
                "routes": [
                    {
                        "dest": "2001:db8::/32",
                        "next_hops": [
                            {"interface": "GigaEthernet2.0", "dhcp": True, "tag": 4},
                        ],
                    },
                    {
                        "dest": "2001:db8:1::/48",
                        "next_hops": [
                            {"interface": "GigaEthernet2.0", "ra": True, "distance": 9},
                        ],
                    },
                    {
                        "dest": "2001:db8:2::/48",
                        "next_hops": [
                            {
                                "forward_router_address": "fe80::1%GigaEthernet0.0",
                                "metric": 2,
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "vrf": "blue",
        "address_families": [
            {
                "afi": "ipv4",
                "routes": [
                    {
                        "dest": "198.51.100.0/24",
                        "next_hops": [{"interface": "Null0.0"}],
                    },
                ],
            },
        ],
    },
]


# IPv6 routes exactly as IX2215 10.11.18 shows them in running-config. It
# shows the options as "metric tag distance", not in the order of 10.10.29.
IPV6_OPTIONS_CONFIG = dedent("""\
    ipv6 route 2001:db8:95:1::/64 2001:db8:95::1 metric 2 tag 7 distance 9
    ipv6 route 2001:db8:95:11::/64 Null0.0 metric 2 distance 9
    ipv6 route 2001:db8:95:12::/64 Null0.0 tag 7 distance 9
    ipv6 route 2001:db8:95:13::/64 Null0.0 metric 2 tag 7
    ipv6 route 2001:db8:95:14::/64 Null0.0 distance 9
    """)


def v6(*routes: tuple) -> dict:
    """Return an IPv6 config entry from (dest, [next_hops...]) tuples."""
    return {
        "address_families": [
            {
                "afi": "ipv6",
                "routes": [{"dest": d, "next_hops": nh} for d, nh in routes],
            },
        ],
    }


IPV6_OPTIONS_PARSED = [
    v6(
        (
            "2001:db8:95:1::/64",
            [
                {
                    "forward_router_address": "2001:db8:95::1",
                    "distance": 9,
                    "metric": 2,
                    "tag": 7,
                },
            ],
        ),
        ("2001:db8:95:11::/64", [{"interface": "Null0.0", "distance": 9, "metric": 2}]),
        ("2001:db8:95:12::/64", [{"interface": "Null0.0", "distance": 9, "tag": 7}]),
        ("2001:db8:95:13::/64", [{"interface": "Null0.0", "metric": 2, "tag": 7}]),
        ("2001:db8:95:14::/64", [{"interface": "Null0.0", "distance": 9}]),
    ),
]


def v4(*routes: tuple, **kw: str) -> dict:
    """Return an IPv4 config entry from (dest, [next_hops...]) tuples and an optional vrf."""
    entry = {
        "address_families": [
            {
                "afi": "ipv4",
                "routes": [{"dest": d, "next_hops": nh} for d, nh in routes],
            },
        ],
    }
    if kw.get("vrf"):
        entry["vrf"] = kw["vrf"]
    return entry


class TestIxStaticRoutesModule(TestIxModule):
    """Unit tests of the ix_static_routes module."""

    module = ix_static_routes

    def setUp(self) -> None:
        """Patch the connection and the function that returns the device config."""
        super().setUp()
        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.mock_get_resource_connection.start()
        self.mock_get_data = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.static_routes.static_routes."
            "StaticRoutesFacts.get_static_route_data",
        )
        self.get_data = self.mock_get_data.start()
        self.get_data.return_value = RUNNING_CONFIG
        self.maxDiff = None

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection.stop()
        self.mock_get_data.stop()

    # ---- read ----
    def test_parsed(self) -> None:
        """Parsed reads the routes from running_config."""
        set_module_args({"running_config": RUNNING_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == PARSED

    def test_gathered(self) -> None:
        """Gathered reads the routes of the device."""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == PARSED

    def test_parsed_no_routes(self) -> None:
        """Parsed returns nothing when there are no routes."""
        set_module_args({"running_config": NO_ROUTES_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == []

    def test_gathered_no_routes(self) -> None:
        """Gathered returns nothing when there are no routes."""
        self.get_data.return_value = NO_ROUTES_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == []

    def test_rendered(self) -> None:
        """Rendered returns the route commands."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "192.0.2.0/24",
                            [
                                {
                                    "forward_router_address": "192.0.2.1",
                                    "interface": "GigaEthernet0.0",
                                    "connected": True,
                                    "distance": 10,
                                    "metric": 5,
                                    "tag": 7,
                                },
                                # defaults are treated as not specified
                                {"interface": "Null0.0", "distance": 1, "metric": 1},
                            ],
                        ),
                        vrf="blue",
                    ),
                    {
                        "address_families": [
                            {
                                "afi": "ipv6",
                                "routes": [
                                    {
                                        "dest": "2001:db8::/32",
                                        "next_hops": [
                                            {
                                                "interface": "GigaEthernet0.0",
                                                "ra": True,
                                                "tag": 3,
                                            },
                                        ],
                                    },
                                ],
                            },
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip route vrf blue 192.0.2.0/24 192.0.2.1 GigaEthernet0.0 connected distance 10 metric 5 tag 7",
            "ip route vrf blue 192.0.2.0/24 Null0.0",
            "ipv6 route 2001:db8::/32 GigaEthernet0.0 ra tag 3",
        ]

    # ---- merged ----
    def test_merged_new_route(self) -> None:
        """Merged adds a new route."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "192.0.2.128/25",
                            [
                                {
                                    "forward_router_address": "192.168.37.26",
                                    "distance": 20,
                                },
                            ],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["ip route 192.0.2.128/25 192.168.37.26 distance 20"],
        )

    def test_merged_first_route(self) -> None:
        """Merged adds a route when there are none."""
        self.get_data.return_value = NO_ROUTES_CONFIG
        set_module_args(
            {
                "config": [
                    v4(("default", [{"forward_router_address": "192.168.37.26"}])),
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=True, commands=["ip route default 192.168.37.26"])

    def test_merged_idempotent(self) -> None:
        """Merged with the current routes changes nothing."""
        set_module_args(
            {
                "config": [
                    v4(
                        ("default", [{"forward_router_address": "192.168.37.26"}]),
                        (
                            "198.51.100.0/24",
                            [
                                {
                                    "forward_router_address": "192.168.37.26",
                                    "distance": 10,
                                    "tag": 7,
                                },
                            ],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_merged_default_values_idempotent(self) -> None:
        # distance 1 / metric 1 never appear in running-config
        """Merged with distance 1 and metric 1, which running-config does not show, changes nothing."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "default",
                            [
                                {
                                    "forward_router_address": "192.168.37.26",
                                    "distance": 1,
                                    "metric": 1,
                                },
                            ],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    # Lines as IX2215 10.11.17 shows the routes after "tag 0" was sent with
    # them: it does not show the default tag 0 (#174).
    TAG_0_CONFIG = dedent("""\
        ip route 198.51.100.0/24 Null0.0
        ipv6 route 2001:db8:100::/48 Null0.0
        """)

    @staticmethod
    def _tag_routes(tag: int) -> list:
        """Return the IPv4 and IPv6 test routes with the given tag."""
        return [
            {
                "address_families": [
                    {
                        "afi": afi,
                        "routes": [
                            {
                                "dest": dest,
                                "next_hops": [{"interface": "Null0.0", "tag": tag}],
                            },
                        ],
                    }
                    for afi, dest in (
                        ("ipv4", "198.51.100.0/24"),
                        ("ipv6", "2001:db8:100::/48"),
                    )
                ],
            },
        ]

    def test_tag_0_rendered(self) -> None:
        """A tag of 0, which running-config does not show, is not rendered (#174)."""
        set_module_args({"config": self._tag_routes(0), "state": "rendered"})
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip route 198.51.100.0/24 Null0.0",
            "ipv6 route 2001:db8:100::/48 Null0.0",
        ]

    def test_tag_0_idempotent(self) -> None:
        """A tag of 0, which running-config does not show, changes nothing (#174)."""
        self.get_data.return_value = self.TAG_0_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": self._tag_routes(0), "state": state})
                self.execute_module(changed=False, commands=[])

    def test_tag_0_merged_keeps_device_tag(self) -> None:
        """Merged treats tag 0 as not specified and keeps the tag of the device (#174)."""
        self.get_data.return_value = dedent("""\
            ip route 198.51.100.0/24 Null0.0 tag 7
            ipv6 route 2001:db8:100::/48 Null0.0 tag 7
            """)
        set_module_args({"config": self._tag_routes(0), "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_tag_0_replaced_removes_device_tag(self) -> None:
        """Replaced with tag 0 enters the routes again without a tag (#174)."""
        self.get_data.return_value = dedent("""\
            ip route 198.51.100.0/24 Null0.0 tag 7
            ipv6 route 2001:db8:100::/48 Null0.0 tag 7
            """)
        set_module_args({"config": self._tag_routes(0), "state": "replaced"})
        self.execute_module(
            changed=True,
            commands=[
                "ip route 198.51.100.0/24 Null0.0",
                "ipv6 route 2001:db8:100::/48 Null0.0",
            ],
        )

    def test_merged_change_one_option_keeps_others(self) -> None:
        # IX replaces all options when a route is re-entered, so the command
        # must carry the existing distance and tag
        """Merged that changes one option keeps the other options of the route."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "198.51.100.0/24",
                            [{"forward_router_address": "192.168.37.26", "metric": 5}],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip route 198.51.100.0/24 192.168.37.26 distance 10 metric 5 tag 7",
            ],
        )

    def test_merged_omitted_option_keeps_device_value(self) -> None:
        """Merged keeps the options of the device that the config leaves out."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "198.51.100.0/24",
                            [{"forward_router_address": "192.168.37.26"}],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_merged_gateway_case_insensitive(self) -> None:
        """Merged compares IPv6 gateway addresses without regard to case."""
        set_module_args(
            {
                "config": [
                    {
                        "address_families": [
                            {
                                "afi": "ipv6",
                                "routes": [
                                    {
                                        "dest": "2001:db8:2::/48",
                                        "next_hops": [
                                            {
                                                "forward_router_address": "FE80::1%GigaEthernet0.0",
                                                "metric": 2,
                                            },
                                        ],
                                    },
                                ],
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    # ---- replaced ----
    def test_replaced(self) -> None:
        """Replaced sets the routes of the destination and removes the others."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "198.51.100.0/24",
                            [{"forward_router_address": "192.168.37.26", "metric": 5}],
                        ),
                    ),
                ],
                "state": "replaced",
            },
        )
        # option set is replaced as a whole (distance/tag reset to default),
        # the Null0.0 route to the same dest is removed (identity only),
        # other destinations are untouched
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip route 198.51.100.0/24 192.168.37.26 metric 5",
                "no ip route 198.51.100.0/24 Null0.0",
            ],
        )

    def test_replaced_idempotent(self) -> None:
        """Replaced with the current routes changes nothing."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "198.51.100.0/24",
                            [
                                {
                                    "forward_router_address": "192.168.37.26",
                                    "distance": 10,
                                    "tag": 7,
                                },
                                {"interface": "Null0.0", "distance": 250},
                            ],
                        ),
                    ),
                ],
                "state": "replaced",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_replaced_no_routes(self) -> None:
        """Replaced adds routes when there are none."""
        self.get_data.return_value = NO_ROUTES_CONFIG
        set_module_args(
            {
                "config": [v4(("192.0.2.0/24", [{"interface": "Null0.0"}]))],
                "state": "replaced",
            },
        )
        self.execute_module(changed=True, commands=["ip route 192.0.2.0/24 Null0.0"])

    # ---- overridden ----
    def test_overridden(self) -> None:
        """Overridden removes every route that is not given."""
        set_module_args(
            {
                "config": [
                    v4(
                        ("default", [{"forward_router_address": "192.168.37.26"}]),
                        ("192.0.2.0/24", [{"interface": "Null0.0"}]),
                    ),
                ],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip route 192.0.2.0/24 Null0.0",
                "no ip route 198.51.100.0/24 192.168.37.26",
                "no ip route 198.51.100.0/24 Null0.0",
                "no ip route 198.51.100.128/25 192.168.37.26 GigaEthernet0.0",
                "no ip route 203.0.113.0/24 GigaEthernet2.0 dhcp",
                "no ip route 192.0.2.0/24 192.168.37.26 connected",
                "no ipv6 route 2001:db8::/32 GigaEthernet2.0 dhcp",
                "no ipv6 route 2001:db8:1::/48 GigaEthernet2.0 ra",
                "no ipv6 route 2001:db8:2::/48 fe80::1%GigaEthernet0.0",
                "no ip route vrf blue 198.51.100.0/24 Null0.0",
            ],
        )

    def test_overridden_idempotent(self) -> None:
        """Overridden with the current routes changes nothing."""
        set_module_args({"config": PARSED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    def test_overridden_no_routes(self) -> None:
        """Overridden adds routes when there are none."""
        self.get_data.return_value = NO_ROUTES_CONFIG
        set_module_args(
            {
                "config": [v4(("192.0.2.0/24", [{"interface": "Null0.0"}]))],
                "state": "overridden",
            },
        )
        self.execute_module(changed=True, commands=["ip route 192.0.2.0/24 Null0.0"])

    # ---- deleted ----
    def test_deleted_all(self) -> None:
        """Deleted without config removes every route."""
        self.get_data.return_value = "ip route default 192.168.37.26\nip route vrf blue 198.51.100.0/24 Null0.0\n"
        set_module_args({"state": "deleted"})
        self.execute_module(
            changed=True,
            commands=[
                "no ip route default 192.168.37.26",
                "no ip route vrf blue 198.51.100.0/24 Null0.0",
            ],
        )

    def test_deleted_all_no_routes(self) -> None:
        """Deleted without config changes nothing when there are no routes."""
        self.get_data.return_value = NO_ROUTES_CONFIG
        set_module_args({"state": "deleted"})
        self.execute_module(changed=False, commands=[])

    def test_deleted_last_route(self) -> None:
        # facts are read again for "after"; by then the device has no routes
        """Deleted removes the last route."""
        self.get_data.side_effect = [
            "ip route default 192.168.37.26\n",
            NO_ROUTES_CONFIG,
        ]
        set_module_args({"state": "deleted"})
        result = self.execute_module(
            changed=True,
            commands=["no ip route default 192.168.37.26"],
        )
        assert result["after"] == []

    def test_deleted_by_dest(self) -> None:
        """Deleted with a destination removes every route to it."""
        set_module_args(
            {
                "config": [
                    {
                        "address_families": [
                            {"afi": "ipv4", "routes": [{"dest": "198.51.100.0/24"}]},
                        ],
                    },
                ],
                "state": "deleted",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "no ip route 198.51.100.0/24 192.168.37.26",
                "no ip route 198.51.100.0/24 Null0.0",
            ],
        )

    def test_deleted_by_next_hop_ignores_options(self) -> None:
        """Deleted with a next hop removes that route whatever its options are."""
        set_module_args(
            {
                "config": [v4(("198.51.100.0/24", [{"interface": "Null0.0"}]))],
                "state": "deleted",
            },
        )
        self.execute_module(
            changed=True,
            commands=["no ip route 198.51.100.0/24 Null0.0"],
        )

    def test_deleted_by_vrf(self) -> None:
        """Deleted with a VRF removes the routes of that VRF."""
        set_module_args({"config": [{"vrf": "blue"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            commands=["no ip route vrf blue 198.51.100.0/24 Null0.0"],
        )

    def test_deleted_idempotent(self) -> None:
        """Deleted for a route that does not exist changes nothing."""
        set_module_args(
            {
                "config": [v4(("192.0.2.128/25", [{"interface": "Null0.0"}]))],
                "state": "deleted",
            },
        )
        self.execute_module(changed=False, commands=[])

    # ---- order of the IPv6 options ----
    def test_ipv6_options_in_device_order_parsed(self) -> None:
        """Parsed reads IPv6 routes with their options in the order 10.11.18 shows them (#166)."""
        set_module_args({"running_config": IPV6_OPTIONS_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == IPV6_OPTIONS_PARSED

    def test_ipv6_options_in_any_order_parsed(self) -> None:
        """Parsed reads distance, metric and tag of an IPv6 route in any order."""
        options = {"distance": 9, "metric": 2, "tag": 7}
        for order in permutations(options):
            text = "".join(f" {name} {options[name]}" for name in order)
            line = f"ipv6 route 2001:db8:95:11::/64 Null0.0{text}"
            with self.subTest(line=line):
                set_module_args({"running_config": line + "\n", "state": "parsed"})
                result = self.execute_module(changed=False)
                assert result["parsed"] == [
                    v6(("2001:db8:95:11::/64", [{"interface": "Null0.0", **options}])),
                ]

    def test_ipv6_options_in_device_order_merged_idempotent(self) -> None:
        """Merged with the IPv6 routes on the device changes nothing (#166)."""
        self.get_data.return_value = IPV6_OPTIONS_CONFIG
        set_module_args({"config": IPV6_OPTIONS_PARSED, "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ipv6_options_in_device_order_merged_keeps_others(self) -> None:
        """Merged that changes the metric of an IPv6 route keeps its distance and tag."""
        self.get_data.return_value = IPV6_OPTIONS_CONFIG
        set_module_args(
            {
                "config": [
                    v6(
                        (
                            "2001:db8:95:1::/64",
                            [{"forward_router_address": "2001:db8:95::1", "metric": 5}],
                        ),
                    ),
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ipv6 route 2001:db8:95:1::/64 2001:db8:95::1 distance 9 metric 5 tag 7",
            ],
        )

    def test_ipv6_options_in_device_order_overridden_idempotent(self) -> None:
        """Overridden with the IPv6 routes on the device changes nothing (#166)."""
        self.get_data.return_value = IPV6_OPTIONS_CONFIG
        set_module_args({"config": IPV6_OPTIONS_PARSED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    def test_ipv6_options_in_device_order_deleted(self) -> None:
        """Deleted removes the IPv6 routes whatever order their options are shown in (#166)."""
        self.get_data.return_value = IPV6_OPTIONS_CONFIG
        routes = IPV6_OPTIONS_PARSED[0]["address_families"][0]["routes"]
        set_module_args(
            {
                "config": [
                    {
                        "address_families": [
                            {
                                "afi": "ipv6",
                                "routes": [{"dest": route["dest"]} for route in routes],
                            },
                        ],
                    },
                ],
                "state": "deleted",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "no ipv6 route 2001:db8:95:1::/64 2001:db8:95::1",
                "no ipv6 route 2001:db8:95:11::/64 Null0.0",
                "no ipv6 route 2001:db8:95:12::/64 Null0.0",
                "no ipv6 route 2001:db8:95:13::/64 Null0.0",
                "no ipv6 route 2001:db8:95:14::/64 Null0.0",
            ],
        )

    # ---- interface types ----
    def test_ix3015_gathered(self) -> None:
        """Gathered reads the routes through FastEthernet and Serial."""
        self.get_data.return_value = IX3015_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == IX3015_PARSED

    def test_ix3015_merged_idempotent(self) -> None:
        """Merged with the routes on the device changes nothing."""
        self.get_data.return_value = IX3015_CONFIG
        set_module_args({"config": IX3015_PARSED, "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix3015_overridden(self) -> None:
        """Overridden removes the routes through FastEthernet and Serial."""
        self.get_data.return_value = IX3015_CONFIG
        set_module_args(
            {
                "config": [v4(("10.0.0.0/8", [{"interface": "Null0.0"}]))],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "no ip route default FastEthernet0/0.1",
                "no ip route 192.0.2.0/24 Serial0/0:1.0",
                "no ip route 198.51.100.0/24 192.0.2.1 FastEthernet1/0:2.3",
                "no ipv6 route 2001:db8:100::/64 FastEthernet0/0.1",
                "no ipv6 route 2001:db8:101::/64 Serial0/0:1.0",
                "no ipv6 route 2001:db8:102::/64 fe80::1%FastEthernet0/0.1",
            ],
        )

    def test_ix3015_deleted_all(self) -> None:
        """Deleted without config removes the routes through FastEthernet and Serial."""
        self.get_data.return_value = IX3015_CONFIG
        set_module_args({"state": "deleted"})
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "no ip route 10.0.0.0/8 Null0.0",
                "no ip route default FastEthernet0/0.1",
                "no ip route 192.0.2.0/24 Serial0/0:1.0",
                "no ip route 198.51.100.0/24 192.0.2.1 FastEthernet1/0:2.3",
                "no ipv6 route 2001:db8:100::/64 FastEthernet0/0.1",
                "no ipv6 route 2001:db8:101::/64 Serial0/0:1.0",
                "no ipv6 route 2001:db8:102::/64 fe80::1%FastEthernet0/0.1",
            ],
        )

    def test_ix3015_parsed_options(self) -> None:
        """The other parts of a route are read around FastEthernet and Serial names."""
        running_config = dedent("""\
            ip route default FastEthernet0/0.1 dhcp
            ip route vrf blue 10.0.0.0/8 FastEthernet0/1.0
            ip route 10.1.0.0/16 192.0.2.1 Serial1/0:23.0 connected distance 3 tag 9
            ipv6 route default FastEthernet1/0:4.8 ra
            ipv6 route 2001:db8:200::/64 Serial0/0:1.0 dhcp
            ipv6 route 2001:db8:201::/64 fe80::1%Serial0/0:1.0 metric 4
            ipv6 route 2001:db8:202::/64 fe80::2 FastEthernet1/0.32
            """)
        set_module_args({"running_config": running_config, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "address_families": [
                    {
                        "afi": "ipv4",
                        "routes": [
                            {
                                "dest": "default",
                                "next_hops": [
                                    {"interface": "FastEthernet0/0.1", "dhcp": True},
                                ],
                            },
                            {
                                "dest": "10.1.0.0/16",
                                "next_hops": [
                                    {
                                        "forward_router_address": "192.0.2.1",
                                        "interface": "Serial1/0:23.0",
                                        "connected": True,
                                        "distance": 3,
                                        "tag": 9,
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "afi": "ipv6",
                        "routes": [
                            {
                                "dest": "default",
                                "next_hops": [
                                    {"interface": "FastEthernet1/0:4.8", "ra": True},
                                ],
                            },
                            {
                                "dest": "2001:db8:200::/64",
                                "next_hops": [
                                    {"interface": "Serial0/0:1.0", "dhcp": True},
                                ],
                            },
                            {
                                "dest": "2001:db8:201::/64",
                                "next_hops": [
                                    {
                                        "forward_router_address": "fe80::1%Serial0/0:1.0",
                                        "metric": 4,
                                    },
                                ],
                            },
                            {
                                "dest": "2001:db8:202::/64",
                                "next_hops": [
                                    {
                                        "forward_router_address": "fe80::2",
                                        "interface": "FastEthernet1/0.32",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            v4(("10.0.0.0/8", [{"interface": "FastEthernet0/1.0"}]), vrf="blue"),
        ]

    def test_usb_serial_parsed(self) -> None:
        """USB-Serial is read whole, not as Serial."""
        set_module_args(
            {
                "running_config": "ip route 203.0.113.0/24 USB-Serial0.0\n",
                "state": "parsed",
            },
        )
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            v4(("203.0.113.0/24", [{"interface": "USB-Serial0.0"}])),
        ]

    # ---- validation ----
    def _fails(self, config: list, msg: str) -> None:
        set_module_args({"config": config, "state": "merged"})
        result = self.execute_module(failed=True)
        assert msg in result["msg"]

    def test_fail_no_next_hop_target(self) -> None:
        """A next hop without a gateway or an interface is rejected."""
        self._fails(
            [v4(("192.0.2.0/24", [{"distance": 5}]))],
            "forward_router_address and/or interface",
        )

    def test_fail_no_next_hop_target_ipv6(self) -> None:
        """An IPv6 next hop without a gateway or an interface asks for one of them (#199)."""
        set_module_args(
            {"config": [v6(("2001:db8::/32", [{"distance": 5}]))], "state": "merged"},
        )
        result = self.execute_module(failed=True)
        assert result["msg"] == (
            "ipv6 route 2001:db8::/32: next_hops needs either "
            "forward_router_address or interface"
        )

    def test_ix_static_routes_interface_name_case_fails(self) -> None:
        """An interface whose type is not written as IX shows it is rejected (#125).

        Replaced and overridden would otherwise remove the route through
        Null0.0, which IX shows for null0.0.
        """
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "address_families": [
                                    {
                                        "afi": "ipv4",
                                        "routes": [
                                            {
                                                "dest": "198.51.100.0/24",
                                                "next_hops": [{"interface": "null0.0"}],
                                            },
                                        ],
                                    },
                                ],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "ipv4 route 198.51.100.0/24 interface: null0.0 has the type null, "
                    "which IX shows as Null; write Null0.0"
                )

    def test_fail_ra_on_ipv4(self) -> None:
        """An IPv4 route with ra is rejected."""
        self._fails(
            [v4(("192.0.2.0/24", [{"interface": "GigaEthernet0.0", "ra": True}]))],
            "ra is only valid for ipv6",
        )

    def test_fail_dhcp_without_interface(self) -> None:
        """A route with dhcp but no interface is rejected."""
        self._fails(
            [
                v4(
                    (
                        "192.0.2.0/24",
                        [{"forward_router_address": "192.0.2.1", "dhcp": True}],
                    ),
                ),
            ],
            "dhcp requires interface",
        )

    def test_ix_static_routes_ipv6_gateway_with_interface_fails(self) -> None:
        """An IPv6 next hop with both a gateway and an interface is rejected (#199).

        IX rejects "ipv6 route <dest> <gateway> <interface>", also when the
        gateway has %<interface>, so every state that takes config fails
        before sending anything.
        """
        gateways = ("2001:db8:1::2", "fe80::1", "fe80::1%GigaEthernet2.0")
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for gateway in gateways:
                with self.subTest(state=state, gateway=gateway):
                    set_module_args(
                        {
                            "config": [
                                v6(
                                    (
                                        "2001:db8:100::/48",
                                        [
                                            {
                                                "forward_router_address": gateway,
                                                "interface": "GigaEthernet2.0",
                                            },
                                        ],
                                    ),
                                ),
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "ipv6 route 2001:db8:100::/48: IX does not take "
                        "forward_router_address and interface together for ipv6; "
                        "write the interface in forward_router_address as "
                        "<address>%<interface>, for example fe80::1%GigaEthernet0.0, "
                        "and leave out interface"
                    )

    def test_ix_static_routes_ipv6_gateway_or_interface(self) -> None:
        """An IPv6 next hop with only one of gateway%interface or interface is sent (#199)."""
        set_module_args(
            {
                "config": [
                    v6(
                        (
                            "2001:db8:101::/48",
                            [{"forward_router_address": "fe80::1%GigaEthernet2.0"}],
                        ),
                        (
                            "2001:db8:102::/48",
                            [{"interface": "GigaEthernet2.0", "ra": True}],
                        ),
                    ),
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == [
            "ipv6 route 2001:db8:101::/48 fe80::1%GigaEthernet2.0",
            "ipv6 route 2001:db8:102::/48 GigaEthernet2.0 ra",
        ]

    def test_ix_static_routes_ipv4_gateway_with_interface(self) -> None:
        """IPv4 keeps taking a gateway and an interface together (#199)."""
        set_module_args(
            {
                "config": [
                    v4(
                        (
                            "203.0.113.0/24",
                            [
                                {
                                    "forward_router_address": "192.0.2.1",
                                    "interface": "GigaEthernet2.0",
                                },
                            ],
                        ),
                    ),
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip route 203.0.113.0/24 192.0.2.1 GigaEthernet2.0",
        ]

    def test_ix_static_routes_vrf_literal_like(self) -> None:
        """A VRF name that Python reads as a value is read as written (#150)."""
        for vrf in LITERAL_LIKE_NAMES:
            with self.subTest(vrf=vrf):
                config = f"ip route vrf {vrf} 198.51.100.0/24 Null0.0\n"
                entry = v4(
                    ("198.51.100.0/24", [{"interface": "Null0.0"}]),
                    vrf=vrf,
                )
                set_module_args({"running_config": config, "state": "parsed"})
                result = self.execute_module(changed=False)
                assert result["parsed"] == [entry]

                self.get_data.return_value = config
                set_module_args({"config": [entry], "state": "merged"})
                self.execute_module(changed=False, commands=[])


class TestIxFactsStaticRoutes(TestIxModule):
    """Unit tests of ix_facts for static routes."""

    module = ix_facts

    def setUp(self) -> None:
        """Patch the connection and the function that returns the device config."""
        super().setUp()
        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.facts.facts."
            "get_resource_connection",
        )
        self.mock_get_resource_connection.start()
        self.mock_get_data = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.static_routes.static_routes."
            "StaticRoutesFacts.get_static_route_data",
        )
        self.get_data = self.mock_get_data.start()
        self.get_data.return_value = NO_ROUTES_CONFIG

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection.stop()
        self.mock_get_data.stop()

    def test_ix_facts_static_routes_no_routes(self) -> None:
        """ix_facts succeeds and returns no routes when there are none."""
        set_module_args({"gather_network_resources": ["static_routes"]})
        result = self.execute_module(changed=False)
        assert (
            result["ansible_facts"]["ansible_network_resources"]["static_routes"] == []
        )
