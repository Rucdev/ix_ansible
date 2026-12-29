# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_interfaces module."""

from __future__ import annotations

import string

from textwrap import dedent
from typing import ClassVar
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
        """Parsed reads only the interface blocks of a full running-config.

        "ip mtu" is read by ix_l3_interfaces (#85).
        """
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

    def test_ix_interfaces_description_non_ascii_fails(self) -> None:
        """A description with a non-ASCII character is rejected in every state that takes config.

        IX clears the top bit of each byte, so the module would send it on every run (#179).
        """
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for description in ("日本語", "uplink 東京", "café", "a\u00a0b"):
                with self.subTest(state=state, description=description):
                    set_module_args(
                        {
                            "config": [
                                {"name": "GigaEthernet2.0", "enabled": False},
                                {
                                    "name": "GigaEthernet1.0",
                                    "description": description,
                                },
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        "description of GigaEthernet1.0 has a non-ASCII character, "
                        "which IX does not store as written; use only ASCII characters"
                    )

    def test_ix_interfaces_description_ascii_symbols(self) -> None:
        """A description with ASCII symbols passes the check and is sent as written.

        The CRM does not allow " and ? in a command, so they are left out.
        """
        description = "Az09 " + "".join(
            char for char in string.punctuation if char not in '"?'
        )
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2.0",
                        "description": description,
                        "enabled": False,
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet2.0",
            f"description {description}",
            "shutdown",
        ]

    def test_ix_interfaces_interface_name_case_fails(self) -> None:
        """A name whose type is not written as IX shows it is rejected in every state that takes config.

        IX shows gigaethernet2.0 as GigaEthernet2.0, so the module would send
        the name on every run, and deleted would leave the interface as it is
        (#125).
        """
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [{"name": "gigaethernet2.0", "enabled": False}],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "name: gigaethernet2.0 has the type gigaethernet, which IX "
                    "shows as GigaEthernet; write GigaEthernet2.0"
                )

    def test_ix_interfaces_interface_name_types(self) -> None:
        """Each interface and device type passes as IX shows it and fails in another case."""
        names = (
            "BRI0.0",
            "BVI0",
            "Dialer0",
            "FastEthernet0/1.0",
            "GigaEthernet2:1.0",
            "Loopback0.0",
            "Null0.0",
            "Serial0/0:1.0",
            "Tunnel0.0",
            "USB0",
            "USB-Serial0.0",
        )
        for shown in names:
            with self.subTest(name=shown):
                set_module_args(
                    {
                        "config": [{"name": shown, "description": "x"}],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert f"interface {shown}" in result["rendered"]
            written = shown.lower() if shown != shown.lower() else shown.upper()
            for name in {written, shown.upper()} - {shown}:
                with self.subTest(name=name):
                    set_module_args(
                        {
                            "config": [{"name": name, "description": "x"}],
                            "state": "rendered",
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"].endswith(f"; write {shown}")

    def test_ix_interfaces_interface_name_other_types_pass(self) -> None:
        """A type that is not in the table, or a name without one, is left to IX."""
        for name in ("Vlan1", "lo0.0", "0.0"):
            with self.subTest(name=name):
                set_module_args(
                    {
                        "config": [{"name": name, "description": "x"}],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["rendered"] == [
                    f"interface {name}",
                    "description x",
                    "no shutdown",
                ]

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
                config = (
                    f"interface GigaEthernet2.0\n  description {description}\n"
                    "  no shutdown\n!\n"
                )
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

    # Every interface with an administrative state shows "shutdown" or "no
    # shutdown"; Loopback0.0 and Null0.0 show neither (IX2215 10.11.18).
    # GigaEthernet1.0 shows neither too, so that the tests check what the
    # running-config shows, not the interface name (#167).
    NO_STATE_LINE_CONFIG = dedent("""\
        interface GigaEthernet0.0
          ip address 192.168.1.1/24
          no shutdown
        !
        interface GigaEthernet1.0
          description no state line
          no ip address
        !
        interface GigaEthernet2.0
          description down
          no ip address
          shutdown
        !
        interface Loopback0.0
          description lo
          no ip address
        !
        interface Null0.0
          no ip address
        !
        """)

    def test_ix_interfaces_no_state_line_gathered(self) -> None:
        """Gathered leaves out enabled for an interface without a state line (#167)."""
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        for state in ("gathered", "parsed"):
            with self.subTest(state=state):
                args = {"state": state}
                if state == "parsed":
                    args["running_config"] = self.NO_STATE_LINE_CONFIG
                set_module_args(args)
                result = self.execute_module(changed=False)
                assert result[state] == [
                    {"name": "GigaEthernet0.0", "enabled": True},
                    {"name": "GigaEthernet1.0", "description": "no state line"},
                    {
                        "name": "GigaEthernet2.0",
                        "description": "down",
                        "enabled": False,
                    },
                    {"name": "Loopback0.0", "description": "lo"},
                    {"name": "Null0.0"},
                ]

    def test_ix_interfaces_no_state_line_deleted(self) -> None:
        """Deleted shuts down only an interface that shows no shutdown (#167)."""
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        set_module_args({"state": "deleted"})
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet0.0",
                "shutdown",
                "interface GigaEthernet1.0",
                "no description no state line",
                "interface GigaEthernet2.0",
                "no description down",
                "interface Loopback0.0",
                "no description lo",
            ],
        )

    def test_ix_interfaces_no_state_line_deleted_one(self) -> None:
        """Deleted of an interface without a state line sends no shutdown (#167)."""
        configs = {
            "with description": (
                self.NO_STATE_LINE_CONFIG,
                ["interface Loopback0.0", "no description lo"],
            ),
            "second run": (
                self.NO_STATE_LINE_CONFIG.replace("  description lo\n", ""),
                [],
            ),
        }
        for name, (config, commands) in configs.items():
            with self.subTest(run=name):
                self.get_data.return_value = config
                set_module_args(
                    {"config": [{"name": "Loopback0.0"}], "state": "deleted"},
                )
                self.execute_module(
                    changed=bool(commands),
                    sort=False,
                    commands=commands,
                )

    def test_ix_interfaces_no_state_line_overridden(self) -> None:
        """Overridden sends no shutdown to an interface without a state line (#167)."""
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        set_module_args(
            {
                "config": [{"name": "GigaEthernet0.0"}],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=[
                "interface GigaEthernet1.0",
                "no description no state line",
                "interface GigaEthernet2.0",
                "no description down",
                "interface Loopback0.0",
                "no description lo",
            ],
        )

    def test_ix_interfaces_no_state_line_enabled_true(self) -> None:
        """An enabled true, given or the default, sends nothing without a state line (#167)."""
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        written = {
            "default": [
                {"name": "GigaEthernet1.0", "description": "no state line"},
                {"name": "Loopback0.0", "description": "lo"},
                {"name": "Null0.0"},
            ],
            "given": [
                {
                    "name": "GigaEthernet1.0",
                    "description": "no state line",
                    "enabled": True,
                },
                {"name": "Loopback0.0", "description": "lo", "enabled": True},
                {"name": "Null0.0", "enabled": True},
            ],
        }
        for name, config in written.items():
            for state in ("merged", "replaced"):
                with self.subTest(written=name, state=state):
                    set_module_args({"config": config, "state": state})
                    self.execute_module(changed=False, commands=[])

    def test_ix_interfaces_no_state_line_enabled_false(self) -> None:
        """An enabled false sends shutdown even without a state line (#167).

        IX rejects it for Loopback and Null, and that rejection fails the task.
        """
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "Loopback0.0",
                                "description": "lo",
                                "enabled": False,
                            },
                        ],
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    commands=["interface Loopback0.0", "shutdown"],
                )

    def test_ix_interfaces_no_state_line_gathered_round_trip(self) -> None:
        """Feeding gathered back to replaced and overridden sends nothing (#167)."""
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        set_module_args({"state": "gathered"})
        gathered = self.execute_module(changed=False)["gathered"]
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                set_module_args({"config": gathered, "state": state})
                self.execute_module(changed=False, commands=[])

    def test_ix_interfaces_new_interface_enabled(self) -> None:
        """An interface not in the running-config still gets no shutdown (#167).

        IX creates a new Tunnel or GigaEthernet sub-interface shut down, so
        only an interface that the running-config shows without a state line
        is left alone.
        """
        self.get_data.return_value = self.NO_STATE_LINE_CONFIG
        set_module_args(
            {
                "config": [{"name": "Tunnel0.0", "description": "new"}],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            sort=False,
            commands=["interface Tunnel0.0", "description new", "no shutdown"],
        )

    # IX shows bandwidth at the top of the interface block (IX2215 10.11.17).
    BANDWIDTH_CONFIG = dedent("""\
        interface GigaEthernet1.0
          bandwidth 100000
          description lan
          no ip address
          no shutdown
        !
        interface GigaEthernet2.0
          no ip address
          no shutdown
        !
        """)

    BANDWIDTH_FACTS: ClassVar[list] = [
        {
            "name": "GigaEthernet1.0",
            "bandwidth": 100000,
            "description": "lan",
            "enabled": True,
        },
        {"name": "GigaEthernet2.0", "enabled": True},
    ]

    def _run_bandwidth(self, config: list, state: str, commands: list) -> list:
        """Run the module against BANDWIDTH_CONFIG and return its warnings."""
        self.get_data.return_value = self.BANDWIDTH_CONFIG
        set_module_args({"config": config, "state": state})
        return self.execute_module_with_warnings(
            changed=bool(commands),
            commands=commands,
            sort=False,
        )["warnings"]

    def test_ix_interfaces_bandwidth_parsed(self) -> None:
        """Parsed reads bandwidth as an int (#90)."""
        set_module_args({"running_config": self.BANDWIDTH_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == self.BANDWIDTH_FACTS

    def test_ix_interfaces_bandwidth_idempotent(self) -> None:
        """The gathered config sends nothing and gives no warning (#90)."""
        self.get_data.return_value = self.BANDWIDTH_CONFIG
        set_module_args({"state": "gathered"})
        gathered = self.execute_module(changed=False)["gathered"]
        assert gathered == self.BANDWIDTH_FACTS
        for state in ("merged", "replaced", "overridden"):
            with self.subTest(state=state):
                assert not self._run_bandwidth(gathered, state, [])

    def test_ix_interfaces_bandwidth_changed(self) -> None:
        """A bandwidth is set, changed or removed, with a warning for each (#90)."""
        lan = {"name": "GigaEthernet1.0", "description": "lan"}
        cases = (
            (
                "merged",
                [{"name": "GigaEthernet2.0", "bandwidth": 1}],
                ["interface GigaEthernet2.0", "bandwidth 1"],
                ["GigaEthernet2.0"],
            ),
            (
                "merged",
                [{"name": "GigaEthernet1.0", "bandwidth": 10000000}],
                ["interface GigaEthernet1.0", "bandwidth 10000000"],
                ["GigaEthernet1.0"],
            ),
            # merged removes nothing: bandwidth left out keeps the device value
            ("merged", [lan], [], []),
            (
                "replaced",
                [lan],
                ["interface GigaEthernet1.0", "no bandwidth"],
                ["GigaEthernet1.0"],
            ),
            (
                "overridden",
                [{"name": "GigaEthernet2.0", "bandwidth": 5000}],
                [
                    "interface GigaEthernet1.0",
                    "no description lan",
                    "no bandwidth",
                    "shutdown",
                    "interface GigaEthernet2.0",
                    "bandwidth 5000",
                ],
                ["GigaEthernet1.0", "GigaEthernet2.0"],
            ),
            (
                "deleted",
                [{"name": "GigaEthernet1.0"}],
                [
                    "interface GigaEthernet1.0",
                    "no description lan",
                    "no bandwidth",
                    "shutdown",
                ],
                ["GigaEthernet1.0"],
            ),
            # a change of another option does not restart the interface
            (
                "merged",
                [{"name": "GigaEthernet1.0", "description": "new"}],
                ["interface GigaEthernet1.0", "description new"],
                [],
            ),
        )
        for state, config, commands, warned in cases:
            with self.subTest(state=state, config=config):
                assert self._run_bandwidth(config, state, commands) == [
                    f"bandwidth of {name} changes; IX restarts the interface when its "
                    "bandwidth changes, which interrupts its traffic"
                    for name in warned
                ]

    def test_ix_interfaces_bandwidth_rendered(self) -> None:
        """Rendered gives the command without the warning, as nothing restarts (#90)."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet1.0", "bandwidth": 100000}],
                "state": "rendered",
            },
        )
        result = self.execute_module_with_warnings(changed=False)
        assert result["rendered"] == [
            "interface GigaEthernet1.0",
            "bandwidth 100000",
            "no shutdown",
        ]
        assert not result["warnings"]

    def test_ix_interfaces_bandwidth_out_of_range(self) -> None:
        """A bandwidth outside 1 to 10000000 fails in every state that takes config (#90)."""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for bandwidth in (-1, 0, 10000001):
                with self.subTest(state=state, bandwidth=bandwidth):
                    set_module_args(
                        {
                            "config": [
                                {"name": "GigaEthernet2.0", "bandwidth": bandwidth},
                            ],
                            "state": state,
                        },
                    )
                    result = self.execute_module(failed=True)
                    assert result["msg"] == (
                        f"bandwidth of GigaEthernet2.0 is {bandwidth}, which is out of "
                        "range; set a value from 1 to 10000000 (kbps)"
                    )
