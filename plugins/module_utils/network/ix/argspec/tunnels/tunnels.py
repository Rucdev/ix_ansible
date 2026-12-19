# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The arg spec for the ix_tunnels module."""

from typing import ClassVar


class TunnelsArgs:
    """The arg spec for the ix_tunnels module."""

    argument_spec: ClassVar[dict] = {
        "config": {
            "type": "list",
            "elements": "dict",
            "options": {
                "name": {"required": True, "type": "str"},
                "mode": {
                    "type": "str",
                    "choices": [
                        "gre",
                        "ether-ip",
                        "4-over-4",
                        "4-over-6",
                        "6-over-4",
                        "6-over-6",
                    ],
                },
                "delivery": {"type": "str", "choices": ["ip", "ipv6"]},
                "destination": {"type": "str"},
                "source": {"type": "str"},
                "outgoing_interface": {"type": "str"},
                "adjust_mtu": {
                    "type": "dict",
                    "options": {
                        "enabled": {"type": "bool"},
                        "size": {"type": "int"},
                    },
                },
                "df_bit": {"type": "str", "choices": ["auto", "ignore", "off", "on"]},
                "key": {"type": "int", "no_log": False},
                "checksum": {"type": "bool"},
                "sequence_number": {"type": "bool"},
                "keepalive": {
                    "type": "dict",
                    "options": {
                        "enabled": {"type": "bool"},
                        "period": {"type": "int"},
                        "retries": {"type": "int"},
                        "recoveries": {"type": "int"},
                    },
                },
            },
        },
        "running_config": {"type": "str"},
        "state": {
            "choices": [
                "merged",
                "replaced",
                "overridden",
                "deleted",
                "rendered",
                "gathered",
                "parsed",
            ],
            "default": "merged",
            "type": "str",
        },
    }
