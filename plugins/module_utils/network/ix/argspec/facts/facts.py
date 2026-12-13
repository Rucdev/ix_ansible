#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The arg spec for the ix facts module."""

from typing import ClassVar


class FactsArgs:
    """The arg spec for the ix facts module."""

    # gather_network_resources has no choices: a value can start with "!" to
    # exclude a resource, and FactsBase of ansible.netcommon rejects any name
    # that is not in FACT_RESOURCE_SUBSETS.
    argument_spec: ClassVar[dict] = {
        "gather_subset": {"default": ["min"], "type": "list", "elements": "str"},
        "gather_network_resources": {"type": "list", "elements": "str"},
    }
