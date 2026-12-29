# Copyright 2022 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""The L3 Interfaces parser templates file.

This contains
a list of parser definitions and associated functions that
facilitates both facts gathering and native command generation for
the given network resource.
"""

from __future__ import annotations

import re

from typing import TYPE_CHECKING, ClassVar

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.network_template import (
    IxNetworkTemplate,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule


class L3InterfacesTemplate(IxNetworkTemplate):
    """Parsers and command templates of the ix_l3_interfaces module."""

    def __init__(
        self,
        lines: list[str] | None = None,
        module: AnsibleModule | None = None,
    ) -> None:
        """Set up the template with the parsers of the resource."""
        super().__init__(
            lines=lines,
            tmplt=self,
            module=module,
        )

    PARSERS: ClassVar[list] = [
        {
            "name": "name",
            "getval": re.compile(
                r"""^interface
                    (\s(?P<name>\S+))
                    $""",
                re.VERBOSE,
            ),
            "compval": "name",
            "setval": "interface {{ name }}",
            "result": {"{{ name }}": {"name": "{{ name }}"}},
            "shared": True,
        },
        {
            "name": "ipv4.address",
            # Only the form with an address. "ip address" also takes dhcp,
            # ipcp, map-e and v6pv instead of an address (CRM 10.11 p159),
            # which the parsers below read.
            "getval": re.compile(
                r"""\s+ip\saddress
                    (\s(?P<ipv4>\d+\.\d+\.\d+\.\d+/\d+))
                    (\s(?P<secondary>secondary))?
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip address {{ ipv4.address }}"
            "{{ ' secondary' if ipv4.secondary|d(False) else ''}}",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "address": "{{ ipv4 }}",
                            "secondary": "{{ True if secondary is defined }}",
                        },
                    ],
                },
            },
        },
        {
            # IX shows distance before metric (IX2215 10.11.17), and the Command
            # Reference Manual writes metric first, so either order is read.
            "name": "ipv4.dhcp",
            "getval": re.compile(
                r"""\s+ip\saddress
                    (\s(?P<dhcp>dhcp))
                    (\s(?P<receive_default>receive-default)
                        (\s(distance\s(?P<distance>\d+)|metric\s(?P<metric>\d+)))*
                    )?
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip address dhcp"
            "{{ ' receive-default' if ipv4.dhcp.receive_default|d(False) else '' }}"
            "{{ ' metric ' + ipv4.dhcp.metric|string if ipv4.dhcp.metric is defined else '' }}"
            "{{ ' distance ' + ipv4.dhcp.distance|string if ipv4.dhcp.distance is defined else '' }}",
            # removes the line whatever its options are (IX2215 10.11.17)
            "remval": "ip address dhcp",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "dhcp": {
                                "enable": "{{ True if dhcp is defined }}",
                                "receive_default": "{{ True if receive_default is defined }}",
                                "metric": "{{ metric }}",
                                "distance": "{{ distance }}",
                            },
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv4.ipcp",
            "getval": re.compile(
                r"""\s+ip\saddress
                    (\s(?P<ipcp>ipcp))
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip address ipcp",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "ipcp": "{{ True if ipcp is defined }}",
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv4.map_e",
            "getval": re.compile(
                r"""\s+ip\saddress
                    (\s(?P<map_e>map-e))
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip address map-e",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "map_e": "{{ True if map_e is defined }}",
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv4.v6pv",
            "getval": re.compile(
                r"""\s+ip\saddress\sv6pv\slan
                    (\s(?P<lan>\S+))
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip address v6pv lan {{ ipv4.v6pv.lan }}",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "v6pv": {"lan": "{{ lan }}"},
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv4.mtu",
            "getval": re.compile(
                r"""\s+ip\smtu
                    (\s(?P<mtu>\d+))
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip mtu {{ ipv4.mtu }}",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "mtu": "{{ mtu }}",
                        },
                    ],
                },
            },
        },
        {
            # The group is not called "name": the "name" of the interface line
            # is shared with every line of the interface and would replace it.
            "name": "ipv4.source_interface",
            "getval": re.compile(
                r"""\s+ip\sunnumbered
                    (\s(?P<source>\S+))?
                    $""",
                re.VERBOSE,
            ),
            "setval": "ip unnumbered"
            "{{ ' ' + ipv4.source_interface.name if ipv4.source_interface.name is defined else '' }}",
            "result": {
                "{{ name }}": {
                    "ipv4": [
                        {
                            "source_interface": {
                                "name": "{{ source }}",
                                "set": "{{ True if source is undefined }}",
                            },
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv6.address",
            # Only the form with an address, which has a colon. The other form
            # of "ipv6 address" is autoconfig (CRM 10.11 p210), which the
            # ipv6.autoconfig parser reads.
            "getval": re.compile(
                r"""\s+ipv6\saddress
                    (\s(?P<ipv6>\S*:\S*/\d+))
                    (\s(?P<anycast>anycast))?
                    (\s(?P<eui>eui-64))?
                    $""",
                re.VERBOSE,
            ),
            "setval": "ipv6 address {{ ipv6.address }}{{ ' anycast' if ipv6.anycast|d(False) else ''}}"
            "{{' eui-64' if ipv6.eui|d(False) else ''}}",
            "result": {
                "{{ name }}": {
                    "ipv6": [
                        {
                            "address": "{{ ipv6 }}",
                            "anycast": "{{ True if anycast is defined }}",
                            "eui": "{{ True if eui is defined }}",
                        },
                    ],
                },
            },
        },
        {
            "name": "ipv6.autoconfig",
            "getval": re.compile(
                r"""\s+ipv6\saddress
                    (\s(?P<enable>autoconfig))
                    (\s(?P<default>receive-default))?
                    $""",
                re.VERBOSE,
            ),
            "setval": "{{ 'ipv6 address autoconfig' if ipv6.autoconfig.enable|d(False) or ipv6.autoconfig.default|d(False) else ''}}"
            "{{ ' receive-default' if ipv6.autoconfig.default|d(False) else ''}}",
            "result": {
                "{{ name }}": {
                    "ipv6": [
                        {
                            "autoconfig": {
                                "enable": "{{ True if enable is defined }}",
                                "default": "{{ True if default is defined }}",
                            },
                        },
                    ],
                },
            },
        },
    ]
