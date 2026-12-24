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
  - IX shows some values in its own form, and the module compares values as
    written. Write route-map names, IPv6 prefixes and area IDs as the
    running-config shows them. The descriptions of those options tell what
    happens otherwise.
  - B(Default values are treated as not specified.) IX does not show
    C(area <area_id> default-cost 1) or a C(distance) line whose three
    distances are all 110 in the running-config, so I(areas[].default_cost=1)
    and a I(distance) with all three values 110 are ignored, the same as
    leaving them out.
  - IX does not show C(metric 1), C(metric-type 2) or C(tag 0) of a
    C(redistribute) line either, so I(metric=1), I(metric_type=2) and I(tag=0)
    in I(redistribute) are ignored. An entry that has only these values still
    redistributes the protocol.
  - With I(state=merged), options that are not specified keep the value
    currently on the device, so I(state=merged) cannot set these options back
    to their defaults. Use I(state=replaced) or I(state=overridden) and leave
    the option out.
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
                  - IX takes the two forms of an area ID, such as C(1) and C(0.0.0.1),
                    as one area. Write an area ID in the form that the running-config
                    shows, and use the same form in I(areas) and I(network). With
                    another form, I(state=replaced) and I(state=overridden) set the area
                    and then remove it with C(no area) in the old form, so the area is
                    gone until the next run.
                type: str
              default_cost:
                description:
                  - The default cost vaule of stub area
                  - The default (1) is treated as not specified (see the notes).
                type: int
              ranges:
                description: Setting configuration of address range for area
                type: list
                elements: dict
                suboptions:
                  address:
                    description:
                      - IPv6 address range (X:X::X:X/<0-128>)
                      - Write the prefix in the form that IX shows, such as
                        C(2001:db8:98::/48) rather than C(2001:DB8:98::/48) or
                        C(2001:db8:98:0::/48). IX writes it in lower case and shortens
                        the zeros, so with another form I(state=merged) sends the range
                        on every run, and I(state=replaced) and I(state=overridden)
                        remove the range on every other run.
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
                    description:
                      - C(true) makes the area a stub area.
                      - C(false) makes it a normal area. For a stub area, the
                        module sends C(no area N stub), which also removes the
                        no-summary of the area.
                    type: bool
                  no_summary:
                    description:
                      - Do not send summary LSA to stub area
                      - C(true) also makes the area a stub area, as I(set) does,
                        so it cannot be used with I(set=false).
                      - C(false) is the same as leaving it out. It does not make
                        the area a stub area, and with I(state=merged) the area
                        keeps the no-summary of the device.
                    type: bool
          distance:
            description:
              - Define an administrative distance
              - A process restart is required for the settings to take effect
              - When all three distances are 110 (the default), I(distance) is
                treated as not specified (see the notes). Otherwise IX shows
                only the distances that are not 110.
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
                description:
                  - Set the OSPF area ID
                  - IX takes C(1) and C(0.0.0.1) as one area (see I(areas[].area_id)).
                    Write the area ID in the form that the C(area) line of the
                    running-config shows. With another form, I(state=replaced) and
                    I(state=overridden) can fail with
                    C(% Area contains some interfaces or virtual-links.)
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
                description:
                  - Route-map reference name
                  - IX shows a route-map name in lower case. Write it in lower case,
                    such as C(rm1) rather than C(RM1). With another case,
                    I(state=merged), I(state=replaced) and I(state=overridden) send it
                    on every run.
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
                      - C(false) means that the protocol is not redistributed. The module removes the line
                        (C(no redistribute connected)) if the device has one, also with I(state=merged).
                        It cannot be given with another option of I(connected).
                    type: bool
                  metric:
                    description:
                      - The metric of the redistributed routes (1-16777215).
                      - The default (1) is treated as not specified (see the notes).
                    type: int
                  metric_type:
                    description:
                      - The metric type of the redistributed routes as external routes.
                      - The default (2) is treated as not specified (see the notes).
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description:
                      - The tag of the redistributed routes (0-4294967295).
                      - The default (0) is treated as not specified (see the notes).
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
                    description:
                      - The metric of the redistributed routes (1-16777215).
                      - The default (1) is treated as not specified (see the notes).
                    type: int
                  metric_type:
                    description:
                      - The metric type of the redistributed routes as external routes.
                      - The default (2) is treated as not specified (see the notes).
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description:
                      - The tag of the redistributed routes (0-4294967295).
                      - The default (0) is treated as not specified (see the notes).
                    type: int
              rip:
                description: Redistribute the routes of RIP.
                type: dict
                suboptions:
                  set:
                    description:
                      - Redistribute the protocol without options. It is needed only when no other option is given.
                      - C(false) means that the protocol is not redistributed. The module removes the line
                        (C(no redistribute rip)) if the device has one, also with I(state=merged).
                        It cannot be given with another option of I(rip).
                    type: bool
                  metric:
                    description:
                      - The metric of the redistributed routes (1-16777215).
                      - The default (1) is treated as not specified (see the notes).
                    type: int
                  metric_type:
                    description:
                      - The metric type of the redistributed routes as external routes.
                      - The default (2) is treated as not specified (see the notes).
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description:
                      - The tag of the redistributed routes (0-4294967295).
                      - The default (0) is treated as not specified (see the notes).
                    type: int
              static:
                description: Redistribute the static routes.
                type: dict
                suboptions:
                  set:
                    description:
                      - Redistribute the protocol without options. It is needed only when no other option is given.
                      - C(false) means that the protocol is not redistributed. The module removes the line
                        (C(no redistribute static)) if the device has one, also with I(state=merged).
                        It cannot be given with another option of I(static).
                    type: bool
                  metric:
                    description:
                      - The metric of the redistributed routes (1-16777215).
                      - The default (1) is treated as not specified (see the notes).
                    type: int
                  metric_type:
                    description:
                      - The metric type of the redistributed routes as external routes.
                      - The default (2) is treated as not specified (see the notes).
                    type: int
                    choices: [1, 2]
                  route_map:
                    description:
                      - The route-map applied to the routes, at most 31 characters.
                      - IX stores the name in lowercase, so a name with uppercase letters fails the module.
                      - IX removes spaces at the start and the end of the name, so a name with them fails the module.
                    type: str
                  tag:
                    description:
                      - The tag of the redistributed routes (0-4294967295).
                      - The default (0) is treated as not specified (see the notes).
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

# Before state:
# -------------
# (no ipv6 router ospf)

- name: Configure OSPFv3 process 1
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - interface: GigaEthernet2.0
              area: "0"
          areas:
            - area_id: "1"
              stub:
                set: true
          passive_interfaces:
            - GigaEthernet2.0
    state: merged

# Commands sent:
# - ipv6 router ospf 1
# - router-id 192.0.2.1
# - network GigaEthernet2.0 area 0
# - passive-interface GigaEthernet2.0
# - area 1
# - area 1 stub

# Using merged to redistribute routes

# Before state:
# -------------
# ipv6 router ospf 1
#   router-id 192.0.2.1
#   area 0
#   network GigaEthernet2.0 area 0

- name: Redistribute connected routes and OSPFv3 process 2 into OSPFv3 process 1
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
          redistribute:
            - connected:
                set: true
            - ospf:
                process_id: 2
                metric: 20
    state: merged

# Commands sent:
# - ipv6 router ospf 1
# - redistribute connected
# - redistribute ospf 2 metric 20

# Using replaced

# Before state:
# -------------
# ipv6 router ospf 1
#   router-id 192.0.2.1
#   area 0
#   area 1 stub
#   network GigaEthernet2.0 area 0
#   passive-interface GigaEthernet2.0

- name: Replace the configuration of OSPFv3 process 1
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - interface: Loopback0.0
              area: "0"
    state: replaced

# Commands sent:
# - ipv6 router ospf 1
# - network Loopback0.0 area 0
# - no network GigaEthernet2.0 area 0
# - no passive-interface GigaEthernet2.0
# - no area 1

# Using overridden

# Before state:
# -------------
# ipv6 router ospf 1
#   router-id 192.0.2.1
#   area 0
#   network Loopback0.0 area 0

- name: Override every OSPFv3 process
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 2
          router_id: 192.0.2.2
          network:
            - interface: GigaEthernet2.0
              area: "0"
    state: overridden

# Commands sent:
# - no ipv6 router ospf 1
# - ipv6 router ospf 2
# - router-id 192.0.2.2
# - network GigaEthernet2.0 area 0

# Using deleted

# Before state:
# -------------
# ipv6 router ospf 2
#   router-id 192.0.2.2
#   area 0
#   network GigaEthernet2.0 area 0

- name: Remove OSPFv3 process 2
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 2
    state: deleted

# Commands sent:
# - no ipv6 router ospf 2

# Using gathered

# Before state:
# -------------
# ipv6 router ospf 1
#   router-id 192.0.2.1
#   area 0
#   area 1 stub
#   network GigaEthernet2.0 area 0
#   passive-interface GigaEthernet2.0

- name: Gather the OSPFv3 configuration
  rucdev.ix.ix_ospfv3:
    state: gathered

# Task Output:
# gathered:
#   processes:
#     - process_id: 1
#       router_id: 192.0.2.1
#       areas:
#         - area_id: "0"
#         - area_id: "1"
#           stub:
#             set: true
#       network:
#         - interface: GigaEthernet2.0
#           area: "0"
#       passive_interfaces:
#         - GigaEthernet2.0

# Using rendered

- name: Render the commands for provided configuration
  rucdev.ix.ix_ospfv3:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - interface: GigaEthernet2.0
              area: "0"
    state: rendered

# Task Output:
# rendered:
#   - ipv6 router ospf 1
#   - router-id 192.0.2.1
#   - network GigaEthernet2.0 area 0

# Using parsed

- name: Parse the provided configuration
  rucdev.ix.ix_ospfv3:
    running_config: |
      ipv6 router ospf 1
        router-id 192.0.2.1
        area 0
        area 1 stub
        network GigaEthernet2.0 area 0
        passive-interface GigaEthernet2.0
      !
    state: parsed

# Task Output:
# parsed:
#   processes:
#     - process_id: 1
#       router_id: 192.0.2.1
#       areas:
#         - area_id: "0"
#         - area_id: "1"
#           stub:
#             set: true
#       network:
#         - interface: GigaEthernet2.0
#           area: "0"
#       passive_interfaces:
#         - GigaEthernet2.0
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
