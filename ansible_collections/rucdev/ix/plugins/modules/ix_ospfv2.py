#!/usr/bin/python
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The module file for ix_ospfv2."""

DOCUMENTATION = """
module: ix_ospfv2
short_description: Resource module to configure OSPF.
description:
  - This module provides declarative management of OSPF on NEC IX devices.
version_added: 0.2.0
author:
  - Yushi Takeda(@Rucdev)
notes:
  - Tested against NEC IX version 10.2.39 on IX 2105.
  - Tested against NEC IX version 10.10.29 on IX 2215 (nssa_ranges).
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
    description: A dictionary of OSPF options.
    type: dict
    suboptions:
      processes:
        description:
          - List of OSPF instance.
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
                  - The default cost vaule of area
                  - Can be used only for a stub area (I(stub)), and the module
                    fails otherwise. IX does not keep the default cost of a
                    normal area, and for an NSSA it sets the I(nssa.default_metric)
                    instead, so use that for an NSSA.
                type: int
              nssa:
                description:
                  - Settings for configuring the area as a nssa
                type: dict
                suboptions:
                  no_summary:
                    description: Do not send summary LSA to Not-So-Stubby area
                    type: bool
                  translate:
                    description: Always convert Type-7 LSA to Type-5 LSA
                    type: bool
                  stability_interval:
                    description: The time to keep translations running after you are no longer a Translator
                    type: int
                  default_metric:
                    description: The cost of Type-7 default route advertised to NSSA
                    type: int
                  default_metric_type:
                    description: Type-7 default route type to be advertised to NSSA
                    type: int
                    choices:
                      - 1
                      - 2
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
              virtual_links:
                description:
                  - Setting configuration for virtual-link
                  - The maximum number of Virtual-links that can be configured is 16
                type: list
                elements: dict
                suboptions:
                  address:
                    description: Opposite address of the virtual link
                    type: str
                  authentication:
                    description: Virtual link authentication
                    type: dict
                    suboptions:
                      auth_type:
                        description: Virtual link authentication type
                        type: str
                        default: "null"
                        choices:
                          - "text"
                          - "message-digest"
                          - "null"
                      text_password:
                        description: Authentication text password
                        type: str
                      message_digest_key_id:
                        description: Message digest key id(1~255)
                        type: int
                      message_digest_password:
                        description: Message digest password
                        type: str
                  dead_interval:
                    description: Dead interval (seconds)
                    type: int
                    default: 40
                  hello_interval:
                    description: Hello interval (seconds)
                    type: int
                    default: 10
                  retransmit_interval:
                    description: Retransmit interval (seconds)
                    type: int
                    default: 5
                  transmit_delay:
                    description: Transit delay (seconds)
                    type: int
                    default: 1
          compatible:
            description: OSPF router compatibility list
            type: dict
            suboptions:
              rfc1583:
                description: compatible with RFC 1583
                type: bool
          default_metric:
            description: Set metric of redistributed routes
            type: int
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
              nssa_external:
                description: OSPF nssa-external routes
                type: int
                default: 110
          distribute_list:
            description:
              - Used for filtering when storing contents in the routing table
              - Specify a prefix list or route map
              - The OSPF process must be restarted for the settings to take effectJJ;W
            type: dict
            suboptions:
              type:
                description: Type of distribute list
                type: str
                choices:
                  - prefix
                  - route-map
              name:
                description: Name of the list for distribute
                type: str
          network:
            description: Enable routing on an OSPF network
            type: list
            elements: dict
            suboptions:
              address:
                description: Network number
                type: str
              area:
                description: Set the OSPF area ID
                type: str
          nssa_ranges:
            description: Setting configuration of address range for nssa
            type: list
            elements: dict
            suboptions:
              range:
                description: The range of aggregated route
                type: str
              not_advertise:
                description: Whether to distribute aggregated route
                type: bool
              tag:
                description: The tag to attach to aggregated route
                type: str
          originate_default:
            description: Setting of configure the default route
            type: dict
            suboptions:
              always:
                description: Always advertise default route
                type: bool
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
          passive_interfaces:
            description:
              - Setting of configure the specified interface not to send or receive OSPF packets
            type: list
            elements: str
          redistribute:
            description:
              - Redistribution of the routes of other protocols into OSPF. Each entry takes one protocol.
              - IX keeps one line for each protocol.
              - With I(merged), an option that is left out keeps its value.
                When I(bgp) is given another AS number, IX replaces the line, so the options
                of the old line are not kept.
              - With I(replaced) and I(overridden), an option that is left out goes back to the default.
              - IX does not show the defaults (metric 1, metric_type 2, tag 0) in the running-config.
                A value equal to the default is the same as not setting it.
            type: list
            elements: dict
            suboptions:
              bgp:
                description: Redistribute the routes of BGP.
                type: dict
                suboptions:
                  as_number:
                    description: The AS number of BGP (1-65535).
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
          rib:
            description:
              - Setting of rib
              - A process restart is required for the settings to take effect
            type: dict
            suboptions:
              max_entries:
                description: Setting of the max entries(64 ~ 65535)
                type: int
          router_id:
            description:
              - Setting of router id
              - A process restart is required for the settings to take effect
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

- name: Configure OSPFv2 process 1
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 1
          router_id: 10.0.0.1
          network:
            - address: 10.0.0.0/24
              area: "0"
          passive_interfaces:
            - GigaEthernet0.0
          redistribute:
            - static:
                set: true
            - connected:
                metric: 10
                metric_type: 1
            - bgp:
                as_number: 65000
                route_map: rm1
    state: merged

# Using deleted

- name: Remove OSPFv2 process 1
  rucdev.ix.ix_ospfv2:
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

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.ospfv2.ospfv2 import (
    Ospfv2Args,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.config.ospfv2.ospfv2 import (
    Ospfv2,
)


def main() -> None:
    """Run the module.

    :returns: the result form module invocation
    """
    module = AnsibleModule(
        argument_spec=Ospfv2Args.argument_spec,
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

    result = Ospfv2(module).execute_module()
    module.exit_json(**result)


if __name__ == "__main__":
    main()
