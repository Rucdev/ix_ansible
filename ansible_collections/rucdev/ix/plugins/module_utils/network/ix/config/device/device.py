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
        wantd = {entry["name"]: entry for entry in self.want}
        haved = {entry["name"]: entry for entry in self.have}

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            merged = dict_merge(haved, wantd)
            for k, want in wantd.items():
                if "keepalive" in want:
                    merged[k]["keepalive"] = self._merge_keepalive(
                        haved.get(k, {}).get("keepalive"),
                        want["keepalive"],
                    )
            wantd = merged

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

    def normalize_interface_names(self, param: dict) -> dict:
        """Return param unchanged; IX interface names need no normalization."""
        return param
