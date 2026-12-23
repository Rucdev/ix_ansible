#
# Copyright 2026 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The ix_l2_interfaces class.

It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to its desired end-state is
created.
"""

from __future__ import annotations

import re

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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.l2_interfaces import (
    L2InterfacesTemplate,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    validate_interface_name,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

DEFAULT_TPID = "8100"
TPID_MIN = 0x5DD
VLAN_ID_MIN = 1
VLAN_ID_MAX = 4095
BRIDGE_GROUP_MIN = 1
BRIDGE_GROUP_MAX = 65535

RESTART_WARNING = (
    "IX may need a router restart before an encapsulation dot1q change takes "
    "effect (it says so when a sub-interface switches between PPPoE and dot1q). "
    "This module does not restart the router."
)


def normalize_tpid(tpid: str) -> str | None:
    """Return the TPID as IX shows it, or None if it is not a hex number.

    IX shows the TPID in lower-case hex without leading zeros.
    """
    value = str(tpid).strip().lower()
    value = value.removeprefix("0x")
    if not re.match(r"^[0-9a-f]{1,4}$", value):
        return None
    return format(int(value, 16), "x")


class L2Interfaces(ResourceModule):
    """The ix_l2_interfaces class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val=[],
            facts_module=Facts(module),
            module=module,
            resource="l2_interfaces",
            tmplt=L2InterfacesTemplate(),
        )
        self._kept_dot1q = []

    def execute_module(self) -> dict:
        """Execute the module.

        :rtype: A dictionary
        :returns: The result from module execution
        """
        if self.state not in ["parsed", "gathered"]:
            self._validate_want()
            self.generate_commands()
            # rendered sends nothing, so there is nothing to restart for
            if self.state != "rendered" and any(
                c.startswith("encapsulation dot1q ") for c in self.commands
            ):
                self.warnings.append(RESTART_WARNING)
            if self._kept_dot1q:
                self.warnings.append(
                    "encapsulation dot1q was left unchanged on "
                    f"{', '.join(self._kept_dot1q)}: IX has no "
                    "'no encapsulation dot1q' for Ethernet sub-interfaces. "
                    "Remove the sub-interface itself (no interface NAME) to "
                    "drop the VLAN tag.",
                )
            self.run_commands()
        return self.result

    def _validate_want(self) -> None:
        """Fail the module on a value IX does not accept; normalize a given TPID."""
        for entry in self.want or []:
            name = entry["name"]
            validate_interface_name(self._module, name, "name")
            dot1q = entry.get("dot1q")
            if dot1q:
                dot, sub_id = name.rpartition(".")[1:]
                if not dot or sub_id == "0":
                    self._module.fail_json(
                        msg="dot1q can only be set on a sub-interface "
                        f"(e.g. GigaEthernet0.1), not on {name}",
                    )
                if not VLAN_ID_MIN <= dot1q["vlan_id"] <= VLAN_ID_MAX:
                    self._module.fail_json(
                        msg=f"dot1q.vlan_id must be between {VLAN_ID_MIN} and "
                        f"{VLAN_ID_MAX}: {dot1q['vlan_id']} ({name})",
                    )
                if "tpid" in dot1q:
                    tpid = normalize_tpid(dot1q["tpid"])
                    if tpid is None or int(tpid, 16) < TPID_MIN:
                        self._module.fail_json(
                            msg="dot1q.tpid must be a hex value between 5dd and ffff: "
                            f"{dot1q['tpid']} ({name})",
                        )
                    dot1q["tpid"] = tpid
            bridge_group = entry.get("bridge_group")
            if (
                bridge_group
                and not BRIDGE_GROUP_MIN <= bridge_group["group"] <= BRIDGE_GROUP_MAX
            ):
                self._module.fail_json(
                    msg=f"bridge_group.group must be between {BRIDGE_GROUP_MIN} and "
                    f"{BRIDGE_GROUP_MAX}: {bridge_group['group']} ({name})",
                )

    def generate_commands(self) -> None:
        """Generate the commands to send based on want, have and the state."""
        wantd = {entry["name"]: entry for entry in self.want or []}
        haved = {entry["name"]: entry for entry in self.have or []}
        self._fill_default_tpid(haved)

        if self.state == "merged":
            wantd = dict_merge(haved, wantd)
        # after the merge, so that merged keeps the TPID of the device when
        # want does not give one
        self._fill_default_tpid(wantd)

        if self.state == "deleted":
            haved = {k: v for k, v in haved.items() if k in wantd or not wantd}
            wantd = {}

        # remove superfluous config
        if self.state in ["overridden", "deleted"]:
            for name, have in haved.items():
                if name not in wantd:
                    self._compare(want={"name": name}, have=have)

        for name, want in wantd.items():
            self._compare(want=want, have=haved.get(name, {"name": name}))

    @staticmethod
    def _fill_default_tpid(interfaces: dict) -> None:
        """Set the TPID that IX uses on each dot1q entry without one."""
        for entry in interfaces.values():
            if entry.get("dot1q"):
                entry["dot1q"].setdefault("tpid", DEFAULT_TPID)

    def _compare(self, want: dict, have: dict) -> None:
        begin = len(self.commands)

        wdot1q = want.get("dot1q")
        hdot1q = have.get("dot1q")
        if wdot1q and wdot1q != hdot1q:
            self.addcmd(want, "dot1q")
        elif hdot1q and not wdot1q:
            self._kept_dot1q.append(want["name"])

        # An interface belongs to at most one bridge group; IX rejects a
        # second "bridge-group N" with "Multiple VLAN not supported", so the
        # old membership has to go first.
        wbridge = want.get("bridge_group")
        hbridge = have.get("bridge_group")
        if hbridge and hbridge != wbridge:
            self.addcmd(have, "bridge_group", negate=True)
        if wbridge and wbridge != hbridge:
            self.addcmd(want, "bridge_group")

        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want, "name", negate=False),
            )
