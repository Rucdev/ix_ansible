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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.l3_interfaces import (
    L3InterfacesTemplate,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    validate_interface_name,
    validate_ipv4,
    validate_ipv6,
)

# What an entry of each address family needs, named in the message about an
# entry without a value
ENTRY_KEYS = {"ipv4": "address or source_interface", "ipv6": "address"}

# The options of an entry that IX has once for the interface, with their
# commands. Any entry can give them.
INTERFACE_OPTIONS = {
    "ipv4": {"mtu": "ip mtu", "tcp_adjust_mss": "ip tcp adjust-mss"},
    "ipv6": {"tcp_adjust_mss": "ipv6 tcp adjust-mss"},
}

# The MSS that "ip tcp adjust-mss" and "ipv6 tcp adjust-mss" take (10.11
# Command Reference, p165 and p224)
TCP_MSS_MIN = 64
TCP_MSS_MAX = {"ipv4": 65495, "ipv6": 65475}
TCP_MSS_RE = re.compile(r"[1-9][0-9]*")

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
            # "ipv4.dhcp",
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
        self.validate_interface_options(wantd)
        self.validate_tcp_adjust_mss(wantd)
        self.validate_primaries(wantd)
        for each in wantd, haved:
            self._take_interface_options(each)
            self.list_to_dict(each)
        if self.state == "merged":
            self._warn_secondary_to_primary(wantd, haved)
        self._default_secondary(wantd)

        if self.state == "merged":
            merged = dict_merge(haved, wantd)
            self._replace_source_interfaces(merged, wantd)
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
            parsers=[
                f"{afi}.{option}"
                for afi, options in INTERFACE_OPTIONS.items()
                for option in options
            ],
            want=want.pop("interface_options", {}),
            have=have.pop("interface_options", {}),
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
            changed = self._ipv6_form_changes(wacls, hacls) if afi == "ipv6" else {}
            begin = len(self.commands)
            self._compare_primaries(afi, wacls, hacls)
            self._compare_secondaries(afi, wacls, hacls)
            if wunnum and wunnum != hunnum:
                # "ip unnumbered" replaces every address of the interface
                # (verified on IX2215 10.11.18)
                self.addcmd({afi: wunnum}, "ipv4.source_interface", negate=False)
            additions = self.commands[begin:]
            del self.commands[begin:]
            if hunnum and not wunnum:
                # removed with the removals, before the addresses are set: a
                # secondary address is rejected while the interface is
                # unnumbered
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
                hacls = self._ipv4_removals(wacls, hacls)
            for entry in [*changed.values(), *hacls.values()]:
                self.validate_ips(afi, have=entry)
                self.compare(parsers=self.parsers, want={}, have={afi: entry})
            # Send the removals before the additions, as cisco.ios does. IX
            # rejects an IPv6 address while the interface still has the same
            # address, with another prefix length for example (IX2215
            # 10.11.18). The IPv4 addresses that IX replaces by itself are not
            # among the removals (see _ipv4_removals).
            self.commands.extend(additions)

    @staticmethod
    def _ipv4_removals(wacls: dict, hacls: dict) -> dict:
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
        - the primary is not removed when want has another primary, which has
          already replaced it;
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
        if any(w.get("address") and not w.get("secondary") for w in wacls.values()):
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

    def _compare_secondaries(self, afi: str, wacls: dict, hacls: dict) -> None:
        """Compare the secondary addresses; matched ones are removed from hacls."""
        for key, entry in wacls.items():
            if entry.get("secondary", False) is False:
                continue
            # entry is set as secondary
            hacl = hacls.get(key, {})
            # hacl is set as primary, if wacls has no other primary entry we must keep
            # this entry as primary (so we'll compare entry to hacl and not
            # generate commands)
            if hacl.get("secondary", False) is False and list(
                filter(
                    lambda w: w.get("secondary", False) is False,
                    wacls.values(),
                ),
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
        be idempotent. The entry of ip unnumbered holds nothing else but
        the options in INTERFACE_OPTIONS,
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
        # these are for the interface, whichever entry gives them (see
        # _take_interface_options)
        others = sorted(
            k
            for k in unnumbered[0]
            if k != "source_interface" and k not in INTERFACE_OPTIONS["ipv4"]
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
            self.validate_source_interface_name(name, source["name"])

    def validate_source_interface_name(self, name: str, source: str) -> None:
        """Fail the module unless the interface of ip unnumbered is written as IX shows it.

        IX removes spaces at the ends of the name (verified on IX2215
        10.11.18), so a name written with them would never be idempotent. The
        case of the interface type is checked as for the other interface names
        (validate_interface_name). Other mistakes are left to IX, which
        rejects them.
        """
        if source != source.strip():
            self._module.fail_json(
                msg=f"ipv4 source_interface name {source!r} of {name} starts or "
                "ends with a space, which IX removes; remove the spaces",
            )
        validate_interface_name(
            self._module,
            source,
            f"{name} ipv4 source_interface name",
        )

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

    def validate_interface_options(self, wantd: dict) -> None:
        """Fail the module if the entries of an interface give an option different values.

        IX has one line for an interface of each option in INTERFACE_OPTIONS,
        so it cannot take both.
        """
        for name, want in wantd.items():
            for afi, options in INTERFACE_OPTIONS.items():
                for option, command in options.items():
                    values = sorted(
                        {e[option] for e in want.get(afi, []) if option in e},
                    )
                    if len(values) > 1:
                        self._module.fail_json(
                            msg=f"{afi} {option} of {name} is given with different values "
                            f"({', '.join(map(str, values))}); IX has one {command} for an interface",
                        )

    def validate_tcp_adjust_mss(self, wantd: dict) -> None:
        """Fail the module unless tcp_adjust_mss in wantd is auto or an MSS in range.

        IX takes "0100" but shows it as "100", so a number with leading zeros
        would never match the running-config. The range is not the same for
        IPv4 and IPv6.
        """
        for name, want in wantd.items():
            for afi, highest in TCP_MSS_MAX.items():
                for entry in want.get(afi, []):
                    value = entry.get("tcp_adjust_mss")
                    if value is None or value == "auto":
                        continue
                    if (
                        not TCP_MSS_RE.fullmatch(value)
                        or not TCP_MSS_MIN <= int(value) <= highest
                    ):
                        self._module.fail_json(
                            msg=f"{afi} tcp_adjust_mss of {name} is {value}; set auto or "
                            f"a number from {TCP_MSS_MIN} to {highest}",
                        )

    @staticmethod
    def _take_interface_options(param: dict) -> None:
        """Move the options in INTERFACE_OPTIONS out of the entries of each interface.

        IX has one line of each for an interface, whichever entry gives it, so
        they are compared on their own and not as an address. An entry left
        empty is dropped.
        """
        for val in param.values():
            taken = {}
            for afi, options in INTERFACE_OPTIONS.items():
                if afi not in val:
                    continue
                entries = []
                for each in val[afi]:
                    for option in options:
                        if option in each:
                            taken.setdefault(afi, {})[option] = each[option]
                    entry = {k: v for k, v in each.items() if k not in options}
                    if entry:
                        entries.append(entry)
                val[afi] = entries
            if taken:
                val["interface_options"] = taken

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
                if entry.get("address")
                and entry["address"] != "dhcp"
                and entry.get("secondary") is not True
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
            if each.get("address") and each.get("address") != "dhcp":
                temp.update({each["address"]: each})
            elif each.get("address") == "dhcp":
                # deprecated attribute
                temp.update(
                    {
                        "dhcp": {
                            "dhcp": {
                                "client_id": each.get("dhcp_client"),
                                "hostname": each.get("dhcp_hostname"),
                            },
                        },
                    },
                )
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
