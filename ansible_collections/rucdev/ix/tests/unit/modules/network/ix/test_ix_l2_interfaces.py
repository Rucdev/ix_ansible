#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_l2_interfaces module."""

from textwrap import dedent
from unittest.mock import patch

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.rucdev.ix.plugins.modules import ix_l2_interfaces
from ansible_collections.rucdev.ix.tests.unit.modules.utils import set_module_args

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

        # ansible.netcommon 8.8.0 and later emit the warnings with module.warn()
        # instead of returning them in the result.
        self.mock_warn = patch.object(AnsibleModule, "warn", autospec=True)
        self.warn = self.mock_warn.start()

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()
        self.mock_warn.stop()

    def warnings(self, result: dict) -> list[str]:
        """Return the warnings in the result and those emitted with module.warn()."""
        return result.get("warnings", []) + [
            call.args[1] for call in self.warn.call_args_list
        ]

    # merged

    def test_merged_new_subinterface(self) -> None:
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
        result = self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet2.3",
                "encapsulation dot1q 30 tpid 8100",
                "bridge-group 1",
            ],
            sort=False,
        )
        assert len(self.warnings(result)) == 1
        assert "restart" in self.warnings(result)[0]

    def test_merged_changes_vlan_and_moves_bridge_group(self) -> None:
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

    def test_merged_keeps_unspecified_settings(self) -> None:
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
        result = self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.2", "bridge-group 3"],
            sort=False,
        )
        assert self.warnings(result) == []

    def test_merged_idempotent(self) -> None:
        """Merged sends nothing when the device already matches, whatever the TPID notation."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet2.0", "bridge_group": {"group": 1}},
                    # tpid omitted == 8100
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

    def test_merged_tpid_change(self) -> None:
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

    # replaced

    def test_replaced_removes_bridge_group_and_keeps_dot1q(self) -> None:
        """Replaced removes the bridge group but keeps the tag and warns."""
        set_module_args({"config": [{"name": "GigaEthernet2.1"}], "state": "replaced"})
        result = self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.1", "no bridge-group 1"],
            sort=False,
        )
        assert len(self.warnings(result)) == 1
        assert "GigaEthernet2.1" in self.warnings(result)[0]
        assert "no encapsulation dot1q" in self.warnings(result)[0]

    def test_replaced_idempotent(self) -> None:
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

    def test_overridden(self) -> None:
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

    def test_overridden_idempotent(self) -> None:
        """Overridden sends nothing when the device already matches."""
        set_module_args({"config": GATHERED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    # deleted

    def test_deleted_one(self) -> None:
        """Deleted removes the bridge group of the given interface."""
        set_module_args({"config": [{"name": "GigaEthernet2.0"}], "state": "deleted"})
        result = self.execute_module(
            changed=True,
            commands=["interface GigaEthernet2.0", "no bridge-group 1"],
            sort=False,
        )
        assert self.warnings(result) == []

    def test_deleted_all(self) -> None:
        """Deleted without config removes every bridge group and warns about the kept tags."""
        set_module_args({"state": "deleted"})
        result = self.execute_module(
            changed=True,
            commands=[
                "interface GigaEthernet2.0",
                "no bridge-group 1",
                "interface GigaEthernet2.1",
                "no bridge-group 1",
            ],
            sort=False,
        )
        assert "GigaEthernet2.1, GigaEthernet2.2" in self.warnings(result)[0]

    def test_deleted_idempotent(self) -> None:
        """Deleted sends nothing when only tags, which it keeps, are left."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet2.1
              encapsulation dot1q 10 tpid 8100
              no ip address
            """)
        set_module_args({"state": "deleted"})
        self.execute_module(changed=False, commands=[])

    # gathered / parsed / rendered

    def test_gathered(self) -> None:
        """Gathered returns the interfaces that carry L2 settings."""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == GATHERED

    def test_gathered_empty(self) -> None:
        """Gathered returns an empty list when no interface carries L2 settings."""
        self.execute_show_command.return_value = dedent("""\
            interface GigaEthernet0.0
              ip address 192.168.37.127/24
              no shutdown
            """)
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == []

    def test_parsed(self) -> None:
        """Parsed reads the L2 settings from running_config."""
        set_module_args({"running_config": RUNNING_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == GATHERED

    def test_parsed_vlan_group_interfaces(self) -> None:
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

    def test_rendered(self) -> None:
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
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet0.1",
            "encapsulation dot1q 100 tpid 88a8",
            "interface BVI0",
            "bridge-group 1",
        ]

    # validation

    def test_dot1q_on_base_interface_fails(self) -> None:
        """Dot1q on a .0 interface fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.0", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_dot1q_on_vlan_group_base_interface_fails(self) -> None:
        """Dot1q on the .0 interface of a vlan-group fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2:1.0", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_dot1q_without_sub_interface_number_fails(self) -> None:
        """Dot1q on a name without a sub-interface number fails."""
        set_module_args(
            {
                "config": [{"name": "BVI1", "dot1q": {"vlan_id": 10}}],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "sub-interface" in result["msg"]

    def test_vlan_id_out_of_range_fails(self) -> None:
        """A VLAN ID above 4095 fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.1", "dot1q": {"vlan_id": 4096}}],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)

    def test_tpid_out_of_range_fails(self) -> None:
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

    def test_tpid_not_hex_fails(self) -> None:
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

    def test_bridge_group_out_of_range_fails(self) -> None:
        """Bridge group 0 fails."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2.1", "bridge_group": {"group": 0}}],
                "state": "rendered",
            },
        )
        self.execute_module(failed=True)
