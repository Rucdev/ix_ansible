#
# Copyright 2024 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
#


"""The ix_ospfv2 config file.

It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to its desired end-state is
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
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.rm_templates.ospfv2 import (
    Ospfv2Template,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.utils import (
    remove_defaults,
    validate_interface_name,
)

# IX does not show these values of redistribute in the running-config
# (verified on IX2215 10.11.18), so a value equal to the default is the same
# as not setting it. Without this, giving a default would never be idempotent.
REDISTRIBUTE_DEFAULTS = {"metric": 1, "metric_type": 2, "tag": 0}

if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule

# The values that each auth_type of a virtual-link needs.
VIRTUAL_LINK_AUTH_VALUES = {
    "text": ("text_password",),
    "message-digest": ("message_digest_key_id", "message_digest_password"),
}

# IX does not show these settings with their default value (verified on
# IX2215 10.11.17), so a value equal to the default is the same as not
# specifying it, as in ix_static_routes. To go back to the default, use
# replaced/overridden (merged keeps the device's current value for settings
# that are not specified).
PROCESS_DEFAULTS = {"default_metric": 1}
AREA_DEFAULTS = {"default_cost": 1}
# "area N nssa" hides these too, with or without translate. An NSSA left with
# no option is shown as "area N nssa", which nssa.set true stands for.
NSSA_DEFAULTS = {
    "default_metric": 1,
    "default_metric_type": 2,
    "stability_interval": 40,
}
# IX shows "distance" with the distances that are not 110 only, and no line
# when all of them are 110. The facts fill the missing distances with 110.
DEFAULT_DISTANCE = 110


def _is_backbone(area_id: str) -> bool:
    """Return whether area_id is the backbone area, as "0" or as "0.0.0.0"."""
    return all(part.isdigit() and int(part) == 0 for part in area_id.split("."))


class Ospfv2(ResourceModule):
    """The ix_ospfv2 config class."""

    def __init__(self, module: AnsibleModule) -> None:
        """Set up the resource module with the argument spec and the template."""
        super().__init__(
            empty_fact_val={},
            facts_module=Facts(module),
            module=module,
            resource="ospfv2",
            tmplt=Ospfv2Template(),
        )
        self.parsers = [
            "compatible",
            "default_metric",
            "distance",
            "distribute_list",
            "originate_default",
            "rib",
            "router_id",
            "timers",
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
        self._validate_nssa_set()
        self._validate_virtual_link_auth_set()
        self._validate_interface_names()
        if self.state != "deleted":
            self._validate_stub()
        self._validate_virtual_link_auth()
        self._validate_redistribute()
        wantd = self._processes_by_id(self.want)
        haved = self._processes_by_id(self.have)
        # the areas that want gives a default_cost for, before merged adds
        # the default cost of the device
        want_costs = self._default_cost_areas(wantd)

        if self.state != "deleted":
            # after want_costs, so that a default_cost of 1 is still checked
            self._remove_defaults(wantd)

        # if state is merged, merge want onto have and then compare
        if self.state == "merged":
            wantd = dict_merge(self._merge_base(haved, wantd), wantd)

        # rendered has no device to compare with, so it keeps the defaults
        if self.state != "rendered":
            self._drop_redistribute_defaults(wantd)
        self._drop_redistribute_set_false(wantd)

        # after the merge, so that with merged the defaults still replace
        # a not-advertise or a tag of the range on the device
        self._drop_nssa_range_defaults(wantd)

        if self.state != "deleted":
            # have has the form of the parser already
            self._normalize_nssa(wantd)
            self._normalize_virtual_link_auth(wantd)
            self._validate_default_cost(wantd, want_costs)

        # if state is deleted, empty out wantd and set haved to wantd
        if self.state == "deleted":
            haved = {k: v for k, v in haved.items() if k in wantd or not wantd}
            wantd = {}

        # delete processes first so we do run into "more than one" errors
        if self.state in ["overridden", "deleted"]:
            for k, have in haved.items():
                if k not in wantd:
                    self.addcmd(have, "pid", negate=True)

        for k, want in wantd.items():
            self._compare(want=want, have=haved.pop(k, {}))

    def _validate_interface_names(self) -> None:
        """Fail if an interface name in want is not written as IX shows it."""
        for proc in (self.want or {}).get("processes", []):
            pid = proc.get("process_id")
            for name in proc.get("passive_interfaces", []):
                validate_interface_name(
                    self._module,
                    name,
                    f"process {pid} passive_interfaces",
                )

    def _validate_nssa_set(self) -> None:
        """Fail if nssa.set false is given with another nssa option.

        set false means the area is not an NSSA, and any other option makes
        it one.
        """
        for proc in (self.want or {}).get("processes", []):
            for area in proc.get("areas", []):
                nssa = area.get("nssa") or {}
                options = [
                    key
                    for key, value in nssa.items()
                    if key != "set" and value is not False
                ]
                if nssa.get("set") is False and options:
                    self._module.fail_json(
                        msg=f"process {proc['process_id']} area {area.get('area_id')}: "
                        f"nssa.set false cannot be given with {', '.join(sorted(options))}",
                    )

    def _validate_virtual_link_auth_set(self) -> None:
        """Fail if set of a virtual-link authentication does not fit its options.

        set false means the virtual-link has no authentication, and any other
        option gives it one. set true needs the auth_type to send.
        """
        for proc in (self.want or {}).get("processes", []):
            for area in proc.get("areas", []):
                for link in area.get("virtual_links", []):
                    auth = link.get("authentication") or {}
                    options = sorted(key for key in auth if key != "set")
                    if auth.get("set") is False and options:
                        reason = f"set false cannot be given with {', '.join(options)}"
                    elif auth.get("set") and "auth_type" not in auth:
                        reason = "set true needs auth_type"
                    else:
                        continue
                    self._module.fail_json(
                        msg=f"process {proc['process_id']} area {area.get('area_id')} "
                        f"virtual-link {link.get('address')}: authentication.{reason}",
                    )

    def _validate_stub(self) -> None:
        """Fail if stub has set false and no_summary true.

        no_summary true makes the area a stub area ("area N stub
        no-summary"), and set false makes it a normal area.
        """
        for proc in (self.want or {}).get("processes", []):
            for area in proc.get("areas", []):
                stub = area.get("stub") or {}
                if stub.get("set") is False and stub.get("no_summary"):
                    self._module.fail_json(
                        msg=f"process {proc.get('process_id')} area {area.get('area_id')}: "
                        "stub.no_summary true makes the area a stub area, so it cannot be "
                        "used with stub.set false",
                    )

    def _validate_virtual_link_auth(self) -> None:
        """Fail if the authentication values of a virtual-link do not fit together.

        The template has a command only for "authentication
        authentication-key PASSWORD" and "authentication message-digest
        message-digest-key ID PASSWORD". Without a value, rendering the
        virtual-link failed and its line was dropped without an error; a
        value of another auth_type was dropped, too (#176).

        The argument spec checks most combinations, but not a value given
        without its auth_type (required_if looks only at a given auth_type),
        nor a value given as null or an empty string (required_if counts the
        key as given). set true with an auth_type also needs the values of
        that auth_type. _validate_virtual_link_auth_set() checks set itself.
        """
        for proc in (self.want or {}).get("processes", []):
            for area in proc.get("areas", []):
                for link in area.get("virtual_links", []):
                    auth = link.get("authentication")
                    if not auth:
                        continue
                    where = (
                        f"process {proc.get('process_id')} area {area.get('area_id')} "
                        f"virtual-link {link.get('address')}"
                    )
                    auth_type = auth.get("auth_type")
                    needed = VIRTUAL_LINK_AUTH_VALUES.get(auth_type, ())
                    missing = [name for name in needed if name not in auth]
                    if missing:
                        self._module.fail_json(
                            msg=f"{where}: authentication with auth_type {auth_type} "
                            f"needs {' and '.join(missing)}",
                        )
                    for owner, names in VIRTUAL_LINK_AUTH_VALUES.items():
                        given = [name for name in names if name in auth]
                        if given and owner != auth_type:
                            shown = "not given" if auth_type is None else auth_type
                            self._module.fail_json(
                                msg=f"{where}: authentication {' and '.join(given)} can be "
                                f"used only with auth_type {owner} (auth_type is {shown})",
                            )

    def _processes_by_id(self, config: dict) -> dict:
        """Return the processes of config keyed by process ID, with lists as dicts."""
        processes = {}
        if config:
            for entry in config.get("processes", []):
                processes.update({(entry["process_id"]): entry})
        # turn all lists of dicts into dicts prior to merge
        if processes:
            self._list_to_dict(processes)
        return processes

    @staticmethod
    def _remove_defaults(processes: dict) -> None:
        """Remove the settings that have the default value IX does not show."""
        for proc in processes.values():
            remove_defaults(proc, PROCESS_DEFAULTS)
            distance = proc.get("distance")
            if distance and all(
                value == DEFAULT_DISTANCE for value in distance.values()
            ):
                del proc["distance"]
            for area in proc.get("areas", {}).values():
                remove_defaults(area, AREA_DEFAULTS)
                nssa = area.get("nssa")
                if nssa and nssa.get("set") is not False:
                    remove_defaults(nssa, NSSA_DEFAULTS)
                    # the area stays an NSSA when only defaults were given
                    nssa["set"] = True

    @staticmethod
    def _drop_nssa_range_defaults(processes: dict) -> None:
        """Remove not_advertise false and tag 0 from the NSSA ranges.

        They are the defaults of "nssa-range", and IX shows neither of them,
        so a range is compared and sent as if they were left out.
        """
        for proc in processes.values():
            for entry in (proc.get("nssa_ranges") or {}).values():
                if entry.get("not_advertise") is False:
                    del entry["not_advertise"]
                if entry.get("tag") == "0":
                    del entry["tag"]

    @staticmethod
    def _default_cost_areas(processes: dict) -> set:
        """Return the (process ID, area ID) pairs that have a default_cost."""
        return {
            (pid, area_id)
            for pid, proc in processes.items()
            for area_id, area in proc.get("areas", {}).items()
            if area.get("default_cost") is not None
        }

    def _validate_default_cost(self, processes: dict, want_costs: set) -> None:
        """Fail if default_cost is given for an area that is not a stub area.

        IX accepts "area N default-cost" for any area, but it keeps the value
        only for a stub area: a normal area does not show it, and an NSSA
        shows it as its "nssa ... default-metric". Either way the module
        would send it on every run.

        Only the default_cost that want gives is checked, on the area after
        merged has added the settings of the device that want does not give.
        The default cost of the device is not checked: "no area N stub" for
        stub set false removes it.
        """
        for pid, area_id in sorted(want_costs):
            area = processes[pid]["areas"][area_id]
            if (area.get("stub") or {}).get("set"):
                continue
            if area.get("nssa"):
                reason = (
                    "on an NSSA, IX sets it as the nssa default-metric; "
                    "use nssa.default_metric instead"
                )
            else:
                reason = "IX does not keep it for a normal area"
            self._module.fail_json(
                msg=f"process {pid} area {area_id}: default_cost can be used only for a "
                f"stub area ({reason})",
            )

    def _compare(self, want: dict, have: dict) -> None:
        """Add the commands that change have into want, using the parsers."""
        begin = len(self.commands)
        self.compare(parsers=self.parsers, want=want, have=have)
        self._complex_compare(want=want, have=have)
        self._redistribute_compare(want=want, have=have)
        self._areas_compare(want, have)
        # want can differ from have with nothing to send (have has the area
        # that IX adds for a network), so the process line is sent only
        # before other commands, or to create the process.
        if len(self.commands) != begin or not have:
            self.commands.insert(
                begin,
                self._tmplt.render(want or have, "pid", negate=False),
            )

    def _complex_compare(self, want: dict, have: dict) -> None:
        complex_parsers = ["network", "passive_interfaces", "nssa_ranges"]
        for _parser in complex_parsers:
            wdist = want.get(_parser, {})
            hdist = have.get(_parser, {})
            for key, wanting in wdist.items():
                haveing = hdist.pop(key, {})
                if wanting != haveing:
                    # IX identifies a network by its address and an
                    # nssa-range by its prefix, and rejects registering them
                    # again with other values ("This network is already
                    # registered.", "This range is already registered."), so
                    # the existing entry must be removed first in every state.
                    if haveing:
                        self.addcmd(haveing, _parser, negate=True)
                    self.addcmd(wanting, _parser, negate=False)
            for haveing in hdist.values():
                self.addcmd(haveing, _parser, negate=True)

    @staticmethod
    def _merge_base(haved: dict, wantd: dict) -> dict:
        """Return haved without the redistribute bgp lines that want gives another AS number.

        IX holds one redistribute bgp line and replaces it as a whole when the
        AS number changes (verified on IX2215 10.11.18), so the options of the
        line of the old AS number are not kept for the new one.
        """
        base = deepcopy(haved)
        for pid, want in wantd.items():
            wbgp = want.get("redistribute", {}).get("bgp")
            hdist = base.get(pid, {}).get("redistribute", {})
            if (
                wbgp
                and "bgp" in hdist
                and hdist["bgp"]["as_number"] != wbgp["as_number"]
            ):
                del hdist["bgp"]
        return base

    def _validate_redistribute(self) -> None:
        """Fail the module on redistribute entries that IX cannot hold as given."""
        for proc in (self.want or {}).get("processes") or []:
            where = "process {}".format(proc["process_id"])
            protocols = set()
            for entry in proc.get("redistribute") or []:
                if not entry:
                    self._module.fail_json(
                        msg=f"{where}: a redistribute entry has no protocol; "
                        "use set: true for a protocol without options",
                    )
                if len(entry) != 1:
                    self._module.fail_json(
                        msg="{}: a redistribute entry takes one protocol, got {}".format(
                            where,
                            ", ".join(sorted(entry)),
                        ),
                    )
                ((protocol, options),) = entry.items()
                others = sorted(set(options) - {"set"})
                if options.get("set") is False and others:
                    self._module.fail_json(
                        msg=f"{where}: set false of redistribute {protocol} "
                        f"cannot be given with {', '.join(others)}",
                    )
                route_map = options.get("route_map")
                if route_map and route_map != route_map.strip():
                    self._module.fail_json(
                        msg=f"{where}: route_map {route_map!r} of redistribute "
                        f"{protocol} starts or ends with a space, which IX "
                        "removes; remove the spaces",
                    )
                if route_map and route_map != route_map.lower():
                    self._module.fail_json(
                        msg=f"{where}: route_map {route_map} of redistribute "
                        f"{protocol} has uppercase letters, which IX stores in "
                        "lowercase; write it in lowercase",
                    )
                # one line per protocol: IX replaces "redistribute bgp" with
                # another AS number (verified on IX2215 10.11.18)
                if protocol in protocols:
                    self._module.fail_json(
                        msg=f"{where}: redistribute {protocol} is given more than once",
                    )
                protocols.add(protocol)

    @staticmethod
    def _drop_redistribute_defaults(processes: dict) -> None:
        """Remove the redistribute options that equal the IX defaults.

        The running-config never shows them, so have never has them. Dropping
        them makes giving a default idempotent, and turns a change back to the
        default into the line without the option.
        """
        for proc in processes.values():
            for entry in proc.get("redistribute", {}).values():
                for key, default in REDISTRIBUTE_DEFAULTS.items():
                    if entry.get(key) == default:
                        del entry[key]

    @staticmethod
    def _drop_redistribute_set_false(processes: dict) -> None:
        """Remove the redistribute entries with set false.

        set false means that the device does not have the line. In merged this
        happens after want is merged onto have, so the line of the device is
        removed.
        """
        for proc in processes.values():
            if proc.get("redistribute"):
                proc["redistribute"] = {
                    key: entry
                    for key, entry in proc["redistribute"].items()
                    if entry.get("set") is not False
                }

    def _redistribute_compare(self, want: dict, have: dict) -> None:
        """Send the redistribute lines that differ, and remove the unwanted ones.

        Sending a line again replaces the whole line, and leaving an option
        out sets its default (verified on IX2215 10.11.18), so a changed entry
        needs no "no" first.
        """
        wdist = want.get("redistribute", {})
        hdist = have.get("redistribute", {})
        for key, wanting in wdist.items():
            if wanting != hdist.pop(key, None):
                self.addcmd(wanting, "redistribute", negate=False)
        for haveing in hdist.values():
            self.addcmd(haveing, "redistribute", negate=True)

    def _areas_compare(self, want: dict, have: dict) -> None:
        wareas = want.get("areas", {})
        hareas = have.get("areas", {})
        # IX adds "area N" by itself for the area of a network and rejects
        # "no area N" while a network uses it ("Area contains some interfaces
        # or virtual-links."), so such an area is kept without its options.
        in_use = {entry.get("area") for entry in want.get("network", {}).values()}
        # IX also adds the backbone area for a virtual-link, and rejects "no
        # area 0" while one exists ("Backbone area cannot be deleted, remove
        # virtual-link first."). It shows the area as "area 0", or as "area
        # 0.0.0.0" when it was given so.
        if any(entry.get("virtual_links") for entry in wareas.values()):
            in_use.update(name for name in hareas if _is_backbone(name))
        for name, entry in wareas.items():
            self._area_compare(want=entry, have=hareas.pop(name, {}))
        # The areas with virtual-links go first, so that their virtual-links
        # are removed before "no area 0" of the backbone area.
        for name, entry in sorted(
            hareas.items(),
            key=lambda item: not item[1].get("virtual_links"),
        ):
            if name in in_use:
                self._area_compare(want={"area_id": name}, have=entry)
            else:
                self._area_remove(have=entry)

    def _area_remove(self, have: dict) -> None:
        """Remove an area that is not wanted.

        "no area N" also removes the stub, nssa and default-cost settings of
        the area, and IX rejects removing them afterwards ("Area not found.").
        But the area's ranges stay in the running-config, and IX rejects
        "no area N" while the area has virtual-links, so those are removed
        first.
        """
        self._area_complex_compare(want={}, have=have, area_id=have["area_id"])
        self.addcmd(have, "area_id", negate=True)

    def _area_compare(self, want: dict, have: dict) -> None:
        self.compare(parsers=["area_id"], want=want, have=have)
        self._stub_compare(want, have)
        self.compare(parsers=["nssa", "default_cost"], want=want, have=have)
        self._area_complex_compare(
            want,
            have,
            want.get("area_id") or have.get("area_id"),
        )

    def _stub_compare(self, want: dict, have: dict) -> None:
        """Add the command that changes the stub setting of have into want.

        "area N stub" also removes the no-summary of a stub area, and
        "no area N stub" removes the whole stub setting, with no-summary and
        the default cost. want has no stub, or stub set false, for a normal
        area.
        """
        wstub = want.get("stub") or {}
        hstub = have.get("stub") or {}
        if wstub.get("set"):
            if wstub != hstub:
                self.addcmd(want, "stub", negate=False)
        elif hstub:
            self.addcmd(
                {"area_id": have["area_id"], "stub": {"set": True}},
                "stub",
                negate=True,
            )

    def _area_complex_compare(
        self,
        want: dict,
        have: dict,
        area_id: str | None,
    ) -> None:
        area_complex_parsers = ["ranges", "virtual_links"]
        for _parser in area_complex_parsers:
            wantr = want.get(_parser, {})
            haver = have.get(_parser, {})
            for key, wanting in wantr.items():
                haveing = haver.pop(key, {})
                haveing["area_id"] = area_id
                wanting["area_id"] = area_id
                if wanting != haveing:
                    # A virtual-link line replaces all the options of the
                    # virtual-link (IX2215 10.11.17), so removing it first
                    # is not needed and would tear the link down (#195).
                    if (
                        haveing
                        and _parser != "virtual_links"
                        and self.state in ["overridden", "replaced"]
                    ):
                        self.addcmd(haveing, _parser, negate=True)
                    self.addcmd(wanting, _parser, negate=False)
            for haveing in haver.values():
                haveing["area_id"] = area_id
                self.addcmd(haveing, _parser, negate=True)

    def _list_to_dict(self, param: dict) -> None:
        for proc in param.values():
            for area in proc.get("areas", []):
                self._normalize_stub(area)
                area["ranges"] = {
                    entry["address"]: entry for entry in area.get("ranges", [])
                }
                area["virtual_links"] = {
                    entry["address"]: entry for entry in area.get("virtual_links", [])
                }
            proc["areas"] = {entry["area_id"]: entry for entry in proc.get("areas", [])}

            # list to dict
            if proc.get("network"):
                proc["network"] = {
                    entry["address"]: entry for entry in proc.get("network", [])
                }
            if proc.get("redistribute"):
                # set true only fills an entry without options; the entry itself
                # stands for the line, so it is left out of the comparison. set
                # false stays until _drop_redistribute_set_false removes the entry
                proc["redistribute"] = {
                    protocol: dict(
                        {k: v for k, v in options.items() if k != "set" or v is False},
                        protocol=protocol,
                    )
                    for entry in proc["redistribute"]
                    for protocol, options in entry.items()
                }
            if proc.get("passive_interfaces"):
                proc["passive_interfaces"] = {
                    entry: {"interface": entry}
                    for entry in proc.get("passive_interfaces", [])
                }
            if proc.get("nssa_ranges"):
                # keyed by prefix only: IX allows one nssa-range per prefix
                proc["nssa_ranges"] = {
                    entry["range"]: entry for entry in proc["nssa_ranges"]
                }

    @staticmethod
    def _normalize_nssa(processes: dict) -> None:
        """Give nssa the form the parser returns for "area N nssa [options]".

        Any nssa option implies an NSSA, and an option set to false is the
        same as leaving it out. set false means the area is not an NSSA, so
        nssa is dropped; in merged this happens after want is merged onto
        have, so the NSSA of the device is removed.
        """
        for proc in processes.values():
            for area in proc.get("areas", {}).values():
                nssa = area.get("nssa")
                if not nssa:
                    continue
                if nssa.get("set") is False:
                    del area["nssa"]
                    continue
                options = {
                    key: value
                    for key, value in nssa.items()
                    if key != "set" and value is not False
                }
                area["nssa"] = {"set": True, **options}

    @staticmethod
    def _normalize_virtual_link_auth(processes: dict) -> None:
        """Give authentication the form the parser returns, which has no set.

        set false means no authentication, so authentication is dropped; in
        merged this happens after want is merged onto have, so the
        authentication of the device is removed. A virtual-link line replaces
        all the options of the virtual-link, so the line without
        authentication is enough to remove it. "no area N virtual-link X
        authentication" would remove the whole virtual-link.
        """
        for proc in processes.values():
            for area in proc.get("areas", {}).values():
                for link in area.get("virtual_links", {}).values():
                    if link.get("authentication", {}).pop("set", None) is False:
                        del link["authentication"]

    @staticmethod
    def _normalize_stub(area: dict) -> None:
        """Give stub the form the parser returns for "area N stub [no-summary]".

        no_summary implies a stub area ("area N stub no-summary"), and
        no_summary false is the same as leaving it out. set false (a normal
        area) is kept as it is, so that merged does not take the stub
        setting of the device.
        """
        stub = area.get("stub")
        if stub is None:
            return
        if stub.get("no_summary"):
            area["stub"] = {"set": True, "no_summary": True}
        elif stub.get("set") is not None:
            area["stub"] = {"set": stub["set"]}
        else:
            del area["stub"]
