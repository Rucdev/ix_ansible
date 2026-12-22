#!/usr/bin/python
# Copyright 2024 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The module file for ix_static_routes."""

DOCUMENTATION = """
module: ix_static_routes
short_description: Resource module to configure static routes.
description:
  - This module provides declarative management of static routes
    (C(ip route) / C(ipv6 route)) on NEC IX devices.
version_added: "0.2.0"
author:
  - "Chihiro Nakayama (@nakayumc0278)"
notes:
  - Tested against NEC IX2215 Version 10.10.29.
  - This module works with connection C(network_cli).
  - A route is identified by I(vrf), I(afi), I(dest), I(forward_router_address),
    I(interface) and the I(connected) / I(dhcp) / I(ra) flags.
    I(distance), I(metric) and I(tag) are options of that route.
  - B(Default values are treated as not specified.) IX does not show
    C(distance 1), C(metric 1) or C(tag 0) in the running-config, so
    I(distance=1), I(metric=1) and I(tag=0) are ignored, the same as leaving
    them out.
  - With I(state=merged), options that are not specified keep the value
    currently on the device. To set an option back to its default, use
    I(state=replaced) or I(state=overridden) and leave the option out.
  - I(state=overridden) removes every static route that is not listed,
    including the default route. List the default route if you need to keep it.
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
    description: A list of static route configurations, one per VRF (or global).
    type: list
    elements: dict
    suboptions:
      vrf:
        description:
          - VRF name. Omit for the global routing table.
          - IPv4 only. IX has no VRF form of C(ipv6 route).
        type: str
      address_families:
        description: Static routes per address family.
        type: list
        elements: dict
        suboptions:
          afi:
            description: Address family.
            type: str
            choices:
              - ipv4
              - ipv6
            required: true
          routes:
            description: Static routes.
            type: list
            elements: dict
            suboptions:
              dest:
                description:
                  - Destination prefix, for example C(192.0.2.0/24), or C(default).
                  - Write an IPv6 prefix in the form that IX shows, such as
                    C(2001:db8:100::/48) rather than C(2001:DB8:100::/48),
                    C(2001:db8:100:0::/48) or C(2001:db8:100::1/48). IX writes it in
                    lower case, shortens the zeros and clears the host bits, so with
                    another form I(state=merged) and I(state=replaced) send the route
                    on every run, I(state=overridden) removes the route on every other
                    run, and I(state=deleted) does not find the route and removes
                    nothing.
                type: str
                required: true
              next_hops:
                description:
                  - Next hops of the route. Each one is a separate route on the device.
                  - With I(state=deleted), omit this to delete every route to I(dest).
                type: list
                elements: dict
                suboptions:
                  forward_router_address:
                    description:
                      - Gateway address.
                      - For IPv6, C(<address>%<interface>) (for example
                        C(fe80::1%GigaEthernet0.0)) is also accepted.
                        Use this form to give the outgoing interface of an IPv6
                        route with a gateway.
                    type: str
                  interface:
                    description:
                      - Outgoing interface, for example C(GigaEthernet0.0) or C(Null0.0).
                      - For IPv6, give either I(forward_router_address) or I(interface),
                        not both. IX rejects an IPv6 route with both, so the module
                        fails before it sends anything. Write the interface in
                        I(forward_router_address) as C(<address>%<interface>) instead.
                    type: str
                  connected:
                    description: (IPv4 only) Inject the route only when the IPv4 subsystem is connected.
                    type: bool
                  dhcp:
                    description: Use the gateway given by DHCP. Requires I(interface).
                    type: bool
                  ra:
                    description: (IPv6 only) Use the address from Router Advertisement as the next hop. Requires I(interface).
                    type: bool
                  distance:
                    description:
                      - Administrative distance (0-255).
                      - The default (1) is treated as not specified.
                    type: int
                  metric:
                    description:
                      - Metric (1-255).
                      - The default (1) is treated as not specified.
                    type: int
                  tag:
                    description:
                      - Tag for this route.
                      - The default (0) is treated as not specified.
                    type: int
  running_config:
    description:
      - This option is used only with state I(parsed).
      - The value of this option should be the output received from the IX device
        by executing the command B(show running-config).
    type: str
  state:
    description:
      - The state the configuration should be left in.
    type: str
    choices:
      - merged
      - replaced
      - overridden
      - deleted
      - rendered
      - gathered
      - parsed
    default: merged
"""

EXAMPLES = """
# Using merged

# Before state:
# -------------
# ip route default 192.0.2.254

- name: Merge provided configuration with device configuration
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: 198.51.100.0/24
                next_hops:
                  - forward_router_address: 192.0.2.1
                    distance: 10
                    tag: 50
                  - interface: Null0.0
                    distance: 250
    state: merged

# Commands sent:
# - ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50
# - ip route 198.51.100.0/24 Null0.0 distance 250

# Using merged to change one option

# Before state:
# -------------
# ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

- name: Change only the metric; distance and tag are kept
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: 198.51.100.0/24
                next_hops:
                  - forward_router_address: 192.0.2.1
                    metric: 5
    state: merged

# Commands sent:
# - ip route 198.51.100.0/24 192.0.2.1 distance 10 metric 5 tag 50

# Using replaced

# Before state:
# -------------
# ip route 198.51.100.0/24 Null0.0 distance 250
# ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

- name: Replace the routes to 198.51.100.0/24
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: 198.51.100.0/24
                next_hops:
                  - forward_router_address: 192.0.2.2
    state: replaced

# Commands sent:
# - ip route 198.51.100.0/24 192.0.2.2
# - no ip route 198.51.100.0/24 Null0.0
# - no ip route 198.51.100.0/24 192.0.2.1

# Using overridden

# overridden removes every route that is not in config, including the default
# route. List the default route to keep it.

# Before state:
# -------------
# ip route default 192.0.2.254
# ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50
# ip route 203.0.113.0/24 Null0.0

- name: Override every static route
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: default
                next_hops:
                  - forward_router_address: 192.0.2.254
              - dest: 198.51.100.0/24
                next_hops:
                  - forward_router_address: 192.0.2.2
    state: overridden

# Commands sent:
# - ip route 198.51.100.0/24 192.0.2.2
# - no ip route 198.51.100.0/24 192.0.2.1
# - no ip route 203.0.113.0/24 Null0.0

# Using deleted

# Before state:
# -------------
# ip route default 192.0.2.254
# ip route 198.51.100.0/24 Null0.0 distance 250
# ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

- name: Delete every route to 198.51.100.0/24
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: 198.51.100.0/24
    state: deleted

# Commands sent:
# - no ip route 198.51.100.0/24 Null0.0
# - no ip route 198.51.100.0/24 192.0.2.1

# Using gathered

# Before state:
# -------------
# ip route default 192.0.2.254
# ip route 198.51.100.0/24 Null0.0 distance 250
# ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

- name: Gather static routes
  rucdev.ix.ix_static_routes:
    state: gathered

# Task Output:
# gathered:
#   - address_families:
#       - afi: ipv4
#         routes:
#           - dest: default
#             next_hops:
#               - forward_router_address: 192.0.2.254
#           - dest: 198.51.100.0/24
#             next_hops:
#               - interface: Null0.0
#                 distance: 250
#               - forward_router_address: 192.0.2.1
#                 distance: 10
#                 tag: 50

# Using rendered

- name: Render the commands for provided configuration
  rucdev.ix.ix_static_routes:
    config:
      - address_families:
          - afi: ipv4
            routes:
              - dest: 198.51.100.0/24
                next_hops:
                  - forward_router_address: 192.0.2.1
                    distance: 10
      - vrf: blue
        address_families:
          - afi: ipv4
            routes:
              - dest: 203.0.113.0/24
                next_hops:
                  - interface: Null0.0
    state: rendered

# Task Output:
# rendered:
#   - ip route 198.51.100.0/24 192.0.2.1 distance 10
#   - ip route vrf blue 203.0.113.0/24 Null0.0

# Using parsed

- name: Parse the provided configuration
  rucdev.ix.ix_static_routes:
    running_config: |
      ip route default 192.0.2.254
      ip route vrf blue 198.51.100.0/24 Null0.0 distance 250
      ipv6 route 2001:db8::/32 GigaEthernet0.0 ra
    state: parsed

# Task Output:
# parsed:
#   - address_families:
#       - afi: ipv4
#         routes:
#           - dest: default
#             next_hops:
#               - forward_router_address: 192.0.2.254
#       - afi: ipv6
#         routes:
#           - dest: 2001:db8::/32
#             next_hops:
#               - interface: GigaEthernet0.0
#                 ra: true
#   - vrf: blue
#     address_families:
#       - afi: ipv4
#         routes:
#           - dest: 198.51.100.0/24
#             next_hops:
#               - interface: Null0.0
#                 distance: 250
"""

RETURN = """
before:
  description: The configuration prior to the module execution.
  returned: when I(state) is C(merged), C(replaced), C(overridden) or C(deleted)
  type: list
  sample: >
    This output will always be in the same format as the
    module argspec.
after:
  description: The resulting configuration after module execution.
  returned: when changed
  type: list
  sample: >
    This output will always be in the same format as the
    module argspec.
commands:
  description: The set of commands pushed to the remote device.
  returned: when I(state) is C(merged), C(replaced), C(overridden) or C(deleted)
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

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.static_routes.static_routes import (
    StaticRoutesArgs,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.config.static_routes.static_routes import (
    StaticRoutes,
)


def main() -> None:
    """Run the module.

    :returns: the result form module invocation
    """
    module = AnsibleModule(
        argument_spec=StaticRoutesArgs.argument_spec,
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

    result = StaticRoutes(module).execute_module()
    module.exit_json(**result)


if __name__ == "__main__":
    main()
