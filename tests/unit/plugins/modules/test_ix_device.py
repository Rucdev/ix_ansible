#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_device module."""

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_device
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule

# "show running-config device" on IX2215 (10.10.29). GigaEthernet2 is an
# 8-port switch, so IX writes speed, duplex and mdi-mdix once per port.
RUNNING_CONFIG = dedent("""\
    device GigaEthernet0
    !
    device GigaEthernet1
    !
    device GigaEthernet2
      port 1 mdi-mdix mdi
      port 1 speed 100
      port 1 duplex full
      port 2 mdi-mdix mdi
      port 2 speed 100
      port 2 duplex full
      keepalive 10 3
      output-buffer 100
    !
    device BRI0
      isdn switch-type hsd128k
    !
    device USB0
      shutdown
    !
    """)

GE2 = {
    "name": "GigaEthernet2",
    "duplex": "full",
    "keepalive": {"down_notification_time": 10, "down_notification_count": 3},
    "mdix": "mdi",
    "output_buffer": 100,
    "speed": "100",
}

PARSED = [
    {"name": "BRI0"},
    {"name": "GigaEthernet0"},
    {"name": "GigaEthernet1"},
    GE2,
    {"name": "USB0"},
]

# Speeds that only IX2310 (2500, 5000 and 10000) and IX3315 (10000) accept,
# per "speed" in the 10.11 Command Reference. The device names follow the
# IX2310 interfaces GigaEthernet0.0 to GigaEthernet3.0 in the appendix of the
# 10.11 Function Description. Built from the manuals, not taken from a device:
# these models were not available for testing.
MULTIGIG_CONFIG = dedent("""\
    device GigaEthernet0
      speed 10000
    !
    device GigaEthernet1
      duplex full
    !
    device GigaEthernet2
      speed 2500
    !
    device GigaEthernet3
      speed 5000
    !
    """)

MULTIGIG_PARSED = [
    {"name": "GigaEthernet0", "speed": "10000"},
    {"name": "GigaEthernet1", "duplex": "full"},
    {"name": "GigaEthernet2", "speed": "2500"},
    {"name": "GigaEthernet3", "speed": "5000"},
]

# Removing every explicit setting of GigaEthernet2 in RUNNING_CONFIG.
GE2_REMOVED = [
    "device GigaEthernet2",
    "no duplex full",
    "keepalive 4 3",
    "no mdi-mdix mdi",
    "no output-buffer 100",
    "no speed 100",
]


# "no keepalive" as IX2215 (10.11.18) shows it, on a device that is not a
# switch (GigaEthernet1) and on one that is (GigaEthernet2).
KEEPALIVE_DISABLED_CONFIG = dedent("""\
    device GigaEthernet1
      no keepalive
    !
    device GigaEthernet2
      no keepalive
    !
    """)

KEEPALIVE_DISABLED = [
    {"name": "GigaEthernet1", "keepalive": {"enabled": False}},
    {"name": "GigaEthernet2", "keepalive": {"enabled": False}},
]

# vlan-group as IX2215 (10.11.18) shows it: one line per group, with the
# ports in ascending order whatever order they were entered in.
VLAN_GROUP_CONFIG = dedent("""\
    device GigaEthernet0
    !
    device GigaEthernet2
      vlan-group 1 port 1 2
      vlan-group 2 port 3
    !
    """)

VLAN_GROUPS = [
    {"group": 1, "ports": [1, 2]},
    {"group": 2, "ports": [3]},
]


class TestIxDeviceModule(TestIxModule):
    """Unit tests of the ix_device module."""

    module = ix_device

    def setUp(self) -> None:
        """Patch the connection and the function that returns the device config."""
        super().setUp()

        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.mock_get_resource_connection.start()

        self.mock_get_data = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.device.device."
            "DeviceFacts.get_device_data",
        )
        self.get_data = self.mock_get_data.start()
        self.get_data.return_value = RUNNING_CONFIG

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection.stop()
        self.mock_get_data.stop()

    def test_ix_device_parsed(self) -> None:
        """Parsed reads every device block, with one value for the per-port settings."""
        set_module_args({"running_config": RUNNING_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == PARSED

    def test_ix_device_parsed_no_device(self) -> None:
        """Parsed returns an empty list when the config has no device block."""
        set_module_args({"running_config": "hostname ix\n", "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == []

    def test_ix_device_gathered(self) -> None:
        """Gathered reads the device blocks of the device."""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == PARSED

    def test_ix_device_gathered_does_not_invent_defaults(self) -> None:
        """Gathered reports no duplex or mdix value that is not configured.

        Otherwise deleted and overridden would try to negate them.
        """
        self.get_data.return_value = "device GigaEthernet2\n!\n"
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == [{"name": "GigaEthernet2"}]

    def test_ix_device_rendered(self) -> None:
        """Rendered returns the commands of every option."""
        set_module_args({"config": [GE2], "state": "rendered"})
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "device GigaEthernet2",
            "duplex full",
            "mdi-mdix mdi",
            "output-buffer 100",
            "speed 100",
            "keepalive 10 3",
        ]

    def test_ix_device_sflow_parsed_and_rendered(self) -> None:
        """Parsed reads the sflow options and rendered writes them back."""
        cfg = dedent("""\
            device GigaEthernet2
              sflow max-header-size 64
              sflow polling-interval 30
              sflow sampling-rate 512 in
              sflow sampling-rate 1024 out
            !
            """)
        sflow = {
            "max_header_size": 64,
            "polling_interval": 30,
            "sampling_rate": {"in": 512, "out": 1024},
        }
        set_module_args({"running_config": cfg, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [{"name": "GigaEthernet2", "sflow": sflow}]

        set_module_args(
            {
                "config": [{"name": "GigaEthernet2", "sflow": sflow}],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "device GigaEthernet2",
            "sflow max-header-size 64",
            "sflow polling-interval 30",
            "sflow sampling-rate 512 in",
            "sflow sampling-rate 1024 out",
        ]

    def test_ix_device_merged(self) -> None:
        """Merged adds the new settings under each device line."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet1", "speed": "1000", "duplex": "full"},
                    {
                        "name": "GigaEthernet2",
                        "keepalive": {
                            "down_notification_time": 20,
                            "down_notification_count": 5,
                        },
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet1",
                "duplex full",
                "speed 1000",
                "device GigaEthernet2",
                "keepalive 20 5",
            ],
            sort=False,
        )

    def test_ix_device_merged_keepalive_defaults(self) -> None:
        """Merged with the keepalive defaults replaces a configured keepalive with them."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        "keepalive": {
                            "down_notification_time": 4,
                            "down_notification_count": 3,
                        },
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "keepalive 4 3"],
            sort=False,
        )

    def test_ix_device_merged_defaults_idempotent(self) -> None:
        """Merged with the IX defaults on unset devices changes nothing.

        IX never shows defaults in the running-config, so they are the same as
        not set.
        """
        defaults = {
            "duplex": "auto",
            "keepalive": {"down_notification_time": 4, "down_notification_count": 3},
            "sflow": {"max_header_size": 128},
            "speed": "auto",
        }
        self.get_data.return_value = (
            "device GigaEthernet1\n!\ndevice GigaEthernet2\n!\n"
        )
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet1", **defaults},
                    {"name": "GigaEthernet2", **defaults},
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_device_merged_mdix_always_sent(self) -> None:
        """Merged sends an unset mdi-mdix even when it may be the default.

        The default depends on the model and the device, so the module does
        not guess it. Giving the default mdix is not idempotent.
        """
        self.get_data.return_value = (
            "device GigaEthernet1\n!\ndevice GigaEthernet2\n!\n"
        )
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet1", "mdix": "mdix"},
                    {"name": "GigaEthernet2", "mdix": "mdi"},
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet1",
                "mdi-mdix mdix",
                "device GigaEthernet2",
                "mdi-mdix mdi",
            ],
            sort=False,
        )

    def test_ix_device_merged_back_to_defaults(self) -> None:
        """Merged with the defaults removes the configured values."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        "duplex": "auto",
                        "mdix": "mdix",
                        "speed": "auto",
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet2",
                "no duplex full",
                "mdi-mdix mdix",
                "no speed 100",
            ],
        )

    def test_ix_device_replaced_defaults(self) -> None:
        """Replaced with only the defaults removes every configured value."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet2", "speed": "auto", "duplex": "auto"},
                ],
                "state": "replaced",
            },
        )
        self.execute_module(changed=True, commands=[*GE2_REMOVED])

    def test_ix_device_rendered_keeps_defaults(self) -> None:
        """Rendered has no device to compare with, so it renders the defaults."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet1", "speed": "auto", "mdix": "mdi"}],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "device GigaEthernet1",
            "mdi-mdix mdi",
            "speed auto",
        ]

    def test_ix_device_merged_idempotent(self) -> None:
        """Merged with the current settings changes nothing."""
        set_module_args({"config": [GE2], "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix_device_merged_partial_idempotent(self) -> None:
        """Merged with part of the current settings changes nothing."""
        set_module_args(
            {"config": [{"name": "GigaEthernet2", "speed": "100"}], "state": "merged"},
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_device_multigig_gathered(self) -> None:
        """Gathered reads the 2500, 5000 and 10000 speeds instead of failing."""
        self.get_data.return_value = MULTIGIG_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == MULTIGIG_PARSED

    def test_ix_device_multigig_merged_other_device(self) -> None:
        """A device at 10000 does not make merged on another device fail."""
        self.get_data.return_value = MULTIGIG_CONFIG
        set_module_args(
            {
                "config": [{"name": "GigaEthernet1", "duplex": "half"}],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet1", "duplex half"],
            sort=False,
        )

    def test_ix_device_multigig_merged(self) -> None:
        """Merged sets the new speeds and is idempotent with them."""
        self.get_data.return_value = MULTIGIG_CONFIG
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet0", "speed": "5000"},
                    {"name": "GigaEthernet1", "speed": "10000"},
                    {"name": "GigaEthernet2", "speed": "2500"},
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet0",
                "speed 5000",
                "device GigaEthernet1",
                "speed 10000",
            ],
            sort=False,
        )

        set_module_args({"config": MULTIGIG_PARSED, "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix_device_multigig_rendered(self) -> None:
        """Rendered accepts the new speeds."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet0", "speed": "10000"},
                    {"name": "GigaEthernet2", "speed": "2500"},
                    {"name": "GigaEthernet3", "speed": "5000"},
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "device GigaEthernet0",
            "speed 10000",
            "device GigaEthernet2",
            "speed 2500",
            "device GigaEthernet3",
            "speed 5000",
        ]

    def test_ix_device_multigig_removed(self) -> None:
        """Replaced, overridden and deleted negate the new speeds."""
        self.get_data.return_value = MULTIGIG_CONFIG
        set_module_args(
            {
                "config": [{"name": "GigaEthernet0", "speed": "auto"}],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet0", "no speed 10000"],
            sort=False,
        )

        set_module_args(
            {
                "config": [{"name": "GigaEthernet1", "duplex": "full"}],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet0",
                "no speed 10000",
                "device GigaEthernet2",
                "no speed 2500",
                "device GigaEthernet3",
                "no speed 5000",
            ],
            sort=False,
        )

        set_module_args({"config": [{"name": "GigaEthernet3"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet3", "no speed 5000"],
            sort=False,
        )

    def test_ix_device_replaced(self) -> None:
        """Replaced removes the settings that are not given.

        Keepalive is removed with the IX defaults, because "no keepalive"
        disables keepalive.
        """
        set_module_args(
            {"config": [{"name": "GigaEthernet2", "mdix": "mdi"}], "state": "replaced"},
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet2",
                "no duplex full",
                "keepalive 4 3",
                "no output-buffer 100",
                "no speed 100",
            ],
        )

    def test_ix_device_replaced_idempotent(self) -> None:
        """Replaced with the current settings changes nothing."""
        set_module_args({"config": [GE2], "state": "replaced"})
        self.execute_module(changed=False, commands=[])

    def test_ix_device_overridden(self) -> None:
        """Overridden also removes the settings of the devices that are not given."""
        set_module_args(
            {
                "config": [{"name": "GigaEthernet1", "speed": "100"}],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            commands=[*GE2_REMOVED, "device GigaEthernet1", "speed 100"],
        )

    def test_ix_device_overridden_idempotent(self) -> None:
        """Overridden with the gathered config changes nothing."""
        set_module_args({"config": PARSED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    def test_ix_device_deleted_one(self) -> None:
        """Deleted removes the settings of the given device."""
        set_module_args({"config": [{"name": "GigaEthernet2"}], "state": "deleted"})
        self.execute_module(changed=True, commands=GE2_REMOVED)

    def test_ix_device_deleted_all(self) -> None:
        """Deleted without config removes the settings of every device."""
        set_module_args({"state": "deleted"})
        self.execute_module(changed=True, commands=GE2_REMOVED)

    def test_ix_device_deleted_idempotent(self) -> None:
        """Deleted without explicit settings changes nothing."""
        self.get_data.return_value = (
            "device GigaEthernet2\n!\ndevice USB0\n  shutdown\n!\n"
        )
        set_module_args({"state": "deleted"})
        self.execute_module(changed=False, commands=[])

    def test_ix_device_purged_not_supported(self) -> None:
        """Purged is rejected, because IX does not accept "no device" (verified on IX2215)."""
        set_module_args({"config": [{"name": "GigaEthernet2"}], "state": "purged"})
        self.execute_module(failed=True)

    def test_ix_device_reset_not_supported(self) -> None:
        """The reset option was never implemented and has been removed."""
        set_module_args(
            {"config": [{"name": "GigaEthernet2"}], "reset": {"name": "GigaEthernet2"}},
        )
        result = self.execute_module(failed=True)
        assert "reset" in result["msg"]

    def test_ix_device_keepalive_requires_both_values(self) -> None:
        """Keepalive with only one value is rejected instead of being dropped.

        IX has only "keepalive TIME COUNT", so one value alone gives no command.
        """
        for keepalive in (
            {"down_notification_time": 20},
            {"down_notification_count": 5},
        ):
            set_module_args(
                {
                    "config": [{"name": "GigaEthernet2", "keepalive": keepalive}],
                    "state": "replaced",
                },
            )
            result = self.execute_module(failed=True)
            assert "required together" in result["msg"]

    def test_ix_device_parsed_keepalive_disabled(self) -> None:
        """Parsed and gathered read "no keepalive" as enabled false."""
        set_module_args(
            {"running_config": KEEPALIVE_DISABLED_CONFIG, "state": "parsed"},
        )
        result = self.execute_module(changed=False)
        assert result["parsed"] == KEEPALIVE_DISABLED

        self.get_data.return_value = KEEPALIVE_DISABLED_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == KEEPALIVE_DISABLED

    def test_ix_device_keepalive_disabled_back_to_defaults(self) -> None:
        """Every state that removes or resets keepalive sends the IX defaults.

        That clears "no keepalive" on the device.
        """
        self.get_data.return_value = KEEPALIVE_DISABLED_CONFIG
        expected = [
            "device GigaEthernet1",
            "keepalive 4 3",
            "device GigaEthernet2",
            "keepalive 4 3",
        ]
        cases = {
            "merged defaults": {
                "config": [
                    {
                        "name": name,
                        "keepalive": {
                            "down_notification_time": 4,
                            "down_notification_count": 3,
                        },
                    }
                    for name in ("GigaEthernet1", "GigaEthernet2")
                ],
                "state": "merged",
            },
            "merged enabled true": {
                "config": [
                    {"name": name, "keepalive": {"enabled": True}}
                    for name in ("GigaEthernet1", "GigaEthernet2")
                ],
                "state": "merged",
            },
            "replaced": {
                "config": [{"name": "GigaEthernet1"}, {"name": "GigaEthernet2"}],
                "state": "replaced",
            },
            # overridden handles the devices that are not given first
            "overridden": {
                "config": [{"name": "GigaEthernet2"}],
                "state": "overridden",
            },
            "deleted": {
                "config": [{"name": "GigaEthernet1"}, {"name": "GigaEthernet2"}],
                "state": "deleted",
            },
            "deleted all": {"state": "deleted"},
        }
        for case, args in cases.items():
            with self.subTest(case=case):
                set_module_args(args)
                self.execute_module(changed=True, commands=expected, sort=False)

    def test_ix_device_keepalive_disabled_idempotent(self) -> None:
        """Keeping keepalive disabled changes nothing."""
        self.get_data.return_value = KEEPALIVE_DISABLED_CONFIG
        cases = {
            "merged": {"config": KEEPALIVE_DISABLED, "state": "merged"},
            "merged without keepalive": {
                "config": [{"name": "GigaEthernet1"}, {"name": "GigaEthernet2"}],
                "state": "merged",
            },
            "replaced": {"config": KEEPALIVE_DISABLED, "state": "replaced"},
            "overridden with the gathered config": {
                "config": KEEPALIVE_DISABLED,
                "state": "overridden",
            },
        }
        for case, args in cases.items():
            with self.subTest(case=case):
                set_module_args(args)
                self.execute_module(changed=False, commands=[])

    def test_ix_device_keepalive_disabled_to_times(self) -> None:
        """Times replace "no keepalive" in merged and replaced."""
        self.get_data.return_value = KEEPALIVE_DISABLED_CONFIG
        for state in ("merged", "replaced"):
            for keepalive in (
                {"down_notification_time": 10, "down_notification_count": 5},
                {
                    "enabled": True,
                    "down_notification_time": 10,
                    "down_notification_count": 5,
                },
            ):
                with self.subTest(state=state, keepalive=keepalive):
                    set_module_args(
                        {
                            "config": [
                                {"name": "GigaEthernet1", "keepalive": keepalive},
                            ],
                            "state": state,
                        },
                    )
                    self.execute_module(
                        changed=True,
                        commands=["device GigaEthernet1", "keepalive 10 5"],
                        sort=False,
                    )

    def test_ix_device_keepalive_disable(self) -> None:
        """Enabled false sends "no keepalive", replacing configured times."""
        for state in ("merged", "replaced"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "GigaEthernet2",
                                **{k: v for k, v in GE2.items() if k != "name"},
                                "keepalive": {"enabled": False},
                            },
                        ],
                        "state": state,
                    },
                )
                self.execute_module(
                    changed=True,
                    commands=["device GigaEthernet2", "no keepalive"],
                    sort=False,
                )

    def test_ix_device_keepalive_enabled_true(self) -> None:
        """Enabled true alone keeps the times in merged and resets them in replaced."""
        args = {"config": [{"name": "GigaEthernet2", "keepalive": {"enabled": True}}]}
        set_module_args({**args, "state": "merged"})
        self.execute_module(changed=False, commands=[])

        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        **{
                            k: v
                            for k, v in GE2.items()
                            if k not in ("name", "keepalive")
                        },
                        "keepalive": {"enabled": True},
                    },
                ],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "keepalive 4 3"],
            sort=False,
        )

        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        "keepalive": {
                            "enabled": True,
                            "down_notification_time": 20,
                            "down_notification_count": 5,
                        },
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "keepalive 20 5"],
            sort=False,
        )

    def test_ix_device_keepalive_rendered(self) -> None:
        """Rendered writes "no keepalive", and the defaults for enabled true alone."""
        cases = {
            "no keepalive": {"enabled": False},
            "keepalive 4 3": {"enabled": True},
            "keepalive 10 5": {
                "enabled": True,
                "down_notification_time": 10,
                "down_notification_count": 5,
            },
        }
        for command, keepalive in cases.items():
            with self.subTest(keepalive=keepalive):
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet1", "keepalive": keepalive}],
                        "state": "rendered",
                    },
                )
                result = self.execute_module(changed=False)
                assert result["rendered"] == ["device GigaEthernet1", command]

    def test_ix_device_keepalive_disabled_with_times_fails(self) -> None:
        """Enabled false with times is rejected, because IX has only one of them."""
        keepalive = {
            "enabled": False,
            "down_notification_time": 10,
            "down_notification_count": 5,
        }
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [{"name": "GigaEthernet1", "keepalive": keepalive}],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "keepalive of GigaEthernet1 cannot have down_notification_time "
                    "and down_notification_count when enabled is false"
                )

    def test_ix_device_keepalive_enabled_requires_both_values(self) -> None:
        """Enabled does not lift the rule that the times are given together."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        "keepalive": {"enabled": True, "down_notification_time": 20},
                    },
                ],
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        assert "required together" in result["msg"]

    SPEED_1000_HALF = (
        "GigaEthernet2: speed 1000 cannot be used with duplex half; IX does not "
        "support the combination and keeps running at 1000 full"
    )

    def test_ix_device_speed_1000_duplex_half_fails(self) -> None:
        """Speed 1000 with duplex half fails before sending anything (#149)."""
        config = [{"name": "GigaEthernet2", "speed": "1000", "duplex": "half"}]
        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                set_module_args({"config": config, "state": state})
                result = self.execute_module(failed=True)
                assert result["msg"] == self.SPEED_1000_HALF

    def test_ix_device_speed_1000_duplex_half_merged_with_device(self) -> None:
        """Merged fails when the value on the device makes the combination (#149)."""
        self.get_data.return_value = dedent("""\
            device GigaEthernet2
              port 1 speed 1000
              port 1 duplex full
            !
            device GigaEthernet1
              duplex half
            !
            """)
        configs = {
            "duplex half onto speed 1000": {"name": "GigaEthernet2", "duplex": "half"},
            "speed 1000 onto duplex half": {"name": "GigaEthernet1", "speed": "1000"},
        }
        for name, entry in configs.items():
            with self.subTest(config=name):
                set_module_args({"config": [entry], "state": "merged"})
                result = self.execute_module(failed=True)
                assert result["msg"].startswith(f"{entry['name']}: speed 1000")

    def test_ix_device_speed_1000_duplex_half_merged_other_settings(self) -> None:
        """Merged of other settings works on a device that has the combination."""
        self.get_data.return_value = dedent("""\
            device GigaEthernet2
              speed 1000
              duplex half
            !
            """)
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2", "output_buffer": 100}],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "output-buffer 100"],
        )

    def test_ix_device_speed_1000_duplex_half_replaced_other_values(self) -> None:
        """Replaced checks only want: setting duplex half and removing speed 1000 is fine."""
        self.get_data.return_value = dedent("""\
            device GigaEthernet2
              speed 1000
              duplex full
            !
            """)
        set_module_args(
            {
                "config": [{"name": "GigaEthernet2", "duplex": "half"}],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "duplex half", "no speed 1000"],
        )

    def test_ix_device_speed_1000_duplex_half_deleted(self) -> None:
        """Deleted does not check the values; it removes them."""
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet2", "speed": "1000", "duplex": "half"},
                ],
                "state": "deleted",
            },
        )
        self.execute_module(changed=True)

    def test_ix_device_name_case_fails(self) -> None:
        """A device name whose type is not written as IX shows it is rejected in every state that takes config (#125)."""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    {
                        "config": [
                            {
                                "name": "gigaethernet2",
                                "keepalive": {
                                    "down_notification_time": 10,
                                    "down_notification_count": 5,
                                },
                            },
                        ],
                        "state": state,
                    },
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "name: gigaethernet2 has the type gigaethernet, which IX shows as "
                    "GigaEthernet; write GigaEthernet2"
                )

    def _vlan_args(
        self,
        vlan_groups: list,
        state: str,
        name: str = "GigaEthernet2",
    ) -> None:
        """Set the module args of one device with the given vlan groups."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args(
            {"config": [{"name": name, "vlan_groups": vlan_groups}], "state": state},
        )

    def test_ix_device_vlan_groups_parsed(self) -> None:
        """Parsed reads each vlan-group line into a group and its ports."""
        set_module_args({"running_config": VLAN_GROUP_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {"name": "GigaEthernet0"},
            {"name": "GigaEthernet2", "vlan_groups": VLAN_GROUPS},
        ]

    def test_ix_device_vlan_groups_parsed_order(self) -> None:
        """Parsed orders the groups by their number."""
        cfg = dedent("""\
            device GigaEthernet2
              vlan-group 8 port 8
              vlan-group 2 port 4 5 6
            !
            """)
        set_module_args({"running_config": cfg, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "name": "GigaEthernet2",
                "vlan_groups": [
                    {"group": 2, "ports": [4, 5, 6]},
                    {"group": 8, "ports": [8]},
                ],
            },
        ]

    def test_ix_device_vlan_groups_gathered(self) -> None:
        """Gathered reads the vlan groups of the device."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"][1] == {
            "name": "GigaEthernet2",
            "vlan_groups": VLAN_GROUPS,
        }

    def test_ix_device_vlan_groups_rendered(self) -> None:
        """Rendered writes one vlan-group line per group, with the ports sorted."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "GigaEthernet2",
                        "vlan_groups": [
                            {"group": 2, "ports": [5, 4]},
                            {"group": 1, "ports": [1]},
                        ],
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "device GigaEthernet2",
            "vlan-group 1 port 1",
            "vlan-group 2 port 4 5",
        ]

    def test_ix_device_vlan_groups_merged_new_group(self) -> None:
        """Merged adds a new group and keeps the groups that are not given."""
        self._vlan_args([{"group": 3, "ports": [4, 5]}], "merged")
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "vlan-group 3 port 4 5"],
            sort=False,
        )

    def test_ix_device_vlan_groups_merged_adds_ports(self) -> None:
        """Merged sends only the ports that the group does not have yet.

        "vlan-group N port P" adds P to the group on IX (verified on IX2215
        10.11.18), so the ports already in it are not sent again.
        """
        self._vlan_args([{"group": 1, "ports": [1, 2, 4]}], "merged")
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "vlan-group 1 port 4"],
            sort=False,
        )

    def test_ix_device_vlan_groups_merged_moves_port(self) -> None:
        """Merged moves a port with the addition alone.

        Entering a port in another group moves it on IX (verified on IX2215
        10.11.18), so it is not removed from its old group first, which would
        bridge it into GigaEthernet2.0 in between.
        """
        self._vlan_args([{"group": 2, "ports": [1]}], "merged")
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "vlan-group 2 port 1"],
            sort=False,
        )

    def test_ix_device_vlan_groups_merged_idempotent(self) -> None:
        """Merged with ports already in their groups changes nothing, in any order."""
        for vlan_groups in (
            VLAN_GROUPS,
            [{"group": 1, "ports": [2, 1, 2]}],
            [{"group": 2, "ports": [3]}],
        ):
            with self.subTest(vlan_groups=vlan_groups):
                self._vlan_args(vlan_groups, "merged")
                self.execute_module(changed=False, commands=[])

    def test_ix_device_vlan_groups_replaced_removes_port(self) -> None:
        """Replaced removes the ports that are not given from their group."""
        self._vlan_args(
            [{"group": 1, "ports": [1]}, {"group": 2, "ports": [3]}],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "no vlan-group 1 port 2"],
            sort=False,
        )

    def test_ix_device_vlan_groups_replaced_removes_group(self) -> None:
        """Replaced removes a group that is not given as a whole."""
        self._vlan_args([{"group": 1, "ports": [1, 2]}], "replaced")
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "no vlan-group 2"],
            sort=False,
        )

    def test_ix_device_vlan_groups_replaced_moves_port(self) -> None:
        """Replaced adds first and does not remove a port that moves to another group."""
        self._vlan_args(
            [{"group": 1, "ports": [1]}, {"group": 2, "ports": [2, 3]}],
            "replaced",
        )
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "vlan-group 2 port 2"],
            sort=False,
        )

    def test_ix_device_vlan_groups_replaced_all_ports_move(self) -> None:
        """Replaced sends no removal for a group whose ports all move away.

        IX drops a group when its last port leaves it, so there is nothing
        left to remove.
        """
        self._vlan_args([{"group": 1, "ports": [1, 2, 3]}], "replaced")
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "vlan-group 1 port 3"],
            sort=False,
        )

    def test_ix_device_vlan_groups_replaced_without_vlan_groups(self) -> None:
        """Replaced with a device that has no vlan_groups removes all of its groups."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args({"config": [{"name": "GigaEthernet2"}], "state": "replaced"})
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "no vlan-group 1", "no vlan-group 2"],
            sort=False,
        )

    def test_ix_device_vlan_groups_replaced_idempotent(self) -> None:
        """Replaced with the current vlan groups changes nothing."""
        self._vlan_args(VLAN_GROUPS, "replaced")
        self.execute_module(changed=False, commands=[])

    def test_ix_device_vlan_groups_overridden(self) -> None:
        """Overridden removes the groups of the devices that are not given."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args(
            {
                "config": [{"name": "GigaEthernet0", "speed": "100"}],
                "state": "overridden",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "device GigaEthernet2",
                "no vlan-group 1",
                "no vlan-group 2",
                "device GigaEthernet0",
                "speed 100",
            ],
            sort=False,
        )

    def test_ix_device_vlan_groups_overridden_idempotent(self) -> None:
        """Overridden with the gathered vlan groups changes nothing."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args(
            {
                "config": [
                    {"name": "GigaEthernet0"},
                    {"name": "GigaEthernet2", "vlan_groups": VLAN_GROUPS},
                ],
                "state": "overridden",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_device_vlan_groups_deleted(self) -> None:
        """Deleted removes every group of the device."""
        self.get_data.return_value = VLAN_GROUP_CONFIG
        set_module_args({"config": [{"name": "GigaEthernet2"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            commands=["device GigaEthernet2", "no vlan-group 1", "no vlan-group 2"],
            sort=False,
        )

    def test_ix_device_vlan_groups_port_in_two_groups_fails(self) -> None:
        """A port given in two groups of one device is rejected; it would only end up in the last."""
        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                self._vlan_args(
                    [{"group": 1, "ports": [1, 2]}, {"group": 2, "ports": [2]}],
                    state,
                )
                result = self.execute_module(failed=True)
                assert result["msg"] == (
                    "vlan_groups of GigaEthernet2: port 2 is given in groups 1 and 2; "
                    "a port belongs to one group"
                )

    def test_ix_device_vlan_groups_group_twice_fails(self) -> None:
        """A group given twice in one device is rejected."""
        self._vlan_args(
            [{"group": 1, "ports": [1]}, {"group": 1, "ports": [2]}],
            "merged",
        )
        result = self.execute_module(failed=True)
        assert (
            result["msg"]
            == "vlan_groups of GigaEthernet2: group 1 is given more than once"
        )

    def test_ix_device_vlan_groups_without_ports_fails(self) -> None:
        """A group without ports is rejected; such a group does not exist on IX."""
        self._vlan_args([{"group": 1, "ports": []}], "replaced")
        result = self.execute_module(failed=True)
        assert (
            result["msg"]
            == "vlan_groups of GigaEthernet2: group 1 needs at least one port"
        )
