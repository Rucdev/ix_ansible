#!/usr/bin/python
# Copyright: Contributors to the Ansible project
#
# This file is part of Ansible
#
# Ansible is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ansible is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ansible.  If not, see <http://www.gnu.org/licenses/>.
#


"""The ix_command module."""

DOCUMENTATION = """
module: ix_command
author: Yushi Takeda (@rucdev)
short_description: Run commands on remote NEC IX devices.
description:
  - Send arbitrary commands to an IX node and return the results read from the device.
version_added: 0.1.0
options:
  commands:
    description:
      - List of commands to send to the remote IX device.
        The resulting output from the command is returned.
        If the I(wait_for) argument is provided, the module
        is not returned until the condition is satisfied or
        the number of retries has expired. If a command sent
        to the device requires answering a prompt, it is
        possible to pass a dict containing I(command), I(answer)
        and I(prompt).
    required: true
    type: list
    elements: raw
  wait_for:
    description:
      - List of conditions to evaluate against the output of the
        command. The task will wait for each condition to be true
        before moving forward. If the conditional is not true within
        the configured number of retries, the task fails. See examples.
    aliases:
      - waitfor
    type: list
    elements: str
  retries:
    description:
      - Specifies the number of retries a command should be tried before it is considered
        failed. The command is run on the target device every retry and evaluated against
        the I(wait_for) conditions.
    default: 9
    type: int
  interval:
    description:
      - Configures the interval in seconds to wait between retries of the command. If
        the command does not pass the specified conditions, the interval indicates how
        long to wait before trying the command again.
    default: 1
    type: int
"""

EXAMPLES = """
- name: Get the running-config
  rucdev.ix.ix_command:
    commands: show running-config

- name: Run multiple commands
  rucdev.ix.ix_command:
    commands:
      - show clock
      - show ip route

# Task Output (stdout_lines):
# stdout_lines:
#   - - Saturday, 12 December 2026 18:09:50 +09 00
#   - - IP Routing Table - 3 entries, 1 hidden, 2044 frees
#     - 'Entries: 2 Connected, 1 Static, 0 RIP, 0 OSPF, 0 BGP'
#     - ...
#     - S*   0.0.0.0/0 [1/1] via 192.0.2.254, GigaEthernet0.0, 7d5h40m47s
#     - ...

- name: Run show version and check to see if output contains IX
  rucdev.ix.ix_command:
    commands: show version
    wait_for: result[0] contains IX
"""

RETURN = """
stdout:
  description: The set of responses from the commands
  returned: always apart from low level errors (such as action plugin)
  type: list
  sample: ['...', '...']
stdout_lines:
  description: The value of stdout split into a list
  returned: always apart from low level errors (such as action plugin)
  type: list
  sample: [['...', '...'], ['...'], ['...']]
failed_conditions:
  description: The list of conditionals that have failed
  returned: failed
  type: list
  sample: ['...', '...']
"""

import time

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.parsing import (
    Conditional,
)
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
    to_lines,
    transform_commands,
)

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.ix import (
    run_commands,
)


def parse_commands(module: AnsibleModule, warnings: list) -> list:
    """Return the commands to run; in check mode, skip non-show commands with a warning."""
    commands = transform_commands(module)

    if module.check_mode:
        for item in list(commands):
            if not item["command"].startswith("show"):
                warnings.append(
                    f"Only show commands are supported when using check mode, not executing {item['command']}",
                )
                commands.remove(item)
    return commands


def main() -> None:
    """Run the module."""
    argument_spec = {
        "commands": {"type": "list", "elements": "raw", "required": True},
        "wait_for": {"type": "list", "elements": "str", "aliases": ["waitfor"]},
        "retries": {"default": 9, "type": "int"},
        "interval": {"default": 1, "type": "int"},
    }
    module = AnsibleModule(argument_spec=argument_spec, supports_check_mode=True)
    warnings = []
    result = {"changed": False, "warnings": warnings}
    commands = parse_commands(module, warnings)
    wait_for = module.params["wait_for"] or []
    conditionals = []

    try:
        conditionals = [Conditional(c) for c in wait_for]
    except AttributeError as exc:
        module.fail_json(msg=exc)

    retries = module.params["retries"]
    interval = module.params["interval"]

    while retries >= 0:
        responses = run_commands(module, commands)
        for item in list(conditionals):
            if item(responses):
                conditionals.remove(item)
        if not (conditionals):
            break
        time.sleep(interval)
        retries -= 1

    if conditionals:
        failed_conditions = [item.raw for item in conditionals]
        msg = "One or more conditional statements have not been satisfied"
        module.fail_json(msg=msg, failed_conditions=failed_conditions)

    result.update({"stdout": responses, "stdout_lines": list(to_lines(responses))})
    module.exit_json(**result)


if __name__ == "__main__":
    main()
