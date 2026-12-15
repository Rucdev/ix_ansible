#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The ix interfaces fact class.

It is in this file the configuration is collected from the device
for a given resource, parsed, and the facts tree is populated
based on the configuration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common import (
    utils,
)

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.interfaces.interfaces import (
    InterfacesArgs,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.interfaces import (
    InterfacesTemplate,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule
    from ansible.module_utils.connection import Connection


class InterfacesFacts:
    """The ios interfaces facts class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Keep the module and the argument spec of the resource."""
        self._module = module
        self.argument_spec = InterfacesArgs.argument_spec

    def get_interfaces_data(self, connection: Connection) -> str:
        """Return the running config of the device."""
        return connection.configure_get("show running-config interface")

    def preprocess_lines(self, lines: list[str]) -> list[str]:
        """Keep only the lines of the interface blocks.

        A full running-config also has blocks such as ``device USB0`` whose
        sub-commands (``shutdown``, ``description``) the parsers would take
        for the ones of an interface.

        :param lines: A list of configuration lines.

        :rtypes: list
        :returns: lines
        """
        in_interface = False
        filtered_lines = []

        for line in lines:
            if line and not line[0].isspace():
                in_interface = line.startswith("interface ")
            if in_interface:
                filtered_lines.append(line)
        return filtered_lines

    def populate_facts(
        self,
        connection: Connection,
        ansible_facts: dict,
        data: str | None = None,
    ) -> dict:
        """Populate the facts for Interfaces network resource.

        :param connection: the device connection
        :param ansible_facts: Facts dictionary
        :param data: previously collected conf

        :rtype: dictionary
        :returns: facts
        """
        if not data:
            data = self.get_interfaces_data(connection)

        # parse native config using the Interfaces template
        interfaces_parser = InterfacesTemplate(
            lines=self.preprocess_lines(data.splitlines()),
            module=self._module,
        )
        objs = sorted(
            interfaces_parser.parse().values(),
            key=lambda k, sk="name": k[sk],
        )

        # IX shows "shutdown" or "no shutdown" for every interface with an
        # administrative state and neither for Loopback and Null (IX2215
        # 10.11.18). The argspec default of enabled must not fill it in for
        # an interface that shows neither line.
        without_state = {obj["name"] for obj in objs if "enabled" not in obj}

        ansible_facts["ansible_network_resources"].pop("interfaces", None)
        facts = {"interfaces": []}
        params = utils.remove_empties(
            interfaces_parser.validate_config(
                self.argument_spec,
                {"config": objs},
                redact=True,
            ),
        )
        for entry in params.get("config", []):
            if entry["name"] in without_state:
                del entry["enabled"]

        facts["interfaces"] = params.get("config", [])
        ansible_facts["ansible_network_resources"].update(facts)

        return ansible_facts
