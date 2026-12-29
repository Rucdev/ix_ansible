#
# Copyright 2023 AP Communications
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The ix_l3_interfaces class.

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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.l3_interfaces import (
    L3InterfacesTemplate,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    remove_defaults,
    validate_interface_name,
    validate_ipv4,
    validate_ipv6,
)

# What an entry of each address family needs, named in the message about an
# entry without a value
ENTRY_KEYS = {
    "ipv4": "address, dhcp, ipcp, map_e, source_interface or v6pv",
    "ipv6": "address",
}

# The options of an ipv4 entry for the forms of "ip address" that get the
# address automatically, with their commands. IX holds one of them in the
# place of the primary address.
DYNAMIC_FORMS = {
    "dhcp": "ip address dhcp",
    "ipcp": "ip address ipcp",
    "map_e": "ip address map-e",
    "v6pv": "ip address v6pv",
}

# IX does not show these values of "ip address dhcp receive-default" (IX2215
# 10.11.17), the defaults in the 10.11 Command Reference (p159).
DHCP_DEFAULTS = {"metric": 1, "distance": 0}

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule


class L3Interfaces(ResourceModule):
    """The ix_l3_interfaces class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val={},
            facts_module=Facts(module),
            module=module,
            resource="l3_interfaces",
            tmplt=L3InterfacesTemplate(),
        )
        self.parsers = [
            "ipv4.address",
            "ipv6.address",
            "ipv6.autoconfig",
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
        wantd = {each["name"]: each for each in self.want or []}
        haved = {each["name"]: each for each in self.have or []}

        self.validate_names(wantd)
        self.validate_entries(wantd)
        self.validate_autoconfig(wantd)
        self.validate_anycast_eui(wantd)
        self.validate_mtu(wantd)
        self.validate_primaries(wantd)
        self.validate_dynamic(wantd)
        for each in wantd, haved:
            self._take_dynamic(each)
            self._take_mtu(each)
            self.list_to_dict(each)
        if self.state == "merged":
            self._warn_secondary_to_primary(wantd, haved)
        self._default_secondary(wantd)

        if self.state == "merged":
            merged = dict_merge(haved, wantd)
            self._replace_source_interfaces(merged, wantd)
            self._replace_dynamic(merged, wantd)
            wantd = merged

        if self.state == "deleted":
            haved = {k: v for k, v in haved.items() if k in wantd or not wantd}
            wantd = {}

        # remove superfluous config
        if self.state in ["overridden", "deleted"]:
            for k, have in haved.items():
                if k not in wantd:
                    self._compare(want={}, have=have)

        self._drop_disabled_autoconfig(wantd)
        self._drop_disabled_dynamic(wantd)
        self.validate_dhcp_options(wantd)
        for k, want in wantd.items():
            self._compare(want=want, have=haved.pop(k, {}))

    @staticmethod
    def _replace_source_interfaces(merged: dict, wantd: dict) -> None:
        """Put the wanted ip unnumbered back over the merged one.

        "ip unnumbered" holds one value: the form without an interface is not
        the named form with the name left out. dict_merge would keep the
        configured name, so the wanted form replaces it as a whole.
        """
        for name, want in wantd.items():
            source = want.get("ipv4", {}).get("source_interface")
            if source is not None:
                merged[name]["ipv4"]["source_interface"] = source

    def _compare(self, want: dict, have: dict) -> None:
        begin = len(self.commands)
        self._compare_lists(want=want, have=have)
        self.compare(
            parsers=["ipv4.mtu"],
            want={"ipv4": {"mtu": want.pop("mtu", None)}},
            have={"ipv4": {"mtu": have.pop("mtu", None)}},
        )
        if len(self.commands) != begin:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "name", negate=False),
            )

    def _compare_lists(self, want: dict, have: dict) -> None:
        for afi in ("ipv4", "ipv6"):
            wacls = want.pop(afi, {})
            hacls = have.pop(afi, {})
            # only ipv4 has it: "ip unnumbered", compared on its own
            wunnum = wacls.pop("source_interface", None)
            hunnum = hacls.pop("source_interface", None)
            wdynamic = want.pop("dynamic", {}) if afi == "ipv4" else {}
            hdynamic = have.pop("dynamic", {}) if afi == "ipv4" else {}
            changed = self._ipv6_form_changes(wacls, hacls) if afi == "ipv6" else {}
            begin = len(self.commands)
            # before the secondaries, which IX takes only with a primary or
            # one of these forms in its place
            self._compare_dynamic(wdynamic, hdynamic)
            self._compare_primaries(afi, wacls, hacls)
            self._compare_secondaries(afi, wacls, hacls, dynamic=bool(wdynamic))
            if wunnum and wunnum != hunnum:
                # "ip unnumbered" replaces every address of the interface
                # (verified on IX2215 10.11.18)
                self.addcmd({afi: wunnum}, "ipv4.source_interface", negate=False)
            additions = self.commands[begin:]
            del self.commands[begin:]
            if hunnum and not wunnum and not wdynamic:
                # removed with the removals, before the addresses are set: a
                # secondary address is rejected while the interface is
                # unnumbered. A dynamic form replaces ip unnumbered by itself
                # and is sent before the secondaries.
                self.addcmd({afi: hunnum}, "ipv4.source_interface", negate=True)
            if wunnum:
                # The addresses are not removed one by one: ip unnumbered
                # replaces them, and removing the primary removes the
                # secondaries too, after which IX rejects the removal of each
                # secondary.
                hacls = {}
            # remove remaining items in have for replaced
            # these can be subnets that are no longer used
            # or secondaries that have moved to primary
            # or primary that has moved to secondary
            # of which _ipv4_removals leaves out the IPv4 addresses that want
            # still has or that IX has already dropped
            if afi == "ipv4":
                hacls = self._ipv4_removals(wacls, hacls, dynamic=bool(wdynamic))
            for entry in [*changed.values(), *hacls.values()]:
                self.validate_ips(afi, have=entry)
                self.compare(parsers=self.parsers, want={}, have={afi: entry})
            replaced = wdynamic or wunnum or self._has_primary(wacls)
            if hdynamic and not replaced:
                # after the secondaries, which IX removes with it
                self._remove_dynamic(hdynamic)
            # Send the removals before the additions, as cisco.ios does. IX
            # rejects an IPv6 address while the interface still has the same
            # address, with another prefix length for example (IX2215
            # 10.11.18). The IPv4 addresses that IX replaces by itself are not
            # among the removals (see _ipv4_removals).
            self.commands.extend(additions)

    @staticmethod
    def _has_primary(wacls: dict) -> bool:
        """Return whether the addresses have a primary address."""
        return any(w.get("address") and not w.get("secondary") for w in wacls.values())

    def _compare_dynamic(self, want: dict, have: dict) -> None:
        """Add the line of the form that gets the address automatically, if it differs.

        The line replaces the primary address or the form that the interface
        has, and all of its own options, so nothing is removed first (verified
        on IX2215 10.11.17).
        """
        if want != have:
            for form in want:
                self.addcmd({"ipv4": want}, f"ipv4.{form}", negate=False)

    def _remove_dynamic(self, have: dict) -> None:
        """Remove the form that gets the address automatically."""
        for form in have:
            self.addcmd({"ipv4": have}, f"ipv4.{form}", negate=True)

    @classmethod
    def _ipv4_removals(cls, wacls: dict, hacls: dict, *, dynamic: bool) -> dict:
        """Return the configured IPv4 addresses to remove, in the order to remove them.

        IX (verified on IX2215 10.11.18) finds an address by its IP address
        alone, whatever the prefix length. It replaces the primary with "ip
        address C" and keeps the secondaries, makes a secondary the primary
        with "ip address B" and drops the old primary, replaces a secondary
        with "ip address B secondary" when only the prefix length differs,
        removes an address with "no ip address A" whether it is the primary
        or a secondary, and removes every secondary with the primary. So:

        - an address whose IP address want has is not removed, even when it
          moves between primary and secondary or its prefix length changes,
          because want's line has already replaced it and the removal would
          take the new one away again;
        - the primary is not removed when want has another primary, or a form
          that gets the address automatically (dynamic, verified on IX2215
          10.11.17), which has already replaced it;
        - the secondaries are removed before the primary, which takes them
          with it.
        """
        want_ips = {
            w["address"].split("/")[0] for w in wacls.values() if w.get("address")
        }
        removals = {
            k: v
            for k, v in hacls.items()
            if k not in wacls and v.get("address", k).split("/")[0] not in want_ips
        }
        if dynamic or cls._has_primary(wacls):
            removals = {k: v for k, v in removals.items() if v.get("secondary")}
        order = sorted(removals, key=lambda k: not removals[k].get("secondary"))
        return {k: removals[k] for k in order}

    def _ipv6_form_changes(self, wacls: dict, hacls: dict) -> dict:
        """Take out of hacls the IPv6 addresses that want has with anycast or eui changed.

        The comparison of an address looks at the address alone, so want's
        line is sent only when the address is taken out of hacls. IX rejects
        the line while the interface still has the address ("% ... is assigned
        to ..."), and "no ipv6 address" removes it only with the same anycast
        (verified on IX2215 10.11.18) and the same eui-64 (without eui-64, IX
        takes the line and removes nothing; IX2215 10.11.17). So the old line
        is returned to be removed first, except in merged, which removes
        nothing and leaves the rejection to IX.
        """
        keys = [
            key
            for key, entry in hacls.items()
            if key in wacls
            and entry.get("address")
            and any(
                bool(wacls[key].get(option)) != bool(entry.get(option))
                for option in ("anycast", "eui")
            )
        ]
        changed = {key: hacls.pop(key) for key in keys}
        return {} if self.state == "merged" else changed

    def _compare_primaries(self, afi: str, wacls: dict, hacls: dict) -> None:
        """Compare the primary addresses; matched ones are removed from hacls."""
        for key, entry in wacls.items():
            if entry.get("secondary", False) is True:
                continue
            # entry is set as primary
            hacl = hacls.get(key, {})
            if hacl.get("secondary", False) is True:
                hacl = {}
            self.validate_ips(afi, want=entry, have=hacl)

            if hacl:
                hacls.pop(key, {})

            self.compare(
                parsers=self.parsers,
                want={afi: entry},
                have={afi: hacl},
            )

    def _compare_secondaries(
        self,
        afi: str,
        wacls: dict,
        hacls: dict,
        *,
        dynamic: bool,
    ) -> None:
        """Compare the secondary addresses; matched ones are removed from hacls.

        dynamic tells that want has a form that gets the address automatically,
        which takes the place of the primary.
        """
        for key, entry in wacls.items():
            if entry.get("secondary", False) is False:
                continue
            # entry is set as secondary
            hacl = hacls.get(key, {})
            # hacl is set as primary, if wacls has no other primary entry we must keep
            # this entry as primary (so we'll compare entry to hacl and not
            # generate commands)
            if hacl.get("secondary", False) is False and (
                dynamic
                or any(w.get("secondary", False) is False for w in wacls.values())
            ):
                # another primary is in wacls
                hacl = {}
            self.validate_ips(afi, want=entry, have=hacl)

            if hacl:
                hacls.pop(key, {})

            self.compare(
                parsers=self.parsers,
                want={afi: entry},
                have={afi: hacl},
            )

    def purge(self, have: dict) -> None:
        """Handle operation for purged state."""
        self.commands.append(self._tmplt.render(have, "interface", negate=True))

    def _warn_secondary_to_primary(self, wantd: dict, haved: dict) -> None:
        """Warn when merged makes a secondary of the device the primary.

        An address without secondary is the primary (#135), so merged sends
        "ip address B" for an address that is a secondary on the device, and
        IX drops the old primary. Merged usually only adds, and before #135 it
        kept such an address a secondary, so the change is reported. An
        explicit secondary: false is taken as meant and not warned about.
        """
        for name, want in wantd.items():
            hacls = haved.get(name, {}).get("ipv4", {})
            primaries = [
                entry["address"]
                for entry in hacls.values()
                if entry.get("address") and entry.get("secondary") is not True
            ]
            for key, entry in want.get("ipv4", {}).items():
                if "secondary" in entry or not entry.get("address"):
                    continue
                if hacls.get(key, {}).get("secondary") is not True:
                    continue
                dropped = (
                    f" and IX drops the primary {', '.join(primaries)}"
                    if primaries
                    else ""
                )
                self.warnings.append(
                    f"{name}: {entry['address']} is a secondary on the device and becomes "
                    f"the primary because secondary is left out{dropped}; set secondary: "
                    "true to keep it a secondary",
                )

    @staticmethod
    def _default_secondary(wantd: dict) -> None:
        """Make an IPv4 address of want without secondary a primary address.

        Leaving secondary out means primary in every state. Without the
        explicit false, merged would keep secondary true from have, because
        dict_merge fills in what want leaves out.
        """
        for want in wantd.values():
            for entry in want.get("ipv4", {}).values():
                if entry.get("address"):
                    entry.setdefault("secondary", False)

    @staticmethod
    def _drop_disabled_autoconfig(wantd: dict) -> None:
        """Take autoconfig with enable false out of want, so that it is removed.

        Without the entry in want, the configured autoconfig is left over in
        have and removed with "no ipv6 address autoconfig". Comparing the entry
        would instead send the configured line again in merged, whose want also
        holds default from have.
        """
        for want in wantd.values():
            entry = want.get("ipv6", {}).get("autoconfig", {})
            if entry.get("autoconfig", {}).get("enable") is False:
                del want["ipv6"]["autoconfig"]

    def normalize_interface_names(self, param: dict) -> dict:
        """Return param unchanged; IX interface names need no normalization."""
        return param

    def validate_ips(
        self,
        afi: str,
        want: dict | None = None,
        have: dict | None = None,
    ) -> None:
        """Fail the module unless the address in want and in have is valid for afi.

        Each address must be "<address>/<prefix length>", with an address of the
        IP version of afi and a prefix length in range.
        """
        for entry in (want, have):
            if not entry or not entry.get("address"):
                continue
            if afi == "ipv4":
                validate_ipv4(self._module, entry["address"])
            elif afi == "ipv6":
                validate_ipv6(self._module, entry["address"])

    def validate_names(self, wantd: dict) -> None:
        """Fail the module if a name in wantd is not written as IX shows it."""
        for name in wantd:
            validate_interface_name(self._module, name, "name")

    def validate_entries(self, wantd: dict) -> None:
        """Fail the module if an ipv4 or ipv6 entry in wantd has no value.

        An entry whose values are all empty, such as {"address": ""}, is left
        as {} by remove_empties. It has no key to be stored under, so it is
        rejected before list_to_dict.
        """
        for name, want in wantd.items():
            for afi in ("ipv4", "ipv6"):
                if {} in want.get(afi, []):
                    self._module.fail_json(
                        msg=f"an {afi} entry of {name} has no value, set {ENTRY_KEYS[afi]} or remove the entry",
                    )
            self.validate_source_interface(name, want.get("ipv4", []))

    def validate_source_interface(self, name: str, entries: list) -> None:
        """Fail the module unless the ipv4 entries of an interface hold one form.

        IX holds either "ip unnumbered" or the addresses, and replaces one with
        the other (verified on IX2215 10.11.18), so giving both would never
        be idempotent. The entry of ip unnumbered holds nothing else but mtu,
        and names one form of it: with an interface, or without one.
        """
        unnumbered = [e for e in entries if "source_interface" in e]
        if not unnumbered:
            return
        if len(unnumbered) > 1:
            self._module.fail_json(
                msg=f"ipv4 source_interface of {name} is given more than once",
            )
        if any(e.get("address") for e in entries):
            self._module.fail_json(
                msg=f"ipv4 source_interface of {name} cannot be given with an ipv4 address; "
                "IX replaces the addresses with ip unnumbered",
            )
        # mtu is for the interface, whichever entry gives it (see _take_mtu)
        others = sorted(
            k for k in unnumbered[0] if k not in {"source_interface", "mtu"}
        )
        if others:
            self._module.fail_json(
                msg=f"ipv4 source_interface of {name} cannot be given with "
                f"{', '.join(others)} in the same entry",
            )
        source = unnumbered[0]["source_interface"]
        if source.get("set") is False:
            self._module.fail_json(
                msg=f"ipv4 source_interface of {name} has set: false; "
                "remove the entry to remove ip unnumbered",
            )
        if source.get("set") and source.get("name"):
            self._module.fail_json(
                msg=f"ipv4 source_interface of {name} has both name and set; "
                "give name for ip unnumbered with an interface, or set: true "
                "for the form without one",
            )
        if source.get("name"):
            self.validate_borrowed_name(name, "source_interface name", source["name"])

    def validate_borrowed_name(self, name: str, option: str, source: str) -> None:
        """Fail the module unless the interface that option names is written as IX shows it.

        IX removes spaces at the ends of the name (verified on IX2215
        10.11.18), so a name written with them would never be idempotent. The
        case of the interface type is checked as for the other interface names
        (validate_interface_name). Other mistakes are left to IX, which
        rejects them.
        """
        if source != source.strip():
            self._module.fail_json(
                msg=f"ipv4 {option} {source!r} of {name} starts or "
                "ends with a space, which IX removes; remove the spaces",
            )
        validate_interface_name(
            self._module,
            source,
            f"{name} ipv4 {option}",
        )

    @staticmethod
    def _is_enabled(forms: dict, form: str) -> bool:
        """Return whether the value of a form in forms (see DYNAMIC_FORMS) asks for it.

        ipcp and map_e are bools. dhcp asks for it unless enable is false, as
        ipv6 autoconfig does.
        """
        if form == "dhcp":
            return forms[form].get("enable") is not False
        return bool(forms[form])

    def validate_dynamic(self, wantd: dict) -> None:
        """Fail the module unless the ipv4 entries of an interface give one form.

        IX holds one of the primary address, ip unnumbered and the forms in
        DYNAMIC_FORMS, and each replaces the others (verified on IX2215
        10.11.17), so giving two would never be idempotent. Secondary
        addresses stay next to a form in DYNAMIC_FORMS, in entries of their
        own. A form that is turned off does not count.
        """
        for name, want in wantd.items():
            entries = want.get("ipv4", [])
            given = []
            for entry in entries:
                forms = [
                    form
                    for form in DYNAMIC_FORMS
                    if form in entry and self._is_enabled(entry, form)
                ]
                if forms and "secondary" in entry:
                    self._module.fail_json(
                        msg=f"ipv4 {forms[0]} of {name} cannot be given with secondary in the "
                        "same entry; give the secondary address in an entry of its own",
                    )
                if entry.get("address") and entry.get("secondary") is not True:
                    forms.insert(0, "address")
                if "source_interface" in entry:
                    forms.append("source_interface")
                given.extend(forms)
            if len(given) > 1 and any(form in DYNAMIC_FORMS for form in given):
                self._module.fail_json(
                    msg=f"ipv4 of {name} has {' and '.join(given)}; IX holds only one primary "
                    "address, dhcp, ipcp, map_e, source_interface or v6pv for an interface",
                )
            self.validate_dynamic_values(name, entries)

    def validate_dynamic_values(self, name: str, entries: list) -> None:
        """Fail the module if dhcp or v6pv of an entry cannot be sent as given."""
        for entry in entries:
            dhcp = entry.get("dhcp", {})
            others = [
                k for k in ("receive_default", "metric", "distance") if dhcp.get(k)
            ]
            if dhcp.get("enable") is False and others:
                self._module.fail_json(
                    msg=f"ipv4 dhcp of {name} has enable: false with {', '.join(others)}; "
                    "remove them to remove ip address dhcp, or set enable: true",
                )
            if "v6pv" in entry:
                self.validate_borrowed_name(name, "v6pv lan", entry["v6pv"]["lan"])

    def validate_dhcp_options(self, wantd: dict) -> None:
        """Fail the module if dhcp has metric or distance without receive_default.

        They are options of receive-default, and IX rejects them without it.
        This is checked after merged has filled in the options of the device.
        """
        for name, want in wantd.items():
            dhcp = want.get("dynamic", {}).get("dhcp", {})
            others = [k for k in DHCP_DEFAULTS if k in dhcp]
            if others and not dhcp.get("receive_default"):
                self._module.fail_json(
                    msg=f"ipv4 dhcp of {name} has {' and '.join(others)} without "
                    "receive_default; set receive_default: true",
                )

    @classmethod
    def _take_dynamic(cls, param: dict) -> None:
        """Move the forms in DYNAMIC_FORMS out of the ipv4 entries of each interface.

        They take the place of the primary address, so they are compared on
        their own. An entry left empty is dropped. A form that is turned off
        is kept only when no other form is given, as it then asks merged to
        remove the form.
        """
        for val in param.values():
            if "ipv4" not in val:
                continue
            on, off = {}, {}
            entries = []
            for each in val["ipv4"]:
                for form in DYNAMIC_FORMS:
                    if form in each:
                        taken = on if cls._is_enabled(each, form) else off
                        taken[form] = each[form]
                entry = {k: v for k, v in each.items() if k not in DYNAMIC_FORMS}
                if entry:
                    entries.append(entry)
            val["ipv4"] = entries
            if "dhcp" in on:
                on["dhcp"] = {**on["dhcp"], "enable": True}
                remove_defaults(on["dhcp"], DHCP_DEFAULTS)
            if on or off:
                val["dynamic"] = on or off

    @classmethod
    def _replace_dynamic(cls, merged: dict, wantd: dict) -> None:
        """Leave one form for each interface in merged, the one that want gives.

        The primary address, ip unnumbered and the forms in DYNAMIC_FORMS
        replace each other on IX, so a wanted one replaces the configured one,
        as for ip unnumbered. The options of dhcp that want leaves out are
        kept when the device has dhcp too.
        """
        for name, want in wantd.items():
            dynamic = want.get("dynamic", {})
            wacls = want.get("ipv4", {})
            entry = merged[name]
            if any(cls._is_enabled(dynamic, form) for form in dynamic):
                entry["dynamic"] = {form: entry["dynamic"][form] for form in dynamic}
                entry["ipv4"] = {
                    key: acl
                    for key, acl in entry.get("ipv4", {}).items()
                    if key in wacls or acl.get("secondary")
                }
                dhcp = dynamic.get("dhcp", {})
                if dhcp.get("receive_default") is False:
                    # without receive-default, IX has no place for its options
                    for option in DHCP_DEFAULTS:
                        if option not in dhcp:
                            entry["dynamic"]["dhcp"].pop(option, None)
            elif cls._has_primary(wacls) or "source_interface" in wacls:
                entry.pop("dynamic", None)

    @classmethod
    def _drop_disabled_dynamic(cls, wantd: dict) -> None:
        """Take the forms that are turned off out of want, so that they are removed.

        receive_default false is the same as leaving it out.
        """
        for want in wantd.values():
            given = want.pop("dynamic", {})
            dynamic = {
                form: value
                for form, value in given.items()
                if cls._is_enabled(given, form)
            }
            if "dhcp" in dynamic and not dynamic["dhcp"].get("receive_default"):
                dynamic["dhcp"].pop("receive_default", None)
            if dynamic:
                want["dynamic"] = dynamic

    def validate_autoconfig(self, wantd: dict) -> None:
        """Fail the module if an ipv6 autoconfig in wantd is both off and on.

        With enable false, autoconfig is removed, so default true (the
        receive-default form) cannot be given with it.
        """
        for name, want in wantd.items():
            for entry in want.get("ipv6", []):
                autoconfig = entry.get("autoconfig") or {}
                if autoconfig.get("enable") is False and autoconfig.get("default"):
                    self._module.fail_json(
                        msg=f"ipv6 autoconfig of {name} has enable: false with default: true; "
                        "remove default to remove autoconfig, or set enable: true",
                    )

    def validate_anycast_eui(self, wantd: dict) -> None:
        """Fail the module if an IPv6 address in wantd has both anycast and eui.

        IX takes "ipv6 address A anycast eui-64" but shows it as "ipv6 address
        A anycast" (IX2215 10.11.17), so the address would never match the
        device, and every run would send it again.
        """
        for name, want in wantd.items():
            for entry in want.get("ipv6", []):
                if entry.get("anycast") and entry.get("eui"):
                    self._module.fail_json(
                        msg=f"ipv6 address {entry.get('address')} of {name} has anycast: true "
                        "with eui: true; IX does not keep eui-64 on an anycast address, "
                        "set only one of them",
                    )

    def validate_mtu(self, wantd: dict) -> None:
        """Fail the module if the ipv4 entries of an interface give different mtu values.

        IX has one "ip mtu" for an interface, so it cannot take both.
        """
        for name, want in wantd.items():
            values = sorted({e["mtu"] for e in want.get("ipv4", []) if "mtu" in e})
            if len(values) > 1:
                self._module.fail_json(
                    msg=f"ipv4 mtu of {name} is given with different values "
                    f"({', '.join(map(str, values))}); IX has one ip mtu for an interface",
                )

    @staticmethod
    def _take_mtu(param: dict) -> None:
        """Move the mtu of the ipv4 entries of each interface out of the entries.

        IX has one "ip mtu" for an interface, whichever entry gives it, so it
        is compared on its own and not as an address. An entry left empty is
        dropped.
        """
        for val in param.values():
            if "ipv4" not in val:
                continue
            entries = []
            for each in val["ipv4"]:
                if "mtu" in each:
                    val["mtu"] = each["mtu"]
                entry = {k: v for k, v in each.items() if k != "mtu"}
                if entry:
                    entries.append(entry)
            val["ipv4"] = entries

    def validate_primaries(self, wantd: dict) -> None:
        """Fail the module if an interface in wantd has more than one IPv4 primary.

        An address without secondary is the primary (#135), and IX keeps one
        primary per interface: each "ip address A" replaces the primary. With
        two primaries in want, every run would send one of them and drop the
        other, so the module never settles.
        """
        for name, want in wantd.items():
            primaries = [
                entry["address"]
                for entry in want.get("ipv4", [])
                if entry.get("address") and entry.get("secondary") is not True
            ]
            if len(primaries) > 1:
                self._module.fail_json(
                    msg=f"ipv4 of {name} has more than one primary address ({', '.join(primaries)}); "
                    "set secondary: true on all but one",
                )

    def list_to_dict(self, param: dict) -> None:
        """Turn the address lists of each interface into dicts keyed by address."""
        if param:
            for val in param.values():
                if "ipv4" in val:
                    val["ipv4"] = self._ipv4_to_dict(val["ipv4"])
                if "ipv6" in val:
                    val["ipv6"] = self._ipv6_to_dict(val["ipv6"])

    @staticmethod
    def _ipv4_to_dict(entries: list) -> dict:
        """Key the IPv4 address entries by address."""
        temp = {}
        for each in entries:
            if "source_interface" in each:
                # set only marks the form without an interface, which is the
                # entry without a name, so it is left out of the comparison
                source = {
                    k: v for k, v in each["source_interface"].items() if k != "set"
                }
                temp.update({"source_interface": {"source_interface": source}})
                continue
            if each.get("address"):
                temp.update({each["address"]: each})
            if not each.get("address"):
                temp.update({next(iter(each.keys())): each})
        return temp

    @staticmethod
    def _ipv6_to_dict(entries: list) -> dict:
        """Key the IPv6 address entries by lower-case address."""
        temp = {}
        for each in entries:
            if each.get("address"):
                each["address"] = each["address"].lower()
                temp.update({each["address"]: each})
            if not each.get("address"):
                temp.update({next(iter(each.keys())): each})
        return temp
