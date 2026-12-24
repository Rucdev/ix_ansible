#
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_ospfv2 module."""

from textwrap import dedent
from typing import ClassVar
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_ospfv2
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    LITERAL_LIKE_NAMES,
    set_module_args,
)

from .ix_module import TestIxModule

# originate-default as IX2215 10.11.18 shows it: without
# the default values, and always in this order whatever order was sent
ORIGINATE_DEFAULT_LINES = {
    "originate-default": {"metric": 1, "metric_type": 2},
    "originate-default always": {"always": True, "metric": 1, "metric_type": 2},
    "originate-default metric 5": {"metric": 5, "metric_type": 2},
    "originate-default metric-type 1": {"metric": 1, "metric_type": 1},
    "originate-default route-map rm1": {
        "metric": 1,
        "metric_type": 2,
        "route_map": "rm1",
    },
    "originate-default always metric 7 metric-type 1 route-map rm1": {
        "always": True,
        "metric": 7,
        "metric_type": 1,
        "route_map": "rm1",
    },
}


class TestIxOspfv2Module(TestIxModule):
    """Unit tests of the ix_ospfv2 module."""

    module = ix_ospfv2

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
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.ospfv2.ospfv2."
            "Ospfv2Facts.get_ospfv2_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()
        self.maxDiff = 10000

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    def test_ix_ospfv2_merged(self) -> None:
        """Merged adds the OSPFv2 process settings."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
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
                            "compatible": {"rfc1583": True},
                            "network": [
                                {
                                    "address": "192.168.0.0/24",
                                    "area": "0",
                                },
                                {
                                    "address": "10.0.0.0/24",
                                    "area": "10",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                                {
                                    "area_id": "10",
                                    "nssa": {
                                        "no_summary": True,
                                        "translate": True,
                                        "default_metric": 10,
                                    },
                                },
                            ],
                            "passive_interfaces": [
                                "GigaEthernet0.0",
                                "GigaEthernet0.1",
                            ],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        commands = [
            "ip router ospf 200",
            "network 10.0.0.0/24 area 10",
            "area 10",
            "area 10 nssa no-summary translate default-metric 10",
            "passive-interface GigaEthernet0.1",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv2_merged_idempotent(self) -> None:
        """Merged with the current settings changes nothing."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
             area 0
             area 1
             area 1 default-cost 10
             area 1 stub
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 200,
                            "router_id": "192.168.1.1",
                            "compatible": {"rfc1583": True},
                            "distribute_list": {
                                "type": "prefix",
                                "name": "test_prefix",
                            },
                            "network": [
                                {
                                    "address": "192.168.0.0/24",
                                    "area": "0",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                                {
                                    "area_id": "1",
                                    "default_cost": 10,
                                    "stub": {"set": True},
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

    def test_ix_ospfv2_replaced(self) -> None:
        """Replaced sets the process settings and removes the others."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
             area 0
             area 1
             area 1 default-cost 10
             area 1 stub
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 200,
                            "router_id": "192.168.2.1",
                            "default_metric": 10,
                            "network": [
                                {
                                    "address": "192.168.0.0/24",
                                    "area": "0",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "0",
                                },
                                {
                                    "area_id": "1",
                                    "default_cost": 20,
                                    "stub": {"set": True},
                                },
                            ],
                        },
                    ],
                },
                "state": "replaced",
            },
        )
        commands = [
            "ip router ospf 200",
            "router-id 192.168.2.1",
            "no compatible rfc1583",
            "default-metric 10",
            "no distribute-list prefix test_prefix",
            "area 1 default-cost 20",
            "no passive-interface GigaEthernet0.0",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv2_overridden(self) -> None:
        """Overridden removes the processes that are not given."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
             area 0
             area 1
             area 1 default-cost 10
             area 1 stub
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 100,
                            "router_id": "10.10.10.10",
                            "default_metric": 20,
                            "distance": {
                                "external": 110,
                                "inter_area": 90,
                                "intra_area": 80,
                            },
                            "distribute_list": {
                                "type": "route-map",
                                "name": "new_route_map",
                            },
                            "network": [
                                {
                                    "address": "10.0.0.0/24",
                                    "area": "5",
                                },
                            ],
                            "areas": [
                                {
                                    "area_id": "5",
                                    "nssa": {
                                        "no_summary": True,
                                        "translate": True,
                                        "stability_interval": 10,
                                        "default_metric": 20,
                                        "default_metric_type": 1,
                                    },
                                },
                                {
                                    "area_id": "10",
                                    "stub": {
                                        "set": True,
                                        "no_summary": True,
                                    },
                                },
                            ],
                            "originate_default": {
                                "always": True,
                                "metric": 100,
                                "metric_type": 1,
                                "route_map": "default_map",
                            },
                        },
                    ],
                },
                "state": "overridden",
            },
        )
        commands = [
            "no ip router ospf 200",
            "ip router ospf 100",
            "router-id 10.10.10.10",
            "default-metric 20",
            "distance external 110 inter-area 90 intra-area 80 nssa-external 110",
            "distribute-list route-map new_route_map",
            "network 10.0.0.0/24 area 5",
            "area 5",
            "area 5 nssa no-summary stability-interval 10 translate default-metric 20 default-metric-type 1",
            "area 10",
            "area 10 stub no-summary",
            "originate-default always metric 100 metric-type 1 route-map default_map",
        ]
        result = self.execute_module(changed=True)
        assert sorted(result["commands"]) == sorted(commands)

    def test_ix_ospfv2_deleted(self) -> None:
        """Deleted removes the OSPFv2 process."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
             area 0 default-cost 10
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "config": {"processes": [{"process_id": 200}]},
                "state": "deleted",
            },
        )
        commands = ["no ip router ospf 200"]
        self.execute_module(changed=True, commands=commands)

    def test_ix_ospfv2_parsed(self) -> None:
        """Parsed reads the OSPFv2 settings from running_config."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 200
             router-id 192.168.1.1
             compatible rfc1583
             distribute-list prefix test_prefix
             network 192.168.0.0/24 area 0
             area 0 default-cost 10
             passive-interface GigaEthernet0.0
            """)
        set_module_args(
            {
                "running_config": "ip router ospf 1\n area 5 nssa no-summary stability-interval 10 translate default-metric 20 default-metric-type 1\n",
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
                            "nssa": {
                                "set": True,
                                "no_summary": True,
                                "translate": True,
                                "stability_interval": 10,
                                "default_metric": 20,
                                "default_metric_type": 1,
                            },
                        },
                    ],
                },
            ],
        }
        assert parsed_list == result["parsed"]

    def test_ix_ospfv2_rendered(self) -> None:
        """Rendered returns the OSPFv2 commands."""
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 100,
                            "router_id": "10.10.10.10",
                            "compatible": {"rfc1583": True},
                            "default_metric": 10,
                            "distance": {
                                "external": 110,
                                "inter_area": 90,
                                "intra_area": 80,
                                "nssa_external": 100,
                            },
                            "distribute_list": {
                                "type": "prefix",
                                "name": "test_prefix",
                            },
                            "network": [
                                {
                                    "address": "192.168.0.0/24",
                                    "area": "5",
                                },
                                {
                                    "address": "10.0.0.0/24",
                                    "area": "10",
                                },
                            ],
                            "nssa_ranges": [
                                {
                                    "range": "192.168.1.0/24",
                                    "not_advertise": True,
                                    "tag": "100",
                                },
                            ],
                            "originate_default": {
                                "always": True,
                                "metric": 100,
                                "metric_type": 1,
                                "route_map": "default_map",
                            },
                            "passive_interfaces": [
                                "GigaEthernet0.0",
                                "GigaEthernet0.1",
                            ],
                            "rib": {"max_entries": 10000},
                            "timers": {
                                "delay": 5,
                                "hold": 10,
                            },
                            "areas": [
                                {
                                    "area_id": "0",
                                    "virtual_links": [
                                        {
                                            "address": "192.168.2.1",
                                            "authentication": {
                                                "auth_type": "message-digest",
                                                "message_digest_key_id": 1,
                                                "message_digest_password": "md5password",
                                            },
                                            "dead_interval": 40,
                                            "hello_interval": 10,
                                            "retransmit_interval": 5,
                                            "transmit_delay": 1,
                                        },
                                    ],
                                },
                                {
                                    "area_id": "5",
                                    "nssa": {
                                        "no_summary": True,
                                        "translate": True,
                                        "stability_interval": 10,
                                        "default_metric": 20,
                                        "default_metric_type": 1,
                                    },
                                    "ranges": [
                                        {
                                            "address": "192.168.10.0/24",
                                            "advertise": True,
                                        },
                                    ],
                                },
                                {
                                    "area_id": "10",
                                    "default_cost": 20,
                                    "stub": {
                                        "set": True,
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
            "ip router ospf 100",
            "router-id 10.10.10.10",
            "compatible rfc1583",
            "default-metric 10",
            "distance external 110 inter-area 90 intra-area 80 nssa-external 100",
            "distribute-list prefix test_prefix",
            "network 192.168.0.0/24 area 5",
            "network 10.0.0.0/24 area 10",
            "nssa-range 192.168.1.0/24 not-advertise tag 100",
            "originate-default always metric 100 metric-type 1 route-map default_map",
            "passive-interface GigaEthernet0.0",
            "passive-interface GigaEthernet0.1",
            "rib max-entries 10000",
            "timers delay 5 hold 10",
            "area 0",
            (
                "area 0 virtual-link 192.168.2.1 dead-interval 40 hello-interval 10 retransmit-interval"
                " 5 transmit-delay 1 authentication message-digest message-digest-key 1 md5password"
            ),
            "area 5",
            "area 5 nssa no-summary stability-interval 10 translate default-metric 20 default-metric-type 1",
            "area 5 range 192.168.10.0/24 advertise",
            "area 10",
            "area 10 default-cost 20",
            "area 10 stub no-summary",
        ]
        result = self.execute_module(changed=False)
        assert sorted(result["rendered"]) == sorted(commands)

    def test_ix_ospfv2_originate_default_parsed(self) -> None:
        """Parsed reads originate-default without the default values (#168)."""
        for line, originate_default in ORIGINATE_DEFAULT_LINES.items():
            with self.subTest(line=line):
                set_module_args(
                    {
                        "running_config": f"ip router ospf 1\n  {line}\n!\n",
                        "state": "parsed",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["parsed"]["processes"][0]["originate_default"] == (
                    originate_default
                )

    def test_ix_ospfv2_originate_default_idempotent(self) -> None:
        """Giving the originate-default of the device changes nothing (#168)."""
        defaults = {"metric": 1, "metric_type": 2}
        for line, originate_default in ORIGINATE_DEFAULT_LINES.items():
            self.execute_show_command.return_value = f"ip router ospf 99\n  {line}\n!\n"
            # as gathered, and with only the values that differ from the defaults
            without_defaults = {
                k: v for k, v in originate_default.items() if defaults.get(k) != v
            } or {"metric": 1}
            for written in (originate_default, without_defaults):
                for state in ("merged", "replaced", "overridden"):
                    with self.subTest(line=line, written=written, state=state):
                        set_module_args(
                            {
                                "config": self._process(originate_default=written),
                                "state": state,
                            },
                        )
                        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_originate_default_rendered(self) -> None:
        """Rendered sends originate-default without a route-map (#168)."""
        written = {
            "always": (
                {"always": True},
                "originate-default always metric 1 metric-type 2",
            ),
            "metric": ({"metric": 5}, "originate-default metric 5 metric-type 2"),
            "route_map": (
                {"route_map": "rm1"},
                "originate-default metric 1 metric-type 2 route-map rm1",
            ),
        }
        for name, (originate_default, line) in written.items():
            with self.subTest(written=name):
                set_module_args(
                    {
                        "config": self._process(originate_default=originate_default),
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["rendered"] == ["ip router ospf 99", line]

    def test_ix_ospfv2_originate_default_merged_keeps_options(self) -> None:
        """Merged keeps the options of originate-default that want does not give (#168)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              originate-default route-map rm1
            !
            """)
        set_module_args(
            {
                "config": self._process(originate_default={"always": True}),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 99",
                "originate-default always metric 1 metric-type 2 route-map rm1",
            ],
        )

    def test_ix_ospfv2_replaced_removes_originate_default(self) -> None:
        """Replaced removes an originate-default that IX shows without metric (#168)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              router-id 10.94.0.2
              originate-default always route-map rm1
            !
            """)
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._process(router_id="10.94.0.2"), "state": state},
                )
                self.execute_module(
                    changed=True,
                    commands=[
                        "ip router ospf 99",
                        "no originate-default always metric 1 metric-type 2 route-map rm1",
                    ],
                )

    def test_ix_ospfv2_distance_parsed(self) -> None:
        """Parsed reads distance in any order, with the values IX omits as 110 (#168)."""
        lines = {
            # IX2215 10.11.18 shows these
            "distance intra-area 100": {"intra_area": 100},
            "distance intra-area 100 nssa-external 160": {
                "intra_area": 100,
                "nssa_external": 160,
            },
            "distance external 150 inter-area 120 intra-area 100 nssa-external 160": {
                "external": 150,
                "inter_area": 120,
                "intra_area": 100,
                "nssa_external": 160,
            },
            # the order ix_ospfv3 shows
            "distance nssa-external 160 intra-area 100 inter-area 120 external 150": {
                "external": 150,
                "inter_area": 120,
                "intra_area": 100,
                "nssa_external": 160,
            },
        }
        for line, values in lines.items():
            distance = {
                "external": 110,
                "inter_area": 110,
                "intra_area": 110,
                "nssa_external": 110,
                **values,
            }
            with self.subTest(line=line):
                set_module_args(
                    {
                        "running_config": f"ip router ospf 1\n  {line}\n!\n",
                        "state": "parsed",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["parsed"]["processes"][0]["distance"] == distance

                self.execute_show_command.return_value = (
                    f"ip router ospf 99\n  {line}\n!\n"
                )
                for state in ("merged", "replaced"):
                    with self.subTest(line=line, state=state):
                        set_module_args(
                            {
                                "config": self._process(distance=values),
                                "state": state,
                            },
                        )
                        self.execute_module(changed=False, commands=[])

    # as IX2215 10.11.18 shows an NSSA without options and one with an option
    NSSA_CONFIG = dedent("""\
        ip router ospf 99
          area 2
          area 3
          area 2 nssa
          area 3 nssa translate
        !
        """)

    def test_ix_ospfv2_nssa_gathered(self) -> None:
        """Gathered reads an NSSA without options as nssa.set (#168)."""
        self.execute_show_command.return_value = self.NSSA_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["areas"] == [
            {"area_id": "2", "nssa": {"set": True}},
            {"area_id": "3", "nssa": {"set": True, "translate": True}},
        ]

    def test_ix_ospfv2_nssa_idempotent(self) -> None:
        """Giving the NSSA settings of the device changes nothing (#168)."""
        self.execute_show_command.return_value = self.NSSA_CONFIG
        written = {
            "as gathered": ({"set": True}, {"set": True, "translate": True}),
            "other forms": (
                {"set": True, "no_summary": False},
                {"translate": True, "no_summary": False},
            ),
            # main sent "area 2 nssa" on every run for this form
            "false option only": ({"translate": False}, {"translate": True}),
        }
        for name, (nssa2, nssa3) in written.items():
            areas = [
                {"area_id": "2", "nssa": nssa2},
                {"area_id": "3", "nssa": nssa3},
            ]
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(written=name, state=state):
                    set_module_args(
                        {"config": self._process(areas=areas), "state": state},
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_replaced(self) -> None:
        """Replaced removes an NSSA without options and drops options (#168).

        "area N nssa" replaces all the options of the NSSA, and "no area N
        nssa" removes the NSSA whatever options follow (IX2215 10.11.18).
        """
        self.execute_show_command.return_value = self.NSSA_CONFIG
        areas = [{"area_id": "2"}, {"area_id": "3", "nssa": {"set": True}}]
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._process(areas=areas), "state": state},
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=["ip router ospf 99", "no area 2 nssa", "area 3 nssa"],
                )

    def test_ix_ospfv2_nssa_set_merged(self) -> None:
        """Merged with nssa.set makes an area an NSSA without options (#168)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 2
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    areas=[{"area_id": "2", "nssa": {"set": True}}],
                ),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["ip router ospf 99", "area 2 nssa"],
        )

    def test_ix_ospfv2_nssa_set_false(self) -> None:
        """nssa.set false removes the NSSA, also in merged (#168, as #173 expects for stub)."""
        self.execute_show_command.return_value = self.NSSA_CONFIG
        areas = [
            {"area_id": "2", "nssa": {"set": False}},
            # the options of the device are merged in, but set false wins
            {"area_id": "3", "nssa": {"set": False, "no_summary": False}},
        ]
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._process(areas=areas), "state": state},
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "ip router ospf 99",
                        "no area 2 nssa",
                        "no area 3 nssa translate",
                    ],
                )

    def test_ix_ospfv2_nssa_set_false_not_nssa(self) -> None:
        """nssa.set false on an area that is not an NSSA sends nothing (#168)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 2
            !
            """)
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(
                            areas=[{"area_id": "2", "nssa": {"set": False}}],
                        ),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_set_false_with_option_fails(self) -> None:
        """nssa.set false with another nssa option fails before sending (#168)."""
        self.execute_show_command.return_value = self.NSSA_CONFIG
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(
                            areas=[
                                {
                                    "area_id": "2",
                                    "nssa": {
                                        "set": False,
                                        "translate": True,
                                        "default_metric": 5,
                                    },
                                },
                            ],
                        ),
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "process 99 area 2: nssa.set false cannot be given with "
                    "default_metric, translate"
                )

    NSSA_RANGES_CONFIG = dedent("""\
        ip router ospf 1
          area 1
          nssa-range 192.168.1.0/24 tag 100
          nssa-range 192.168.2.0/24 not-advertise
        !
        """)

    def test_ix_ospfv2_nssa_ranges_parsed(self) -> None:
        """Parsed reads the NSSA ranges."""
        set_module_args({"running_config": self.NSSA_RANGES_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"]["processes"][0]["nssa_ranges"] == [
            {"range": "192.168.1.0/24", "tag": "100"},
            {"range": "192.168.2.0/24", "not_advertise": True},
        ]

    def test_ix_ospfv2_nssa_ranges_gathered(self) -> None:
        """Gathered reads the NSSA ranges of the device."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["nssa_ranges"] == [
            {"range": "192.168.1.0/24", "tag": "100"},
            {"range": "192.168.2.0/24", "not_advertise": True},
        ]

    def test_ix_ospfv2_nssa_ranges_merged(self) -> None:
        """Merged adds an NSSA range."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 1,
                            "nssa_ranges": [{"range": "10.0.0.0/8", "tag": "200"}],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["ip router ospf 1", "nssa-range 10.0.0.0/8 tag 200"],
        )

    def test_ix_ospfv2_nssa_ranges_merged_idempotent(self) -> None:
        """Merged with the current NSSA ranges changes nothing."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 1,
                            "nssa_ranges": [
                                {"range": "192.168.1.0/24", "tag": "100"},
                                {"range": "192.168.2.0/24", "not_advertise": True},
                            ],
                            "areas": [{"area_id": "1"}],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_ranges_replaced(self) -> None:
        """Replaced removes the NSSA ranges that are not given."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 1,
                            "nssa_ranges": [{"range": "192.168.1.0/24", "tag": "300"}],
                            "areas": [{"area_id": "1"}],
                        },
                    ],
                },
                "state": "replaced",
            },
        )
        # IX rejects re-registering an existing prefix, so the old entry
        # must be removed before the new one is added (order is checked).
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 1",
                "no nssa-range 192.168.1.0/24 tag 100",
                "nssa-range 192.168.1.0/24 tag 300",
                "no nssa-range 192.168.2.0/24 not-advertise",
            ],
        )

    def test_ix_ospfv2_nssa_ranges_merged_change_tag(self) -> None:
        """Merged changes the tag of an NSSA range."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args(
            {
                "config": {
                    "processes": [
                        {
                            "process_id": 1,
                            "nssa_ranges": [{"range": "192.168.1.0/24", "tag": "300"}],
                        },
                    ],
                },
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 1",
                "no nssa-range 192.168.1.0/24 tag 100",
                "nssa-range 192.168.1.0/24 tag 300",
            ],
        )

    def test_ix_ospfv2_nssa_ranges_deleted(self) -> None:
        """Deleted removes the NSSA ranges with the process."""
        self.execute_show_command.return_value = self.NSSA_RANGES_CONFIG
        set_module_args({"state": "deleted"})
        self.execute_module(changed=True, commands=["no ip router ospf 1"])

    NSSA_RANGES_99 = dedent("""\
        ip router ospf 99
          nssa-range 10.97.0.0/16
          nssa-range 10.98.0.0/16 not-advertise tag 5
        !
        """)

    def test_ix_ospfv2_nssa_ranges_defaults_idempotent(self) -> None:
        """not_advertise false and tag 0 match a range that IX shows without them (#175)."""
        self.execute_show_command.return_value = self.NSSA_RANGES_99
        variants = (
            {"not_advertise": False},
            {"tag": "0"},
            {"not_advertise": False, "tag": "0"},
        )
        for state in ("merged", "replaced", "overridden"):
            for defaults in variants:
                with self.subTest(state=state, defaults=defaults):
                    ranges = [
                        {"range": "10.97.0.0/16", **defaults},
                        {"range": "10.98.0.0/16", "not_advertise": True, "tag": "5"},
                    ]
                    set_module_args(
                        {
                            "config": self._process(nssa_ranges=ranges),
                            "state": state,
                        },
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_ranges_defaults_not_sent(self) -> None:
        """A new range with not_advertise false and tag 0 is sent without them (#175)."""
        self.execute_show_command.return_value = ""
        ranges = [{"range": "10.97.0.0/16", "not_advertise": False, "tag": "0"}]
        set_module_args(
            {"config": self._process(nssa_ranges=ranges), "state": "merged"},
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=["ip router ospf 99", "nssa-range 10.97.0.0/16"],
        )

    def test_ix_ospfv2_nssa_ranges_change_options(self) -> None:
        """A range is removed and added again when its options change (#175)."""
        self.execute_show_command.return_value = self.NSSA_RANGES_99
        cases = (
            ("merged", {"tag": "7"}, "nssa-range 10.98.0.0/16 not-advertise tag 7"),
            ("merged", {"not_advertise": False}, "nssa-range 10.98.0.0/16 tag 5"),
            ("merged", {"tag": "0"}, "nssa-range 10.98.0.0/16 not-advertise"),
            (
                "merged",
                {"not_advertise": False, "tag": "0"},
                "nssa-range 10.98.0.0/16",
            ),
            ("replaced", {"tag": "7"}, "nssa-range 10.98.0.0/16 tag 7"),
            (
                "replaced",
                {"not_advertise": False, "tag": "0"},
                "nssa-range 10.98.0.0/16",
            ),
            ("overridden", {"tag": "0"}, "nssa-range 10.98.0.0/16"),
        )
        for state, options, added in cases:
            with self.subTest(state=state, options=options):
                ranges = [
                    {"range": "10.97.0.0/16"},
                    {"range": "10.98.0.0/16", **options},
                ]
                set_module_args(
                    {"config": self._process(nssa_ranges=ranges), "state": state},
                )
                # IX rejects registering a prefix again, so the old range is
                # removed first (order is checked).
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "ip router ospf 99",
                        "no nssa-range 10.98.0.0/16 not-advertise tag 5",
                        added,
                    ],
                )

    def test_ix_ospfv2_nssa_ranges_defaults_deleted(self) -> None:
        """Deleted removes the process when the ranges are given with the defaults."""
        self.execute_show_command.return_value = self.NSSA_RANGES_99
        ranges = [{"range": "10.97.0.0/16", "not_advertise": False, "tag": "0"}]
        set_module_args(
            {"config": self._process(nssa_ranges=ranges), "state": "deleted"},
        )
        self.execute_module(changed=True, commands=["no ip router ospf 99"])

    def _process(self, **options: object) -> dict:
        """Return a config with process 99 and the given options."""
        return {"processes": [{"process_id": 99, **options}]}

    def test_ix_ospfv2_replaced_keeps_area_of_network(self) -> None:
        """Replaced keeps the area line that IX adds for a network (#138)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 0
              network 10.99.0.0/24 area 0
            !
            """)
        network = [{"address": "10.99.0.0/24", "area": "0"}]
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._process(network=network), "state": state},
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_replaced_area_of_network_loses_options(self) -> None:
        """Replaced removes the options of an area in use, but not the area (#138)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 default-cost 5
              area 1 stub
              network 10.99.0.0/24 area 1
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    network=[{"address": "10.99.0.0/24", "area": "1"}],
                ),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 99",
                "no area 1 stub",
                "no area 1 default-cost 5",
            ],
        )

    def test_ix_ospfv2_merged_network_area_change(self) -> None:
        """Merged removes a network before adding it to another area (#139)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 0
              network 10.99.0.0/24 area 0
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    network=[{"address": "10.99.0.0/24", "area": "1"}],
                ),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 99",
                "no network 10.99.0.0/24 area 0",
                "network 10.99.0.0/24 area 1",
            ],
        )

    RANGES_CONFIG = dedent("""\
        ip router ospf 99
          area 1
          area 1 range 10.98.0.0/16 advertise
          area 1 range 10.97.0.0/16 not-advertise
        !
        """)

    def test_ix_ospfv2_passive_interface_name_case_fails(self) -> None:
        """A passive interface whose type is not written as IX shows it is rejected (#125).

        Replaced and overridden would otherwise remove passive-interface
        BRI0.0, which IX shows for bri0.0.
        """
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              passive-interface BRI0.0
            !
            """)
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(passive_interfaces=["bri0.0"]),
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "process 99 passive_interfaces: bri0.0 has the type bri, which IX "
                    "shows as BRI; write BRI0.0"
                )

    # A virtual-link with MD5 authentication. The authentication keeps the
    # tests clear of the auth_type default "null" (#170).
    MD5_VIRTUAL_LINK_CONFIG = dedent("""\
        ip router ospf 99
          area 3
          area 0
          area 3 virtual-link 10.94.0.5 hello-interval 20 authentication message-digest message-digest-key 1 k2md5
          network 10.94.3.0/24 area 3
        !
        """)

    def _md5_virtual_link_process(self, **virtual_link: object) -> dict:
        """Return process 99 with the network of area 3, one virtual-link and area 0."""
        return self._process(
            network=[{"address": "10.94.3.0/24", "area": "3"}],
            areas=[
                {
                    "area_id": "3",
                    "virtual_links": [
                        {
                            "address": "10.94.0.5",
                            "authentication": {
                                "auth_type": "message-digest",
                                "message_digest_key_id": 1,
                                "message_digest_password": "k2md5",
                            },
                            **virtual_link,
                        },
                    ],
                },
                # the backbone area that IX adds for the virtual-link, given
                # so that "no area 0" (#170) stays out of these tests
                {"area_id": "0"},
            ],
        )

    def test_ix_ospfv2_virtual_link_changed_without_removal(self) -> None:
        """Replaced and overridden send only the new virtual-link line (#195).

        The line replaces all the options of the virtual-link, so "no area
        3 virtual-link" first would only tear the link down.
        """
        self.execute_show_command.return_value = self.MD5_VIRTUAL_LINK_CONFIG
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._md5_virtual_link_process(hello_interval=30),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "ip router ospf 99",
                        (
                            "area 3 virtual-link 10.94.0.5 dead-interval 40 hello-interval 30"
                            " retransmit-interval 5 transmit-delay 1 authentication"
                            " message-digest message-digest-key 1 k2md5"
                        ),
                    ],
                )

    def test_ix_ospfv2_virtual_link_unchanged(self) -> None:
        """Replaced and overridden send nothing for an unchanged virtual-link."""
        self.execute_show_command.return_value = self.MD5_VIRTUAL_LINK_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._md5_virtual_link_process(hello_interval=20),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_replaced_removes_other_virtual_link(self) -> None:
        """Replaced still removes a virtual-link that is not in config."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 3
              area 0
              area 3 virtual-link 10.94.0.5 hello-interval 20 authentication message-digest message-digest-key 1 k2md5
              area 3 virtual-link 10.94.0.6 authentication message-digest message-digest-key 1 k2md5
              network 10.94.3.0/24 area 3
            !
            """)
        set_module_args(
            {
                "config": self._md5_virtual_link_process(hello_interval=20),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 99",
                (
                    "no area 3 virtual-link 10.94.0.6 dead-interval 40 hello-interval 10"
                    " retransmit-interval 5 transmit-delay 1 authentication"
                    " message-digest message-digest-key 1 k2md5"
                ),
            ],
        )

    def test_ix_ospfv2_ranges_parsed(self) -> None:
        """Parsed reads the ranges that IX shows with advertise (#140)."""
        set_module_args({"running_config": self.RANGES_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"]["processes"][0]["areas"] == [
            {
                "area_id": "1",
                "ranges": [
                    {"address": "10.98.0.0/16", "advertise": True},
                    {"address": "10.97.0.0/16", "advertise": False},
                ],
            },
        ]

    def test_ix_ospfv2_ranges_idempotent(self) -> None:
        """Giving the ranges of the device changes nothing (#140)."""
        self.execute_show_command.return_value = self.RANGES_CONFIG
        areas = [
            {
                "area_id": "1",
                "ranges": [
                    {"address": "10.98.0.0/16", "advertise": True},
                    {"address": "10.97.0.0/16", "advertise": False},
                ],
            },
        ]
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_replaced_removes_range(self) -> None:
        """Replaced removes a range with the area ID in the command (#140)."""
        self.execute_show_command.return_value = self.RANGES_CONFIG
        set_module_args(
            {
                "config": self._process(
                    areas=[
                        {
                            "area_id": "1",
                            "ranges": [{"address": "10.98.0.0/16"}],
                        },
                    ],
                ),
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 99",
                "no area 1 range 10.97.0.0/16 not-advertise",
            ],
        )

    def test_ix_ospfv2_replaced_removes_area(self) -> None:
        """Replaced removes the ranges of an area and then only the area."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 default-cost 5
              area 1 range 10.98.0.0/16 advertise
              area 1 stub
            !
            """)
        set_module_args({"config": self._process(), "state": "replaced"})
        # "no area 1" removes the stub and default-cost settings, and IX
        # rejects removing them afterwards; it keeps the range, though.
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "ip router ospf 99",
                "no area 1 range 10.98.0.0/16 advertise",
                "no area 1",
            ],
        )

    # as IX2215 10.11.18 shows a virtual-link through area 3: IX adds the
    # backbone area by itself
    VIRTUAL_LINK_CONFIG = dedent("""\
        ip router ospf 99
          router-id 10.94.0.2
          area 3
          area 0
          area 3 virtual-link 10.94.0.5
          network 10.94.3.0/24 area 3
        !
        """)

    def _virtual_link_process(self, **virtual_link: object) -> dict:
        return self._process(
            router_id="10.94.0.2",
            network=[{"address": "10.94.3.0/24", "area": "3"}],
            areas=[
                {
                    "area_id": "3",
                    "virtual_links": [{"address": "10.94.0.5", **virtual_link}],
                },
            ],
        )

    def test_ix_ospfv2_virtual_link_gathered(self) -> None:
        """Gathered returns a virtual-link without authentication as none (#170)."""
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["areas"] == [
            {
                "area_id": "3",
                "virtual_links": [
                    {
                        "address": "10.94.0.5",
                        "dead_interval": 40,
                        "hello_interval": 10,
                        "retransmit_interval": 5,
                        "transmit_delay": 1,
                    },
                ],
            },
            {"area_id": "0"},
        ]

    def test_ix_ospfv2_virtual_link_idempotent(self) -> None:
        """Giving the virtual-link of the device changes nothing (#170).

        main removed and added the virtual-link again, and sent "no area 0"
        for the backbone area that IX adds for it.
        """
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._virtual_link_process(), "state": state},
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_virtual_link_gathered_round_trip(self) -> None:
        """Feeding gathered back to replaced and overridden sends nothing (#170)."""
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG
        set_module_args({"state": "gathered"})
        gathered = self.execute_module(changed=False)["gathered"]
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": gathered, "state": state})
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_virtual_link_backbone_given_dotted(self) -> None:
        """The backbone shown as "area 0.0.0.0" is kept for a virtual-link too (#170)."""
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG.replace(
            "area 0\n",
            "area 0.0.0.0\n",
        )
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._virtual_link_process(), "state": state},
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_auth_type_null_is_not_a_choice(self) -> None:
        """auth_type null is no longer a choice (#170)."""
        set_module_args(
            {
                "config": self._virtual_link_process(
                    authentication={"auth_type": "null"},
                ),
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "auth_type" in result["msg"]
        assert "null" in result["msg"]

    # the authentication of a virtual-link as IX2215 10.11.18 shows it, the
    # last two without a key
    VIRTUAL_LINK_AUTH = (
        "authentication authentication-key pw1",
        "authentication message-digest message-digest-key 3 md5pw",
        "authentication",
        "authentication message-digest",
    )

    VIRTUAL_LINK_COMMAND = (
        "area 3 virtual-link 10.94.0.5 dead-interval 40 hello-interval 10"
        " retransmit-interval 5 transmit-delay 1"
    )

    def _virtual_link_auth_config(self, auth: str) -> str:
        line = "area 3 virtual-link 10.94.0.5"
        return self.VIRTUAL_LINK_CONFIG.replace(line, f"{line} {auth}")

    def test_ix_ospfv2_virtual_link_auth_gathered(self) -> None:
        """Gathered returns the authentication of the device without set (#170)."""
        self.execute_show_command.return_value = self._virtual_link_auth_config(
            "authentication authentication-key pw1",
        )
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        areas = result["gathered"]["processes"][0]["areas"]
        assert areas[0]["virtual_links"][0]["authentication"] == {
            "auth_type": "text",
            "text_password": "pw1",
        }

    def test_ix_ospfv2_virtual_link_auth_set_false(self) -> None:
        """authentication.set false sends the virtual-link without it, also in merged (#170)."""
        for auth in self.VIRTUAL_LINK_AUTH:
            self.execute_show_command.return_value = self._virtual_link_auth_config(
                auth,
            )
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(auth=auth, state=state):
                    set_module_args(
                        {
                            "config": self._virtual_link_process(
                                authentication={"set": False},
                            ),
                            "state": state,
                        },
                    )
                    # replaced and overridden do not remove the virtual-link
                    # before the new line either (#195)
                    self.execute_module(
                        changed=True,
                        sort=False,
                        commands=["ip router ospf 99", self.VIRTUAL_LINK_COMMAND],
                    )

    def test_ix_ospfv2_virtual_link_auth_set_false_without_auth(self) -> None:
        """authentication.set false sends nothing when the device has none (#170)."""
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._virtual_link_process(
                            authentication={"set": False},
                        ),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_virtual_link_auth_set_true(self) -> None:
        """authentication.set true with auth_type is the same as without set (#170)."""
        config = self._virtual_link_process(
            authentication={"set": True, "auth_type": "text", "text_password": "pw1"},
        )
        auth = "authentication authentication-key pw1"
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self.execute_show_command.return_value = self._virtual_link_auth_config(
                    auth,
                )
                set_module_args({"config": config, "state": state})
                self.execute_module(changed=False, commands=[])
        self.execute_show_command.return_value = self.VIRTUAL_LINK_CONFIG
        set_module_args({"config": config, "state": "merged"})
        self.execute_module(
            changed=True,
            sort=False,
            commands=["ip router ospf 99", f"{self.VIRTUAL_LINK_COMMAND} {auth}"],
        )

    def test_ix_ospfv2_virtual_link_auth_set_rendered(self) -> None:
        """Rendered gives no authentication for authentication.set false (#170)."""
        set_module_args(
            {
                "config": self._virtual_link_process(authentication={"set": False}),
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"][-1] == self.VIRTUAL_LINK_COMMAND

    def test_ix_ospfv2_virtual_link_auth_set_fails(self) -> None:
        """Set that does not fit the other options fails before sending (#170)."""
        self.execute_show_command.return_value = self._virtual_link_auth_config(
            "authentication authentication-key pw1",
        )
        text = {"auth_type": "text", "text_password": "pw1"}
        digest = {"message_digest_key_id": 3, "message_digest_password": "md5pw"}
        cases = [
            (
                {"set": False, **text},
                "set false cannot be given with auth_type, text_password",
            ),
            (
                {"set": False, "auth_type": "message-digest", **digest},
                f"set false cannot be given with auth_type, {', '.join(digest)}",
            ),
            (
                {"set": False, "text_password": "pw1"},
                "set false cannot be given with text_password",
            ),
            (
                {"set": False, **digest},
                f"set false cannot be given with {', '.join(digest)}",
            ),
            ({"set": True}, "set true needs auth_type"),
            ({"set": True, "text_password": "pw1"}, "set true needs auth_type"),
        ]
        for authentication, message in cases:
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(authentication=authentication, state=state):
                    set_module_args(
                        {
                            "config": self._virtual_link_process(
                                authentication=authentication,
                            ),
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "process 99 area 3 virtual-link 10.94.0.5: "
                        f"authentication.{message}"
                    )

    def test_ix_ospfv2_replaced_removes_virtual_link_first(self) -> None:
        """Replaced removes the virtual-links before "no area 0" (#170).

        IX rejects "no area 0" while a virtual-link exists. The order must
        not depend on the order in which the device shows the areas.
        """
        configs = {
            "backbone after": self.VIRTUAL_LINK_CONFIG,
            "backbone first": dedent("""\
                ip router ospf 99
                  router-id 10.94.0.2
                  area 0
                  area 3
                  area 3 virtual-link 10.94.0.5
                  network 10.94.3.0/24 area 3
                !
                """),
        }
        wants = {
            # the virtual-link is removed, the transit area stays for the network
            "network only": (
                self._process(
                    router_id="10.94.0.2",
                    network=[{"address": "10.94.3.0/24", "area": "3"}],
                ),
                [
                    "ip router ospf 99",
                    (
                        "no area 3 virtual-link 10.94.0.5 dead-interval 40"
                        " hello-interval 10 retransmit-interval 5 transmit-delay 1"
                    ),
                    "no area 0",
                ],
            ),
            # the transit area goes too
            "router-id only": (
                self._process(router_id="10.94.0.2"),
                [
                    "ip router ospf 99",
                    "no network 10.94.3.0/24 area 3",
                    (
                        "no area 3 virtual-link 10.94.0.5 dead-interval 40"
                        " hello-interval 10 retransmit-interval 5 transmit-delay 1"
                    ),
                    "no area 3",
                    "no area 0",
                ],
            ),
        }
        for config_name, config in configs.items():
            self.execute_show_command.return_value = config
            for want_name, (want, commands) in wants.items():
                for state in ("replaced", "overridden"):
                    with self.subTest(config=config_name, want=want_name, state=state):
                        set_module_args({"config": want, "state": state})
                        self.execute_module(
                            changed=True,
                            sort=False,
                            commands=commands,
                        )

    def test_ix_ospfv2_stub_gathered(self) -> None:
        """Gathered reads a stub area without no_summary false (#141)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 stub
              area 2
              area 2 stub no-summary
            !
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["areas"] == [
            {"area_id": "1", "stub": {"set": True}},
            {"area_id": "2", "stub": {"set": True, "no_summary": True}},
        ]

    def test_ix_ospfv2_stub_idempotent(self) -> None:
        """Giving the stub settings of the device changes nothing (#141)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 stub
              area 2
              area 2 stub no-summary
            !
            """)
        written = {
            "set only": ({"set": True}, {"set": True, "no_summary": True}),
            "no_summary false": (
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
                        {"config": self._process(areas=areas), "state": state},
                    )
                    self.execute_module(changed=False, commands=[])

    STUB_CONFIG = dedent("""\
        ip router ospf 99
          area 1
          area 1 stub
          area 2
          area 2 stub no-summary
        !
        """)

    def test_ix_ospfv2_stub_set_false(self) -> None:
        """A stub area with stub set false gets "no area N stub" (#173)."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        areas = [
            {"area_id": "1", "stub": {"set": False}},
            {"area_id": "2", "stub": {"set": False, "no_summary": False}},
        ]
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=["ip router ospf 99", "no area 1 stub", "no area 2 stub"],
                )

    def test_ix_ospfv2_stub_false_normal_area(self) -> None:
        """A normal area with stub set false or only no_summary false is kept (#173)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
            !
            """)
        for stub in ({"set": False}, {"no_summary": False}):
            areas = [{"area_id": "1", "stub": stub}]
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(stub=stub, state=state):
                    set_module_args(
                        {"config": self._process(areas=areas), "state": state},
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_stub_set_false_default_cost(self) -> None:
        """Stub set false removes the stub setting with the default cost (#173).

        "no area 1 stub" also removes the default cost, so merged sends only
        that, and does not fail for the default cost of the device.
        """
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 stub
              area 1 default-cost 5
            !
            """)
        areas = [{"area_id": "1", "stub": {"set": False}}]
        expected = {
            "merged": ["ip router ospf 99", "no area 1 stub"],
            "replaced": [
                "ip router ospf 99",
                "no area 1 stub",
                "no area 1 default-cost 5",
            ],
        }
        for state, commands in expected.items():
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                self.execute_module(changed=True, sort=False, commands=commands)
        areas = [{"area_id": "1", "stub": {"set": False}, "default_cost": 5}]
        for state in expected:
            with self.subTest(state=state, default_cost=5):
                set_module_args({"config": self._process(areas=areas), "state": state})
                result = self.execute_module(failed=True)
                assert "process 99 area 1: default_cost" in result["msg"]

    def test_ix_ospfv2_stub_no_summary_false_only(self) -> None:
        """Stub with only no_summary false is the same as no stub (#173)."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        areas = [
            {"area_id": "1", "stub": {"no_summary": False}},
            {"area_id": "2", "stub": {"no_summary": False}},
        ]
        expected = {
            "merged": [],
            "replaced": ["ip router ospf 99", "no area 1 stub", "no area 2 stub"],
            "overridden": ["ip router ospf 99", "no area 1 stub", "no area 2 stub"],
        }
        for state, commands in expected.items():
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                self.execute_module(
                    changed=bool(commands),
                    sort=False,
                    commands=commands,
                )

    def test_ix_ospfv2_stub_removes_no_summary(self) -> None:
        """Replaced removes no-summary with "area N stub"; merged keeps it."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        for stub in ({"set": True}, {"set": True, "no_summary": False}):
            areas = [
                {"area_id": "1", "stub": {"set": True}},
                {"area_id": "2", "stub": stub},
            ]
            expected = {
                "merged": [],
                "replaced": ["ip router ospf 99", "area 2 stub"],
            }
            for state, commands in expected.items():
                with self.subTest(stub=stub, state=state):
                    set_module_args(
                        {"config": self._process(areas=areas), "state": state},
                    )
                    self.execute_module(changed=bool(commands), commands=commands)

    def test_ix_ospfv2_stub_set_false_no_summary_true_fails(self) -> None:
        """Stub set false with no_summary true fails before sending (#173)."""
        self.execute_show_command.return_value = self.STUB_CONFIG
        areas = [{"area_id": "2", "stub": {"set": False, "no_summary": True}}]
        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "process 99 area 2: stub.no_summary true makes the area a stub "
                    "area, so it cannot be used with stub.set false"
                )

    def test_ix_ospfv2_default_cost_needs_stub(self) -> None:
        """default_cost of a normal area or an NSSA fails before sending (#142)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
            !
            """)
        areas = {
            "normal area": ({"area_id": "1", "default_cost": 5}, "normal area"),
            "stub set false": (
                {"area_id": "1", "default_cost": 5, "stub": {"set": False}},
                "normal area",
            ),
            "nssa": (
                {"area_id": "1", "default_cost": 5, "nssa": {"translate": True}},
                "use nssa.default_metric",
            ),
        }
        for name, (area, reason) in areas.items():
            for state in ("merged", "replaced", "overridden", "rendered"):
                with self.subTest(area=name, state=state):
                    set_module_args(
                        {"config": self._process(areas=[area]), "state": state},
                    )
                    result = self.execute_module(failed=True)
                    assert "process 99 area 1: default_cost" in result["msg"]
                    assert reason in result["msg"]

    def test_ix_ospfv2_default_cost_merged_on_stub_area(self) -> None:
        """Merged sets default_cost of an area that is a stub on the device (#142)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 stub
            !
            """)
        set_module_args(
            {
                "config": self._process(areas=[{"area_id": "1", "default_cost": 5}]),
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["ip router ospf 99", "area 1 default-cost 5"],
        )

    def test_ix_ospfv2_default_cost_merged_nssa_set_false(self) -> None:
        """Merged checks default_cost on the area after nssa.set false removes the NSSA.

        The area is an NSSA on the device, and want makes it a normal area,
        so the reason is the one for a normal area (#142, #168, #173).
        """
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 1 nssa
            !
            """)
        set_module_args(
            {
                "config": self._process(
                    areas=[
                        {"area_id": "1", "default_cost": 5, "nssa": {"set": False}},
                    ],
                ),
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "process 99 area 1: default_cost" in result["msg"]
        assert "normal area" in result["msg"]

    def test_ix_ospfv2_deleted_ignores_default_cost(self) -> None:
        """Deleted does not check default_cost; it removes the process."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
            !
            """)
        set_module_args(
            {
                "config": self._process(areas=[{"area_id": "1", "default_cost": 5}]),
                "state": "deleted",
            },
        )
        self.execute_module(changed=True, commands=["no ip router ospf 99"])

    def test_ix_ospfv2_route_map_literal_like(self) -> None:
        """Names that Python reads as values are read as written (#150).

        IX2215 (10.11.17) shows "distribute-list route-map 1e3" and
        "originate-default metric 5 route-map 0x10" as they are given.
        """
        for name in LITERAL_LIKE_NAMES:
            with self.subTest(name=name):
                config = dedent(f"""\
                    ip router ospf 1
                      distribute-list route-map {name}
                      originate-default metric 5 route-map {name}
                    !
                    """)
                process = {
                    "process_id": 1,
                    "distribute_list": {"type": "route-map", "name": name},
                    "originate_default": {"metric": 5, "route_map": name},
                }
                set_module_args({"running_config": config, "state": "parsed"})
                result = self.execute_module(changed=False)
                parsed = result["parsed"]["processes"][0]
                assert parsed["distribute_list"] == process["distribute_list"]
                assert parsed["originate_default"]["route_map"] == name

                self.execute_show_command.return_value = config
                set_module_args(
                    {"config": {"processes": [process]}, "state": "merged"},
                )
                self.execute_module(changed=False, commands=[])

    COMPATIBLE_CONFIG = dedent("""\
        ip router ospf 99
          compatible rfc1583
        !
        """)

    def test_ix_ospfv2_compatible_false_removes(self) -> None:
        """rfc1583 false removes compatible rfc1583 from the device (#172)."""
        self.execute_show_command.return_value = self.COMPATIBLE_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(compatible={"rfc1583": False}),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=["ip router ospf 99", "no compatible rfc1583"],
                )

    def test_ix_ospfv2_compatible_false_idempotent(self) -> None:
        """rfc1583 false sends nothing when the device has no compatible line (#172)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              router-id 10.99.0.1
            !
            """)
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(
                            router_id="10.99.0.1",
                            compatible={"rfc1583": False},
                        ),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_compatible_true(self) -> None:
        """rfc1583 true sets compatible rfc1583 and keeps it (#172)."""
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state, device="without"):
                self.execute_show_command.return_value = dedent("""\
                    ip router ospf 99
                    !
                    """)
                set_module_args(
                    {
                        "config": self._process(compatible={"rfc1583": True}),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=["ip router ospf 99", "compatible rfc1583"],
                )
            with self.subTest(state=state, device="with"):
                self.execute_show_command.return_value = self.COMPATIBLE_CONFIG
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_compatible_rendered(self) -> None:
        """Rendered gives compatible rfc1583 for true and no line for false (#172)."""
        expected = {
            True: ["ip router ospf 99", "compatible rfc1583"],
            False: ["ip router ospf 99"],
        }
        for rfc1583, commands in expected.items():
            with self.subTest(rfc1583=rfc1583):
                set_module_args(
                    {
                        "config": self._process(compatible={"rfc1583": rfc1583}),
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["rendered"] == commands

    def test_ix_ospfv2_compatible_removed_without_option(self) -> None:
        """Replaced and deleted without compatible still remove the line (#172)."""
        self.execute_show_command.return_value = self.COMPATIBLE_CONFIG
        expected = {
            "replaced": ["ip router ospf 99", "no compatible rfc1583"],
            "deleted": ["no ip router ospf 99"],
        }
        for state, commands in expected.items():
            with self.subTest(state=state):
                set_module_args({"config": self._process(), "state": state})
                self.execute_module(changed=True, sort=False, commands=commands)

    # IX2215 (10.11.17) shows a process with all of DEFAULTS like this: it
    # does not show "area 1 default-cost 1", "default-metric 1" or a distance
    # line whose four distances are 110 (#174).
    DEFAULTS_CONFIG = dedent("""\
        ip router ospf 99
          area 1
          area 1 stub
        !
        """)
    DEFAULTS: ClassVar[dict] = {
        "areas": [{"area_id": "1", "stub": {"set": True}, "default_cost": 1}],
        "default_metric": 1,
        "distance": {
            "external": 110,
            "inter_area": 110,
            "intra_area": 110,
            "nssa_external": 110,
        },
    }

    def test_ix_ospfv2_defaults_rendered(self) -> None:
        """Values equal to the defaults that IX does not show are not rendered (#174)."""
        set_module_args({"config": self._process(**self.DEFAULTS), "state": "rendered"})
        result = self.execute_module(changed=False)
        assert result["rendered"] == ["ip router ospf 99", "area 1", "area 1 stub"]

    def test_ix_ospfv2_defaults_idempotent(self) -> None:
        """Values equal to the defaults that IX does not show change nothing (#174)."""
        self.execute_show_command.return_value = self.DEFAULTS_CONFIG
        distance_omitted = {**self.DEFAULTS, "distance": {}}
        for name, options in (
            ("all given", self.DEFAULTS),
            ("distance given as an empty dict", distance_omitted),
        ):
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(written=name, state=state):
                    set_module_args(
                        {"config": self._process(**options), "state": state},
                    )
                    self.execute_module(changed=False, commands=[])

    NOT_DEFAULTS_CONFIG = dedent("""\
        ip router ospf 99
          area 1
          area 1 default-cost 5
          area 1 stub
          default-metric 5
          distance external 150
        !
        """)

    def test_ix_ospfv2_defaults_merged_keeps_device_values(self) -> None:
        """Merged treats the defaults as not specified and keeps the device values (#174)."""
        self.execute_show_command.return_value = self.NOT_DEFAULTS_CONFIG
        set_module_args({"config": self._process(**self.DEFAULTS), "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_defaults_replaced_removes_device_values(self) -> None:
        """Replaced with the defaults removes the values that are not the defaults (#174)."""
        self.execute_show_command.return_value = self.NOT_DEFAULTS_CONFIG
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {"config": self._process(**self.DEFAULTS), "state": state},
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "ip router ospf 99",
                        "no default-metric 5",
                        (
                            "no distance external 150 inter-area 110 intra-area 110 "
                            "nssa-external 110"
                        ),
                        "no area 1 default-cost 5",
                    ],
                )

    def test_ix_ospfv2_distance_not_all_default_is_sent(self) -> None:
        """A distance with one value that is not 110 is still compared and sent (#174).

        IX shows only that value, and the facts fill the others with 110.
        """
        self.execute_show_command.return_value = self.DEFAULTS_CONFIG
        distance = {"external": 110, "inter_area": 120}
        set_module_args(
            {"config": self._process(distance=distance), "state": "merged"},
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 99",
                "distance external 110 inter-area 120 intra-area 110 nssa-external 110",
            ],
        )
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              distance inter-area 120
            !
            """)
        set_module_args(
            {"config": self._process(distance=distance), "state": "merged"},
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_default_cost_1_needs_stub(self) -> None:
        """default_cost 1 of a normal area still fails, as other values do (#142, #174)."""
        self.execute_show_command.return_value = self.DEFAULTS_CONFIG
        areas = [{"area_id": "2", "default_cost": 1}]
        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "process 99 area 2: default_cost can be used only for a stub "
                    "area (IX does not keep it for a normal area)"
                )

    # IX2215 (10.11.17) shows "area N nssa" without default-metric 1,
    # default-metric-type 2 and stability-interval 40, with or without
    # translate (#174)
    NSSA_DEFAULTS: ClassVar[dict] = {
        "default_metric": 1,
        "default_metric_type": 2,
        "stability_interval": 40,
    }

    def _nssa_default_areas(self) -> list:
        """Return areas 2 and 3 as NSSAs with the defaults, area 3 with translate."""
        return [
            {"area_id": "2", "nssa": dict(self.NSSA_DEFAULTS)},
            {"area_id": "3", "nssa": {"translate": True, **self.NSSA_DEFAULTS}},
        ]

    def test_ix_ospfv2_nssa_defaults_rendered(self) -> None:
        """The nssa defaults that IX does not show are not rendered (#174)."""
        set_module_args(
            {
                "config": self._process(areas=self._nssa_default_areas()),
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip router ospf 99",
            "area 2",
            "area 2 nssa",
            "area 3",
            "area 3 nssa translate",
        ]

    def test_ix_ospfv2_nssa_defaults_idempotent(self) -> None:
        """The nssa defaults alone keep the area an NSSA and change nothing (#174).

        main sent "area 2 nssa default-metric 1 ..." on every run.
        """
        self.execute_show_command.return_value = self.NSSA_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(areas=self._nssa_default_areas()),
                        "state": state,
                    },
                )
                self.execute_module(changed=False, commands=[])

    NSSA_NOT_DEFAULTS_CONFIG = dedent("""\
        ip router ospf 99
          area 2
          area 3
          area 2 nssa default-metric 5 default-metric-type 1
          area 3 nssa stability-interval 100 translate
        !
        """)

    def test_ix_ospfv2_nssa_defaults_merged_keeps_device_values(self) -> None:
        """Merged treats the nssa defaults as not specified (#174)."""
        self.execute_show_command.return_value = self.NSSA_NOT_DEFAULTS_CONFIG
        set_module_args(
            {
                "config": self._process(areas=self._nssa_default_areas()),
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_defaults_replaced_removes_device_values(self) -> None:
        """Replaced with the nssa defaults sends the NSSA without them (#174).

        "area N nssa [options]" replaces all the options of the NSSA, so this
        sets the defaults back (IX2215 10.11.17).
        """
        self.execute_show_command.return_value = self.NSSA_NOT_DEFAULTS_CONFIG
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": self._process(areas=self._nssa_default_areas()),
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    sort=False,
                    commands=[
                        "ip router ospf 99",
                        "area 2 nssa",
                        "area 3 nssa translate",
                    ],
                )

    def test_ix_ospfv2_nssa_not_default_is_sent(self) -> None:
        """An nssa value that is not the default is still sent, without the defaults (#174)."""
        self.execute_show_command.return_value = self.NSSA_CONFIG
        areas = [
            {"area_id": "2", "nssa": {**self.NSSA_DEFAULTS, "default_metric": 5}},
            {"area_id": "3", "nssa": {"set": True, "translate": True}},
        ]
        set_module_args({"config": self._process(areas=areas), "state": "merged"})
        self.execute_module(
            changed=True,
            commands=["ip router ospf 99", "area 2 nssa default-metric 5"],
        )
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 2
              area 3
              area 2 nssa default-metric 5
              area 3 nssa translate
            !
            """)
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                set_module_args({"config": self._process(areas=areas), "state": state})
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_nssa_set_false_with_default_fails(self) -> None:
        """nssa.set false with a default value still fails, as other values do (#174)."""
        areas = [{"area_id": "2", "nssa": {"set": False, "default_metric": 1}}]
        set_module_args({"config": self._process(areas=areas), "state": "merged"})
        result = self.execute_module(failed=True)
        assert "nssa.set false cannot be given with default_metric" in result["msg"]

    def _virtual_link(self, **options: object) -> dict:
        """Return a config with virtual-link 10.255.0.9 in area 1 of process 99."""
        link = {"address": "10.255.0.9", **options}
        return self._process(areas=[{"area_id": "1", "virtual_links": [link]}])

    def test_ix_ospfv2_virtual_link_auth_mismatch_fails(self) -> None:
        """Authentication values that do not fit auth_type fail before sending (#176).

        main dropped the whole virtual-link line without an error when a value
        that auth_type needs was missing, and dropped a value of another
        auth_type, such as a text_password without auth_type.
        """
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
            !
            """)
        where = "process 99 area 1 virtual-link 10.255.0.9: authentication"
        context = (
            " found in config -> processes -> areas -> virtual_links -> authentication"
        )
        cases = {
            # checked by the argument spec
            "text without password": (
                {"auth_type": "text"},
                "auth_type is text but all of the following are missing: text_password"
                + context,
            ),
            "message-digest without values": (
                {"auth_type": "message-digest"},
                "auth_type is message-digest but all of the following are missing: "
                "message_digest_key_id, message_digest_password" + context,
            ),
            "message-digest without password": (
                {"auth_type": "message-digest", "message_digest_key_id": 3},
                "auth_type is message-digest but all of the following are missing: "
                "message_digest_password" + context,
            ),
            "message-digest without key id": (
                {"auth_type": "message-digest", "message_digest_password": "md5pw"},
                "auth_type is message-digest but all of the following are missing: "
                "message_digest_key_id" + context,
            ),
            "text with message-digest values": (
                {
                    "auth_type": "text",
                    "message_digest_key_id": 3,
                    "message_digest_password": "md5pw",
                },
                "auth_type is text but all of the following are missing: text_password"
                + context,
            ),
            "message-digest with text password": (
                {"auth_type": "message-digest", "text_password": "pw1"},
                "auth_type is message-digest but all of the following are missing: "
                "message_digest_key_id, message_digest_password" + context,
            ),
            "text with a message-digest value": (
                {
                    "auth_type": "text",
                    "text_password": "pw1",
                    "message_digest_key_id": 3,
                },
                "parameters are mutually exclusive: text_password|message_digest_key_id"
                + context,
            ),
            "message-digest with text password and its values": (
                {
                    "auth_type": "message-digest",
                    "text_password": "pw1",
                    "message_digest_key_id": 3,
                    "message_digest_password": "md5pw",
                },
                "parameters are mutually exclusive: "
                "text_password|message_digest_key_id, "
                "text_password|message_digest_password" + context,
            ),
            "set true and text without password": (
                {"set": True, "auth_type": "text"},
                "auth_type is text but all of the following are missing: text_password"
                + context,
            ),
            # checked by the module: required_if looks only at a given auth_type
            "text password without auth_type": (
                {"text_password": "pw1"},
                (
                    f"{where} text_password can be used only with auth_type text "
                    "(auth_type is not given)"
                ),
            ),
            "message-digest values without auth_type": (
                {"message_digest_key_id": 3, "message_digest_password": "md5pw"},
                (
                    f"{where} message_digest_key_id and message_digest_password can be "
                    "used only with auth_type message-digest (auth_type is not given)"
                ),
            ),
            "message-digest key id without auth_type": (
                {"message_digest_key_id": 3},
                (
                    f"{where} message_digest_key_id can be used only with auth_type "
                    "message-digest (auth_type is not given)"
                ),
            ),
            # checked by the module: required_if counts a null or empty value
            "text password null": (
                {"auth_type": "text", "text_password": None},
                f"{where} with auth_type text needs text_password",
            ),
            "text password empty": (
                {"auth_type": "text", "text_password": ""},
                f"{where} with auth_type text needs text_password",
            ),
            "set true and text password null": (
                {"set": True, "auth_type": "text", "text_password": None},
                f"{where} with auth_type text needs text_password",
            ),
            "message-digest password null": (
                {
                    "auth_type": "message-digest",
                    "message_digest_key_id": 3,
                    "message_digest_password": None,
                },
                f"{where} with auth_type message-digest needs message_digest_password",
            ),
        }
        for name, (authentication, msg) in cases.items():
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(case=name, state=state):
                    set_module_args(
                        {
                            "config": self._virtual_link(authentication=authentication),
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == msg
                    assert "commands" not in result

    def test_ix_ospfv2_virtual_link_auth_rendered(self) -> None:
        """The authentication values that fit together render as before (#176)."""
        line = (
            "area 1 virtual-link 10.255.0.9 dead-interval 40 hello-interval 10 "
            "retransmit-interval 5 transmit-delay 1"
        )
        cases = {
            "text": (
                {"auth_type": "text", "text_password": "pw1"},
                f"{line} authentication authentication-key pw1",
            ),
            "message-digest": (
                {
                    "auth_type": "message-digest",
                    "message_digest_key_id": 3,
                    "message_digest_password": "md5pw",
                },
                f"{line} authentication message-digest message-digest-key 3 md5pw",
            ),
            "set true": (
                {"set": True, "auth_type": "text", "text_password": "pw1"},
                f"{line} authentication authentication-key pw1",
            ),
        }
        for name, (authentication, command) in cases.items():
            with self.subTest(case=name):
                set_module_args(
                    {
                        "config": self._virtual_link(authentication=authentication),
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["rendered"] == ["ip router ospf 99", "area 1", command]
        with self.subTest(case="no authentication"):
            set_module_args({"config": self._virtual_link(), "state": "rendered"})
            result = self.execute_module(changed=False)
            assert result["rendered"] == ["ip router ospf 99", "area 1", line]

    def test_ix_ospfv2_virtual_link_auth_merged_idempotent(self) -> None:
        """Merged with the authentication of the device sends nothing (#176)."""
        cases = {
            "text": (
                {"auth_type": "text", "text_password": "pw1"},
                "authentication authentication-key pw1",
            ),
            "message-digest": (
                {
                    "auth_type": "message-digest",
                    "message_digest_key_id": 3,
                    "message_digest_password": "md5pw",
                },
                "authentication message-digest message-digest-key 3 md5pw",
            ),
        }
        for name, (authentication, shown) in cases.items():
            with self.subTest(case=name):
                self.execute_show_command.return_value = dedent(f"""\
                    ip router ospf 99
                      area 1
                      area 0
                      area 1 virtual-link 10.255.0.9 {shown}
                    !
                    """)
                set_module_args(
                    {
                        "config": self._virtual_link(authentication=authentication),
                        "state": "merged",
                    },
                )
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_virtual_link_auth_without_key_on_device(self) -> None:
        """A virtual-link that IX has with authentication and no key is still read (#176).

        IX takes "authentication" and "authentication message-digest" without
        a key. The module does not send them, but the facts must not fail on
        them, and merged must still work for other settings.
        """
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
              area 0
              area 1 virtual-link 10.255.0.9 authentication
              area 1 virtual-link 10.255.0.10 authentication message-digest
            !
            """)
        intervals = {
            "dead_interval": 40,
            "hello_interval": 10,
            "retransmit_interval": 5,
            "transmit_delay": 1,
        }
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["areas"] == [
            {
                "area_id": "1",
                "virtual_links": [
                    {
                        "address": "10.255.0.9",
                        "authentication": {"auth_type": "text"},
                        **intervals,
                    },
                    {
                        "address": "10.255.0.10",
                        "authentication": {"auth_type": "message-digest"},
                        **intervals,
                    },
                ],
            },
            {"area_id": "0"},
        ]

        set_module_args(
            {"config": self._process(router_id="10.0.0.1"), "state": "merged"},
        )
        self.execute_module(
            changed=True,
            commands=["ip router ospf 99", "router-id 10.0.0.1"],
        )

    # As shown by IX2215 10.11.18, which lowercases route-map names and leaves
    # out the defaults (metric 1, metric-type 2, tag 0).
    REDISTRIBUTE_CONFIG = dedent("""\
        ip router ospf 1
          redistribute connected route-map rm1
          redistribute static
          redistribute bgp 65001 metric 7 metric-type 1 route-map r3 tag 4294967295
          redistribute rip metric 3
        !
        """)

    REDISTRIBUTE_FACTS: ClassVar[list] = [
        {"connected": {"route_map": "rm1"}},
        {"static": {"set": True}},
        {
            "bgp": {
                "as_number": 65001,
                "metric": 7,
                "metric_type": 1,
                "route_map": "r3",
                "tag": 4294967295,
            },
        },
        {"rip": {"metric": 3}},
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

    def test_ix_ospfv2_redistribute_parsed(self) -> None:
        """Parsed reads each redistribute line, with set for a line without options."""
        set_module_args(
            {"running_config": self.REDISTRIBUTE_CONFIG, "state": "parsed"},
        )
        result = self.execute_module(changed=False)
        assert result["parsed"]["processes"][0]["redistribute"] == (
            self.REDISTRIBUTE_FACTS
        )

    def test_ix_ospfv2_redistribute_gathered(self) -> None:
        """Gathered reads the redistribute lines of the device."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["redistribute"] == (
            self.REDISTRIBUTE_FACTS
        )

    def test_ix_ospfv2_redistribute_gathered_idempotent(self) -> None:
        """Merged and replaced with the gathered entries change nothing."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for state in ("merged", "replaced", "overridden"):
            self._set_redistribute(self.REDISTRIBUTE_FACTS, state)
            self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_merged(self) -> None:
        """Merged sends a changed line whole, keeping its other options."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute(
            [
                {"connected": {"metric": 10}},
                {"bgp": {"as_number": 65001, "tag": 5}},
            ],
            "merged",
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 1",
                "redistribute connected metric 10 route-map rm1",
                "redistribute bgp 65001 metric 7 metric-type 1 route-map r3 tag 5",
            ],
            sort=False,
        )

    def test_ix_ospfv2_redistribute_merged_bgp_new_as(self) -> None:
        """Merged with another AS number of bgp replaces the line without its old options."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute([{"bgp": {"as_number": 65002, "metric": 9}}], "merged")
        self.execute_module(
            changed=True,
            commands=["ip router ospf 1", "redistribute bgp 65002 metric 9"],
            sort=False,
        )

    def test_ix_ospfv2_redistribute_merged_set_keeps_options(self) -> None:
        """Merged with set: true on a protocol with options changes nothing."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute([{"rip": {"set": True}}], "merged")
        self.execute_module(changed=False, commands=[])

    # IX2215 (10.11.18) shows none of these in a redistribute line
    REDISTRIBUTE_DEFAULTS: ClassVar[dict] = {"metric": 1, "metric_type": 2, "tag": 0}

    def _redistribute_defaults(self) -> list:
        """Return a redistribute entry with only the defaults for each kind of line."""
        return [
            {"connected": dict(self.REDISTRIBUTE_DEFAULTS)},
            {"static": {"set": True, **self.REDISTRIBUTE_DEFAULTS}},
            {"bgp": {"as_number": 65001, **self.REDISTRIBUTE_DEFAULTS}},
        ]

    REDISTRIBUTE_DEFAULTS_CONFIG = dedent("""\
        ip router ospf 1
          redistribute connected
          redistribute static
          redistribute bgp 65001
        !
        """)

    def test_ix_ospfv2_redistribute_defaults_rendered(self) -> None:
        """The redistribute defaults that IX does not show are not rendered."""
        self._set_redistribute(self._redistribute_defaults(), "rendered")
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip router ospf 1",
            "redistribute connected",
            "redistribute static",
            "redistribute bgp 65001",
        ]

    def test_ix_ospfv2_redistribute_defaults_idempotent(self) -> None:
        """The redistribute defaults change nothing on lines without options."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_DEFAULTS_CONFIG
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self._set_redistribute(self._redistribute_defaults(), state)
                self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_defaults_create_line(self) -> None:
        """An entry with only the defaults still adds the line of its protocol."""
        self.execute_show_command.return_value = "ip router ospf 1\n!\n"
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self._set_redistribute(self._redistribute_defaults(), state)
                self.execute_module(
                    changed=True,
                    commands=[
                        "ip router ospf 1",
                        "redistribute connected",
                        "redistribute static",
                        "redistribute bgp 65001",
                    ],
                    sort=False,
                )

    REDISTRIBUTE_NOT_DEFAULTS_CONFIG = dedent("""\
        ip router ospf 1
          redistribute connected metric 5 route-map rm1
          redistribute static metric 5 metric-type 1 tag 7
          redistribute bgp 65001 metric-type 1
        !
        """)

    def test_ix_ospfv2_redistribute_defaults_merged_keeps_device_values(self) -> None:
        """Merged treats the redistribute defaults as not specified."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_NOT_DEFAULTS_CONFIG
        self._set_redistribute(self._redistribute_defaults(), "merged")
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_defaults_merged_with_other_value(self) -> None:
        """Merged changes only the value that is not the default."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_NOT_DEFAULTS_CONFIG
        self._set_redistribute(
            [{"static": {"metric": 10, "metric_type": 2, "tag": 0}}],
            "merged",
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 1",
                "redistribute static metric 10 metric-type 1 tag 7",
            ],
            sort=False,
        )

    def test_ix_ospfv2_redistribute_defaults_replaced_removes_device_values(
        self,
    ) -> None:
        """Replaced with the redistribute defaults sends the lines without options."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_NOT_DEFAULTS_CONFIG
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                self._set_redistribute(self._redistribute_defaults(), state)
                self.execute_module(
                    changed=True,
                    commands=[
                        "ip router ospf 1",
                        "redistribute connected",
                        "redistribute static",
                        "redistribute bgp 65001",
                    ],
                    sort=False,
                )

    def test_ix_ospfv2_redistribute_replaced(self) -> None:
        """Replaced sends the wanted lines whole and removes the other protocols."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute(
            [
                {"static": {"set": True, "metric": 20}},
                {"bgp": {"as_number": 65001}},
            ],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 1",
                "redistribute static metric 20",
                "redistribute bgp 65001",
                "no redistribute connected",
                "no redistribute rip",
            ],
            sort=False,
        )

    def test_ix_ospfv2_redistribute_overridden(self) -> None:
        """Overridden removes the protocols that are not wanted, with the AS number of bgp."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute([{"static": {"set": True}}], "overridden")
        self.execute_module(
            changed=True,
            commands=[
                "ip router ospf 1",
                "no redistribute connected",
                "no redistribute bgp 65001",
                "no redistribute rip",
            ],
            sort=False,
        )

    def test_ix_ospfv2_redistribute_replaced_without_key(self) -> None:
        """Replaced without redistribute removes the redistribution, which was not read before."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for state in ("replaced", "overridden"):
            set_module_args(
                {"config": {"processes": [{"process_id": 1}]}, "state": state},
            )
            self.execute_module(
                changed=True,
                commands=[
                    "ip router ospf 1",
                    "no redistribute connected",
                    "no redistribute static",
                    "no redistribute bgp 65001",
                    "no redistribute rip",
                ],
                sort=False,
            )

    def test_ix_ospfv2_redistribute_deleted(self) -> None:
        """Deleted removes the redistribution with the process."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        set_module_args(
            {"config": {"processes": [{"process_id": 1}]}, "state": "deleted"},
        )
        self.execute_module(changed=True, commands=["no ip router ospf 1"])

    def test_ix_ospfv2_redistribute_rendered(self) -> None:
        """Rendered writes the options that are not the defaults."""
        self._set_redistribute(
            [
                {"static": {"set": True}},
                {"connected": {"metric": 1, "tag": 5}},
                {"bgp": {"as_number": 65000, "route_map": "rm1"}},
            ],
            "rendered",
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "ip router ospf 1",
            "redistribute static",
            "redistribute connected tag 5",
            "redistribute bgp 65000 route-map rm1",
        ]

    def test_ix_ospfv2_redistribute_numeric_route_map(self) -> None:
        """A route-map name of digits, which IX takes, is read and compared as a string."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 1
              redistribute static route-map 10
            !
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"]["processes"][0]["redistribute"] == [
            {"static": {"route_map": "10"}},
        ]
        for route_map in ("10", 10):
            self._set_redistribute([{"static": {"route_map": route_map}}], "merged")
            self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_set_false(self) -> None:
        """A protocol with set false loses its line, with or without options, also in merged."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        redistribute = [
            {"connected": {"set": False}},
            {"static": {"set": False}},
            *self.REDISTRIBUTE_FACTS[2:],
        ]
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                self._set_redistribute(redistribute, state)
                self.execute_module(
                    changed=True,
                    commands=[
                        "ip router ospf 1",
                        "no redistribute connected",
                        "no redistribute static",
                    ],
                    sort=False,
                )

    def test_ix_ospfv2_redistribute_set_false_without_line(self) -> None:
        """A protocol with set false sends nothing if the device does not have its line."""
        configs = {
            "another protocol": (
                "ip router ospf 1\n  redistribute rip metric 3\n!\n",
                [{"static": {"set": False}}, {"rip": {"metric": 3}}],
            ),
            "no redistribute": (
                "ip router ospf 1\n  router-id 192.0.2.1\n!\n",
                [{"static": {"set": False}}],
            ),
        }
        for name, (config, redistribute) in configs.items():
            self.execute_show_command.return_value = config
            process = {"process_id": 1, "redistribute": redistribute}
            if "router-id" in config:
                process["router_id"] = "192.0.2.1"
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(config=name, state=state):
                    set_module_args(
                        {"config": {"processes": [process]}, "state": state},
                    )
                    self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_set_false_rendered(self) -> None:
        """Rendered writes no line for a protocol with set false."""
        self._set_redistribute(
            [{"static": {"set": False}}, {"rip": {"metric": 3}}],
            "rendered",
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == ["ip router ospf 1", "redistribute rip metric 3"]

    def test_ix_ospfv2_redistribute_set_false_with_option_fails(self) -> None:
        """A set false with another option, a default included, fails in every state."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for options, others in (
            ({"route_map": "rm1", "metric": 5}, "metric, route_map"),
            ({"tag": 0}, "tag"),
        ):
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(options=options, state=state):
                    self._set_redistribute(
                        [{"static": {"set": False, **options}}],
                        state,
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "process 1: set false of redistribute static cannot be "
                        f"given with {others}"
                    )

    def test_ix_ospfv2_redistribute_rejects(self) -> None:
        """Entries that IX cannot hold as given fail the module in every state that takes config."""
        cases = [
            ([{"connected": {"route_map": "RM1"}}], "uppercase"),
            ([{"connected": {"route_map": "rm1 "}}], "starts or ends with a space"),
            ([{"static": {"route_map": " rm1"}}], "starts or ends with a space"),
            ([{"static": {"set": True}, "rip": {"set": True}}], "takes one protocol"),
            ([{"static": {}}], "set: true"),
            ([{"static": {"set": True}}, {"static": {"metric": 5}}], "more than once"),
            ([{"bgp": {"metric": 5}}], "as_number"),
            ([{"static": {"metric_type": 3}}], "metric_type"),
            ([{"ospf": {"process_id": 2}}], "ospf"),
        ]
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        for redistribute, message in cases:
            for state in ("merged", "replaced", "overridden", "rendered"):
                self._set_redistribute(redistribute, state)
                result = self.execute_module(failed=True)
                assert message in result["msg"], (redistribute, state, result)
