#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_l2_interfaces module."""

from __future__ import annotations

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_l2_interfaces
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule

# Format as shown by "show running-config interface" on IX2215 10.10.29
RUNNING_CONFIG = dedent("""\
    interface GigaEthernet0.0
      ip address 192.168.37.127/24
      no shutdown
    !
    interface GigaEthernet2.0
      no ip address
      bridge-group 1
      shutdown
    !
    interface GigaEthernet2.1
      encapsulation dot1q 10 tpid 8100
      auto-connect
      no ip address
      bridge-group 1
      shutdown
    !
    interface GigaEthernet2.2
      encapsulation dot1q 20 tpid 88a8
      auto-connect
      no ip address
      bridge-group 2 port-protected
      bridge-group 2 port-table-size 5
      shutdown
    !
    interface BRI0.0
      encapsulation ppp
      no auto-connect
      no ip address
      shutdown
    !
    interface Loopback0.0
      ip address 192.168.2.1/32
    """)

GATHERED = [
    {"name": "GigaEthernet2.0", "bridge_group": {"group": 1}},
    {
        "name": "GigaEthernet2.1",
        "dot1q": {"vlan_id": 10, "tpid": "8100"},
        "bridge_group": {"group": 1},
    },
    {"name": "GigaEthernet2.2", "dot1q": {"vlan_id": 20, "tpid": "88a8"}},
]


class TestIxL2InterfacesModule(TestIxModule):
    """Unit tests of the ix_l2_interfaces module."""

    module = ix_l2_interfaces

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
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.l2_interfaces.l2_interfaces."
            "L2InterfacesFacts.get_l2_interfaces_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()
        self.execute_show_command.return_value = RUNNING_CONFIG

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    # merged

    def test_ix_l2_interfaces_merged_new_subinterface(self) -> None:
        """Merged sets the tag and the bridge group of a new sub-interface and warns about a restart."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.3",
                        "dot1q": {"vlan_id": 30},
                        "bridge_group": {"group": 1},
                    },
                ],
                "state": "merged",
            },
        )
        result = self.execute_module_with_warnings(
            changed=True,
            commands=[
                "interface GigaEthernet2.3",
                "encapsulation dot1q 30 tpid 8100",
                "bridge-group 1",
            ],
            sort=False,
        )
        assert len(result["warnings"]) == 1
        assert "restart" in result["warnings"][0]

    def test_ix_l2_interfaces_merged_changes_vlan_and_moves_bridge_group(self) -> None:
        """Merged removes the old bridge group before adding the new one."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.1",
                        "dot1q": {"vlan_id": 11},
                        "bridge_group": {"group": 2},
                    },
                ],
                "state": "merged",
            },
        )
        # the old group must go first: IX rejects a second bridge-group
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet2.1",
                "encapsulation dot1q 11 tpid 8100",
                "no bridge-group 1",
                "bridge-group 2",
            ],
            sort=False,
        )

    def test_ix_l2_interfaces_merged_keeps_unspecified_settings(self) -> None:
        """Merged leaves the settings that are not given as they are.

        Only the generated commands are checked here. On a real IX this task fails
        with "% Multiple VLAN not supported", because the port-protected and
        port-table-size lines still tie GigaEthernet2.2 to group 2 (see notes).
        """
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.2", "bridge_group": {"group": 3}}],
                "state": "merged",
            },
        )
        result = self.execute_module_with_warnings(
            changed=True,
            commands=["interface GigaEthernet2.2", "bridge-group 3"],
            sort=False,
        )
        assert result["warnings"] == []

    def test_ix_l2_interfaces_merged_idempotent(self) -> None:
        """Merged sends nothing when the device already matches, whatever the TPID notation."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet2.0", "bridge_group": {"group": 1}},
                    # tpid omitted: the TPID of the device is kept
                    {"name": "GigaEthernet2.1", "dot1q": {"vlan_id": 10}},
                    {
                        "name": "GigaEthernet2.2",
                        "dot1q": {"vlan_id": 20, "tpid": "0x88A8"},
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_l2_interfaces_merged_tpid_change(self) -> None:
        """Merged resends encapsulation dot1q when only the TPID changes."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.1",
                        "dot1q": {"vlan_id": 10, "tpid": "88a8"},
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.1", "encapsulation dot1q 10 tpid 88a8"],
            sort=False,
        )

    def test_ix_l2_interfaces_merged_keeps_tpid(self) -> None:
        """Merged without tpid keeps the TPID of the device, 88a8 here."""
        for vlan_id, commands in (
            (20, []),
            (
                21,
                ["interface GigaEthernet2.2", "encapsulation dot1q 21 tpid 88a8"],
            ),
        ):
            with self.subTest(vlan_id=vlan_id):
                set_module_args(
                    {
                        "config": [
                            {"name": "GigaEthernet2.2", "dot1q": {"vlan_id": vlan_id}},
                        ],
                        "state": "merged",
                    },
                )
                self.execute_module(
                    changed=bool(commands),
                    commands=commands,
                    sort=False,
                )

    def test_ix_l2_interfaces_merged_tpid_back_to_default(self) -> None:
        """Merged sets the default TPID when it is given."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.2",
                        "dot1q": {"vlan_id": 20, "tpid": "8100"},
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.2", "encapsulation dot1q 20 tpid 8100"],
            sort=False,
        )

    # replaced

    def test_ix_l2_interfaces_replaced_without_tpid_sets_default(self) -> None:
        """Replaced and overridden without tpid set the default TPID."""
        for state in ("replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {"name": "GigaEthernet2.0", "bridge_group": {"group": 1}},
                            {
                                "name": "GigaEthernet2.1",
                                "dot1q": {"vlan_id": 10},
                                "bridge_group": {"group": 1},
                            },
                            {"name": "GigaEthernet2.2", "dot1q": {"vlan_id": 20}},
                        ],
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    commands=[
                        "interface GigaEthernet2.2",
                        "encapsulation dot1q 20 tpid 8100",
                    ],
                    sort=False,
                )

    def test_ix_l2_interfaces_replaced_removes_bridge_group_and_keeps_dot1q(
        self,
    ) -> None:
        """Replaced removes the bridge group but keeps the tag and warns."""
        set_module_args({"config": [{"name": "GigaEthernet2.1"}], "state": "replaced"})
        result = self.execute_module_with_warnings(
            changed=True,
            commands=["interface GigaEthernet2.1", "no bridge-group 1"],
            sort=False,
        )
        assert len(result["warnings"]) == 1
        assert "GigaEthernet2.1" in result["warnings"][0]
        assert "no encapsulation dot1q" in result["warnings"][0]

    def test_ix_l2_interfaces_replaced_idempotent(self) -> None:
        """Replaced sends nothing when the device already matches."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.1",
                        "dot1q": {"vlan_id": 10, "tpid": "8100"},
                        "bridge_group": {"group": 1},
                    },
                ],
                "state": "replaced",
            },
        )
        self.execute_module(changed=False, commands=[])

    # overridden

    def test_ix_l2_interfaces_overridden(self) -> None:
        """Overridden removes the bridge groups of the interfaces that are not given."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.1",
                        "dot1q": {"vlan_id": 10},
                        "bridge_group": {"group": 5},
                    },
                    {
                        "name": "GigaEthernet2.2",
                        "dot1q": {"vlan_id": 20, "tpid": "88a8"},
                    },
                ],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet2.0",
                "no bridge-group 1",
                "interface GigaEthernet2.1",
                "no bridge-group 1",
                "bridge-group 5",
            ],
            sort=False,
        )

    def test_ix_l2_interfaces_overridden_idempotent(self) -> None:
        """Overridden sends nothing when the device already matches."""
        set_module_args({"config": GATHERED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    # deleted

    def test_ix_l2_interfaces_deleted_one(self) -> None:
        """Deleted removes the bridge group of the given interface."""
        set_module_args({"config": [{"name": "GigaEthernet2.0"}], "state": "deleted"})
        result = self.execute_module_with_warnings(
            changed=True,
            commands=["interface GigaEthernet2.0", "no bridge-group 1"],
            sort=False,
        )
        assert result["warnings"] == []

    def test_ix_l2_interfaces_deleted_all(self) -> None:
        """Deleted without config removes every bridge group and warns about the kept tags."""
        set_module_args({"state": "deleted"})
        result = self.execute_module_with_warnings(
            changed=True,
            commands=[
                "interface GigaEthernet2.0",
                "no bridge-group 1",
                "interface GigaEthernet2.1",
                "no bridge-group 1",
            ],
            sort=False,
        )
        assert "GigaEthernet2.1, GigaEthernet2.2" in result["warnings"][0]

    def test_ix_l2_interfaces_deleted_idempotent(self) -> None:
        """Deleted sends nothing when only tags, which it keeps, are left."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet2.1
              encapsulation dot1q 10 tpid 8100
              no ip address
            """)
        set_module_args({"state": "deleted"})
        self.execute_module(changed=False, commands=[])

    # gathered / parsed / rendered

    def test_ix_l2_interfaces_gathered(self) -> None:
        """Gathered returns the interfaces that carry L2 settings."""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == GATHERED

    def test_ix_l2_interfaces_gathered_empty(self) -> None:
        """Gathered returns an empty list when no interface carries L2 settings."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
              ip address 192.168.37.127/24
              no shutdown
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == []

    def test_ix_l2_interfaces_parsed(self) -> None:
        """Parsed reads the L2 settings from running_config."""
        set_module_args({"running_config": RUNNING_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == GATHERED

    def test_ix_l2_interfaces_parsed_vlan_group_interfaces(self) -> None:
        """Parsed reads the interfaces of a vlan-group, such as GigaEthernet2:1.0."""
        running_config = dedent("""\
            interface GigaEthernet2:1.0
              no ip address
              bridge-group 1
              shutdown
            !
            interface GigaEthernet2:1.1
              encapsulation dot1q 10 tpid 8100
              auto-connect
              no ip address
              bridge-group 1
              shutdown
            """)
        set_module_args({"running_config": running_config, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {"name": "GigaEthernet2:1.0", "bridge_group": {"group": 1}},
            {
                "name": "GigaEthernet2:1.1",
                "dot1q": {"vlan_id": 10, "tpid": "8100"},
                "bridge_group": {"group": 1},
            },
        ]

    def test_ix_l2_interfaces_parsed_full_running_config(self) -> None:
        """Parsed reads only the L2 settings of the interfaces from a full running-config."""
        running_config = dedent("""\
            hostname router
            !
            bridge irb enable
            !
            device GigaEthernet2
              vlan-group 1 port 1 2
            !
            interface GigaEthernet2.0
              no ip address
              bridge-group 1
              shutdown
            !
            ip router ospf 1
              area 0
            !
            """)
        set_module_args({"running_config": running_config, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {"name": "GigaEthernet2.0", "bridge_group": {"group": 1}},
        ]

    def test_ix_l2_interfaces_tpid_like_a_number(self) -> None:
        """A TPID that also reads as a number, such as 5e10, stays the hex string IX shows (#150)."""
        for tpid in ("5e10", "9100", "88e8"):
            running_config = (
                "interface GigaEthernet2.1\n"
                f"  encapsulation dot1q 10 tpid {tpid}\n"
                "  no ip address\n"
                "  shutdown\n"
                "!\n"
            )
            config = [
                {"name": "GigaEthernet2.1", "dot1q": {"vlan_id": 10, "tpid": tpid}},
            ]
            with self.subTest(tpid=tpid, state="parsed"):
                set_module_args({"running_config": running_config, "state": "parsed"})
                result = self.execute_module(changed=False)
                assert result["parsed"] == config
            self.execute_show_command.return_value = running_config
            for state in ("merged", "replaced", "overridden"):
                with self.subTest(tpid=tpid, state=state):
                    set_module_args({"config": config, "state": state})
                    self.execute_module(changed=False, commands=[])

    def test_ix_l2_interfaces_rendered(self) -> None:
        """Rendered returns the commands with the TPID in lower case."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet0.1",
                        "dot1q": {"vlan_id": 100, "tpid": "88A8"},
                    },
                    {"name": "BVI0", "bridge_group": {"group": 1}},
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module_with_warnings(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet0.1",
            "encapsulation dot1q 100 tpid 88a8",
            "interface BVI0",
            "bridge-group 1",
        ]
        # nothing is sent, so no warning about a restart
        assert result["warnings"] == []

    def test_ix_l2_interfaces_rendered_without_tpid(self) -> None:
        """Rendered writes the default TPID when it is omitted."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet0.1", "dot1q": {"vlan_id": 100}}],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet0.1",
            "encapsulation dot1q 100 tpid 8100",
        ]

    # validation

    def test_ix_l2_interfaces_interface_name_case_fails(self) -> None:
        """A name whose type is not written as IX shows it is rejected in every state that takes config (#125)."""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {"name": "gigaethernet2.0", "bridge_group": {"group": 1}},
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "name: gigaethernet2.0 has the type gigaethernet, which IX "
                    "shows as GigaEthernet; write GigaEthernet2.0"
                )

    def test_ix_l2_interfaces_dot1q_on_base_interface_fails(self) -> None:
        """Dot1q on a .0 interface fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.0", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_ix_l2_interfaces_dot1q_on_vlan_group_base_interface_fails(self) -> None:
        """Dot1q on the .0 interface of a vlan-group fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2:1.0", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_ix_l2_interfaces_dot1q_without_sub_interface_number_fails(self) -> None:
        """Dot1q on a name without a sub-interface number fails."""
        set_module_args(
            {
                "config": [{"name": "BVI1", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_ix_l2_interfaces_vlan_id_out_of_range_fails(self) -> None:
        """A VLAN ID above 4095 fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.1", "dot1q": {"vlan_id": 4096}}],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)

    def test_ix_l2_interfaces_tpid_out_of_range_fails(self) -> None:
        """A TPID below 5dd fails."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.1",
                        "dot1q": {"vlan_id": 10, "tpid": "5dc"},
                    },
                ],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)

    def test_ix_l2_interfaces_tpid_not_hex_fails(self) -> None:
        """A TPID that is not hex fails."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet2.1", "dot1q": {"vlan_id": 10, "tpid": "zz"}},
                ],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)

    def test_ix_l2_interfaces_bridge_group_out_of_range_fails(self) -> None:
        """Bridge group 0 fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.1", "bridge_group": {"group": 0}}],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)
