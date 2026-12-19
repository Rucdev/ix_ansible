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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    validate_interface_name,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# "no keepalive" disables keepalive on IX. Sending the IX defaults instead
# removes the keepalive line, "no keepalive" included, from the running-config.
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
# mdi-mdix is left out on purpose: its default depends on the model and the
# device (the 10.11 reference says mdix on a switching hub and mdi on the
# others, but IX3010 has exceptions and older models are not covered). So an
# mdix equal to the default is sent every time instead of being guessed.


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
        self.validate_keepalive()
        self.validate_vlan_groups()
        wantd = {entry["name"]: entry for entry in self.want}
        haved = {entry["name"]: entry for entry in self.have}

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            wantd = self._merge(haved, wantd)

        # rendered has no device to compare with, so it keeps the defaults
        if self.state != "rendered":
            wantd = {k: self._drop_defaults(want) for k, want in wantd.items()}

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

    def _merge(self, haved: dict, wantd: dict) -> dict:
        """Return the devices of want merged onto those of have.

        keepalive and vlan_groups are combined as IX does (see
        _merge_keepalive and _merge_vlan_groups); dict_merge would combine
        them field by field or list by list.
        """
        merged = dict_merge(
            {k: self._without_vlan_groups(v) for k, v in haved.items()},
            {k: self._without_vlan_groups(v) for k, v in wantd.items()},
        )
        for k, want in wantd.items():
            if "keepalive" in want:
                merged[k]["keepalive"] = self._merge_keepalive(
                    haved.get(k, {}).get("keepalive"),
                    want["keepalive"],
                )
        for k, entry in merged.items():
            vlan_groups = self._merge_vlan_groups(
                haved.get(k, {}).get("vlan_groups", []),
                wantd.get(k, {}).get("vlan_groups", []),
            )
            if vlan_groups:
                entry["vlan_groups"] = vlan_groups
        return merged

    def validate_names(self) -> None:
        """Fail the module if a name in want is not written as IX shows it."""
        for want in self.want:
            validate_interface_name(self._module, want["name"], "name")

    def validate_keepalive(self) -> None:
        """Fail the module if a keepalive in want is disabled and has times.

        IX has either "no keepalive" or "keepalive TIME COUNT", never both.
        """
        for want in self.want:
            keepalive = want.get("keepalive", {})
            if (
                keepalive.get("enabled") is False
                and "down_notification_time" in keepalive
            ):
                self._module.fail_json(
                    msg=f"keepalive of {want['name']} cannot have down_notification_time and down_notification_count when enabled is false",
                )

    def validate_vlan_groups(self) -> None:
        """Fail the module if the vlan groups of a device in want conflict.

        A port belongs to one group on IX: entering it in another group moves
        it there. So a port in two groups of want, or a group given twice,
        cannot be configured as written. A group without ports does not
        exist on IX either.
        """
        for want in self.want:
            groups = set()
            ports = {}
            for entry in want.get("vlan_groups") or []:
                group = entry["group"]
                if group in groups:
                    self._module.fail_json(
                        msg=f"vlan_groups of {want['name']}: group {group} is given more than once",
                    )
                groups.add(group)
                # want has no empty values, so "ports: []" leaves no key
                if not entry.get("ports"):
                    self._module.fail_json(
                        msg=f"vlan_groups of {want['name']}: group {group} needs at least one port",
                    )
                for port in entry["ports"]:
                    if port in ports and ports[port] != group:
                        self._module.fail_json(
                            msg=f"vlan_groups of {want['name']}: port {port} is given in "
                            f"groups {ports[port]} and {group}; a port belongs to one group",
                        )
                    ports[port] = group

    def _validate_speed_duplex(self, want: dict) -> None:
        """Fail if the given speed or duplex makes speed 1000 and duplex half.

        IX keeps the two lines but warns "Speed 1000 and duplex HALF are NOT
        supported" and runs at 1000 full, so the setting would silently not
        take effect. With merged, want already has the values of the device;
        an entry that gives neither speed nor duplex is not checked, so that
        other settings can still be merged onto such a device.
        """
        given = any(
            entry["name"] == want.get("name")
            and ("speed" in entry or "duplex" in entry)
            for entry in self.want
        )
        if given and want.get("speed") == "1000" and want.get("duplex") == "half":
            self._module.fail_json(
                msg=f"{want['name']}: speed 1000 cannot be used with duplex half; IX "
                "does not support the combination and keeps running at 1000 full",
            )

    @staticmethod
    def _merge_keepalive(have_ka: dict | None, want_ka: dict) -> dict:
        """Return the keepalive that merged leaves.

        IX has one keepalive line, so times or enabled false in want replace
        the keepalive of have. enabled true alone keeps the times of have,
        unless keepalive is disabled there.
        """
        if want_ka.get("enabled") is False or "down_notification_time" in want_ka:
            return want_ka
        if have_ka and have_ka.get("enabled") is not False:
            return have_ka
        return want_ka

    @staticmethod
    def _without_vlan_groups(entry: dict) -> dict:
        """Return entry without vlan_groups, which merged combines separately."""
        return {k: v for k, v in entry.items() if k != "vlan_groups"}

    @staticmethod
    def _vlan_groups_to_dict(vlan_groups: list) -> dict:
        """Return the vlan groups as {group: sorted ports}, as IX shows them."""
        return {
            entry["group"]: sorted(set(entry["ports"])) for entry in vlan_groups or []
        }

    def _merge_vlan_groups(self, have_vg: list, want_vg: list) -> list:
        """Return the vlan groups that merged leaves on the device.

        The ports of want are added to their groups. Entering a port moves it
        out of the group it was in, so it leaves that group of have; a group
        of have that loses all of its ports no longer exists.
        """
        haved = self._vlan_groups_to_dict(have_vg)
        wantd = self._vlan_groups_to_dict(want_vg)
        moved = {port for ports in wantd.values() for port in ports}
        merged = {}
        for group, ports in haved.items():
            kept = [port for port in ports if port not in moved]
            if kept:
                merged[group] = kept
        for group, ports in wantd.items():
            merged[group] = sorted(set(merged.get(group, [])) | set(ports))
        return [{"group": group, "ports": merged[group]} for group in sorted(merged)]

    def _drop_defaults(self, want: dict) -> dict:
        """Return want without the values that equal the IX defaults.

        The running-config never shows them, so have never has them.
        mdix is not handled here; see SFLOW_DEFAULTS.
        Dropping them from want turns a change back to the default into the
        "no" command, and makes giving the default idempotent.
        keepalive enabled true is the default as well, so only its times
        are kept.
        """
        want = deepcopy(want)
        keepalive = want.get("keepalive")
        if keepalive and keepalive.get("enabled"):
            del keepalive["enabled"]
            if not keepalive:
                del want["keepalive"]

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
        return want

    def _compare(self, want: dict, have: dict) -> None:
        """Add the commands that change have into want, using the parsers."""
        self._validate_speed_duplex(want)
        begin = len(self.commands)
        self.compare(parsers=self.parsers, want=want, have=have)
        self._compare_keepalive(want, have)
        self._compare_vlan_groups(want, have)

        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "device", negate=False),
            )

    def _compare_keepalive(self, want: dict, have: dict) -> None:
        """Set or disable keepalive, or set the IX defaults when removing it.

        "no keepalive" disables keepalive on IX, so it is sent only for
        enabled false. Removing a keepalive, disabled or not, sends the IX
        defaults.
        """
        want_ka = want.get("keepalive")
        have_ka = have.get("keepalive")
        if want_ka == have_ka:
            return
        if want_ka:
            if want_ka.get("enabled") is False:
                self.addcmd(want, "no_keepalive", negate=False)
            elif "down_notification_time" in want_ka:
                self.addcmd(want, "keepalive", negate=False)
            else:
                # enabled true alone, which only rendered keeps
                self.commands.append(KEEPALIVE_DEFAULT)
        elif have_ka:
            self.commands.append(KEEPALIVE_DEFAULT)

    def _compare_vlan_groups(self, want: dict, have: dict) -> None:
        """Add the commands that turn the vlan groups of have into those of want.

        On IX, "vlan-group N port P" adds P to group N (moving it out of any
        other group), and "no vlan-group N port P" puts P back to the
        ungrouped ports, that is the base device interface (GigaEthernet2.0).
        So the additions are sent first, and a port that moves to another
        group is not removed from its old group: removing it first would
        bridge it into the base interface until it is added again.
        A group of have that is not in want is removed as a whole with
        "no vlan-group N", unless all of its ports moved, which leaves no
        group to remove.
        """
        wgroups = self._vlan_groups_to_dict(want.get("vlan_groups"))
        hgroups = self._vlan_groups_to_dict(have.get("vlan_groups"))
        wanted = {port for ports in wgroups.values() for port in ports}

        for group, ports in sorted(wgroups.items()):
            missing = [port for port in ports if port not in hgroups.get(group, [])]
            if missing:
                self.addcmd({"group": group, "ports": missing}, "vlan_groups")

        for group, ports in sorted(hgroups.items()):
            kept = wgroups.get(group, [])
            # the ports that stay in the group after the additions above
            staying = [port for port in ports if port in kept or port not in wanted]
            extra = [port for port in staying if port not in kept]
            if not extra:
                continue
            if group in wgroups:
                self.addcmd(
                    {"group": group, "ports": extra},
                    "vlan_groups",
                    negate=True,
                )
            else:
                self.addcmd({"group": group}, "vlan_groups", negate=True)

    def normalize_interface_names(self, param: dict) -> dict:
        """Return param unchanged; IX interface names need no normalization."""
        return param
