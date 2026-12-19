# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_tunnels module."""

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.rucdev.ix.plugins.modules import ix_tunnels
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule

# "show running-config interface" as IX2215 (10.11.18) shows it. IX hides the
# defaults (df-bit off, adjust-mtu auto, keepalive period 10, retries 3 and
# recoveries 3). Tunnel3.0 is in a mode that the module does not manage.
RUNNING_CONFIG = dedent("""\
    interface GigaEthernet1.0
      ip address 172.16.1.1/24
      no shutdown
    !
    interface Tunnel0.0
      tunnel mode gre ip
      tunnel adjust-mtu 1400
      tunnel destination 172.16.1.2
      tunnel outgoing-interface GigaEthernet1.0
      tunnel source GigaEthernet1.0
      tunnel checksum
      tunnel key 100
      tunnel keepalive recoveries 2
      tunnel sequence-number
      ip address 10.255.0.1/30
      shutdown
    !
    interface Tunnel1.0
      tunnel mode ether-ip ipv6
      tunnel destination 2001:db8::2
      tunnel source 2001:db8::1
      no ip address
      shutdown
    !
    interface Tunnel2.0
      no ip address
      shutdown
    !
    interface Tunnel3.0
      tunnel mode ipsec
      tunnel destination 203.0.113.1
      no ip address
      shutdown
    !
    """)

TUNNEL0 = {
    "name": "Tunnel0.0",
    "mode": "gre",
    "delivery": "ip",
    "adjust_mtu": {"size": 1400},
    "destination": "172.16.1.2",
    "outgoing_interface": "GigaEthernet1.0",
    "source": "GigaEthernet1.0",
    "checksum": True,
    "key": 100,
    "keepalive": {"enabled": True, "recoveries": 2},
    "sequence_number": True,
}

TUNNEL1 = {
    "name": "Tunnel1.0",
    "mode": "ether-ip",
    "delivery": "ipv6",
    "destination": "2001:db8::2",
    "source": "2001:db8::1",
}

PARSED = [TUNNEL0, TUNNEL1, {"name": "Tunnel2.0"}]


class TestIxTunnelsModule(TestIxModule):
    """Unit tests of the ix_tunnels module."""

    module = ix_tunnels

    def setUp(self) -> None:
        """Patch the connection and the function that returns the device config."""
        super().setUp()

        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.mock_get_resource_connection.start()

        self.mock_get_data = patch(
            "ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.tunnels.tunnels."
            "TunnelsFacts.get_tunnels_data",
        )
        self.get_data = self.mock_get_data.start()
        self.get_data.return_value = RUNNING_CONFIG

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection.stop()
        self.mock_get_data.stop()

    def test_ix_tunnels_parsed(self) -> None:
        """Parsed reads the tunnel lines of the Tunnel interfaces only.

        Tunnel3.0, in a mode that the module does not manage, is left out.
        """
        set_module_args({"running_config": RUNNING_CONFIG, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == PARSED

    def test_ix_tunnels_parsed_adjust_mtu_disabled(self) -> None:
        """Parsed reads "no tunnel adjust-mtu", which IX shows, as enabled false."""
        cfg = "interface Tunnel0.0\n  tunnel mode 4-over-4\n  no tunnel adjust-mtu\n!\n"
        set_module_args({"running_config": cfg, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {"name": "Tunnel0.0", "mode": "4-over-4", "adjust_mtu": {"enabled": False}},
        ]

    def test_ix_tunnels_parsed_fqdn_and_keepalive_defaults(self) -> None:
        """Parsed reads "fqdn NAME" as the name, and a bare keepalive as enabled."""
        cfg = dedent("""\
            interface Tunnel0.0
              tunnel mode gre ip
              tunnel destination fqdn vpn.example.com
              tunnel df-bit on
              tunnel keepalive
            !
            """)
        set_module_args({"running_config": cfg, "state": "parsed"})
        result = self.execute_module(changed=False)
        assert result["parsed"] == [
            {
                "name": "Tunnel0.0",
                "mode": "gre",
                "delivery": "ip",
                "destination": "vpn.example.com",
                "df_bit": "on",
                "keepalive": {"enabled": True},
            },
        ]

    def test_ix_tunnels_gathered(self) -> None:
        """Gathered reads the tunnels of the device."""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        assert result["gathered"] == PARSED

    def test_ix_tunnels_rendered(self) -> None:
        """Rendered writes the mode first, then the other settings."""
        set_module_args({"config": [TUNNEL0], "state": "rendered"})
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface Tunnel0.0",
            "tunnel mode gre ip",
            "tunnel destination 172.16.1.2",
            "tunnel source GigaEthernet1.0",
            "tunnel outgoing-interface GigaEthernet1.0",
            "tunnel key 100",
            "tunnel checksum",
            "tunnel sequence-number",
            "tunnel adjust-mtu 1400",
            "tunnel keepalive recoveries 2",
        ]

    def test_ix_tunnels_rendered_fqdn_defaults_and_disabled(self) -> None:
        """Rendered writes a host name with fqdn, keeps the defaults, and turns adjust-mtu off."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "mode": "gre",
                        "delivery": "ip",
                        "destination": "vpn.example.com",
                        "df_bit": "off",
                        "adjust_mtu": {"enabled": False},
                        "keepalive": {"period": 10, "retries": 3, "recoveries": 3},
                    },
                ],
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        assert result["rendered"] == [
            "interface Tunnel0.0",
            "tunnel mode gre ip",
            "tunnel destination fqdn vpn.example.com",
            "tunnel df-bit off",
            "no tunnel adjust-mtu",
            "tunnel keepalive period 10 retries 3 recoveries 3",
        ]

    def test_ix_tunnels_merged_new_tunnel(self) -> None:
        """Merged sets the mode and the settings of an interface without a mode."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel2.0",
                        "mode": "6-over-4",
                        "destination": "198.51.100.1",
                        "source": "172.16.1.1",
                        "df_bit": "on",
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel2.0",
                "tunnel mode 6-over-4",
                "tunnel destination 198.51.100.1",
                "tunnel source 172.16.1.1",
                "tunnel df-bit on",
            ],
            sort=False,
        )

    def test_ix_tunnels_merged_change(self) -> None:
        """Merged sends only what changes, with the mode of the device."""
        set_module_args(
            {"config": [{"name": "Tunnel0.0", "key": 200}], "state": "merged"},
        )
        self.execute_module(
            changed=True,
            commands=["interface Tunnel0.0", "tunnel key 200"],
            sort=False,
        )

    def test_ix_tunnels_merged_keepalive_whole_line(self) -> None:
        """Merged sends the whole keepalive line, with the values of the device.

        Entering "tunnel keepalive ..." replaces the whole line on IX
        (verified on IX2215 10.11.18).
        """
        set_module_args(
            {
                "config": [{"name": "Tunnel0.0", "keepalive": {"period": 20}}],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=["interface Tunnel0.0", "tunnel keepalive period 20 recoveries 2"],
            sort=False,
        )

    def test_ix_tunnels_merged_mode_change(self) -> None:
        """Merged with another mode sends it first, and keeps only the outgoing interface of have.

        IX clears the other tunnel settings when the mode changes (verified
        on IX2215 10.11.18).
        """
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "mode": "ether-ip",
                        "delivery": "ip",
                        "destination": "172.16.1.2",
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel0.0",
                "tunnel mode ether-ip ip",
                "tunnel destination 172.16.1.2",
            ],
            sort=False,
        )

    def test_ix_tunnels_merged_idempotent(self) -> None:
        """Merged with the gathered config changes nothing."""
        set_module_args({"config": PARSED, "state": "merged"})
        self.execute_module(changed=False, commands=[])

    def test_ix_tunnels_merged_defaults_idempotent(self) -> None:
        """Merged with the IX defaults changes nothing; IX does not show them."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "df_bit": "off",
                        "keepalive": {"period": 10, "retries": 3},
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_tunnels_merged_ipv6_idempotent(self) -> None:
        """Merged compares IPv6 addresses as IX shows them (lower case, compressed)."""
        set_module_args(
            {
                "config": [{"name": "Tunnel1.0", "destination": "2001:DB8:0::2"}],
                "state": "merged",
            },
        )
        self.execute_module(changed=False, commands=[])

    def test_ix_tunnels_merged_disable(self) -> None:
        """Merged with enabled false turns adjust-mtu off and removes the keepalive."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "adjust_mtu": {"enabled": False},
                        "keepalive": {"enabled": False},
                    },
                ],
                "state": "merged",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel0.0",
                "no tunnel adjust-mtu",
                "no tunnel keepalive",
            ],
            sort=False,
        )

    def test_ix_tunnels_replaced(self) -> None:
        """Replaced removes the settings that are not given.

        adjust-mtu goes back to auto, because "no tunnel adjust-mtu" turns
        it off.
        """
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "mode": "gre",
                        "delivery": "ip",
                        "destination": "172.16.1.2",
                    },
                ],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel0.0",
                "no tunnel source",
                "no tunnel outgoing-interface",
                "no tunnel key",
                "no tunnel checksum",
                "no tunnel sequence-number",
                "tunnel adjust-mtu auto",
                "no tunnel keepalive",
            ],
            sort=False,
        )

    def test_ix_tunnels_replaced_mode_change(self) -> None:
        """Replaced with another mode sends only what IX did not keep after the mode."""
        set_module_args(
            {
                "config": [
                    {
                        "name": "Tunnel0.0",
                        "mode": "4-over-4",
                        "destination": "172.16.1.2",
                        "outgoing_interface": "GigaEthernet1.0",
                    },
                ],
                "state": "replaced",
            },
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel0.0",
                "tunnel mode 4-over-4",
                "tunnel destination 172.16.1.2",
            ],
            sort=False,
        )

    def test_ix_tunnels_replaced_without_mode(self) -> None:
        """Replaced with an interface that has no mode removes all of its tunnel settings."""
        set_module_args({"config": [{"name": "Tunnel0.0"}], "state": "replaced"})
        self.execute_module(
            changed=True,
            commands=["interface Tunnel0.0", "no tunnel mode"],
            sort=False,
        )

    def test_ix_tunnels_replaced_idempotent(self) -> None:
        """Replaced with the gathered config changes nothing."""
        set_module_args({"config": [TUNNEL0, TUNNEL1], "state": "replaced"})
        self.execute_module(changed=False, commands=[])

    def test_ix_tunnels_overridden(self) -> None:
        """Overridden removes the tunnels that are not given, and leaves other modes alone."""
        set_module_args({"config": [TUNNEL1], "state": "overridden"})
        self.execute_module(
            changed=True,
            commands=["interface Tunnel0.0", "no tunnel mode"],
            sort=False,
        )

    def test_ix_tunnels_overridden_idempotent(self) -> None:
        """Overridden with the gathered config changes nothing."""
        set_module_args({"config": PARSED, "state": "overridden"})
        self.execute_module(changed=False, commands=[])

    def test_ix_tunnels_deleted_one(self) -> None:
        """Deleted removes the tunnel settings of the given interface."""
        set_module_args({"config": [{"name": "Tunnel1.0"}], "state": "deleted"})
        self.execute_module(
            changed=True,
            commands=["interface Tunnel1.0", "no tunnel mode"],
            sort=False,
        )

    def test_ix_tunnels_deleted_all(self) -> None:
        """Deleted without config removes the tunnel settings of every managed tunnel."""
        set_module_args({"state": "deleted"})
        self.execute_module(
            changed=True,
            commands=[
                "interface Tunnel0.0",
                "no tunnel mode",
                "interface Tunnel1.0",
                "no tunnel mode",
            ],
            sort=False,
        )

    def test_ix_tunnels_deleted_idempotent(self) -> None:
        """Deleted on interfaces without tunnel settings changes nothing."""
        self.get_data.return_value = (
            "interface Tunnel2.0\n  no ip address\n  shutdown\n!\n"
        )
        set_module_args({"state": "deleted"})
        self.execute_module(changed=False, commands=[])

    def _assert_fails(self, entry: dict, msg: str, state: str = "merged") -> None:
        """Check that the module fails with msg for the given tunnel."""
        set_module_args({"config": [entry], "state": state})
        result = self.execute_module(failed=True)
        assert result["msg"] == msg

    def test_ix_tunnels_delivery_required(self) -> None:
        """Gre and ether-ip need the delivery protocol."""
        self._assert_fails(
            {"name": "Tunnel2.0", "mode": "gre"},
            "Tunnel2.0: mode gre needs delivery (ip or ipv6)",
        )

    def test_ix_tunnels_delivery_not_allowed(self) -> None:
        """The IP-in-IP modes take no delivery protocol."""
        self._assert_fails(
            {"name": "Tunnel2.0", "mode": "4-over-4", "delivery": "ip"},
            "Tunnel2.0: delivery can be given only with mode gre or ether-ip",
        )

    def test_ix_tunnels_option_without_mode(self) -> None:
        """An option without a mode fails, with merged too when the device has none."""
        for state in ("merged", "replaced", "rendered"):
            with self.subTest(state=state):
                self._assert_fails(
                    {"name": "Tunnel2.0", "destination": "198.51.100.1"},
                    "Tunnel2.0: destination needs mode; IX takes no tunnel setting without it",
                    state,
                )

    def test_ix_tunnels_option_not_in_mode(self) -> None:
        """An option that IX rejects in the mode fails (verified on IX2215 10.11.18)."""
        cases = [
            ({"mode": "4-over-4", "key": 1}, "key in mode 4-over-4"),
            (
                {"mode": "gre", "delivery": "ipv6", "df_bit": "on"},
                "df_bit in mode gre ipv6",
            ),
            (
                {"mode": "ether-ip", "delivery": "ip", "adjust_mtu": {"size": 1400}},
                "adjust_mtu in mode ether-ip ip",
            ),
            (
                {"mode": "6-over-6", "keepalive": {"period": 20}},
                "keepalive in mode 6-over-6",
            ),
        ]
        for options, text in cases:
            with self.subTest(text=text):
                self._assert_fails(
                    {"name": "Tunnel2.0", **options},
                    f"Tunnel2.0: IX does not accept {text}",
                )

    def test_ix_tunnels_option_not_in_mode_of_device(self) -> None:
        """With merged, an option is checked against the mode of the device."""
        self._assert_fails(
            {"name": "Tunnel1.0", "key": 1},
            "Tunnel1.0: IX does not accept key in mode ether-ip ipv6",
        )

    def test_ix_tunnels_not_a_tunnel(self) -> None:
        """A name of another interface type fails."""
        self._assert_fails(
            {"name": "GigaEthernet1.0", "mode": "4-over-4"},
            "GigaEthernet1.0: ix_tunnels manages Tunnel interfaces only",
        )

    def test_ix_tunnels_name_case_fails(self) -> None:
        """A name whose type is not written as IX shows it fails."""
        self._assert_fails(
            {"name": "tunnel0.0", "mode": "4-over-4"},
            "name: tunnel0.0 has the type tunnel, which IX shows as Tunnel; write Tunnel0.0",
        )

    def test_ix_tunnels_disabled_with_values_fails(self) -> None:
        """Enabled false cannot be given with other values."""
        self._assert_fails(
            {"name": "Tunnel0.0", "keepalive": {"enabled": False, "period": 20}},
            "Tunnel0.0: keepalive cannot have other values when enabled is false",
        )
        self._assert_fails(
            {"name": "Tunnel0.0", "adjust_mtu": {"enabled": False, "size": 1400}},
            "Tunnel0.0: adjust_mtu cannot have other values when enabled is false",
        )
