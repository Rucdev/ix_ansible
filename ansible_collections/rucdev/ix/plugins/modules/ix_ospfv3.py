#!/usr/bin/python
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The module file for ix_ospfv3."""

DOCUMENTATION = """
module: ix_ospfv3
short_description: Resource module to configure OSPF.
description:
  - This module provides declarative management of OSPF on NEC IX devices.
version_added: 0.2.0
author:
  - Yushi Takeda(@Rucdev)
notes:
  - Tested against NEC IX version 10.2.39 on IX 2105.
  - Tested against NEC IX version 10.11.18 on IX 2215 (redistribute).
  - Write interface names as the running-config shows them, such as
    C(GigaEthernet1.0). The module fails when the type in a name is written in
    another case, such as C(gigaethernet1.0).
  - IX also takes some other names for an interface and shows them under its own
    name, such as C(FastEthernet0/1.0) for C(GigaEthernet1.0) on IX2215. The
    module does not check such names. They never match the running-config, so
    I(state=merged) sends the configuration on every run, and I(state=replaced)
    and I(state=overridden) can remove it.
options:
  config:
    description: A dictionary of OSPFv3 options.
    type: dict
    suboptions:
      processes:
        description:
          - List of OSPFv3 instance.
        type: list
        elements: dict
        suboptions:
          process_id:
            description: Process ID
            required: true
            type: int
          areas:
            description:
              - OSPF area parameters
              - IX adds C(area <area_id>) by itself for the area of each I(network),
                and does not allow removing it while a network uses it. So with
                I(state=replaced) or I(state=overridden), the module keeps such an
                area even when I(areas) does not list it, and removes only its
                other settings.
            type: list
            elements: dict
            suboptions:
              area_id:
                description:
                  - The Area ID (0-4294967295 or A.B.C.D)
                type: str
              default_cost:
                description:
                  - The default cost vaule of stub area
                type: int
              ranges:
                description: Setting configuration of address range for area
                type: list
                elements: dict
                suboptions:
                  address:
                    description: IP address range (A.B.C.D/<0-32>)
                    type: str
                  advertise:
                    description: Advertise this range (default)
                    type: bool
                    default: true
              stub:
                description:
                  - Settings for configuring the area as a stub
                type: dict
                suboptions:
                  set:
                    description: Enable a stub area
                    type: bool
                  no_summary:
                    description:
                      - Do not send summary LSA to stub area
                      - C(true) also makes the area a stub area, as I(set) does.
                    type: bool
          distance:
            description:
              - Define an administrative distance
              - A process restart is required for the settings to take effect
            type: dict
            suboptions:
              external:
                description: OSPF external routes
                type: int
                default: 110
              inter_area:
                description: OSPF inter-area routes
                type: int
                default: 110
              intra_area:
                description: OSPF intra-area routes
                type: int
                default: 110
          network:
            description: Enable routing on an OSPF network
            type: list
            elements: dict
            suboptions:
              interface:
                description: Interface name
                type: str
              area:
                description: Set the OSPF area ID
                type: str
          originate_default:
            description: Setting of configure the default route
            type: dict
            suboptions:
              metric:
                description: OSPF default metric
                type: int
                default: 1
              metric_type:
                description: OSPF metric type for default routes
                type: int
                default: 2
              route_map:
                description: Route-map reference name
                type: str
              tag:
                description: Tag value to be assigned
                type: int
                default: 0
          passive_interfaces:
            description:
              - Setting of configure the specified interface not to send or receive OSPF packets
            type: list
            elements: str
          redistribute:
            description:
              - Redistribution of the routes of other protocols into OSPF. Each entry takes one protocol.
              - IX keeps one line for each protocol, and one for each process ID of ospf.
              - With I(merged), an option that is left out keeps its value.
              - With I(replaced) and I(overridden), an option that is left out goes back to the default.
              - IX does not show the defaults (metric 1, metric_type 2, tag 0) in the running-config.
                A value equal to the default is the same as not setting it.
            type: list
            elements: dict
            suboptions:
              connected:
                description: Redistribute the routes of the connected networks.
                type: dict
                suboptions:
                  set:
                    description:
                      - Redistribute the protocol without options. It is needed only when no other option is given.
                      - C(false) fails the module; remove the entry instead.
                    type: bool
                  metric:
                    description: The metric of the redistributed routes (1-16777215).
                    type: int
                  metric_type:
                    description: The metric type of the redistributed routes as external routes.
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description: The tag of the redistributed routes (0-4294967295).
                    type: int
              ospf:
                description: Redistribute the routes of another OSPFv3 process.
                type: dict
                suboptions:
                  process_id:
                    description: The process ID of the OSPFv3 process.
                    type: int
                    required: true
                  metric:
                    description: The metric of the redistributed routes (1-16777215).
                    type: int
                  metric_type:
                    description: The metric type of the redistributed routes as external routes.
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description: The tag of the redistributed routes (0-4294967295).
                    type: int
              rip:
                description: Redistribute the routes of RIP.
                type: dict
                suboptions:
                  set:
                    description:
                      - Redistribute the protocol without options. It is needed only when no other option is given.
                      - C(false) fails the module; remove the entry instead.
                    type: bool
                  metric:
                    description: The metric of the redistributed routes (1-16777215).
                    type: int
                  metric_type:
                    description: The metric type of the redistributed routes as external routes.
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description: The tag of the redistributed routes (0-4294967295).
                    type: int
              static:
                description: Redistribute the static routes.
                type: dict
                suboptions:
                  set:
                    description:
                      - Redistribute the protocol without options. It is needed only when no other option is given.
                      - C(false) fails the module; remove the entry instead.
                    type: bool
                  metric:
                    description: The metric of the redistributed routes (1-16777215).
                    type: int
                  metric_type:
                    description: The metric type of the redistributed routes as external routes.
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description: The tag of the redistributed routes (0-4294967295).
                    type: int
          router_id:
            description:
              - Setting of router id
              - A process restart is required for the settings to take effect
              - IX cannot remove the router-id of an OSPFv3 process except by
                removing the process. So with I(state=replaced) or
                I(state=overridden), a router-id that is not given is kept and the
                module returns a warning. Use I(state=deleted) to remove it with
                the process.
            type: str
          timers:
            description: Adjust routing timers
            type: dict
            suboptions:
              delay:
                description: The time between receipt of topology change and recalculation
                type: int
                default: 5
              hold:
                description: Consecutive calculation intervals
                type: int
                default: 10
  running_config:
    description:
      - This option is used only with state I(parsed).
      - The value of this option should be the output received from the ix
        device by executing the command B(show running-config ospf).
      - The state I(parsed) reads the configuration from C(running_config)
        option and transforms it into Ansible structured data as per the
        resource module's argspec and the value is then returned in the
        I(parsed) key within the result.
    type: str
  state:
    description:
      - The state the configuration should be left in
      - The states I(rendered), I(gathered) and I(parsed) does not perform any change
        on the device.
      - The state I(rendered) will transform the configuration in C(config) option to
        platform specific CLI commands which will be returned in the I(rendered) key
        within the result. For state I(rendered) active connection to remote host is
        not required.
      - The state I(gathered) will fetch the running configuration from device and transform
        it into structured data in the format as per the resource module argspec and
        the value is returned in the I(gathered) key within the result.
      - The state I(parsed) reads the configuration from C(running_config) option and
        transforms it into JSON format as per the resource module parameters and the
        value is returned in the I(parsed) key within the result. The value of C(running_config)
        option should be the same format as the output of command I(show running-config ospf)
        executed on device. For state I(parsed) active
        connection to remote host is not required.
    type: str
    choices:
      - merged
      - replaced
      - overridden
      - deleted
      - gathered
      - rendered
      - parsed
    default: merged
"""

EXAMPLES = """
# Using merged

- name: Configure OSPFv3 process 1
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
          router_id: 10.0.0.1
          network:
            - interface: GigaEthernet1.0
              area: "0"
          passive_interfaces:
            - GigaEthernet0.0
          redistribute:
            - connected:
                set: true
            - ospf:
                process_id: 2
                metric: 20
    state: merged

# Using deleted

- name: Remove OSPFv3 process 1
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
    state: deleted
"""

RETURN = """
before:
  description: The configuration prior to the module execution.
  returned: when I(state) is C(merged), C(replaced), C(overridden), C(deleted) or C(purged)
  type: dict
  sample: >
    This output will always be in the same format as the
    module argspec.
after:
  description: The resulting configuration after module execution.
  returned: when changed
  type: dict
  sample: >
    This output will always be in the same format as the
    module argspec.
commands:
  description: The set of commands pushed to the remote device.
  returned: when I(state) is C(merged), C(replaced), C(overridden), C(deleted) or C(purged)
  type: list
  sample:
    - sample command 1
    - sample command 2
    - sample command 3
rendered:
  description: The provided configuration in the task rendered in device-native format (offline).
  returned: when I(state) is C(rendered)
  type: list
  sample:
    - sample command 1
    - sample command 2
    - sample command 3
gathered:
  description: Facts about the network resource gathered from the remote device as structured data.
  returned: when I(state) is C(gathered)
  type: list
  sample: >
    This output will always be in the same format as the
    module argspec.
parsed:
  description: The device native config provided in I(running_config) option parsed into structured data as per module argspec.
  returned: when I(state) is C(parsed)
  type: list
  sample: >
    This output will always be in the same format as the
    module argspec.
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.ospfv3.ospfv3 import (
    Ospfv3Args,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.config.ospfv3.ospfv3 import (
    Ospfv3,
)


def main() -> None:
    """Run the module.

    :returns: the result form module invocation
    """
    module = AnsibleModule(
        argument_spec=Ospfv3Args.argument_spec,
        mutually_exclusive=[["config", "running_config"]],
        required_if=[
            ["state", "merged", ["config"]],
            ["state", "replaced", ["config"]],
            ["state", "overridden", ["config"]],
            ["state", "rendered", ["config"]],
            ["state", "parsed", ["running_config"]],
        ],
        supports_check_mode=True,
    )

    result = Ospfv3(module).execute_module()
    module.exit_json(**result)


if __name__ == "__main__":
    main()
