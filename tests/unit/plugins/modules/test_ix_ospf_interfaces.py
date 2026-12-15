#
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_ospf_interfaces module."""

from __future__ import annotations

import importlib.util

from contextlib import contextmanager
from textwrap import dedent
from typing import TYPE_CHECKING, ClassVar, NoReturn
from unittest.mock import patch

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.rucdev.ix.plugins.modules import ix_ospf_interfaces
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    LITERAL_LIKE_NAMES,
    AnsibleExitJsonError,
    set_module_args,
)

from .ix_module import TestIxModule

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def hidden_values() -> Iterator[set]:
    """Yield the set of values that ansible-core is to hide for the module run.

    Up to ansible-core 2.21, exit_json replaces the no_log values of the
    module in its result, so the set holds them when the module exits. From
    2.22, exit_json no longer does that: the module registers the no_log
    values as secrets, sends them to the controller, and the controller masks
    them; the set holds the values registered while the module runs.
    """
    values: set = set()
    secrets = importlib.util.find_spec("ansible.module_utils.secrets")
    if secrets is None:

        def exit_json(module: AnsibleModule, **kwargs: object) -> NoReturn:
            values.update(module.no_log_values)
            kwargs.setdefault("changed", False)
            raise AnsibleExitJsonError(kwargs)

        with patch.object(AnsibleModule, "exit_json", exit_json):
            yield values
    else:
        # Records the values even if an earlier test registered them already.
        with patch(
            "ansible.module_utils.secrets.register_secrets",
            side_effect=values.update,
        ):
            yield values


class TestIxOspfInterfacesModule(TestIxModule):
    """Unit tests of the ix_ospf_interfaces module."""

    module = ix_ospf_interfaces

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
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.ospf_interfaces.ospf_interfaces."
            "OspfInterfacesFacts.get_ospf_interfaces_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()
        self.maxDiff = None

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    def test_ix_ospf_interfaces_merged(self) -> None:
        """Merged adds the OSPF interface settings."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf cost 100
             ip ospf network point-to-point
            interface GigaEthernet1.0
             ipv6 ospf priority 60
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "mtu_ignore": True,
                                "priority": 40,
                            },
                        ],
                    },
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv6",
                                "priority": 80,
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        commands = [
            "interface GigaEthernet0.0",
            "ip ospf mtu-ignore",
            "ip ospf priority 40",
            "interface GigaEthernet1.0",
            "ipv6 ospf priority 80",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospf_interfaces_merged_idempotent(self) -> None:
        """Merged with the current settings changes nothing."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf mtu-ignore
            interface GigaEthernet1.0
             ipv6 ospf priority 60
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "priority": 20,
                                "mtu_ignore": True,
                            },
                        ],
                    },
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv6",
                                "priority": 60,
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_replaced(self) -> None:
        """Replaced sets the interface settings and removes the others."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf network point-to-point
             ip ospf cost 100
            interface GigaEthernet1.0
             ipv6 ospf priority 60
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "priority": 30,
                                "cost": 200,
                            },
                        ],
                    },
                ],
                "state": "replaced",
            },
        )
        commands = [
            "interface GigaEthernet0.0",
            "no ip ospf network point-to-point",
            "ip ospf priority 30",
            "ip ospf cost 200",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospf_interfaces_replaced_name_only(self) -> None:
        """Replaced with only the name removes all OSPF settings of the interface (#143)."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
              ip ospf cost 10
              ip ospf priority 5
              ipv6 ospf cost 20
            !
            interface GigaEthernet1.0
              ip ospf priority 60
            !
            """)
        set_module_args(
            {"config": [{"name": "GigaEthernet0.0"}], "state": "replaced"},
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet0.0",
                "no ip ospf cost 10",
                "no ip ospf priority 5",
                "no ipv6 ospf cost 20",
            ],
        )

    def test_ix_ospf_interfaces_replaced_name_only_idempotent(self) -> None:
        """Replaced with only the name changes nothing without OSPF settings (#143)."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              ip ospf priority 60
            !
            """)
        set_module_args(
            {"config": [{"name": "GigaEthernet0.0"}], "state": "replaced"},
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_name_only_other_states(self) -> None:
        """Merged changes nothing and overridden removes everything for a name only entry."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
              ip ospf cost 10
            !
            """)
        set_module_args({"config": [{"name": "GigaEthernet0.0"}], "state": "merged"})
        self.execute_module(changed=False, commands=[])
        set_module_args(
            {"config": [{"name": "GigaEthernet0.0"}], "state": "overridden"},
        )
        self.execute_module(
            changed=True,
            commands=["interface GigaEthernet0.0", "no ip ospf cost 10"],
        )

    def test_ix_ospf_interfaces_ipv4_only_options_under_ipv6(self) -> None:
        # IX has no "ipv6 ospf" form of these; they used to render "ip ospf ..."
        """Each IPv4-only option under afi ipv6 is rejected."""
        for option, value in (
            ("authentication_type", "message-digest"),
            ("authentication_key", "secret01"),
            ("message_digest_key", {"key_id": 1, "password": "secret01"}),
            ("mtu_ignore", True),
            ("mtu_ignore", False),
            ("interface_type", "point-to-point"),
        ):
            with self.subTest(option=option, value=value):
                af = {"afi": "ipv6", "cost": 10}
                af[option] = value
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet1.0", "address_family": [af]}],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(failed=True)
                assert option in result["msg"]
                assert "GigaEthernet1.0" in result["msg"]

    def test_ix_ospf_interfaces_ipv4_only_options_without_afi(self) -> None:
        # without afi these used to be silently ignored
        """Each IPv4-only option without afi is rejected."""
        for option, value in (
            ("authentication_type", "message-digest"),
            ("authentication_key", "secret01"),
            ("message_digest_key", {"key_id": 1, "password": "secret01"}),
            ("mtu_ignore", True),
            ("interface_type", "point-to-point"),
        ):
            with self.subTest(option=option, value=value):
                af = {"cost": 10}
                af[option] = value
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet1.0", "address_family": [af]}],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(failed=True)
                assert option in result["msg"]
                assert "afi: not set" in result["msg"]

    def test_ix_ospf_interfaces_ipv4_only_options_under_ipv6_merged(self) -> None:
        """Several IPv4-only options under afi ipv6 are rejected together."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              ipv6 ospf cost 20
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv6",
                                "mtu_ignore": True,
                                "interface_type": "point-to-point",
                                "authentication_key": "secret01",
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "authentication_key, mtu_ignore, interface_type" in result["msg"]

    def test_ix_ospf_interfaces_ipv6_common_options(self) -> None:
        # options with an "ipv6 ospf" form are still accepted under ipv6
        """Options that have an ipv6 ospf form are accepted under afi ipv6."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv6",
                                "cost": 10,
                                "hello_interval": 5,
                                "priority": 0,
                            },
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(
            [
                "interface GigaEthernet1.0",
                "ipv6 ospf cost 10",
                "ipv6 ospf hello-interval 5",
                "ipv6 ospf priority 0",
            ],
        )

    def test_ix_ospf_interfaces_overridden(self) -> None:
        """Overridden removes the settings of the interfaces that are not given."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf network point-to-point
            interface GigaEthernet1.0
             ipv6 ospf priority 60
             ipv6 ospf cost 150
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "priority": 50,
                                "hello_interval": 15,
                            },
                        ],
                    },
                ],
                "state": "overridden",
            },
        )
        commands = [
            "interface GigaEthernet0.0",
            "no ip ospf network point-to-point",
            "ip ospf priority 50",
            "ip ospf hello-interval 15",
            "interface GigaEthernet1.0",
            "no ipv6 ospf priority 60",
            "no ipv6 ospf cost 150",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospf_interfaces_deleted(self) -> None:
        """Deleted removes the OSPF settings of the interface."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf network point-to-point
             ip ospf cost 100
            interface GigaEthernet1.0
             ipv6 ospf priority 60
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                    },
                ],
                "state": "deleted",
            },
        )
        commands = [
            "interface GigaEthernet0.0",
            "no ip ospf priority 20",
            "no ip ospf network point-to-point",
            "no ip ospf cost 100",
        ]
        self.execute_module(changed=True, commands=commands)

    # An interface whose only OSPF line is "ip ospf network" (e.g. a tunnel).
    NETWORK_TYPE_ONLY = dedent("""\
        interface GigaEthernet1.0
          ip address 10.0.91.2/24
          ip ospf network point-to-point
          no shutdown
        !
        """)

    def test_ix_ospf_interfaces_parsed_network_type_only(self) -> None:
        """Parsed gives an afi to an interface whose only OSPF line is ip ospf network."""
        set_module_args({"running_config": self.NETWORK_TYPE_ONLY, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "name": "GigaEthernet1.0",
                "address_family": [{"afi": "ipv4", "interface_type": "point-to-point"}],
            },
        ]

    def test_ix_ospf_interfaces_merged_network_type_only_idempotent(self) -> None:
        """Merged sends nothing when ip ospf network is already the only OSPF line."""
        self.execute_show_command.return_value = self.NETWORK_TYPE_ONLY
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {"afi": "ipv4", "interface_type": "point-to-point"},
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_replaced_network_type_only(self) -> None:
        """Replaced removes ip ospf network when the config leaves it out."""
        self.execute_show_command.return_value = self.NETWORK_TYPE_ONLY
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [{"afi": "ipv4", "cost": 10}],
                    },
                ],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "ip ospf cost 10",
                "no ip ospf network point-to-point",
            ],
        )

    def test_ix_ospf_interfaces_deleted_network_type_only(self) -> None:
        """Deleted removes ip ospf network when it is the only OSPF line."""
        self.execute_show_command.return_value = self.NETWORK_TYPE_ONLY
        set_module_args({"config": [{"name": "GigaEthernet1.0"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet1.0",
                "no ip ospf network point-to-point",
            ],
        )

    def test_ix_ospf_interfaces_parsed(self) -> None:
        """Parsed reads the OSPF interface settings from running_config."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
             ip ospf priority 20
             ip ospf network point-to-point
            """)
        set_module_args(
            {
                "running_config": "interface GigaEthernet1.0\n ip ospf priority 30\n ip ospf cost 200\n ipv6 ospf priority 40\n",
                "state": "parsed",
            },
        )
        result = self.execute_module(changed=False)
        parsed_list = [
            {
                "name": "GigaEthernet1.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "priority": 30,
                        "cost": 200,
                    },
                    {
                        "afi": "ipv6",
                        "priority": 40,
                    },
                ],
            },
        ]
        assert parsed_list == result["parsed"]

    # IX hides the neighbor defaults (poll-interval 120, priority 1).
    NEIGHBORS = dedent("""\
        interface GigaEthernet1.0
          ip address 10.0.91.2/24
          ipv6 enable
          ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3 poll-interval 180 priority 10
          ip ospf network non-broadcast
          ip ospf neighbor 10.0.91.3 poll-interval 180 priority 10
          ip ospf neighbor 10.0.91.4
          no shutdown
        !
        """)

    @staticmethod
    def _neighbors(v2: list | None = None, v3: list | None = None) -> list:
        """Return the config of GigaEthernet1.0 with the given neighbors."""
        afs = [
            {"afi": "ipv4", "interface_type": "non-broadcast", "neighbor_v2": v2 or []},
        ]
        if v3:
            afs.append({"afi": "ipv6", "neighbor_v3": v3})
        return [{"name": "GigaEthernet1.0", "address_family": afs}]

    V2_3: ClassVar[dict] = {"router_id": "10.0.91.3", "interval": 180, "priority": 10}
    V2_4: ClassVar[dict] = {"router_id": "10.0.91.4"}
    V3_3: ClassVar[dict] = {
        "process_id": 1,
        "router_id": "10.0.91.3",
        "address": "2001:db8:91::3",
        "interval": 180,
        "priority": 10,
    }

    def test_ix_ospf_interfaces_parsed_neighbors(self) -> None:
        """Parsed reads the neighbors and fills in the defaults that IX hides."""
        set_module_args({"running_config": self.NEIGHBORS, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "name": "GigaEthernet1.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "interface_type": "non-broadcast",
                        "neighbor_v2": [
                            self.V2_3,
                            {"router_id": "10.0.91.4", "interval": 120, "priority": 1},
                        ],
                    },
                    {"afi": "ipv6", "neighbor_v3": [self.V3_3]},
                ],
            },
        ]

    def test_ix_ospf_interfaces_rendered_neighbors(self) -> None:
        """Rendered gives one command per neighbor, without default or missing options."""
        set_module_args(
            {
                "config": self._neighbors(
                    v2=[
                        self.V2_3,
                        self.V2_4,
                        {"router_id": "10.0.91.5", "priority": 20},
                    ],
                    v3=[self.V3_3],
                ),
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(
            [
                "interface GigaEthernet1.0",
                "ip ospf network non-broadcast",
                "ip ospf neighbor 10.0.91.3 poll-interval 180 priority 10",
                "ip ospf neighbor 10.0.91.4",
                "ip ospf neighbor 10.0.91.5 priority 20",
                "ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3 poll-interval 180 priority 10",
            ],
        )

    def test_ix_ospf_interfaces_merged_neighbor_add(self) -> None:
        """Merged adds a new neighbor."""
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args(
            {
                "config": self._neighbors(
                    v2=[{"router_id": "10.0.91.1", "priority": 20}],
                ),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet1.0",
                "ip ospf neighbor 10.0.91.1 priority 20",
            ],
        )

    def test_ix_ospf_interfaces_merged_neighbor_idempotent(self) -> None:
        """Merged sends nothing for neighbors that are already configured."""
        # includes a neighbor with default options and an upper-case v3 address
        self.execute_show_command.return_value = self.NEIGHBORS
        v3 = dict(self.V3_3, address="2001:DB8:91::3")
        set_module_args(
            {
                "config": self._neighbors(v2=[self.V2_3, self.V2_4], v3=[v3]),
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_merged_neighbor_change_options(self) -> None:
        """Merged sends a neighbor again when its options change."""
        # re-entering a neighbor replaces all of its options on IX
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args(
            {
                "config": self._neighbors(
                    v2=[{"router_id": "10.0.91.3", "priority": 20}],
                    v3=[dict(self.V3_3, interval=120)],
                ),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet1.0",
                "ip ospf neighbor 10.0.91.3 priority 20",
                "ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3 priority 10",
            ],
        )

    def test_ix_ospf_interfaces_replaced_neighbors(self) -> None:
        """Replaced adds the missing neighbors and removes the others."""
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args(
            {
                "config": self._neighbors(v2=[self.V2_3, {"router_id": "10.0.91.5"}]),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "ip ospf neighbor 10.0.91.5",
                "no ip ospf neighbor 10.0.91.4",
                "no ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3",
            ],
        )

    def test_ix_ospf_interfaces_overridden_neighbors(self) -> None:
        """Overridden removes the neighbors and settings that the config leaves out."""
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [{"afi": "ipv4", "neighbor_v2": [self.V2_4]}],
                    },
                ],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "no ip ospf network non-broadcast",
                "no ip ospf neighbor 10.0.91.3",
                "no ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3",
            ],
        )

    def test_ix_ospf_interfaces_deleted_neighbors(self) -> None:
        """Deleted removes every neighbor of the interface."""
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args({"config": [{"name": "GigaEthernet1.0"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "no ip ospf network non-broadcast",
                "no ip ospf neighbor 10.0.91.3",
                "no ip ospf neighbor 10.0.91.4",
                "no ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3",
            ],
        )

    # IX keeps one OSPFv3 neighbor per process ID and router ID (#177).
    V3_3_NEW_ADDRESS: ClassVar[dict] = dict(V3_3, address="2001:db8:91::33")

    def test_ix_ospf_interfaces_neighbor_v3_address_change(self) -> None:
        """A new neighbor_v3 address is sent without removing the old one (#177).

        Entering the neighbor with another address replaces it on IX, and
        "no ipv6 ospf neighbor" with the old address would remove the new one.
        """
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self.execute_show_command.return_value = self.NEIGHBORS
                set_module_args(
                    {
                        "config": self._neighbors(
                            v2=[self.V2_3, self.V2_4],
                            v3=[self.V3_3_NEW_ADDRESS],
                        ),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "interface GigaEthernet1.0",
                        "ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::33 poll-interval 180 priority 10",
                    ],
                )

    def test_ix_ospf_interfaces_neighbor_v3_address_change_idempotent(self) -> None:
        """The neighbor_v3 with the new address is idempotent (#177)."""
        self.execute_show_command.return_value = self.NEIGHBORS.replace(
            "2001:db8:91::3 ",
            "2001:db8:91::33 ",
        )
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._neighbors(
                            v2=[self.V2_3, self.V2_4],
                            v3=[self.V3_3_NEW_ADDRESS],
                        ),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_neighbor_v3_other_router_id(self) -> None:
        """Replaced removes a neighbor_v3 whose router ID the config leaves out."""
        self.execute_show_command.return_value = self.NEIGHBORS
        set_module_args(
            {
                "config": self._neighbors(
                    v2=[self.V2_3, self.V2_4],
                    v3=[
                        dict(self.V3_3, router_id="10.0.91.4"),
                        dict(self.V3_3, process_id=2),
                    ],
                ),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "ipv6 ospf neighbor 1 10.0.91.4 2001:db8:91::3 poll-interval 180 priority 10",
                "ipv6 ospf neighbor 2 10.0.91.3 2001:db8:91::3 poll-interval 180 priority 10",
                "no ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3",
            ],
        )

    def test_ix_ospf_interfaces_neighbor_v3_deleted_after_address_change(self) -> None:
        """Deleted removes the neighbor_v3 with the address that the device has."""
        self.execute_show_command.return_value = self.NEIGHBORS.replace(
            "2001:db8:91::3 ",
            "2001:db8:91::33 ",
        )
        set_module_args({"config": [{"name": "GigaEthernet1.0"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "no ip ospf network non-broadcast",
                "no ip ospf neighbor 10.0.91.3",
                "no ip ospf neighbor 10.0.91.4",
                "no ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::33",
            ],
        )

    def test_ix_ospf_interfaces_neighbor_v3_same_key_last_wins(self) -> None:
        """Of neighbor_v3 entries with the same process and router ID, the last one is used.

        IX keeps only the last of them when the lines are entered in order, so
        sending every entry would change the device on every run.
        """
        v3 = [self.V3_3_NEW_ADDRESS, dict(self.V3_3, address="2001:db8:91::34")]
        with self.subTest(state="rendered"):
            set_module_args(
                {"config": self._neighbors(v3=v3), "state": "rendered"},
            )
            result = self.execute_module(changed=False)
            assert result["rendered"] == [
                "interface GigaEthernet1.0",
                "ip ospf network non-broadcast",
                "ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::34 poll-interval 180 priority 10",
            ]
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                self.execute_show_command.return_value = self.NEIGHBORS
                set_module_args(
                    {
                        "config": self._neighbors(v2=[self.V2_3, self.V2_4], v3=v3),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "interface GigaEthernet1.0",
                        "ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::34 poll-interval 180 priority 10",
                    ],
                )
            with self.subTest(state=state, run="idempotent"):
                self.execute_show_command.return_value = self.NEIGHBORS.replace(
                    "2001:db8:91::3 ",
                    "2001:db8:91::34 ",
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_neighbor_requires_router_id(self) -> None:
        """A neighbor without router_id is rejected."""
        set_module_args(
            {
                "config": self._neighbors(v2=[{"priority": 20}]),
                "state": "rendered",
            },
        )
        result = self.execute_module(failed=True)
        assert "router_id" in result["msg"]

    def test_ix_ospf_interfaces_interface_name_case_fails(self) -> None:
        """A name whose type is not written as IX shows it is rejected in every state that takes config (#125)."""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "bri0.0",
                                "address_family": [{"afi": "ipv4", "priority": 20}],
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "name: bri0.0 has the type bri, which IX shows as BRI; write BRI0.0"
                )

    def test_ix_ospf_interfaces_rendered(self) -> None:
        """Rendered returns the OSPF interface commands."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "priority": 10,
                                "cost": 100,
                                "hello_interval": 15,
                                "dead_interval": 60,
                                "mtu_ignore": True,
                                "interface_type": "point-to-point",
                                "authentication_type": "text",
                                "authentication_key": "mypassword",
                            },
                        ],
                    },
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv6",
                                "priority": 20,
                                "cost": 200,
                                "hello_interval": 20,
                                "dead_interval": 80,
                            },
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        commands = [
            "interface GigaEthernet0.0",
            "ip ospf priority 10",
            "ip ospf cost 100",
            "ip ospf hello-interval 15",
            "ip ospf dead-interval 60",
            "ip ospf mtu-ignore",
            "ip ospf network point-to-point",
            "ip ospf authentication",
            "ip ospf authentication-key mypassword",
            "interface GigaEthernet1.0",
            "ipv6 ospf priority 20",
            "ipv6 ospf cost 200",
            "ipv6 ospf hello-interval 20",
            "ipv6 ospf dead-interval 80",
        ]
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(commands)

    # The running-config snippets below are as printed by an IX2215 (10.11.18).
    # IX stores the passwords in plain text, so they can be compared.

    def test_ix_ospf_interfaces_parsed_authentication(self) -> None:
        """Parsed reads the authentication type and the MD5 key."""
        set_module_args(
            {
                "running_config": dedent("""\
                    interface GigaEthernet1.0
                      no ip address
                      ip ospf authentication message-digest
                      ip ospf message-digest-key 1 md5pw001
                      shutdown
                    !
                    interface GigaEthernet2.0
                      no ip address
                      ip ospf authentication
                      ip ospf authentication-key txtpw001
                      shutdown
                    !
                    """),
                "state": "parsed",
            },
        )
        result = self.execute_module(changed=False)
        parsed_list = [
            {
                "name": "GigaEthernet1.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "authentication_type": "message-digest",
                        "message_digest_key": {
                            "key_id": 1,
                            "password": "md5pw001",
                        },
                    },
                ],
            },
            {
                "name": "GigaEthernet2.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "authentication_type": "text",
                        "authentication_key": "txtpw001",
                    },
                ],
            },
        ]
        assert parsed_list == result["parsed"]

    def test_ix_ospf_interfaces_gathered_authentication(self) -> None:
        """Gathered reads the authentication settings of the device."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        gathered = [
            {
                "name": "GigaEthernet1.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "authentication_type": "message-digest",
                        "message_digest_key": {
                            "key_id": 1,
                            "password": "md5pw001",
                        },
                    },
                ],
            },
        ]
        assert gathered == result["gathered"]

    def test_ix_ospf_interfaces_rendered_authentication(self) -> None:
        """Rendered returns the authentication commands."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "authentication_type": "message-digest",
                                "message_digest_key": {
                                    "key_id": 1,
                                    "password": "md5pw001",
                                },
                            },
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "ip ospf authentication message-digest",
            "ip ospf message-digest-key 1 md5pw001",
        ]
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(commands)

    def test_ix_ospf_interfaces_message_digest_key_needs_both(self) -> None:
        """A message_digest_key without key_id or password is rejected.

        IX rejects "ip ospf message-digest-key KEY_ID" without a password, and
        before this check the module sent nothing and reported no change.
        """
        for key, missing in (
            ({"key_id": 1}, "password"),
            ({"password": "md5pw001"}, "key_id"),
        ):
            with self.subTest(missing=missing):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet1.0",
                                "address_family": [
                                    {"afi": "ipv4", "message_digest_key": key},
                                ],
                            },
                        ],
                        "state": "merged",
                    },
                )
                result = self.execute_module(failed=True)
                assert f"missing required arguments: {missing}" in result["msg"]

    def test_ix_ospf_interfaces_merged_authentication(self) -> None:
        """Merged adds the authentication type and the MD5 key."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "authentication_type": "message-digest",
                                "message_digest_key": {
                                    "key_id": 1,
                                    "password": "md5pw001",
                                },
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "ip ospf authentication message-digest",
            "ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_merged_authentication_idempotent(self) -> None:
        """Merged with the current authentication changes nothing."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "authentication_type": "message-digest",
                                "message_digest_key": {
                                    "key_id": 1,
                                    "password": "md5pw001",
                                },
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_merged_authentication_key_change(self) -> None:
        # IX keeps one key per interface: a new KEY_ID replaces the old key.
        """Merged replaces the MD5 key with a new one."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 2 md5pw002
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "message_digest_key": {
                                    "key_id": 1,
                                    "password": "md5pw001",
                                },
                            },
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_replaced_authentication(self) -> None:
        """Replaced removes the authentication that is not given."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              ip ospf cost 10
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "cost": 10,
                            },
                        ],
                    },
                ],
                "state": "replaced",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "no ip ospf authentication message-digest",
            "no ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_replaced_text_authentication(self) -> None:
        # IX keeps an MD5 key next to text authentication; both must go.
        """Replaced sets text authentication."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication
              ip ospf authentication-key txtpw001
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "cost": 10,
                            },
                        ],
                    },
                ],
                "state": "replaced",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "no ip ospf authentication",
            "no ip ospf authentication-key txtpw001",
            "ip ospf cost 10",
            "no ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_replaced_md5_to_text_authentication(self) -> None:
        # "ip ospf authentication" replaces "ip ospf authentication message-digest".
        """Replaced changes MD5 authentication to text authentication."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "authentication_type": "text",
                                "authentication_key": "txtpw001",
                            },
                        ],
                    },
                ],
                "state": "replaced",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "ip ospf authentication",
            "ip ospf authentication-key txtpw001",
            "no ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_overridden_authentication(self) -> None:
        """Overridden removes the authentication of the other interfaces."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            interface GigaEthernet2.0
              no ip address
              ip ospf authentication
              ip ospf authentication-key txtpw001
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "address_family": [
                            {
                                "afi": "ipv4",
                                "cost": 20,
                            },
                        ],
                    },
                ],
                "state": "overridden",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "no ip ospf authentication message-digest",
            "no ip ospf message-digest-key 1 md5pw001",
            "interface GigaEthernet2.0",
            "no ip ospf authentication",
            "no ip ospf authentication-key txtpw001",
            "ip ospf cost 20",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_deleted_authentication(self) -> None:
        """Deleted removes the authentication settings."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              shutdown
            !
            interface GigaEthernet2.0
              no ip address
              ip ospf authentication
              ip ospf authentication-key txtpw001
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                    },
                ],
                "state": "deleted",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "no ip ospf authentication message-digest",
            "no ip ospf message-digest-key 1 md5pw001",
        ]
        self.execute_module(changed=True, commands=commands, sort=False)

    def test_ix_ospf_interfaces_gathered_authentication_no_log(self) -> None:
        # If the key ID were hidden too, every "1" in the output would be
        # hidden, as in GigaEthernet********.0.
        """Gathered hides only the password read from the device."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              ip ospf cost 10
              shutdown
            !
            """)
        set_module_args({"state": "gathered"})
        with hidden_values() as hidden:
            result = self.execute_module(changed=False)
        gathered = [
            {
                "name": "GigaEthernet1.0",
                "address_family": [
                    {
                        "afi": "ipv4",
                        "authentication_type": "message-digest",
                        "cost": 10,
                        "message_digest_key": {
                            "key_id": 1,
                            "password": "md5pw001",
                        },
                    },
                ],
            },
        ]
        assert gathered == result["gathered"]
        assert hidden == {"md5pw001"}

    def test_ix_ospf_interfaces_deleted_authentication_no_log(self) -> None:
        """Deleted hides only the password, not the key ID."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet1.0
              no ip address
              ip ospf authentication message-digest
              ip ospf message-digest-key 1 md5pw001
              ip ospf cost 10
              shutdown
            !
            """)
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet1.0",
                    },
                ],
                "state": "deleted",
            },
        )
        commands = [
            "interface GigaEthernet1.0",
            "no ip ospf authentication message-digest",
            "no ip ospf cost 10",
            "no ip ospf message-digest-key 1 md5pw001",
        ]
        with hidden_values() as hidden:
            self.execute_module(changed=True, commands=commands, sort=False)
        assert hidden == {"md5pw001"}

    def test_ix_ospf_interfaces_authentication_key_literal_like(self) -> None:
        """A key that Python reads as a value is read as written (#150)."""
        for key in LITERAL_LIKE_NAMES:
            with self.subTest(key=key):
                config = dedent(f"""\
                    interface GigaEthernet2.0
                      ip ospf authentication
                      ip ospf authentication-key {key}
                    !
                    """)
                set_module_args({"running_config": config, "state": "parsed"})
                result = self.execute_module(changed=False)
                address_family = result["parsed"][0]["address_family"][0]
                assert address_family["authentication_key"] == key

                self.execute_show_command.return_value = config
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2.0",
                                "address_family": [
                                    {
                                        "afi": "ipv4",
                                        "authentication_type": "text",
                                        "authentication_key": key,
                                    },
                                ],
                            },
                        ],
                        "state": "merged",
                    },
                )
                self.execute_module(changed=False, commands=[])

    # IX2215 (10.11.17) does not show the "ip ospf" and "ipv6 ospf" settings
    # below when they have their default value, so an interface with only
    # DEFAULTS shows no OSPF line (#174).
    DEFAULTS_CONFIG = dedent("""\
        interface GigaEthernet2.0
          no ip address
          shutdown
        !
        """)
    COMMON_DEFAULTS: ClassVar[dict] = {
        "dead_interval": 40,
        "hello_interval": 10,
        "priority": 1,
        "retransmit_interval": 5,
        "transmit_delay": 1,
    }
    DEFAULTS: ClassVar[list] = [
        {
            "name": "GigaEthernet2.0",
            "address_family": [
                {"afi": "ipv4", "interface_type": "default", **COMMON_DEFAULTS},
                {"afi": "ipv6", **COMMON_DEFAULTS},
            ],
        },
    ]

    def test_ix_ospf_interfaces_defaults_rendered(self) -> None:
        """Values equal to the defaults that IX does not show are not rendered (#174)."""
        set_module_args({"config": self.DEFAULTS, "state": "rendered"})
        result = self.execute_module(changed=False)
        assert result["rendered"] == []

    def test_ix_ospf_interfaces_defaults_idempotent(self) -> None:
        """Values equal to the defaults that IX does not show change nothing (#174)."""
        self.execute_show_command.return_value = self.DEFAULTS_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": self.DEFAULTS, "state": state})
                self.execute_module(changed=False, commands=[])

    NOT_DEFAULTS_CONFIG = dedent("""\
        interface GigaEthernet2.0
          no ip address
          ip ospf dead-interval 80
          ip ospf hello-interval 20
          ip ospf network point-to-point
          ip ospf priority 2
          ip ospf retransmit-interval 6
          ip ospf transmit-delay 2
          ipv6 ospf dead-interval 80
          ipv6 ospf hello-interval 20
          ipv6 ospf priority 2
          ipv6 ospf retransmit-interval 6
          ipv6 ospf transmit-delay 2
          shutdown
        !
        """)

    def test_ix_ospf_interfaces_defaults_merged_keeps_device_values(self) -> None:
        """Merged treats the defaults as not specified and keeps the device values (#174)."""
        self.execute_show_command.return_value = self.NOT_DEFAULTS_CONFIG
        set_module_args({"config": self.DEFAULTS, "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix_ospf_interfaces_defaults_replaced_removes_device_values(self) -> None:
        """Replaced with the defaults removes the values that are not the defaults (#174)."""
        self.execute_show_command.return_value = self.NOT_DEFAULTS_CONFIG
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": self.DEFAULTS, "state": state})
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "interface GigaEthernet2.0",
                        "no ip ospf dead-interval 80",
                        "no ip ospf hello-interval 20",
                        "no ip ospf network point-to-point",
                        "no ip ospf priority 2",
                        "no ip ospf retransmit-interval 6",
                        "no ip ospf transmit-delay 2",
                        "no ipv6 ospf dead-interval 80",
                        "no ipv6 ospf hello-interval 20",
                        "no ipv6 ospf priority 2",
                        "no ipv6 ospf retransmit-interval 6",
                        "no ipv6 ospf transmit-delay 2",
                    ],
                )

    def test_ix_ospf_interfaces_default_interface_type_under_ipv6_fails(self) -> None:
        """interface_type default is still an IPv4-only option under afi ipv6 (#174)."""
        self.execute_show_command.return_value = self.DEFAULTS_CONFIG
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "address_family": [
                            {"afi": "ipv6", "interface_type": "default"},
                        ],
                    },
                ],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "interface_type can be used only with afi ipv4" in result["msg"]
