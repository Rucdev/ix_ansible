#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


# utils


"""Validation helpers for addresses and interface names, and other helpers."""

from __future__ import annotations

import ipaddress
import re

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# An address with a prefix length, "<address>/<length>", splits into two parts.
ADDRESS_PARTS = 2
IPV4_MAX_PREFIX_LENGTH = 32
# "ipv6 address" takes prefix length 1 to 128 (10.11 Command Reference), and
# IX rejects 0 with "% Invalid prefix length".
IPV6_MIN_PREFIX_LENGTH = 1
IPV6_MAX_PREFIX_LENGTH = 128
# A prefix length is a decimal number without leading zeros, of up to 2 digits
# for IPv4 and up to 3 digits for IPv6. IX accepts "/024" but stores it as "/24",
# so a value with leading zeros would never match the device config.
IPV4_PREFIX_LENGTH_RE = re.compile(r"0|[1-9][0-9]?")
IPV6_PREFIX_LENGTH_RE = re.compile(r"0|[1-9][0-9]{0,2}")

# The interface and device types as IX shows them: the interfaces in
# "Interface internal configuration" (an appendix of the 10.11 Function
# Description), and the devices that the 10.11 manuals name in their examples.
# IX takes a type in any case and shows it like this (verified on IX2215
# 10.11.18 for the types it has).
INTERFACE_TYPES = {
    shown.lower(): shown
    for shown in (
        "BRI",
        "BVI",
        "Dialer",
        "FastEthernet",
        "GigaEthernet",
        "Loopback",
        "Null",
        "Serial",
        "Tunnel",
        "USB",
        "USB-Serial",
    )
}
INTERFACE_TYPE_RE = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)?")


def validate_ipv4(module: AnsibleModule, value: str) -> None:
    """Fail the module unless value is an IPv4 address with a prefix length up to 32."""
    if not value:
        return

    parts = value.split("/")
    if len(parts) != ADDRESS_PARTS:
        module.fail_json(
            msg=f"address format is <ipv4 address>/<mask>, got invalid format {value}",
        )
        return

    address, length = parts
    if (
        not IPV4_PREFIX_LENGTH_RE.fullmatch(length)
        or int(length) > IPV4_MAX_PREFIX_LENGTH
    ):
        module.fail_json(
            msg=f"invalid value for mask: {length}, mask should be in range 0-32",
        )
        return

    try:
        ipaddress.IPv4Address(address)
    except ValueError:
        module.fail_json(
            msg=f"invalid value for address: {address}, address should be an IPv4 address",
        )


def validate_ipv6(module: AnsibleModule, value: str) -> None:
    """Fail the module unless value is an IPv6 address with a prefix length from 1 to 128."""
    if not value:
        return

    parts = value.split("/")
    if len(parts) != ADDRESS_PARTS:
        module.fail_json(
            msg=f"address format is <ipv6 address>/<mask>, got invalid format {value}",
        )
        return

    address, length = parts
    if (
        not IPV6_PREFIX_LENGTH_RE.fullmatch(length)
        or not IPV6_MIN_PREFIX_LENGTH <= int(length) <= IPV6_MAX_PREFIX_LENGTH
    ):
        module.fail_json(
            msg=f"invalid value for mask: {length}, mask should be in range 1-128",
        )
        return

    try:
        ipaddress.IPv6Address(address)
    except ValueError:
        module.fail_json(
            msg=f"invalid value for address: {address}, address should be an IPv6 address",
        )


def validate_interface_name(module: AnsibleModule, name: str, where: str) -> None:
    """Fail the module if the type in an interface or device name is not written as IX shows it.

    IX changes the case of the type, such as bri0.0 to BRI0.0 (verified on
    IX2215 10.11.18), so a name written otherwise never matches the
    running-config. The module would send the configuration on every run, and
    where the name is a value, such as a passive interface, replaced would
    remove the configuration that has the shown name.

    Only the case of the types in INTERFACE_TYPES is checked. Other mistakes,
    other types and other names that IX takes for an interface are left to IX.
    """
    written = INTERFACE_TYPE_RE.match(name)
    if not written:
        return
    shown = INTERFACE_TYPES.get(written.group().lower())
    if shown and written.group() != shown:
        module.fail_json(
            msg=f"{where}: {name} has the type {written.group()}, which IX shows as "
            f"{shown}; write {shown}{name[written.end() :]}",
        )


def remove_defaults(options: dict, defaults: dict) -> None:
    """Remove the options whose value is their default in the command reference.

    IX does not show such a value in the running-config, so the module could
    never read it back and would send it on every run. A value equal to the
    default is therefore the same as not specifying the option.
    """
    for key, default in defaults.items():
        if key in options and options[key] == default:
            del options[key]
