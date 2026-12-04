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

    def test_ix_ospfv2_default_cost_needs_stub(self) -> None:
        """default_cost of a normal area or an NSSA fails before sending (#142)."""
        self.execute_show_command.return_value = dedent("""\
            ip router ospf 99
              area 1
            !
            """)
        areas = {
            "normal area": ({"area_id": "1", "default_cost": 5}, "normal area"),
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

    def test_ix_ospfv2_redistribute_merged_defaults_idempotent(self) -> None:
        """A value equal to the IX default is the same as not setting it."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute(
            [{"static": {"metric": 1, "metric_type": 2, "tag": 0}}],
            "merged",
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_ospfv2_redistribute_merged_back_to_default(self) -> None:
        """Merged with the default sends the line without the option."""
        self.execute_show_command.return_value = self.REDISTRIBUTE_CONFIG
        self._set_redistribute([{"rip": {"metric": 1}}], "merged")
        self.execute_module(
            changed=True,
            commands=["ip router ospf 1", "redistribute rip"],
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

    def test_ix_ospfv2_redistribute_rendered_keeps_defaults(self) -> None:
        """Rendered writes the options as given, the defaults included."""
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
            "redistribute connected metric 1 tag 5",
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

    def test_ix_ospfv2_redistribute_rejects(self) -> None:
        """Entries that IX cannot hold as given fail the module in every state that takes config."""
        cases = [
            ([{"connected": {"route_map": "RM1"}}], "uppercase"),
            ([{"connected": {"route_map": "rm1 "}}], "starts or ends with a space"),
            ([{"static": {"route_map": " rm1"}}], "starts or ends with a space"),
            ([{"static": {"set": False}}], "set: false"),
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
