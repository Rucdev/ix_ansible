# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The ix tunnels fact class.

It is in this file the configuration is collected from the device
for a given resource, parsed, and the facts tree is populated
based on the configuration.
"""

from __future__ import annotations

import re

from typing import TYPE_CHECKING

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common import (
    utils,
)

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.tunnels.tunnels import (
    TunnelsArgs,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.tunnels import (
    TunnelsTemplate,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule
    from ansible.module_utils.connection import Connection

# The tunnel modes that the module manages. Tunnels in another mode (IPsec,
# MAP-E, L2TP, mGRE, IPv6 Provisioning, ...) are left out of the facts, so
# that no state changes them unless they are given in config.
SUPPORTED_MODE = re.compile(
    r"^\s+tunnel\smode\s"
    r"(?:(?:gre|ether-ip)\s(?:ip|ipv6)|4-over-4|4-over-6|6-over-4|6-over-6)$",
)


class TunnelsFacts:
    """The ix tunnels fact class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Keep the module and the argument spec of the resource."""
        self._module = module
        self.argument_spec = TunnelsArgs.argument_spec

    def get_tunnels_data(self, connection: Connection) -> str:
        """Return the running config of the interfaces."""
        return connection.configure_get("show running-config interface")

    @staticmethod
    def preprocess_lines(lines: list[str]) -> list[str]:
        """Return the lines of the Tunnel interface blocks in a supported mode.

        A block without "tunnel mode" is kept, with the interface name only.
        A block in a mode that the module does not manage is dropped.
        """
        blocks = []
        block = None
        for line in lines:
            if line and not line[0].isspace():
                block = [line] if line.startswith("interface Tunnel") else None
                if block is not None:
                    blocks.append(block)
            elif block is not None:
                block.append(line)

        filtered = []
        for block in blocks:
            modes = [
                line for line in block[1:] if line.lstrip().startswith("tunnel mode ")
            ]
            if all(SUPPORTED_MODE.match(line) for line in modes):
                filtered.extend(block)
        return filtered

    def populate_facts(
        self,
        connection: Connection,
        ansible_facts: dict,
        data: str | None = None,
    ) -> dict:
        """Populate the facts for the tunnels.

        :param connection: the device connection
        :param ansible_facts: Facts dictionary
        :param data: previously collected conf
        :rtype: dictionary
        :returns: facts.
        """
        if not data:
            data = self.get_tunnels_data(connection)

        tunnels_parser = TunnelsTemplate(
            lines=self.preprocess_lines(data.splitlines()),
            module=self._module,
        )
        objs = sorted(
            tunnels_parser.parse().values(),
            key=lambda k, sk="name": k[sk],
        )

        ansible_facts["ansible_network_resources"].pop("tunnels", None)
        params = utils.remove_empties(
            tunnels_parser.validate_config(
                self.argument_spec,
                {"config": objs},
                redact=True,
            ),
        )
        ansible_facts["ansible_network_resources"].update(
            {"tunnels": params.get("config", [])},
        )
        return ansible_facts
