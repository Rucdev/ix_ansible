#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


# utils


"""Address validation helpers."""

from __future__ import annotations

import ipaddress
import re

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# An address with a prefix length, "<address>/<length>", splits into two parts.
ADDRESS_PARTS = 2
IPV4_MAX_PREFIX_LENGTH = 32
IPV6_MAX_PREFIX_LENGTH = 128
PREFIX_LENGTH_RE = re.compile(r"[0-9]+")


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
    if not PREFIX_LENGTH_RE.fullmatch(length) or int(length) > IPV4_MAX_PREFIX_LENGTH:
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


def validate_ipv6(value: str, module: AnsibleModule) -> None:
    """Fail the module unless value is an IPv6 address with a prefix length up to 128."""
    if not value:
        return

    parts = value.split("/")
    if len(parts) != ADDRESS_PARTS:
        module.fail_json(
            msg=f"address format is <ipv6 address>/<mask>, got invalid format {value}",
        )
        return

    address, length = parts
    if not PREFIX_LENGTH_RE.fullmatch(length) or int(length) > IPV6_MAX_PREFIX_LENGTH:
        module.fail_json(
            msg=f"invalid value for mask: {length}, mask should be in range 0-128",
        )
        return

    try:
        ipaddress.IPv6Address(address)
    except ValueError:
        module.fail_json(
            msg=f"invalid value for address: {address}, address should be an IPv6 address",
        )
