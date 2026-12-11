#
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_ospfv3 module."""

from textwrap import dedent
from typing import ClassVar
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_ospfv3
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    LITERAL_LIKE_NAMES,
    set_module_args,
)

from .ix_module import TestIxModule


class TestIxOspfv3Module(TestIxModule):
    """Unit tests of the ix_ospfv3 module."""

    module = ix_ospfv3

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
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.ospfv3.ospfv3."
            "Ospfv3Facts.get_ospfv3_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()
        self.maxDiff = 10000

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    def test_ix_ospfv3_merged(self) -> None:
        """Merged adds the OSPFv3 process settings."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 200,
                            "router_id": "192.168.1.1",
                            "network": [
                                {
                                    "interface": "GigaEthernet0.0",
                                    "area": "0",
                                },
                                {
                                    "interface": "GigaEthernet0.1",
                                    "area": "10",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                                {
                                    "area_id": "10",
                                    "default_cost": 10,
                                    "stub": {
                                        "set": True,
                                        "no_summary": True,
                                    },
                                },
                            ],
                            "passive_interfaces": [
                                "GigaEthernet0.0",
                                "GigaEthernet0.2",
                            ],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        commands = [
            "ipv6 router ospf 200",
            "network GigaEthernet0.1 area 10",
            "area 10",
            "area 10 default-cost 10",
            "area 10 stub no-summary",
            "passive-interface GigaEthernet0.2",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv3_merged_idempotent(self) -> None:
        """Merged with the current settings changes nothing."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 200,
                            "router_id": "192.168.1.1",
                            "network": [
                                {
                                    "interface": "GigaEthernet0.0",
                                    "area": "0",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                            ],
                            "passive_interfaces": ["GigaEthernet0.0"],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv3_replaced(self) -> None:
        """Replaced sets the process settings and removes the others."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 200,
                            "router_id": "192.168.2.1",
                            "network": [
                                {
                                    "interface": "GigaEthernet0.0",
                                    "area": "0",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                            ],
                        },
                    ],
                },
                "state": "replaced",
            },
        )
        commands = [
            "ipv6 router ospf 200",
            "router-id 192.168.2.1",
            "no passive-interface GigaEthernet0.0",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv3_overridden(self) -> None:
        """Overridden removes the processes that are not given."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 100,
                            "router_id": "10.10.10.10",
                            "distance": {
                                "external": 110,
                                "inter_area": 90,
                                "intra_area": 80,
                            },
                            "network": [
                                {
                                    "interface": "GigaEthernet0.0",
                                    "area": "5",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "10",
                                    "stub": {
                                        "set": True,
                                        "no_summary": True,
                                    },
                                },
                            ],
                            "originate_default": {
                                "metric": 100,
                                "metric_type": 1,
                                "route_map": "default_map",
                                "tag": "20",
                            },
                        },
                    ],
                },
                "state": "overridden",
            },
        )
        commands = [
            "no ipv6 router ospf 200",
            "ipv6 router ospf 100",
            "router-id 10.10.10.10",
            "distance external 110 inter-area 90 intra-area 80",
            "network GigaEthernet0.0 area 5",
            "area 10",
            "area 10 stub no-summary",
            "originate-default metric 100 metric-type 1 route-map default_map tag 20",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv3_deleted(self) -> None:
        """Deleted removes the OSPFv3 process."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {"processes": [{"process_id": 200}]},
                "state": "deleted",
            },
        )
        commands = ["no ipv6 router ospf 200"]
        self.execute_module(changed=True, commands=commands)

    def test_ix_ospfv3_parsed(self) -> None:
        """Parsed reads the OSPFv3 settings from running_config."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 200
             router-id 192.168.1.1
             network GigaEthernet0.0 area 0
             area 0
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "running_config": "ipv6 router ospf 1\n area 5\n network GigaEhternet0.0 area 5",
                "state": "parsed",
            },
        )
        result = self.execute_module(changed=False)
        parsed_list = {
            "processes": [
                {
                    "process_id": 1,
                    "areas": [
                        {
                            "area_id": "5",
                        },
                    ],
                    "network": [
                        {
                            "interface": "GigaEhternet0.0",
                            "area": "5",
                        },
                    ],
                },
            ],
        }
        assert parsed_list == result["parsed"]

    def test_ix_ospfv3_rendered(self) -> None:
        """Rendered returns the OSPFv3 commands."""
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 100,
                            "router_id": "10.10.10.10",
                            "distance": {
                                "external": 110,
                                "inter_area": 90,
                                "intra_area": 80,
                            },
                            "network": [
                                {
                                    "interface": "GigaEthernet0.0",
                                    "area": "5",
                                },
                                {
                                    "interface": "GigaEthernet0.1",
                                    "area": "10",
                                },
                            ],
                            "originate_default": {
                                "metric": 100,
                                "route_map": "default_map",
                            },
                            "passive_interfaces": [
                                "GigaEthernet0.0",
                                "GigaEthernet0.1",
                            ],
                            "timers": {
                                "delay": 5,
                                "hold": 10,
                            },
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                                {
                                    "area_id": "5",
                                    "ranges": [
                                        {
                                            "address": "2001:db8:1::/64",
                                            "advertise": True,
                                        },
                                    ],
                                },
                                {
                                    "area_id": "10",
                                    "default_cost": 20,
                                    "stub": {
                                        "no_summary": True,
                                    },
                                },
                            ],
                        },
                    ],
                },
                "state": "rendered",
            },
        )
        commands = [
            "ipv6 router ospf 100",
            "router-id 10.10.10.10",
            "distance external 110 inter-area 90 intra-area 80",
            "network GigaEthernet0.0 area 5",
            "network GigaEthernet0.1 area 10",
            "originate-default metric 100 metric-type 2 route-map default_map tag 0",
            "passive-interface GigaEthernet0.0",
            "passive-interface GigaEthernet0.1",
            "timers delay 5 hold 10",
            "area 0",
            "area 5",
            "area 5 range 2001:db8:1::/64 advertise",
            "area 10",
            "area 10 default-cost 20",
            "area 10 stub no-summary",
        ]
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(commands)

    def _process(self, **options: object) -> dict:
        """Return a config with process 99 and the given options."""
        return {"processes": [{"process_id": 99, **options}]}

    def _execute_with_warnings(self, **kwargs: object) -> list:
        """Run execute_module and return the warnings of the module.

        ansible.netcommon 8 emits the warnings of a resource module through
        module.warn() and drops them from the result; older versions return
        them in the result.
        """
        with patch("ansible.module_utils.basic.AnsibleModule.warn") as warn:
            result = self.execute_module(**kwargs)
        warnings = list(result.get("warnings", []))
        warnings += [call.args[0] for call in warn.call_args_list]
        return warnings

    def test_ix_ospfv3_replaced_keeps_router_id(self) -> None:
        """Replaced keeps a router-id that is not given and warns (#145)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              router-id 10.255.0.1
            !
            """)
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(passive_interfaces=["GigaEthernet2.0"]),
                        "state": state,
                    },
                )
                warnings = self._execute_with_warnings(
                    changed=True,
                    commands=[
                        "ipv6 router ospf 99",
                        "passive-interface GigaEthernet2.0",
                    ],
                )
                assert any(
                    "process 99: router-id 10.255.0.1 is kept" in w for w in warnings
                ), warnings

    def test_ix_ospfv3_replaced_keeps_router_id_idempotent(self) -> None:
        """Replaced without router_id changes nothing on the second run (#145)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              router-id 10.255.0.1
              passive-interface GigaEthernet2.0
            !
            """)
        set_module_args(
            {
                "config": self._process(passive_interfaces=["GigaEthernet2.0"]),
                "state": "replaced",
            },
        )
        warnings = self._execute_with_warnings(changed=False, commands=[])
        assert len(warnings) == 1, warnings

    def test_ix_ospfv3_replaced_changes_router_id(self) -> None:
        """Replaced sets another router-id without removing the old one."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              router-id 10.255.0.1
            !
            """)
        set_module_args(
            {"config": self._process(router_id="10.255.0.2"), "state": "replaced"},
        )
        warnings = self._execute_with_warnings(
            changed=True,
            commands=["ipv6 router ospf 99", "router-id 10.255.0.2"],
        )
        assert not warnings

    def test_ix_ospfv3_interface_name_case_fails(self) -> None:
        """A network or passive interface whose type is not written as IX shows it is rejected (#125)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              network BRI0.0 area 0
              passive-interface BRI0.0
            !
            """)
        cases = (
            (
                {"network": [{"interface": "bri0.0", "area": "0"}]},
                (
                    "process 99 network interface: bri0.0 has the type bri, which "
                    "IX shows as BRI; write BRI0.0"
                ),
            ),
            (
                {"passive_interfaces": ["bri0.0"]},
                (
                    "process 99 passive_interfaces: bri0.0 has the type bri, which "
                    "IX shows as BRI; write BRI0.0"
                ),
            ),
        )
        for options, msg in cases:
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(options=options, state=state):
                    set_module_args(
                        {"config": self._process(**options), "state": state},
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == msg

    def test_ix_ospfv3_replaced_removes_area(self) -> None:
        """Replaced removes an area with "no area N" only (#146)."""
        configs = {
            "stub and default-cost": """\
                ipv6 router ospf 99
                  area 1 default-cost 5
                  area 1 stub
                  router-id 10.255.0.1
                !
                """,
            "range": """\
                ipv6 router ospf 99
                  area 1
                  area 1 range 2001:db8:98::/48
                  area 1 range 2001:db8:97::/48 not-advertise
                  router-id 10.255.0.1
                !
                """,
        }
        for name, config in configs.items():
            with self.subTest(have=name):
                self.execute_show_command.return_value = dedent(config)
                set_module_args(
                    {
                        "config": self._process(router_id="10.255.0.1"),
                        "state": "replaced",
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=["ipv6 router ospf 99", "no area 1"],
                )

    def test_ix_ospfv3_replaced_removes_range(self) -> None:
        """Replaced removes a range of a kept area with the area ID (#146)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              area 1
              area 1 range 2001:db8:98::/48
              area 1 range 2001:db8:97::/48 not-advertise
              router-id 10.255.0.1
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    router_id="10.255.0.1",
                    areas=[
                        {
                            "area_id": "1",
                            "ranges": [{"address": "2001:db8:98::/48"}],
                        },
                    ],
                ),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ipv6 router ospf 99",
                "no area 1 range 2001:db8:97::/48 not-advertise",
            ],
        )

    def test_ix_ospfv3_merged_network_area_change(self) -> None:
        """Merged removes a network before adding it to another area (#147)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              area 0
              network GigaEthernet2.0 area 0
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    network=[{"interface": "GigaEthernet2.0", "area": "1"}],
                ),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ipv6 router ospf 99",
                "no network GigaEthernet2.0 area 0",
                "network GigaEthernet2.0 area 1",
            ],
        )

    def test_ix_ospfv3_replaced_keeps_area_of_network(self) -> None:
        """Replaced keeps the area line that IX adds for a network (#148)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              area 0
              network GigaEthernet2.0 area 0
              router-id 10.255.0.1
            !
            """)
        config = self._process(
            router_id="10.255.0.1",
            network=[{"interface": "GigaEthernet2.0", "area": "0"}],
        )
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": config, "state": state})
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv3_replaced_area_of_network_loses_options(self) -> None:
        """Replaced removes the options of an area in use, but not the area (#148)."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 99
              area 1 stub
              network GigaEthernet2.0 area 1
              router-id 10.255.0.1
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    router_id="10.255.0.1",
                    network=[{"interface": "GigaEthernet2.0", "area": "1"}],
                ),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=["ipv6 router ospf 99", "no area 1 stub"],
        )

    STUB_CONFIG = dedent("""\
        ipv6 router ospf 99
          area 1 stub
          area 2 stub no-summary
          router-id 10.255.0.1
        !
        """)

    def test_ix_ospfv3_stub_gathered(self) -> None:
        """Gathered reads a stub area with no-summary as set and no_summary."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["areas"] == [
            {"area_id": "1", "stub": {"set": True}},
            {"area_id": "2", "stub": {"set": True, "no_summary": True}},
        ]

    def test_ix_ospfv3_stub_idempotent(self) -> None:
        """Giving the stub settings of the device changes nothing."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        written = {
            "as gathered": ({"set": True}, {"set": True, "no_summary": True}),
            "other forms": (
                {"set": True, "no_summary": False},
                {"no_summary": True},
            ),
        }
        for name, (stub1, stub2) in written.items():
            areas = [
                {"area_id": "1", "stub": stub1},
                {"area_id": "2", "stub": stub2},
            ]
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(written=name, state=state):
                    set_module_args(
                        {
                            "config": self._process(
                                router_id="10.255.0.1",
                                areas=areas,
                            ),
                            "state": state,
                        },
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_ospfv3_route_map_literal_like(self) -> None:
        """A route-map name that Python reads as a value is read as written (#150)."""
        for name in LITERAL_LIKE_NAMES:
            with self.subTest(name=name):
                config = dedent(f"""\
                    ipv6 router ospf 1
                      originate-default metric 5 route-map {name}
                    !
                    """)
                set_module_args({"running_config": config, "state": "parsed"})
                result = self.execute_module(changed=False)
                parsed = result["parsed"]["processes"][0]
                assert parsed["originate_default"]["route_map"] == name

                self.execute_show_command.return_value = config
                set_module_args(
                    {
                        "config": {
                            "processes": [
                                {
                                    "process_id": 1,
                                    "originate_default": {
                                        "metric": 5,
                                        "route_map": name,
                                    },
                                },
                            ],
                        },
                        "state": "merged",
                    },
                )
                self.execute_module(changed=False, commands=[])

    # As shown by IX2215 10.11.18, which lowercases route-map names, leaves out
    # the defaults (metric 1, metric-type 2, tag 0) and keeps one line for each
    # process ID of ospf.
    REDISTRIBUTE_CONFIG = dedent("""\
        ipv6 router ospf 1
          redistribute connected route-map abcdefghijklmnopqrstuvwxyz01234
          redistribute static metric 10 metric-type 1 route-map rm2 tag 5
          redistribute rip
          redistribute ospf 2 metric 20
          redistribute ospf 3
        !
        """)

    REDISTRIBUTE_FACTS: ClassVar[list] = [
        {"connected": {"route_map": "abcdefghijklmnopqrstuvwxyz01234"}},
        {"static": {"metric": 10, "metric_type": 1, "route_map": "rm2", "tag": 5}},
        {"rip": {"set": True}},
        {"ospf": {"process_id": 2, "metric": 20}},
        {"ospf": {"process_id": 3}},
    ]

    def _set_redistribute(self, redistribute: list, state: str) -> None:
        set_module_args(
            {
                "config": {
                    "processes": [{"process_id": 1, "redistribute": redistribute}],
                },
                "state": state,
            },
        )

    def test_ix_ospfv3_redistribute_parsed(self) -> None:
        """Parsed reads each redistribute line, with set for a line without options."""
        set_module_args(
            {"running_config": self.REDISTRIBUTE_CONFIG, "state": "parsed"},
        )
        result = self.execute_module(changed=False)
        assert result["parsed"]["processes"][0]["redistribute"] == (
            self.REDISTRIBUTE_FACTS
        )

    def test_ix_ospfv3_redistribute_gathered(self) -> None:
        """Gathered reads the redistribute lines of the device."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["redistribute"] == (
            self.REDISTRIBUTE_FACTS
        )

    def test_ix_ospfv3_redistribute_gathered_idempotent(self) -> None:
        """Merged and replaced with the gathered entries change nothing."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for state in ("merged", "replaced", "overridden"):
            self._set_redistribute(self.REDISTRIBUTE_FACTS, state)
            self.execute_module(changed=False, commands=[])

    def test_ix_ospfv3_redistribute_merged(self) -> None:
        """Merged adds another ospf process and changes one, keeping its other options."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute(
            [
                {"ospf": {"process_id": 3, "tag": 9}},
                {"ospf": {"process_id": 4}},
                {"static": {"metric_type": 2}},
            ],
            "merged",
        )
        self.execute_module(
            changed=True,
            commands=[
                "ipv6 router ospf 1",
                "redistribute static metric 10 route-map rm2 tag 5",
                "redistribute ospf 3 tag 9",
                "redistribute ospf 4",
            ],
            sort=False,
        )

    def test_ix_ospfv3_redistribute_replaced(self) -> None:
        """Replaced removes each ospf process that is not wanted by its process ID."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute(
            [
                {"rip": {"set": True}},
                {"ospf": {"process_id": 3}},
                {"static": {"metric": 1}},
            ],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=[
                "ipv6 router ospf 1",
                "redistribute static",
                "no redistribute connected",
                "no redistribute ospf 2",
            ],
            sort=False,
        )

    def test_ix_ospfv3_redistribute_deleted(self) -> None:
        """Deleted removes the redistribution with the process."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        set_module_args(
            {"config": {"processes": [{"process_id": 1}]}, "state": "deleted"},
        )
        self.execute_module(changed=True, commands=["no ipv6 router ospf 1"])

    def test_ix_ospfv3_redistribute_rendered_keeps_defaults(self) -> None:
        """Rendered writes the options as given, the defaults included."""
        self._set_redistribute(
            [
                {"ospf": {"process_id": 2, "metric_type": 2}},
                {"connected": {"set": True}},
            ],
            "rendered",
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ipv6 router ospf 1",
            "redistribute ospf 2 metric-type 2",
            "redistribute connected",
        ]

    def test_ix_ospfv3_redistribute_two_processes(self) -> None:
        """The redistribute lines are read and compared for each process."""
        self.execute_show_command.return_value = dedent("""\
            ipv6 router ospf 1
              redistribute ospf 2
            !
            ipv6 router ospf 2
              redistribute ospf 1 metric 5
              redistribute static
            !
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert {
            proc["process_id"]: proc["redistribute"]
            for proc in result["gathered"]["processes"]
        } == {
            1: [{"ospf": {"process_id": 2}}],
            2: [{"ospf": {"metric": 5, "process_id": 1}}, {"static": {"set": True}}],
        }
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 2,
                            "redistribute": [{"ospf": {"process_id": 1}}],
                        },
                    ],
                },
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ipv6 router ospf 2",
                "redistribute ospf 1",
                "no redistribute static",
            ],
            sort=False,
        )

    def test_ix_ospfv3_redistribute_rejects(self) -> None:
        """Entries that IX cannot hold as given fail the module in every state that takes config."""
        cases = [
            ([{"static": {"route_map": "Rm2"}}], "uppercase"),
            ([{"static": {"route_map": "rm2 "}}], "starts or ends with a space"),
            ([{"rip": {"set": False}}], "set: false"),
            (
                [{"static": {"set": True}, "ospf": {"process_id": 2}}],
                "takes one protocol",
            ),
            ([{"connected": {}}], "set: true"),
            (
                [{"ospf": {"process_id": 2}}, {"ospf": {"process_id": 2, "metric": 5}}],
                "ospf 2 is given more than once",
            ),
            ([{"ospf": {"metric": 5}}], "process_id"),
            ([{"bgp": {"as_number": 65000}}], "bgp"),
        ]
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for redistribute, message in cases:
            for state in ("merged", "replaced", "overridden", "rendered"):
                self._set_redistribute(redistribute, state)
                result = self.execute_module(failed=True)
                assert message in result["msg"], (redistribute, state, result)
