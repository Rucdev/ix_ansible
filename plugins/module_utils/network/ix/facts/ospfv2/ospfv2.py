# Copyright 2024 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)


"""The ix ospfv2 fact class.

It is in this file the configuration is collected from the device
for a given resource, parsed, and the facts tree is populated
based on the configuration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common import (
    utils,
)

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.ospfv2.ospfv2 import (
    Ospfv2Args,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.ospfv2 import (
    Ospfv2Template,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule
    from ansible.module_utils.connection import Connection


# The rules between options that AnsibleModule checks in an argument spec.
OPTION_RULES = (
    "mutually_exclusive",
    "required_by",
    "required_if",
    "required_one_of",
    "required_together",
)


def spec_without_rules(spec: dict) -> dict:
    """Return a copy of an argument spec without the rules between options.

    The rules (such as required_if) are about the values that the module can
    send. The device can have other combinations, such as a virtual-link with
    "authentication" and no key (#176), and the facts must still read them:
    validate_config fails the module on a rule that is not met.
    """
    stripped = {}
    for name, option in spec.items():
        kept = {key: value for key, value in option.items() if key not in OPTION_RULES}
        if "options" in kept:
            kept["options"] = spec_without_rules(kept["options"])
        stripped[name] = kept
    return stripped


class Ospfv2Facts:
    """The ix ospfv2 facts class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Keep the module and the argument spec of the resource."""
        self._module = module
        self.argument_spec = spec_without_rules(Ospfv2Args.argument_spec)

    def get_ospfv2_data(self, connection: Connection) -> str:
        """Return the running config of the device."""
        return connection.configure_get("show running-config ospf")

    def dict_to_list(self, ospf_data: dict) -> dict:
        """Convert the areas of each process to a list.

        :param ospf_data: ospf data
        :rtype: dictionary
        :returns: facts_output.
        """
        facts_output = {"processes": []}

        for process in ospf_data.get("processes", []):
            if "areas" in process:
                process["areas"] = list(process["areas"].values())
            facts_output["processes"].append(process)

        return facts_output

    def preprocess_lines(self, lines: list) -> list:
        """Filter the input lines to the OSPFv3 configuration.

        :param lines: A list of configuration lines.

        :rtypes: list
        :returns: lines
        """
        get_line = False
        filtered_lines = []

        for line in lines:
            if line.startswith("ip router ospf"):
                get_line = True
            if get_line:
                filtered_lines.append(line)
            if line.startswith("!"):
                get_line = False
        return filtered_lines

    def populate_facts(
        self,
        connection: Connection,
        ansible_facts: dict,
        data: str | None = None,
    ) -> dict:
        """Populate the facts for Ospfv2 network resource.

        :param connection: the device connection
        :param ansible_facts: Facts dictionary
        :param data: previously collected conf

        :rtype: dictionary
        :returns: facts
        """
        facts = {}

        if not data:
            data = self.get_ospfv2_data(connection)

        # parse native config using the Ospfv2 template
        ospfv2_parser = Ospfv2Template(
            lines=self.preprocess_lines(data.splitlines()),
            module=self._module,
        )
        ospfv2_parsed = ospfv2_parser.parse()

        # Convert dict to list
        ospfv2_parsed["processes"] = (
            ospfv2_parsed["processes"].values() if "processes" in ospfv2_parsed else []
        )

        # converts areas, interfaces in each process to list
        facts_output = self.dict_to_list(ospfv2_parsed)

        ansible_facts["ansible_network_resources"].pop("ospfv2", None)

        params = utils.remove_empties(
            ospfv2_parser.validate_config(
                self.argument_spec,
                {"config": facts_output},
                redact=True,
            ),
        )

        facts["ospfv2"] = params.get("config")
        ansible_facts["ansible_network_resources"].update(facts)

        return ansible_facts
