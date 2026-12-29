# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix terminal plugin."""

from __future__ import annotations

import pytest

from ansible_collections.rucdev.ix.plugins.terminal.ix import TerminalModule

# Responses to rejected lines, as network_cli of ansible.netcommon received them
# from IX2215 (10.11.18). network_cli matches the last 256 bytes it received,
# so the long one starts in the middle of the echoed command.
REJECTED = {
    # addresses that IX does not take: a broadcast address, an IPv6 address
    # with an all-zero interface ID, a route with host bits in the
    # destination, and a multicast destination or next hop
    "improper_address": (
        b"ip address 10.99.0.3/30\r\n% Improper address\r\nIX3(config-BRI0.0)# "
    ),
    "invalid_address": (
        b"ipv6 address 2001:db8:99::/64\r\n% Invalid address.\r\nIX3(config-BRI0.0)# "
    ),
    "inconsistent_address_and_mask": (
        b"ip route 10.98.0.1/24 Null0.0\r\n% Inconsistent address and mask\r\nIX3(config)# "
    ),
    "invalid_destination_prefix": (
        b"ip route 224.0.0.0/24 Null0.0\r\n% Invalid destination prefix\r\nIX3(config)# "
    ),
    "invalid_nexthop_address": (
        b"ip route 10.98.1.0/24 224.0.0.1\r\n% Invalid nexthop address\r\nIX3(config)# "
    ),
    # prefix length 0 in an IPv6 address, which IX rejects in the "no" form too
    "ipv6_prefix_length_zero": (
        b"ipv6 address 2001:db8:97:a::1/0\r\n"
        b"% Invalid prefix length; must be in range from 1 to 128.\r\n"
        b"IX3(config-GigaEthernet2.0)# "
    ),
    "no_ipv6_prefix_length_zero": (
        b"no ipv6 address 2001:db8:97:a::1/0\r\n"
        b"% Invalid prefix length; must be in range from 1 to 128.\r\n"
        b"IX3(config-GigaEthernet2.0)# "
    ),
    # an IPv6 address that the interface already has with another prefix
    # length, and one whose prefix another interface has
    "ipv6_address_assigned": (
        b"ipv6 address 2001:db8:99::1/48\r\n% 2001:db8:99::1/64 is assigned to BRI0.0.\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    "ipv6_same_prefix": (
        b"ipv6 address 2001:db8:99::2/64\r\n"
        b"% 2001:db8:99::1/64 on BRI0.0 has the same prefix.\r\n"
        b"IX3(config-USB-Serial0.0)# "
    ),
    "ipv6_address_with_autoconfig": (
        b"ipv6 address 2001:db8:97::1/64\r\n"
        b"% Address autoconfig is already configured. Disable address autoconfig.\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    "ipv6_autoconfig_with_address": (
        b"ipv6 address autoconfig\r\n"
        b"% Address is already configured. Remove all configured address.\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    "out_of_range": b"ip mtu 100\r\n% 100  -- Out of range.\r\nIX2(config-GigaEthernet2.0)# ",
    "out_of_range_with_range": (
        b"keepalive 31 1\r\n% 31  -- Out of range 1 to 30.\r\nIX2(config-GigaEthernet1)# "
    ),
    # "no redistribute bgp" with an AS number that the line does not have
    "invalid_as_number": (
        b"no redistribute bgp 65002\r\n% Invalid autonomous system number.\r\n"
        b"IX3(config-ospfv2-99)# "
    ),
    "invalid_number": b"redistribute bgp -1\r\n% -1  -- Invalid number.\r\nIX3(config-ospfv2-99)# ",
    "string_too_long": (
        b"cription "
        + b"x" * 38
        + b"\r\n"
        + b" " * 29
        + b"x" * 42
        + b"\r\n% "
        + b"x" * 80
        + b"  -- String too long.\r\nIX2(config-GigaEthernet2.0)# "
    ),
    # "no ip address" for an address that the interface does not have
    "address_not_assigned": (
        b"no ip address 10.99.0.9/30\r\n% 10.99.0.9 is not assigned on BRI0.0\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    # a secondary, or its removal, on an interface without a primary
    "secondary_without_primary": (
        b"ip address 10.99.0.1/30 secondary\r\n"
        b"% Secondary addresses not allowed without primary address\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    # the primary given as a secondary
    "primary_as_secondary": (
        b"no ip address 10.99.0.5/30 secondary\r\n"
        b"% 10.99.0.5 is assigned as primary address on BRI0.0\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    # "no area 0" while a virtual-link exists
    "backbone_area_with_virtual_link": (
        b"no area 0\r\n% Backbone area cannot be deleted, remove virtual-link first.\r\n"
        b"IX2(config-ospfv2-91)# "
    ),
    # forms of "ip address" on an interface that cannot use them, and the
    # removal of a DHCP client that is not there (IX2215 10.11.17)
    "ip_address_dhcp_on_ppp": (
        b"ip address dhcp\r\n% No dynamic address assign via DHCP for this interface\r\n"
        b"IX2(config-BRI0.0)# "
    ),
    "ip_address_ipcp_on_ethernet": (
        b"ip address ipcp\r\n% No dynamic address assign via IPCP for this interface\r\n"
        b"IX2(config-GigaEthernet2.0)# "
    ),
    "no_ip_address_dhcp_without_it": (
        b"no ip address dhcp receive-default distance 10 metric 5\r\n"
        b"% DHCP client is not enabled on this interface\r\n"
        b"IX2(config-GigaEthernet2.0)# "
    ),
    "invalid_command": (
        b"show nonexistent\r\n% nonexistent  -- Invalid command.\r\nIX2(config)# "
    ),
    "unnumbered_on_ethernet": (
        b"ip unnumbered Loopback0.0\r\n"
        b"% Point-to-point (non-multi-access) interfaces only\r\n"
        b"IX3(config-GigaEthernet1.0)# "
    ),
    "secondary_on_unnumbered": (
        b"ip address 10.99.0.5/30 secondary\r\n"
        b"% Secondary addresses not allowed with unnumbered\r\n"
        b"IX3(config-BRI0.0)# "
    ),
    "not_unnumbered": (
        b"no ip unnumbered\r\n% Interface is not unnumbered\r\nIX3(config-BRI0.0)# "
    ),
    # ip unnumbered without an interface, on an interface with ip vrf forwarding
    "unnumbered_without_interface_on_vrf": (
        b"ip unnumbered\r\n% Expects a subcommand or item selection.\r\n"
        b"IX3(config-BRI0.0)# "
    ),
}

# Responses to accepted lines, received the same way.
ACCEPTED = {
    "ip_mtu": b"ip mtu 1400\r\nIX2(config-GigaEthernet2.0)# ",
    "no_area_0": b"no area 0\r\nIX2(config-ospfv2-91)# ",
    "ip_address_secondary": b"ip address 10.99.0.5/30 secondary\r\nIX3(config-BRI0.0)# ",
    "description": b"description uplink to core\r\nIX2(config-GigaEthernet2.0)# ",
    "ip_address_31": b"ip address 10.99.0.1/31\r\nIX3(config-BRI0.0)# ",
    "ipv6_address_link_local": b"ipv6 address fe80::1/64\r\nIX3(config-BRI0.0)# ",
    "keepalive": b"keepalive 10 5\r\nIX2(config-GigaEthernet1)# ",
    "ip_unnumbered": b"ip unnumbered Loopback0.0\r\nIX3(config-BRI0.0)# ",
    "show_running_config_device": (
        b"show running-config device\r\ndevice GigaEthernet0\r\n!\r\n"
        b"device GigaEthernet1\r\n  keepalive 10 5\r\n!\r\ndevice GigaEthernet2\r\n!\r\n"
        b"device BRI0\r\n  isdn switch-type hsd128k\r\n!\r\n"
        b"device USB0\r\n  shutdown\r\nIX2(config)# "
    ),
    "redistribute_bgp": (
        b"redistribute bgp 65001 metric 7 route-map r3\r\nIX3(config-ospfv2-99)# "
    ),
}


def _is_error(response: bytes) -> bool:
    """Return whether network_cli treats the response as an error.

    network_cli fails the command when any pattern of terminal_stderr_re is
    found in the response.
    """
    return any(regex.search(response) for regex in TerminalModule.terminal_stderr_re)


@pytest.mark.parametrize("response", REJECTED.values(), ids=REJECTED.keys())
def test_rejected_line_is_an_error(response: bytes) -> None:
    """A line that IX rejects fails the command instead of reporting a change."""
    assert _is_error(response)


@pytest.mark.parametrize("response", ACCEPTED.values(), ids=ACCEPTED.keys())
def test_accepted_line_is_not_an_error(response: bytes) -> None:
    """A line that IX accepts, and the output of a show command, are not errors."""
    assert not _is_error(response)
