#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""Unit tests of the ix_device module."""

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_device
from ansible_collections.rucdev.ix.tests.unit.modules.utils import set_module_args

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

# "show devices" of a device that is not a switching hub, and of one that is.
SHOW_DEVICES = (
    "Device GigaEthernet1 is down\n  GigaEthernet status:\n    Port status is down\n"
)
SHOW_DEVICES_SWHUB = (
    "Device GigaEthernet2 is down\n  GigaEthernet status:\n"
    "    Extended card is switching hub\n      Port 1 status is down\n"
)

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

# Removing every explicit setting of GigaEthernet2 in RUNNING_CONFIG.
GE2_REMOVED = [
    "device GigaEthernet2",
    "no duplex full",
    "keepalive 4 3",
    "no mdi-mdix mdi",
    "no output-buffer 100",
    "no speed 100",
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
        self.connection = self.mock_get_resource_connection.start().return_value
        self.connection.configure_get.side_effect = lambda command: (
            SHOW_DEVICES_SWHUB
            if command == "show devices GigaEthernet2"
            else SHOW_DEVICES
        )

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
        not set. The mdi-mdix default is mdi, but mdix on a switching hub.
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
                    {"name": "GigaEthernet1", "mdix": "mdi", **defaults},
                    {"name": "GigaEthernet2", "mdix": "mdix", **defaults},
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_device_merged_mdix_not_default(self) -> None:
        """Merged sends an mdi-mdix value that is not the default of the device."""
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

    def test_ix_device_show_devices_only_when_needed(self) -> None:
        """The device is asked for its type only when an unset mdix is given."""
        set_module_args({"config": [GE2], "state": "merged"})
        self.execute_module(changed=False, commands=[])
        self.connection.configure_get.assert_not_called()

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
