# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Terminal plugin for NEC IX routers."""

from __future__ import annotations

import json
import re

from typing import ClassVar

from ansible.errors import AnsibleConnectionFailure
from ansible.module_utils.common.text.converters import to_bytes, to_text
from ansible_collections.ansible.netcommon.plugins.plugin_utils.terminal_base import (
    TerminalBase,
)


class TerminalModule(TerminalBase):
    """Prompts and error messages of the IX CLI, and switching to config mode."""

    terminal_stdout_re: ClassVar[list] = [
        re.compile(
            rb"[\r\n]?[\w\+\-\.:\/\[\]]+(?:\([^\)]+\)){0,3}(?:[%$#]) ?$",
        ),
    ]

    # IX error messages that mean a command failed. Add new ones as they are found.
    terminal_stderr_re: ClassVar[list] = [
        # addresses that IX rejects in "ip address", "ipv6 address", "ip
        # route" and "ipv6 route", such as a broadcast or multicast address
        # (IX2215 10.11.18)
        re.compile(rb"% Improper address"),
        re.compile(rb"% Invalid address\."),
        re.compile(rb"% Inconsistent address and mask"),
        re.compile(rb"% Invalid destination prefix"),
        re.compile(rb"% Invalid nexthop address"),
        # prefix length 0 in "ipv6 address" and "no ipv6 address" (IX2215
        # 10.11.18): "% Invalid prefix length; must be in range from 1 to 128."
        re.compile(rb"% Invalid prefix length;"),
        # an IPv6 address that clashes with one already assigned (IX2215
        # 10.11.18): the same address on the interface, even with another
        # prefix length or anycast, or on another interface, and the same
        # prefix on another interface
        re.compile(rb"% .* is assigned to "),
        re.compile(rb"% .* has the same prefix\."),
        # an IPv6 address on an interface with autoconfig, and autoconfig on an
        # interface with an IPv6 address (IX2215 10.11.18)
        re.compile(rb"% Address autoconfig is already configured\."),
        re.compile(rb"% Address is already configured\. Remove all configured address"),
        re.compile(rb"% .* Invalid command\."),
        re.compile(rb"% .* -- Ambiguous command."),
        # address lines that IX rejects (IX2215 10.11.18): "no ip address" for
        # an address the interface does not have, a secondary or its removal
        # on an interface without a primary, and the primary as a secondary
        re.compile(rb"% .* is not assigned on "),
        re.compile(rb"% Secondary addresses not allowed without primary address"),
        re.compile(rb"% .* is assigned as primary address on "),
        # Also matches the form with the range, such as "Out of range 1 to 30."
        re.compile(rb"% .* -- Out of range"),
        re.compile(rb"% .* -- String too long\."),
        # a negative AS number or process ID in redistribute, such as "bgp -1"
        re.compile(rb"% .* -- Invalid number\."),
        re.compile(rb"% Expects a subcommand or item selection."),
        # ip unnumbered on Ethernet, a secondary address on an unnumbered
        # interface, and "no ip unnumbered" on an interface without it
        re.compile(rb"% Point-to-point \(non-multi-access\) interfaces only"),
        re.compile(rb"% Secondary addresses not allowed with unnumbered"),
        re.compile(rb"% Interface is not unnumbered"),
        # "ip address dhcp" and "ip address ipcp" on an interface that cannot
        # use them, and "no ip address dhcp" without it (IX2215 10.11.17)
        re.compile(rb"% No dynamic address assign via \S+ for this interface"),
        re.compile(rb"% DHCP client is not enabled on this interface"),
        re.compile(rb"% Another OSPF process is already running."),
        re.compile(rb"% This network is already registered."),
        re.compile(rb"% This range is already registered."),
        re.compile(rb"% Area not found."),
        re.compile(rb"% Area is a stub area or nssa, so virtual links are not allowed"),
        re.compile(rb"% Area contains some interfaces or virtual-links."),
        # "no area 0" while a virtual-link exists (IX2215 10.11.18)
        re.compile(rb"% Backbone area cannot be deleted"),
        re.compile(rb"% Same instance ID is already used."),
        re.compile(rb"% Invalid autonomous system number\."),
    ]

    terminal_config_prompt = re.compile(r"^.+\(config\)#$")

    def on_open_shell(self) -> None:
        """Do nothing when the shell opens."""

    def on_become(self, passwd: str | None = None) -> None:
        """Enter config mode, answering the password prompt when a password is given."""
        if self._get_prompt().endswith(b"(config)#"):
            return
        cmd = {"command": "configure"}
        if passwd:
            cmd["prompt"] = to_text(
                r"[\r\n]?Password: ?$",
                errors="surrogate_or_strict",
            )
            cmd["answer"] = passwd
        try:
            self._exec_cli_command(
                to_bytes(json.dumps(cmd), errors="surrogate_or_strict"),
            )
        except AnsibleConnectionFailure as exc:
            msg = "unable to switch configure mode"
            raise AnsibleConnectionFailure(msg) from exc

    def on_unbecome(self) -> None:
        """Leave config mode."""
        prompt = self._get_prompt()
        if prompt is None:
            return
        if b"(config" in prompt:
            self._exec_cli_command(b"configure")
            self._exec_cli_command(b"exit")
