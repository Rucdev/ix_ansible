# Copyright 2024 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""The Ospfv2 parser templates file.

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


def _tmplt_ospf_virtual_link(config_data: dict) -> str:
    # if "virtual_links" in config_data:
    virtual_links_data = config_data
    command = "area {area_id} virtual-link {address}".format(**virtual_links_data)
    if "dead_interval" in virtual_links_data:
        command += " dead-interval {dead_interval}".format(**virtual_links_data)
    if "hello_interval" in virtual_links_data:
        command += " hello-interval {hello_interval}".format(**virtual_links_data)
    if "retransmit_interval" in virtual_links_data:
        command += " retransmit-interval {retransmit_interval}".format(
            **virtual_links_data,
        )
    if "transmit_delay" in virtual_links_data:
        command += " transmit-delay {transmit_delay}".format(**virtual_links_data)
    if "authentication" in config_data:
        authentication_data = virtual_links_data["authentication"]
        if authentication_data.get("auth_type") == "text":
            command += " authentication authentication-key {text_password}".format(
                **authentication_data,
            )
        elif authentication_data.get("auth_type") == "message-digest":
            command += " authentication message-digest message-digest-key {message_digest_key_id} {message_digest_password}".format(
                **authentication_data,
            )
    return command


def _tmplt_ospf_originate_default(config_data: dict) -> str | None:
    """Return the originate-default line with only the options that have a value."""
    if "originate_default" not in config_data:
        return None
    originate_default = config_data["originate_default"]
    command = "originate-default"
    if originate_default.get("always"):
        command += " always"
    if "metric" in originate_default:
        command += " metric {metric}".format(**originate_default)
    if "metric_type" in originate_default:
        command += " metric-type {metric_type}".format(**originate_default)
    if "route_map" in originate_default:
        command += " route-map {route_map}".format(**originate_default)
    return command


def _tmplt_ospf_area_nssa(config_data: dict) -> str | None:
    if "nssa" in config_data:
        nssa_data = config_data["nssa"]
        command = "area {area_id} nssa".format(**config_data)
        if nssa_data.get("no_summary"):
            command += " no-summary"
        if "stability_interval" in nssa_data:
            command += " stability-interval {stability_interval}".format(**nssa_data)
        if nssa_data.get("translate"):
            command += " translate"
        if "default_metric" in nssa_data:
            command += " default-metric {default_metric}".format(**nssa_data)
        if "default_metric_type" in nssa_data:
            command += " default-metric-type {default_metric_type}".format(**nssa_data)
        return command
    return None


# The options in the order that IX shows them in the running-config
# (verified on IX2215 10.11.18).
REDISTRIBUTE_OPTIONS = (
    ("metric", "metric"),
    ("metric_type", "metric-type"),
    ("route_map", "route-map"),
    ("tag", "tag"),
)


def _tmplt_redistribute(config_data: dict) -> str:
    command = _tmplt_redistribute_remove(config_data)
    for option, keyword in REDISTRIBUTE_OPTIONS:
        if option in config_data:
            command += f" {keyword} {config_data[option]}"
    return command


def _tmplt_redistribute_remove(config_data: dict) -> str:
    # IX removes the line by the protocol and its AS number; the other options
    # may be left out (verified on IX2215 10.11.18).
    command = "redistribute {protocol}".format(**config_data)
    if "as_number" in config_data:
        command += " {as_number}".format(**config_data)
    return command


class Ospfv2Template(IxNetworkTemplate):
    """Parsers and command templates of the ix_ospfv2 module."""

    def __init__(
        self,
        lines: list[str] | None = None,
        module: AnsibleModule | None = None,
    ) -> None:
        """Set up the template with the parsers of the resource."""
        super().__init__(lines=lines, tmplt=self, module=module)

    PARSERS: ClassVar[list] = [
        {
            "name": "pid",
            "getval": re.compile(
                r"""
                ^ip\srouter\sospf
                (\s(?P<pid>\d+))
                $""",
                re.VERBOSE,
            ),
            "setval": "ip router ospf {{ process_id }}",
            "result": {
                "processes": {
                    "{{ pid }}": {"process_id": "{{ pid | int }}"},
                },
            },
            "shared": True,
        },
        {
            "name": "area_id",
            "getval": re.compile(
                r"""
                \s+area
                (\s(?P<area_id>\S+))
                $""",
                re.VERBOSE,
            ),
            "setval": "area {{ area_id }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "default_cost",
            "getval": re.compile(
                r"""
                \s+area\s(?P<area_id>\S+)
                \sdefault-cost
                (\s(?P<default_cost>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "area {{ area_id }} default-cost {{ default_cost }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                                "default_cost": "{{ default_cost }}",
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "nssa",
            "getval": re.compile(
                r"""
                \s+area\s(?P<area_id>\S+)
                \s(?P<nssa>nssa)
                (\s(?P<no_summary>no-summary))?
                (\sstability-interval\s(?P<stability_interval>\d+))?
                (\s(?P<translate>translate))?
                (\sdefault-metric\s(?P<default_metric>\d+))?
                (\sdefault-metric-type\s(?P<default_metric_type>\d))?
                $""",
                re.VERBOSE,
            ),
            "setval": _tmplt_ospf_area_nssa,
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                                "nssa": {
                                    "set": "{{ True if nssa is defined }}",
                                    "no_summary": "{{ True if no_summary is defined }}",
                                    "stability_interval": "{{ stability_interval }}",
                                    "translate": "{{ True if translate is defined }}",
                                    "default_metric": "{{ default_metric }}",
                                    "default_metric_type": "{{ default_metric_type }}",
                                },
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "ranges",
            "getval": re.compile(
                r"""
                \s+area
                (\s(?P<area_id>\S+))
                (\srange\s(?P<address>\S+))
                (\s(?:advertise|(?P<not_advertise>not-advertise)))?
                $""",
                re.VERBOSE,
            ),
            "setval": "area {{ area_id }} range {{ address }} {{ 'advertise' if advertise else 'not-advertise' }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                                "ranges": [
                                    {
                                        "address": "{{ address }}",
                                        "advertise": "{{ False if not_advertise is defined else True }}",
                                    },
                                ],
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "stub",
            "getval": re.compile(
                r"""
                \s+area
                (\s(?P<area_id>\S+))
                (\s(?P<stub>stub))?
                (\s(?P<no_sum>no-summary))?
                $""",
                re.VERBOSE,
            ),
            "setval": "area {{ area_id }} stub"
            "{{ (' no-summary') if stub.no_summary is defined and stub.no_summary else '' }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                                "stub": {
                                    "set": "{{ True if stub is defined }}",
                                    "no_summary": "{{ True if no_sum is defined }}",
                                },
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "virtual_links",
            "getval": re.compile(
                r"""
                \s+area
                (\s(?P<area_id>\S+))
                \svirtual-link
                (\s(?P<address>\S+))?
                (\shello-interval\s(?P<hello_interval>\S+))?
                (\sdead-interval\s(?P<dead_interval>\S+))?
                (\sretransmit-interval\s(?P<retransmit_interval>\S+))?
                (\stransmit-delay\s(?P<transmit_delay>\S+))?
                (\s(?P<authentication>authentication)(\s(?P<auth_type>\S+))?)?
                (\sauthentication-key\s(?P<password>\S+))?
                (\smessage-digest-key\s(?P<message_digest_key_id>\d+)\s(?P<message_digest_password>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": _tmplt_ospf_virtual_link,
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "areas": {
                            "{{ area_id }}": {
                                "area_id": "{{ area_id }}",
                                "virtual_links": [
                                    {
                                        "address": "{{ address }}",
                                        "authentication": {
                                            "auth_type": "{{ auth_type if auth_type is defined else 'text' if authentication is defined }}",
                                            "text_password": "{{ password }}",
                                            "message_digest_key_id": "{{ message_digest_key_id }}",
                                            "message_digest_password": "{{ message_digest_password }}",
                                        },
                                        "hello_interval": "{{ hello_interval }}",
                                        "dead_interval": "{{ dead_interval }}",
                                        "retransmit_interval": "{{ retransmit_interval }}",
                                        "transmit_delay": "{{ transmit_delay }}",
                                    },
                                ],
                            },
                        },
                    },
                },
            },
        },
        {
            "name": "compatible",
            "getval": re.compile(
                r"""
                \s+compatible(\s(?P<rfc1583>rfc1583))
                $""",
                re.VERBOSE,
            ),
            # Compared as a bool: true sends "compatible rfc1583", false sends
            # "no compatible rfc1583" only when the device has the line.
            # IX has no other keyword after "compatible".
            "setval": "compatible rfc1583",
            "compval": "compatible.rfc1583",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "compatible": {
                            "rfc1583": "{{ true if rfc1583 is defined }}",
                        },
                    },
                },
            },
        },
        {
            "name": "default_metric",
            "getval": re.compile(
                r"""
                \s+default-metric\s(?P<metric>\S+)
                $""",
                re.VERBOSE,
            ),
            "setval": "default-metric {{ default_metric }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "default_metric": "{{ metric }}",
                    },
                },
            },
        },
        {
            "name": "distance",
            "getval": re.compile(
                r"""
                \s+distance
                # in any order: IX omits the values that are 110, and
                # ix_ospfv3 shows them in another order
                (?:
                    \sexternal\s(?P<external>\S+)
                    |\sinter-area\s(?P<inter_area>\S+)
                    |\sintra-area\s(?P<intra_area>\S+)
                    |\snssa-external\s(?P<nssa_external>\S+)
                )*
                $""",
                re.VERBOSE,
            ),
            "setval": "distance"
            "{{ ' external ' + distance.external|string if distance.external is defined }}"
            "{{ ' inter-area ' + distance.inter_area|string if distance.inter_area is defined }}"
            "{{ ' intra-area ' + distance.intra_area|string if distance.intra_area is defined }}"
            "{{ ' nssa-external ' + distance.nssa_external|string if distance.nssa_external is defined }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "distance": {
                            "external": "{{ external }}",
                            "inter_area": "{{ inter_area }}",
                            "intra_area": "{{ intra_area }}",
                            "nssa_external": "{{ nssa_external }}",
                        },
                    },
                },
            },
        },
        {
            "name": "distribute_list",
            "getval": re.compile(
                r"""
                \s+distribute-list\s(?P<type>\S+)\s(?P<name>\S+)
                $""",
                re.VERBOSE,
            ),
            "setval": "distribute-list"
            " {{ 'prefix' if distribute_list.type == 'prefix' else 'route-map' }}"
            " {{ distribute_list.name }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "distribute_list": {
                            "type": "{{ type }}",
                            "name": "{{ name }}",
                        },
                    },
                },
            },
        },
        {
            "name": "network",
            "getval": re.compile(
                r"""
                \s+network
                \s(?P<address>\S+)
                \sarea\s(?P<area>\S+)
                $""",
                re.VERBOSE,
            ),
            "setval": "network {{ address }} area {{ area }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "network": [
                            {
                                "address": "{{ address }}",
                                "area": "{{ area }}",
                            },
                        ],
                    },
                },
            },
        },
        {
            "name": "nssa_ranges",
            "getval": re.compile(
                r"""
                \s+nssa-range
                \s(?P<range>\S+)
                (\s(?P<not_advertise>not-advertise))?
                (\stag\s(?P<tag>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "nssa-range {{ range }}{{ ' not-advertise' if not_advertise|d(False) }}{{ ' tag ' + tag if tag is defined }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "nssa_ranges": [
                            {
                                "range": "{{ range }}",
                                "not_advertise": "{{ True if not_advertise is defined }}",
                                "tag": "{{ tag if tag is defined }}",
                            },
                        ],
                    },
                },
            },
        },
        {
            "name": "originate_default",
            "getval": re.compile(
                r"""
                \s+originate-default
                # in any order and each one optional: IX omits the default
                # values (metric 1, metric-type 2)
                (?:
                    \s(?P<always>always)
                    |\smetric\s(?P<metric>\S+)
                    |\smetric-type\s(?P<metric_type>\d)
                    |\sroute-map\s(?P<route_map>\S+)
                )*
                $""",
                re.VERBOSE,
            ),
            "setval": _tmplt_ospf_originate_default,
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "originate_default": {
                            "always": "{{ True if always is defined }}",
                            "metric": "{{ metric }}",
                            "metric_type": "{{ metric_type }}",
                            "route_map": "{{ route_map }}",
                        },
                    },
                },
            },
        },
        {
            "name": "passive_interfaces",
            "getval": re.compile(
                r"""
                \s+passive-interface
                (\s(?P<interface>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "passive-interface {{ interface }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "passive_interfaces": [
                            "{{ interface }}",
                        ],
                    },
                },
            },
        },
        {
            "name": "redistribute",
            "getval": re.compile(
                r"""
                \s+redistribute
                \s(?P<protocol>bgp|connected|rip|static)
                (\s(?P<as_number>\d+))?
                (\smetric\s(?P<metric>\d+))?
                (\smetric-type\s(?P<metric_type>\d))?
                (\sroute-map\s(?P<route_map>\S+))?
                (\stag\s(?P<tag>\d+))?
                $""",
                re.VERBOSE,
            ),
            "setval": _tmplt_redistribute,
            "remval": _tmplt_redistribute_remove,
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "redistribute": [
                            {
                                "{{ protocol }}": {
                                    "as_number": "{{ as_number }}",
                                    "set": "{{ True if as_number is undefined and metric is undefined"
                                    " and metric_type is undefined and route_map is undefined"
                                    " and tag is undefined }}",
                                    "metric": "{{ metric }}",
                                    "metric_type": "{{ metric_type }}",
                                    "route_map": "{{ route_map }}",
                                    "tag": "{{ tag }}",
                                },
                            },
                        ],
                    },
                },
            },
        },
        {
            "name": "rib",
            "getval": re.compile(
                r"""
                \s+rib
                (\smax-entries\s(?P<max_entries>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "rib max-entries {{ rib.max_entries }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "rib": {
                            "max_entries": "{{ max_entries }}",
                        },
                    },
                },
            },
        },
        {
            "name": "router_id",
            "getval": re.compile(
                r"""
                \s+router-id
                (\s(?P<router_id>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "router-id {{ router_id }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "router_id": "{{ router_id }}",
                    },
                },
            },
        },
        {
            "name": "timers",
            "getval": re.compile(
                r"""
                \s+timers
                (\sdelay\s(?P<delay>\S+))?
                (\shold\s(?P<hold>\S+))?
                $""",
                re.VERBOSE,
            ),
            "setval": "timers"
            "{{ ' delay ' + timers.delay|string if timers.delay is defined else '' }}"
            "{{ ' hold ' + timers.hold|string if timers.hold is defined else '' }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "timers": {
                            "delay": "{{ delay }}",
                            "hold": "{{ hold }}",
                        },
                    },
                },
            },
        },
    ]
