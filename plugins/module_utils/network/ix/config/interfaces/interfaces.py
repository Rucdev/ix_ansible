#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The ix_interfaces class.

It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to it's desired end-state is
created.
"""

from __future__ import annotations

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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.interfaces import (
    InterfacesTemplate,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    validate_interface_name,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# The range of "bandwidth", in kbps (10.11 Command Reference, p35)
BANDWIDTH_MIN = 1
BANDWIDTH_MAX = 10000000


class Interfaces(ResourceModule):
    """The ix_interfaces class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val={},
            facts_module=Facts(module),
            module=module,
            resource="interfaces",
            tmplt=InterfacesTemplate(),
        )
        self.parsers = ["description", "bandwidth"]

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
        self.validate_names()
        self.validate_descriptions()
        self.validate_bandwidths()
        wantd = {entry["name"]: entry for entry in self.want}
        haved = {entry["name"]: entry for entry in self.have}

        for each in wantd, haved:
            self.normalize_interface_names(each)

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            wantd = dict_merge(haved, wantd)

        # if state is deleted, empty out wantd and set haved to wantd
        if self.state in ["deleted", "purged"]:
            haved = {k: v for k, v in haved.items() if k in wantd or not wantd}
            wantd = {}

        # remove superfluous config for overridden and deleted
        if self.state in ["overridden", "deleted"]:
            for k, have in haved.items():
                if k not in wantd:
                    self._compare(want={}, have=have)

        if self.state == "purged":
            for have in haved.values():
                self.purge(have)
        else:
            for k, want in wantd.items():
                self._compare(want=want, have=haved.pop(k, {}))

    def validate_names(self) -> None:
        """Fail the module if a name in want is not written as IX shows it."""
        for want in self.want:
            validate_interface_name(self._module, want["name"], "name")

    def validate_descriptions(self) -> None:
        """Fail the module if a description in want is not stored as written.

        IX removes the leading spaces of a description (verified on IX2215
        10.11.18). The Command Reference Manual allows only ASCII characters in
        commands, in its notes on command input; IX takes other characters
        without an error but clears the top bit of each of their bytes
        (verified on IX2215 10.11.17). The running-config never matches such a
        description, so the module would send it again on every run.
        """
        for want in self.want:
            description = want.get("description", "")
            if description.startswith(" "):
                self._module.fail_json(
                    msg=f"description of {want['name']} starts with a space, which IX removes; remove the leading spaces",
                )
            if not description.isascii():
                self._module.fail_json(
                    msg=f"description of {want['name']} has a non-ASCII character, which IX does not store as written; use only ASCII characters",
                )

    def validate_bandwidths(self) -> None:
        """Fail the module if a bandwidth in want is out of the range that IX takes."""
        for want in self.want:
            bandwidth = want.get("bandwidth")
            if bandwidth is None:
                continue
            if not BANDWIDTH_MIN <= bandwidth <= BANDWIDTH_MAX:
                self._module.fail_json(
                    msg=f"bandwidth of {want['name']} is {bandwidth}, which is out of range; "
                    f"set a value from {BANDWIDTH_MIN} to {BANDWIDTH_MAX} (kbps)",
                )

    def _warn_bandwidth(self, want: dict, have: dict) -> None:
        """Warn that IX restarts the interface when its bandwidth changes.

        The Command Reference Manual (10.11 p35) says so. rendered sends
        nothing, so nothing restarts.
        """
        if self.state != "rendered" and want.get("bandwidth") != have.get("bandwidth"):
            self.warnings.append(
                f"bandwidth of {(want or have)['name']} changes; IX restarts the interface "
                "when its bandwidth changes, which interrupts its traffic",
            )

    def _compare(self, want: dict, have: dict) -> None:
        """Add the commands that change have into want, using the parsers."""
        begin = len(self.commands)
        self.compare(parsers=self.parsers, want=want, have=have)
        self._warn_bandwidth(want, have)
        self._compare_enabled(want, have)
        if want.get("mode") != have.get("mode"):
            if want.get("mode") == "layer3":
                self.addcmd(want, "mode", negate=True)
            elif want:
                self.addcmd(want, "mode", negate=False)
            elif have.get("mode"):  # can oly have layer2 as switchport no show cli
                # handles deleted as want be blank and only
                self.addcmd(have, "mode", negate=False)
        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "interface", negate=False),
            )

    def _compare_enabled(self, want: dict, have: dict) -> None:
        """Add shutdown or no shutdown if enabled differs.

        Loopback and Null show neither "shutdown" nor "no shutdown" and reject
        both (IX2215 10.11.18), and the facts leave enabled out for any
        interface that shows neither. For such an interface, enabled true
        (given or the default) sends nothing and false sends shutdown, so IX's
        rejection fails the task; deleted and overridden send nothing, as have
        has no enabled. An interface that the running-config does not show
        yet is compared as before: IX creates a Tunnel or a sub-interface shut
        down.
        """
        if want and have and "enabled" not in have:
            if want.get("enabled") is False:
                self.addcmd(want, "enabled", negate=False)
        elif want.get("enabled") != have.get("enabled"):
            if want.get("enabled"):
                self.addcmd(want, "enabled", negate=True)
            elif want:
                self.addcmd(want, "enabled", negate=False)
            elif have.get("enabled"):
                # handles deleted as want be blank and only
                # negates if no shutdown
                self.addcmd(have, "enabled", negate=False)

    def purge(self, have: dict) -> None:
        """Handle operation for purged state."""
        self.commands.append(self._tmplt.render(have, "interface", negate=True))

    def normalize_interface_names(self, param: dict) -> dict:
        """Return param unchanged; IX interface names need no normalization."""
        return param
