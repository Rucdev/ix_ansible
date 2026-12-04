# Copyright 2024 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""The Ospfv3 parser templates file.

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


def _tmplt_ospfv3_originate_default(config_data: dict) -> str | None:
    if "originate_default" in config_data:
        command = "originate-default"
        if "metric" in config_data["originate_default"]:
            command += " metric {metric}".format(**config_data["originate_default"])
        if "metric_type" in config_data["originate_default"]:
            command += " metric-type {metric_type}".format(
                **config_data["originate_default"],
            )
        if "route_map" in config_data["originate_default"]:
            command += " route-map {route_map}".format(
                **config_data["originate_default"],
            )
        if "tag" in config_data["originate_default"]:
            command += " tag {tag}".format(**config_data["originate_default"])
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
    # IX removes the line by the protocol and its process ID; the other options
    # may be left out (verified on IX2215 10.11.18).
    command = "redistribute {protocol}".format(**config_data)
    if "process_id" in config_data:
        command += " {process_id}".format(**config_data)
    return command


class Ospfv3Template(IxNetworkTemplate):
    """Parsers and command templates of the ix_ospfv3 module."""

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
                ^ipv6\srouter\sospf\s(?P<pid>\d+)
                $""",
                re.VERBOSE,
            ),
            "setval": "ipv6 router ospf {{ process_id }}",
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
            "name": "ranges",
            "getval": re.compile(
                r"""
                \s+area
                (\s(?P<area_id>\S+))
                (\srange)
                (\s(?P<address>\S+))
                (\s(?P<not_advertise>not-advertise))?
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
            "name": "distance",
            "getval": re.compile(
                r"""
                \s+distance
                # in any order: IX shows "intra-area inter-area external" and
                # omits the values that are 110
                (?:
                    \sexternal\s(?P<external>\S+)
                    |\sinter-area\s(?P<inter_area>\S+)
                    |\sintra-area\s(?P<intra_area>\S+)
                )*
                $""",
                re.VERBOSE,
            ),
            "setval": "distance"
            "{{ ' external ' + distance.external|string if distance.external is defined }}"
            "{{ ' inter-area ' + distance.inter_area|string if distance.inter_area is defined }}"
            "{{ ' intra-area ' + distance.intra_area|string if distance.intra_area is defined }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "distance": {
                            "external": "{{ external }}",
                            "inter_area": "{{ inter_area }}",
                            "intra_area": "{{ intra_area }}",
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
                \s(?P<interface>\S+)
                \sarea\s(?P<area>\S+)
                $""",
                re.VERBOSE,
            ),
            "setval": "network {{ interface }} area {{ area }}",
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "network": [
                            {
                                "interface": "{{ interface }}",
                                "area": "{{ area }}",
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
                # values (metric 1, metric-type 2, tag 0)
                (?:
                    \smetric\s(?P<metric>\S+)
                    |\smetric-type\s(?P<metric_type>\d)
                    |\sroute-map\s(?P<route_map>\S+)
                    |\stag\s(?P<tag>\d+)
                )*
                $""",
                re.VERBOSE,
            ),
            "setval": _tmplt_ospfv3_originate_default,
            "result": {
                "processes": {
                    "{{ pid }}": {
                        "originate_default": {
                            "metric": "{{ metric }}",
                            "metric_type": "{{ metric_type }}",
                            "route_map": "{{ route_map }}",
                            "tag": "{{ tag }}",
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
                \s(?P<protocol>connected|ospf|rip|static)
                (\s(?P<process_id>\d+))?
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
                                    "process_id": "{{ process_id }}",
                                    "set": "{{ True if process_id is undefined and metric is undefined"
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
