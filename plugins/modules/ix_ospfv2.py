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
  - IX shows some values in its own form, and the module compares values as
    written. Write route-map names, prefixes and area IDs as the running-config
    shows them. The descriptions of those options tell what happens otherwise.
  - B(Default values are treated as not specified.) IX does not show
    C(area <area_id> default-cost 1), C(default-metric 1) or a C(distance) line
    whose four distances are all 110 in the running-config, so
    I(areas[].default_cost=1), I(default_metric=1) and a I(distance) with all
    four values 110 are ignored, the same as leaving them out.
  - In the same way, IX shows C(area <area_id> nssa stability-interval 40
    default-metric 1 default-metric-type 2) as C(area <area_id> nssa), so
    I(areas[].nssa.default_metric=1), I(areas[].nssa.default_metric_type=2) and
    I(areas[].nssa.stability_interval=40) are ignored. An I(nssa) that has only
    these values still makes the area an NSSA, the same as I(nssa.set=true).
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
                  - IX takes the two forms of an area ID, such as C(1) and C(0.0.0.1),
                    as one area. Write an area ID in the form that the running-config
                    shows, and use the same form in I(areas) and I(network). With
                    another form, I(state=replaced) and I(state=overridden) set the area
                    and then remove it with C(no area) in the old form, so the area is
                    gone until the next run.
                type: str
              default_cost:
                description:
                  - The default cost vaule of area
                  - Can be used only for a stub area (I(stub)), and the module
                    fails otherwise. IX does not keep the default cost of a
                    normal area, and for an NSSA it sets the I(nssa.default_metric)
                    instead, so use that for an NSSA.
                  - The default (1) is treated as not specified (see the notes).
                type: int
              nssa:
                description:
                  - Settings for configuring the area as a nssa
                type: dict
                suboptions:
                  set:
                    description:
                      - Configure the area as an NSSA (C(area <area_id> nssa)), with
                        no other option.
                      - Any other option of I(nssa) also configures it, so this is
                        needed only for an NSSA without options. The device shows such
                        an NSSA as C(area <area_id> nssa), which the module returns as
                        I(set=true).
                      - C(false) means that the area is not an NSSA. The module removes
                        the NSSA (C(no area <area_id> nssa)) if the area is one, also with
                        I(state=merged). It cannot be given with another option of
                        I(nssa).
                    type: bool
                  no_summary:
                    description: Do not send summary LSA to Not-So-Stubby area
                    type: bool
                  translate:
                    description: Always convert Type-7 LSA to Type-5 LSA
                    type: bool
                  stability_interval:
                    description:
                      - The time to keep translations running after you are no longer a Translator
                      - The default (40) is treated as not specified (see the notes).
                    type: int
                  default_metric:
                    description:
                      - The cost of Type-7 default route advertised to NSSA
                      - The default (1) is treated as not specified (see the notes).
                    type: int
                  default_metric_type:
                    description:
                      - Type-7 default route type to be advertised to NSSA
                      - The default (2) is treated as not specified (see the notes).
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
                    description:
                      - IP address range (A.B.C.D/<0-32>)
                      - Write the prefix with the host bits zero, such as C(10.98.0.0/16)
                        rather than C(10.98.0.1/16). IX clears the host bits, so with
                        another form I(state=merged) sends the range on every run, and
                        I(state=replaced) and I(state=overridden) remove the range on
                        every other run.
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
                        no-summary and the default cost (I(default_cost)) of
                        the area.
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
                    description:
                      - Virtual link authentication
                      - The values must fit I(auth_type). I(auth_type=text) needs
                        I(text_password), and I(auth_type=message-digest) needs
                        I(message_digest_key_id) and I(message_digest_password).
                        These values cannot be given with another I(auth_type) or
                        without I(auth_type). The module fails before sending anything
                        when the values do not fit.
                      - IX also takes C(authentication) and C(authentication message-digest)
                        without a key, but the module does not send them. A
                        virtual-link set that way on the device is gathered with only
                        I(auth_type), and giving that back to the module fails.
                    type: dict
                    suboptions:
                      set:
                        description:
                          - C(false) means that the virtual link has no authentication.
                            If it has one on the device, the module sends the virtual
                            link again without it, also with I(state=merged). It cannot
                            be given with another option of I(authentication).
                          - C(true) is the same as leaving it out, and needs
                            I(auth_type) and its values. The module does not return
                            I(set).
                        type: bool
                      auth_type:
                        description:
                          - Virtual link authentication type
                          - C(null) is not a choice. IX accepts C(authentication null) for a
                            virtual link, but does not show it in the running-config (the
                            same as no authentication), so it could never be idempotent. To
                            turn authentication off, use I(set=false).
                        type: str
                        choices:
                          - "text"
                          - "message-digest"
                      text_password:
                        description:
                          - Authentication text password
                          - Required with I(auth_type=text), and can be used only with it.
                        type: str
                      message_digest_key_id:
                        description:
                          - Message digest key id(1~255)
                          - Required with I(auth_type=message-digest), and can be used
                            only with it.
                        type: int
                      message_digest_password:
                        description:
                          - Message digest password
                          - Required with I(auth_type=message-digest), and can be used
                            only with it.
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
            description:
              - Set metric of redistributed routes
              - The default (1) is treated as not specified (see the notes).
            type: int
          distance:
            description:
              - Define an administrative distance
              - A process restart is required for the settings to take effect
              - When all four distances are 110 (the default), I(distance) is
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
                description:
                  - Name of the list for distribute
                  - IX shows a route-map name in lower case. Write it in lower case,
                    such as C(rm1) rather than C(RM1). With another case,
                    I(state=merged), I(state=replaced) and I(state=overridden) send it
                    on every run.
                type: str
          network:
            description: Enable routing on an OSPF network
            type: list
            elements: dict
            suboptions:
              address:
                description:
                  - Network number
                  - Write the address with the host bits zero, such as C(10.99.0.0/24)
                    rather than C(10.99.0.1/24). IX clears the host bits, so with
                    another form the next run sends the network again and fails with
                    C(% This network is already registered.)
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
          nssa_ranges:
            description: Setting configuration of address range for nssa
            type: list
            elements: dict
            suboptions:
              range:
                description: The range of aggregated route
                type: str
              not_advertise:
                description:
                  - Whether to distribute aggregated route
                  - The default (C(false)) is the same as leaving it out. IX does
                    not show it. With I(state=merged), leaving it out keeps the
                    current value, and C(false) removes C(not-advertise).
                type: bool
              tag:
                description:
                  - The tag to attach to aggregated route
                  - The default (C(0)) is the same as leaving it out. IX does not
                    show C(tag 0). With I(state=merged), leaving it out keeps the
                    current tag, and C(0) removes it.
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
                description:
                  - Route-map reference name
                  - IX shows a route-map name in lower case. Write it in lower case,
                    such as C(rm1) rather than C(RM1). With another case,
                    I(state=merged), I(state=replaced) and I(state=overridden) send it
                    on every run.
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

# Before state:
# -------------
# (no ip router ospf)

- name: Configure OSPFv2 process 1
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - address: 192.0.2.0/24
              area: "0"
          areas:
            - area_id: "1"
              stub:
                set: true
          passive_interfaces:
            - GigaEthernet2.0
    state: merged

# Commands sent:
# - ip router ospf 1
# - router-id 192.0.2.1
# - network 192.0.2.0/24 area 0
# - passive-interface GigaEthernet2.0
# - area 1
# - area 1 stub

# Using merged to redistribute routes

# Before state:
# -------------
# ip router ospf 1
#   router-id 192.0.2.1
#   area 0
#   network 192.0.2.0/24 area 0

- name: Redistribute static, connected and BGP routes into OSPFv2 process 1
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 1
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

# Commands sent:
# - ip router ospf 1
# - redistribute static
# - redistribute connected metric 10 metric-type 1
# - redistribute bgp 65000 route-map rm1

# Using replaced

# Before state:
# -------------
# ip router ospf 1
#   router-id 192.0.2.1
#   passive-interface GigaEthernet2.0
#   area 0
#   area 1
#   area 1 stub
#   network 192.0.2.0/24 area 0

- name: Replace the configuration of OSPFv2 process 1
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - address: 198.51.100.0/24
              area: "0"
    state: replaced

# Commands sent:
# - ip router ospf 1
# - network 198.51.100.0/24 area 0
# - no network 192.0.2.0/24 area 0
# - no passive-interface GigaEthernet2.0
# - no area 1

# Using overridden

# Before state:
# -------------
# ip router ospf 1
#   router-id 192.0.2.1
#   area 0
#   network 198.51.100.0/24 area 0

- name: Override every OSPFv2 process
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 2
          router_id: 192.0.2.2
          network:
            - address: 192.0.2.0/24
              area: "0"
    state: overridden

# Commands sent:
# - no ip router ospf 1
# - ip router ospf 2
# - router-id 192.0.2.2
# - network 192.0.2.0/24 area 0

# Using deleted

# Before state:
# -------------
# ip router ospf 2
#   router-id 192.0.2.2
#   area 0
#   network 192.0.2.0/24 area 0

- name: Remove OSPFv2 process 2
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 2
    state: deleted

# Commands sent:
# - no ip router ospf 2

# Using gathered

# Before state:
# -------------
# ip router ospf 1
#   router-id 192.0.2.1
#   passive-interface GigaEthernet2.0
#   area 0
#   area 1
#   area 1 stub
#   network 192.0.2.0/24 area 0

- name: Gather the OSPFv2 configuration
  rucdev.ix.ix_ospfv2:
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
#         - address: 192.0.2.0/24
#           area: "0"
#       passive_interfaces:
#         - GigaEthernet2.0

# Using rendered

- name: Render the commands for provided configuration
  rucdev.ix.ix_ospfv2:
    config:
      processes:
        - process_id: 1
          router_id: 192.0.2.1
          network:
            - address: 192.0.2.0/24
              area: "0"
    state: rendered

# Task Output:
# rendered:
#   - ip router ospf 1
#   - router-id 192.0.2.1
#   - network 192.0.2.0/24 area 0

# Using parsed

- name: Parse the provided configuration
  rucdev.ix.ix_ospfv2:
    running_config: |
      ip router ospf 1
        router-id 192.0.2.1
        passive-interface GigaEthernet2.0
        area 0
        area 1
        area 1 stub
        network 192.0.2.0/24 area 0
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
#         - address: 192.0.2.0/24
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
