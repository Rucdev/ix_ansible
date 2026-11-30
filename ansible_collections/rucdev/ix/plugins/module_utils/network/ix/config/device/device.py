#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The ix_device config class.

It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to it's desired end-state is
created.
"""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module import (
    ResourceModule,
)
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
    dict_merge,
)

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.facts import (
    Facts,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.device import (
    DeviceTemplate,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# "no keepalive" disables keepalive on IX. Sending the IX defaults instead
# removes the keepalive line from the running-config.
KEEPALIVE_DEFAULT = "keepalive 4 3"

# IX accepts these values but never shows them in the running-config
# (verified on IX2215 10.11.17), so a value equal to the default is the same
# as not setting it. Without this, giving a default would never be idempotent.
DEFAULTS = {
    "duplex": "auto",
    "keepalive": {"down_notification_time": 4, "down_notification_count": 3},
    "speed": "auto",
}
SFLOW_DEFAULTS = {"max_header_size": 128}

# The mdi-mdix default depends on the device: mdix on a switching hub
# (SWHUB, such as GigaEthernet2 on IX2215), mdi on the others.
MDIX_DEFAULT = "mdi"
MDIX_DEFAULT_SWHUB = "mdix"
SWHUB_MARKER = "switching hub"


class Device(ResourceModule):
    """The ix_device config class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val=[],
            facts_module=Facts(module),
            module=module,
            resource="device",
            tmplt=DeviceTemplate(),
        )
        self.parsers = [
            "duplex",
            "mdix",
            "output_buffer",
            "sflow.max_header_size",
            "sflow.polling_interval",
            "sflow.sampling_rate.in",
            "sflow.sampling_rate.out",
            "speed",
        ]
        self._mdix_defaults: dict[str, str] = {}

    def execute_module(self) -> dict:
        """Execute the module.

        :rtype: A dictionary
        :returns: The result from module execution
        """
        if self.state not in ["parsed", "gathered"]:
            self.generate_commands()
            self.run_commands()
        return self.result

    def generate_commands(self) -> None:
        """Generate the commands to send based on want, have and the state."""
        wantd = {entry["name"]: entry for entry in self.want}
        haved = {entry["name"]: entry for entry in self.have}

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            wantd = dict_merge(haved, wantd)

        # rendered has no device to compare with, so it keeps the defaults
        if self.state != "rendered":
            wantd = {
                k: self._drop_defaults(want, haved.get(k, {}))
                for k, want in wantd.items()
            }

        # if state is deleted, empty out wantd and set haved to wantd
        if self.state == "deleted":
            haved = {k: v for k, v in haved.items() if k in wantd or not wantd}
            wantd = {}

        # remove superfluous config for overridden and deleted
        if self.state in ["overridden", "deleted"]:
            for k, have in haved.items():
                if k not in wantd:
                    self._compare(want={}, have=have)

        for k, want in wantd.items():
            self._compare(want=want, have=haved.pop(k, {}))

    def _drop_defaults(self, want: dict, have: dict) -> dict:
        """Return want without the values that equal the IX defaults.

        The running-config never shows them, so have never has them.
        Dropping them from want turns a change back to the default into the
        "no" command, and makes giving the default idempotent.
        """
        want = deepcopy(want)
        for key, default in DEFAULTS.items():
            if want.get(key) == default:
                del want[key]

        sflow = want.get("sflow")
        if sflow:
            for key, default in SFLOW_DEFAULTS.items():
                if sflow.get(key) == default:
                    del sflow[key]
            if not sflow:
                del want["sflow"]

        # Only an mdix that is not configured yet needs the default. When have
        # has one, it is not the default, and sending want's value is correct.
        mdix = want.get("mdix")
        if mdix and "mdix" not in have and mdix == self._mdix_default(want["name"]):
            del want["mdix"]
        return want

    def _mdix_default(self, name: str) -> str:
        """Return the mdi-mdix default of the device, asking the device once."""
        if name not in self._mdix_defaults:
            output = self._connection.configure_get(f"show devices {name}")
            swhub = SWHUB_MARKER in output.lower()
            self._mdix_defaults[name] = MDIX_DEFAULT_SWHUB if swhub else MDIX_DEFAULT
        return self._mdix_defaults[name]

    def _compare(self, want: dict, have: dict) -> None:
        """Add the commands that change have into want, using the parsers."""
        begin = len(self.commands)
        self.compare(parsers=self.parsers, want=want, have=have)
        self._compare_keepalive(want, have)

        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "device", negate=False),
            )

    def _compare_keepalive(self, want: dict, have: dict) -> None:
        """Set keepalive, or set the IX defaults when removing it.

        "no keepalive" disables keepalive on IX, so it is never sent.
        """
        want_ka = want.get("keepalive")
        have_ka = have.get("keepalive")
        if want_ka == have_ka:
            return
        if want_ka:
            self.addcmd(want, "keepalive", negate=False)
        elif have_ka:
            self.commands.append(KEEPALIVE_DEFAULT)

    def normalize_interface_names(self, param: dict) -> dict:
        """Return param unchanged; IX interface names need no normalization."""
        return param
