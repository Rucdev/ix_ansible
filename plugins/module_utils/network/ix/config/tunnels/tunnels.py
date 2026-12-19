# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The ix_tunnels config class.

It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to it's desired end-state is
created.
"""

from __future__ import annotations

import ipaddress

from contextlib import suppress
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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.tunnels import (
    TunnelsTemplate,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    validate_interface_name,
)

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# The modes that take the delivery protocol (ip or ipv6).
DELIVERY_MODES = ("gre", "ether-ip")

# IX does not show these values, so a value equal to one is the same as not
# setting it (verified on IX2215 10.11.18).
DF_BIT_DEFAULT = "off"
KEEPALIVE_DEFAULTS = {"period": 10, "retries": 3, "recoveries": 3}

# The options that IX accepts in each mode (verified on IX2215 10.11.18).
# destination, source and outgoing_interface are accepted in every mode.
# A mode is (mode, delivery); delivery is None for the modes without one.
GRE_OPTIONS = ("key", "checksum", "sequence_number", "keepalive")


def _accepts(option: str, mode: str, delivery: str | None) -> bool:
    """Return whether IX accepts the option in the mode."""
    if option == "adjust_mtu":
        return mode != "ether-ip"
    if option == "df_bit":
        return (mode, delivery) in (
            ("gre", "ip"),
            ("4-over-4", None),
            ("6-over-4", None),
        )
    if option in GRE_OPTIONS:
        return mode == "gre"
    return True


class Tunnels(ResourceModule):
    """The ix_tunnels config class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val=[],
            facts_module=Facts(module),
            module=module,
            resource="tunnels",
            tmplt=TunnelsTemplate(),
        )
        self.parsers = [
            "destination",
            "source",
            "outgoing_interface",
            "df_bit",
            "key",
            "checksum",
            "sequence_number",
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
        wantd = {entry["name"]: self._normalize(entry) for entry in self.want}
        haved = {entry["name"]: entry for entry in self.have}
        self.validate(wantd, haved)

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            wantd = {
                k: self._merge(haved.get(k, {}), want) for k, want in wantd.items()
            }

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
                    self._compare(want={"name": k}, have=have)

        for k, want in wantd.items():
            self._compare(want=want, have=haved.pop(k, {}))

    def validate(self, wantd: dict, haved: dict) -> None:
        """Fail the module if a tunnel in want cannot be configured as given."""
        for name, want in wantd.items():
            validate_interface_name(self._module, name, "name")
            if not name.startswith("Tunnel"):
                self._module.fail_json(
                    msg=f"{name}: ix_tunnels manages Tunnel interfaces only",
                )
            self._validate_mode(name, want, haved.get(name, {}))
            for option in ("adjust_mtu", "keepalive"):
                value = want.get(option) or {}
                if value.get("enabled") is False and len(value) > 1:
                    self._module.fail_json(
                        msg=f"{name}: {option} cannot have other values when enabled is false",
                    )

    def _validate_mode(self, name: str, want: dict, have: dict) -> None:
        """Fail if want has no mode for its options, or an option the mode rejects.

        With merged, the mode of have counts when want gives none.
        """
        mode = want.get("mode")
        delivery = want.get("delivery")
        if mode in DELIVERY_MODES and not delivery:
            self._module.fail_json(
                msg=f"{name}: mode {mode} needs delivery (ip or ipv6)",
            )
        if delivery and mode not in DELIVERY_MODES:
            self._module.fail_json(
                msg=f"{name}: delivery can be given only with mode gre or ether-ip",
            )
        if not mode and self.state == "merged":
            mode, delivery = have.get("mode"), have.get("delivery")

        options = [
            k
            for k, v in self._drop_defaults(want).items()
            if k not in ("name", "mode", "delivery") and v is not None
        ]
        if options and not mode:
            self._module.fail_json(
                msg=f"{name}: {', '.join(sorted(options))} needs mode; IX takes no tunnel setting without it",
            )
        for option in options:
            if not _accepts(option, mode, delivery):
                shown = f"{mode} {delivery}" if delivery else mode
                self._module.fail_json(
                    msg=f"{name}: IX does not accept {option} in mode {shown}",
                )

    @staticmethod
    def _normalize(entry: dict) -> dict:
        """Return entry with its addresses as IX shows them (lower case, compressed)."""
        entry = deepcopy(entry)
        for key in ("destination", "source"):
            if entry.get(key):
                # a host name or an interface name stays as given
                with suppress(ValueError):
                    entry[key] = ipaddress.ip_address(entry[key]).compressed
        return entry

    @staticmethod
    def _merge(have: dict, want: dict) -> dict:
        """Return want merged onto have.

        Changing the mode clears every tunnel setting but the outgoing
        interface on IX, so with another mode only that is kept from have.
        adjust_mtu has a size or enabled false, so a given one replaces that
        of have; a disabled keepalive replaces that of have as well.
        """
        if want.get("mode") and (want.get("mode"), want.get("delivery")) != (
            have.get("mode"),
            have.get("delivery"),
        ):
            have = {
                k: v for k, v in have.items() if k in ("name", "outgoing_interface")
            }
        merged = dict_merge(have, want)
        if "adjust_mtu" in want:
            merged["adjust_mtu"] = want["adjust_mtu"]
        if (want.get("keepalive") or {}).get("enabled") is False:
            merged["keepalive"] = want["keepalive"]
        return merged

    @staticmethod
    def _drop_defaults(want: dict) -> dict:
        """Return want without the values that IX does not show.

        df-bit off, adjust-mtu auto (enabled true without a size) and the
        keepalive defaults. A keepalive with enabled false is not configured.
        """
        want = deepcopy(want)
        if want.get("df_bit") == DF_BIT_DEFAULT:
            del want["df_bit"]
        if want.get("checksum") is False:
            del want["checksum"]
        if want.get("sequence_number") is False:
            del want["sequence_number"]

        adjust_mtu = want.get("adjust_mtu")
        if adjust_mtu is not None:
            if adjust_mtu.get("enabled") is False:
                want["adjust_mtu"] = {"enabled": False}
            elif adjust_mtu.get("size") is not None:
                want["adjust_mtu"] = {"size": adjust_mtu["size"]}
            else:
                del want["adjust_mtu"]

        keepalive = want.get("keepalive")
        if keepalive is not None:
            if keepalive.get("enabled") is False:
                del want["keepalive"]
            else:
                values = {
                    k: v
                    for k, v in keepalive.items()
                    if k in KEEPALIVE_DEFAULTS
                    and v is not None
                    and v != KEEPALIVE_DEFAULTS[k]
                }
                want["keepalive"] = {"enabled": True, **values}
        return want

    def _compare(self, want: dict, have: dict) -> None:
        """Add the commands that change have into want, under its interface line."""
        begin = len(self.commands)
        if want.get("mode"):
            if (want.get("mode"), want.get("delivery")) != (
                have.get("mode"),
                have.get("delivery"),
            ):
                self.addcmd(want, "mode")
                if have.get("mode"):
                    # IX cleared everything but the outgoing interface
                    have = {
                        k: v
                        for k, v in have.items()
                        if k in ("name", "outgoing_interface")
                    }
            self._compare_settings(want, have)
        elif have.get("mode"):
            # "no tunnel mode" removes every tunnel setting
            self.addcmd(have, "mode", negate=True)

        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "interface", negate=False),
            )

    def _compare_settings(self, want: dict, have: dict) -> None:
        """Add the commands for the settings other than the mode."""
        want = dict(want)
        if want.get("destination"):
            try:
                ipaddress.ip_address(want["destination"])
            except ValueError:
                want["fqdn"] = True
        self.compare(parsers=self.parsers, want=want, have=have)
        self._compare_adjust_mtu(want, have)
        self._compare_keepalive(want, have)

    def _compare_adjust_mtu(self, want: dict, have: dict) -> None:
        """Set the size, turn the adjustment off, or set it back to auto.

        "no tunnel adjust-mtu" turns the adjustment off on IX, so a removal
        sends "tunnel adjust-mtu auto", the default.
        """
        want_am = want.get("adjust_mtu")
        have_am = have.get("adjust_mtu")
        if want_am == have_am:
            return
        if want_am:
            if want_am.get("enabled") is False:
                self.addcmd(want, "adjust_mtu_disabled")
            elif want_am.get("size") is not None:
                self.addcmd(want, "adjust_mtu")
            else:
                # enabled true alone, which only rendered keeps
                self.commands.append("tunnel adjust-mtu auto")
        elif have_am:
            self.commands.append("tunnel adjust-mtu auto")

    def _compare_keepalive(self, want: dict, have: dict) -> None:
        """Send the whole keepalive line, or remove it.

        Entering "tunnel keepalive ..." replaces the whole line on IX, so the
        line always carries every value of want.
        """
        want_ka = want.get("keepalive")
        have_ka = have.get("keepalive")
        if want_ka == have_ka:
            return
        if want_ka and want_ka.get("enabled") is not False:
            self.addcmd(want, "keepalive")
        elif have_ka:
            self.addcmd(have, "keepalive", negate=True)
