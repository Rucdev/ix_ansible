# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The Tunnels parser templates file.

This contains
a list of parser definitions and associated functions that
facilitates both facts gathering and native command generation for
the given network resource.

The lines are the "tunnel" sub-commands of "interface TunnelN.N" as IX2215
(10.11.18) shows them. IX hides the defaults: "df-bit off", "adjust-mtu
auto" and the keepalive period 10, retries 3 and recoveries 3.
"""

from __future__ import annotations

import re

from typing import TYPE_CHECKING, ClassVar

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.network_template import (
    IxNetworkTemplate,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule


class TunnelsTemplate(IxNetworkTemplate):
    """Parsers and command templates of the ix_tunnels module."""

    def __init__(
        self,
        lines: list[str] | None = None,
        module: AnsibleModule | None = None,
    ) -> None:
        """Set up the template with the parsers of the resource."""
        super().__init__(lines=lines, tmplt=self, module=module)

    PARSERS: ClassVar[list] = [
        {
            "name": "interface",
            "getval": re.compile(
                r"""
                ^interface\s(?P<name>Tunnel\S+)$""",
                re.VERBOSE,
            ),
            "setval": "interface {{ name }}",
            "result": {
                "{{ name }}": {
                    "name": "{{ name }}",
                },
            },
            "shared": True,
        },
        {
            # gre and ether-ip take the delivery protocol, the others not.
            # "no tunnel mode" removes every tunnel setting of the interface.
            "name": "mode",
            "getval": re.compile(
                r"""
                ^\s+tunnel\smode
                \s(?P<mode>gre|ether-ip|4-over-4|4-over-6|6-over-4|6-over-6)
                (\s(?P<delivery>ip|ipv6))?$""",
                re.VERBOSE,
            ),
            "setval": "tunnel mode {{ mode }}"
            "{{ ' ' ~ delivery if delivery is defined else '' }}",
            "remval": "tunnel mode",
            "result": {
                "{{ name }}": {
                    "mode": "{{ mode }}",
                    "delivery": "{{ delivery }}",
                },
            },
        },
        {
            # IX writes a host name as "fqdn NAME"; the config class sets
            # fqdn for a destination that is not an IP address.
            "name": "destination",
            "getval": re.compile(
                r"""
                ^\s+tunnel\sdestination
                \s(fqdn\s)?(?P<destination>\S+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel destination "
            "{{ 'fqdn ' if fqdn | default(false) else '' }}{{ destination }}",
            "remval": "tunnel destination",
            "result": {
                "{{ name }}": {
                    "destination": "{{ destination }}",
                },
            },
        },
        {
            "name": "source",
            "getval": re.compile(
                r"""
                ^\s+tunnel\ssource\s(?P<source>\S+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel source {{ source }}",
            "remval": "tunnel source",
            "result": {
                "{{ name }}": {
                    "source": "{{ source }}",
                },
            },
        },
        {
            "name": "outgoing_interface",
            "getval": re.compile(
                r"""
                ^\s+tunnel\soutgoing-interface\s(?P<outgoing_interface>\S+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel outgoing-interface {{ outgoing_interface }}",
            "remval": "tunnel outgoing-interface",
            "result": {
                "{{ name }}": {
                    "outgoing_interface": "{{ outgoing_interface }}",
                },
            },
        },
        {
            "name": "adjust_mtu",
            "getval": re.compile(
                r"""
                ^\s+tunnel\sadjust-mtu\s(?P<size>\d+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel adjust-mtu {{ adjust_mtu.size }}",
            "result": {
                "{{ name }}": {
                    "adjust_mtu": {
                        "size": "{{ size }}",
                    },
                },
            },
        },
        {
            # "no tunnel adjust-mtu" turns the adjustment off; IX then shows
            # this line. The default (auto) is not shown.
            "name": "adjust_mtu_disabled",
            "getval": re.compile(
                r"""
                ^\s+no\stunnel\sadjust-mtu$""",
                re.VERBOSE,
            ),
            "setval": "no tunnel adjust-mtu",
            "result": {
                "{{ name }}": {
                    "adjust_mtu": {
                        "enabled": "False",
                    },
                },
            },
        },
        {
            "name": "df_bit",
            "getval": re.compile(
                r"""
                ^\s+tunnel\sdf-bit\s(?P<df_bit>\S+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel df-bit {{ df_bit }}",
            "remval": "tunnel df-bit",
            "result": {
                "{{ name }}": {
                    "df_bit": "{{ df_bit }}",
                },
            },
        },
        {
            "name": "key",
            "getval": re.compile(
                r"""
                ^\s+tunnel\skey\s(?P<key>\d+)$""",
                re.VERBOSE,
            ),
            "setval": "tunnel key {{ key }}",
            "remval": "tunnel key",
            "result": {
                "{{ name }}": {
                    "key": "{{ key }}",
                },
            },
        },
        {
            "name": "checksum",
            "getval": re.compile(
                r"""
                ^\s+tunnel\schecksum$""",
                re.VERBOSE,
            ),
            "setval": "tunnel checksum",
            "result": {
                "{{ name }}": {
                    "checksum": "True",
                },
            },
        },
        {
            "name": "sequence_number",
            "getval": re.compile(
                r"""
                ^\s+tunnel\ssequence-number$""",
                re.VERBOSE,
            ),
            "setval": "tunnel sequence-number",
            "result": {
                "{{ name }}": {
                    "sequence_number": "True",
                },
            },
        },
        {
            # One line with the values that are not the defaults. Entering
            # "tunnel keepalive ..." replaces the whole line, so the config
            # class always sends all of them.
            "name": "keepalive",
            "getval": re.compile(
                r"""
                ^\s+tunnel\skeepalive
                (\speriod\s(?P<period>\d+))?
                (\sretries\s(?P<retries>\d+))?
                (\srecoveries\s(?P<recoveries>\d+))?$""",
                re.VERBOSE,
            ),
            "setval": "tunnel keepalive"
            "{{ ' period ' ~ keepalive.period if keepalive.period is defined else '' }}"
            "{{ ' retries ' ~ keepalive.retries if keepalive.retries is defined else '' }}"
            "{{ ' recoveries ' ~ keepalive.recoveries if keepalive.recoveries is defined else '' }}",
            "remval": "tunnel keepalive",
            "result": {
                "{{ name }}": {
                    "keepalive": {
                        "enabled": "True",
                        "period": "{{ period }}",
                        "retries": "{{ retries }}",
                        "recoveries": "{{ recoveries }}",
                    },
                },
            },
        },
    ]
