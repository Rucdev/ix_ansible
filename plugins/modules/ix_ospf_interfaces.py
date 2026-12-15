#!/usr/bin/python
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The module file for ix_ospf_interfaces."""

DOCUMENTATION = """
module: ix_ospf_interfaces
short_description: Resource module to configure OSPF interfaces.
description:
  - This module provides declarative management of OSPF on NEC IX devices.
version_added: 0.2.0
author:
  - Yushi Takeda(@Rucdev)
notes:
  - Tested against NEC IX version 10.2.39 on IX 2105.
  - Write I(name) as the running-config shows it, such as C(GigaEthernet1.0).
    The module fails when the type in the name is written in another case, such
    as C(gigaethernet1.0).
  - IX also takes some other names for an interface and shows them under its own
    name, such as C(FastEthernet0/1.0) for C(GigaEthernet1.0) on IX2215. The
    module does not check such names. They never match the running-config, so
    the module sends the configuration on every run, and I(state=overridden)
    removes the configuration of the interface before sending it again.
  - B(Default values are treated as not specified.) IX does not show
    C(dead-interval 40), C(hello-interval 10), C(priority 1),
    C(retransmit-interval 5) or C(transmit-delay 1) (with C(ip ospf) or
    C(ipv6 ospf)), or C(ip ospf network default) in the running-config, so
    I(dead_interval=40), I(hello_interval=10), I(priority=1),
    I(retransmit_interval=5), I(transmit_delay=1) and I(interface_type=default)
    are ignored, the same as leaving them out.
  - With I(state=merged), options that are not specified keep the value
    currently on the device, so I(state=merged) cannot set these options back
    to their defaults. Use I(state=replaced) or I(state=overridden) and leave
    the option out.
options:
  config:
    description: A dictionary of OSPF options.
    type: list
    elements: dict
    suboptions:
      name:
        description: Full name of the interface including subinterface.
        type: str
        required: true
      address_family:
        description:
          - OSPF interfaces settings on the interfaces in addres-family context.
          - With I(state=replaced), an interface given without I(address_family)
            loses all of its OSPF settings.
        type: list
        elements: dict
        suboptions:
          afi:
            description: Address Family Identifier (AFI) for OSPF interfaces settings on the interfaces.
            type: str
            choices:
              - ipv4
              - ipv6
          authentication_type:
            description:
              - Enable authentication
              - Valid only when afi = ipv4. IX has no OSPFv3 equivalent, so the module fails if this is set under afi = ipv6 or without afi.
              - C(null) is not a choice. On IX, C(ip ospf authentication null) is the same as the default
                (no authentication) and is not shown in the running-config, so it could never be idempotent.
                To turn authentication off, leave this option out with I(state=replaced) or I(state=overridden),
                or use I(state=deleted).
            type: str
            choices:
              - message-digest
              - text
          authentication_key:
            description:
              - Sets the password if encryption is not used.
              - Valid only when afi = ipv4. IX has no OSPFv3 equivalent, so the module fails if this is set under afi = ipv6 or without afi.
            type: str
          cost:
            description: Sets the value of cost on the interface.(1~65535)
            type: int
          hello_interval:
            description:
              - Sets the value of hello-interval on the interface.
              - The default (10) is treated as not specified (see the notes).
            type: int
          dead_interval:
            description:
              - Configure the value of dead-interval on the interface.
              - The default (40) is treated as not specified (see the notes).
            type: int
          message_digest_key:
            description:
              - Configure of md5 password.(when you use this, the authentication must be message-digest.)
              - Valid only when afi = ipv4. IX has no OSPFv3 equivalent, so the module fails if this is set under afi = ipv6 or without afi.
            type: dict
            suboptions:
              key_id:
                description: md5 key id(1~255)
                type: int
                required: true
              password:
                description:
                  - md5 password
                  - IX accepts C(ip ospf message-digest-key) only with both the key id and the password.
                type: str
                required: true
          mtu_ignore:
            description:
              - Ignore MTU mismatch
              - Valid only when afi = ipv4. IX has no OSPFv3 equivalent, so the module fails if this is set under afi = ipv6 or without afi.
            type: bool
          neighbor_v2:
            description:
              - Register adjacent routers on the NBMA(Non-Broadcast Multiple Access) interface.
              - Unicast transmission is performed only when the interface type is NBMA.
              - Valid only when afi = ipv4.
            type: list
            elements: dict
            suboptions:
              interval:
                description: The polling interval when adjacent router is down
                type: int
                default: 120
              priority:
                description: Neighboring router priority
                type: int
                default: 1
              router_id:
                description: IP address of the neighbor router (A.B.C.D).
                type: str
                required: true
          neighbor_v3:
            description:
              - Register adjacent routers on the NBMA(Non-Broadcast Multiple Access) interface.
              - Unicast transmission is performed only when the interface type is NBMA.
              - Valid only when afi = ipv6.
              - IX keeps one neighbor per I(process_id) and I(router_id). An entry
                whose I(process_id) and I(router_id) are already configured with
                another I(address) replaces that neighbor, so the module sends it
                without removing the old one.
              - If the list has more than one entry with the same I(process_id) and
                I(router_id), the module uses only the last one, which is what IX
                keeps when the lines are entered in that order.
            type: list
            elements: dict
            suboptions:
              address:
                description: IPv6 address of the neighbor router.
                type: str
                required: true
              interval:
                description: The polling interval when adjacent router is down
                type: int
                default: 120
              priority:
                description: Neighboring router priority
                type: int
                default: 1
              process_id:
                description: OSPFv3 process ID.
                type: int
                required: true
              router_id:
                description: Router ID of the neighbor router (A.B.C.D).
                type: str
                required: true
          interface_type:
            description:
              - Configure type of the interface
              - Valid only when afi = ipv4. IX has no OSPFv3 equivalent, so the module fails if this is set under afi = ipv6 or without afi.
              - C(default), with which IX chooses the type by itself, is treated
                as not specified (see the notes).
            type: str
            choices:
              - broadcast
              - default
              - non-broadcast
              - point-to-point
          priority:
            description:
              - Router priority on interface
              - The default (1) is treated as not specified (see the notes).
            type: int
          retransmit_interval:
            description:
              - Configuration of retransmit-interval on the interface
              - The default (5) is treated as not specified (see the notes).
            type: int
          transmit_delay:
            description:
              - Configuration of transmit-delay on the interface
              - The default (1) is treated as not specified (see the notes).
            type: int
  running_config:
    description:
      - This option is used only with state I(parsed).
      - The value of this option should be the output received from the ix
        device by executing the command B(show running-config interface).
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
        option should be the same format as the output of command I(show running-config interface)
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
# interface GigaEthernet2.0
#   ip address 192.0.2.1/24
#   shutdown

- name: Set OSPF interface parameters on GigaEthernet2.0
  rucdev.ix.ix_ospf_interfaces:
    config:
      - name: GigaEthernet2.0
        address_family:
          - afi: ipv4
            cost: 10
            hello_interval: 5
            dead_interval: 20
          - afi: ipv6
            cost: 20
    state: merged

# Commands sent:
# - interface GigaEthernet2.0
# - ip ospf cost 10
# - ip ospf dead-interval 20
# - ip ospf hello-interval 5
# - ipv6 ospf cost 20

# Using replaced

# Before state:
# -------------
# interface GigaEthernet2.0
#   ip address 192.0.2.1/24
#   ipv6 ospf cost 20
#   ip ospf cost 10
#   ip ospf dead-interval 20
#   ip ospf hello-interval 5
#   shutdown

- name: Replace the OSPF interface parameters of GigaEthernet2.0
  rucdev.ix.ix_ospf_interfaces:
    config:
      - name: GigaEthernet2.0
        address_family:
          - afi: ipv4
            cost: 30
            interface_type: point-to-point
    state: replaced

# Commands sent:
# - interface GigaEthernet2.0
# - ip ospf cost 30
# - no ip ospf dead-interval 20
# - no ip ospf hello-interval 5
# - ip ospf network point-to-point
# - no ipv6 ospf cost 20

# Using overridden

# Before state:
# -------------
# interface GigaEthernet1.0
#   ip address 192.0.2.1/24
#   ip ospf cost 10
#   ip ospf network point-to-point
#   no shutdown
# !
# interface GigaEthernet2.0
#   ip address 198.51.100.1/24
#   ipv6 ospf cost 20
#   shutdown

- name: Override the OSPF interface parameters of every interface
  rucdev.ix.ix_ospf_interfaces:
    config:
      - name: GigaEthernet1.0
        address_family:
          - afi: ipv4
            interface_type: point-to-point
    state: overridden

# Commands sent:
# - interface GigaEthernet2.0
# - no ipv6 ospf cost 20
# - interface GigaEthernet1.0
# - no ip ospf cost 10

# Using deleted

# Before state:
# -------------
# interface GigaEthernet2.0
#   ip address 192.0.2.1/24
#   ip ospf cost 30
#   ip ospf network point-to-point
#   shutdown

- name: Remove the OSPF interface parameters of GigaEthernet2.0
  rucdev.ix.ix_ospf_interfaces:
    config:
      - name: GigaEthernet2.0
    state: deleted

# Commands sent:
# - interface GigaEthernet2.0
# - no ip ospf cost 30
# - no ip ospf network point-to-point

# Using gathered

# Before state:
# -------------
# interface GigaEthernet1.0
#   ip address 192.168.1.1/24
#   ip ospf network point-to-point
#   no shutdown
# !
# interface GigaEthernet2.0
#   ip address 192.0.2.1/24
#   ipv6 ospf cost 20
#   ip ospf cost 10
#   ip ospf dead-interval 20
#   ip ospf hello-interval 5
#   shutdown

- name: Gather the OSPF interface parameters
  rucdev.ix.ix_ospf_interfaces:
    state: gathered

# Task Output:
# gathered:
#   - name: GigaEthernet1.0
#     address_family:
#       - afi: ipv4
#         interface_type: point-to-point
#   - name: GigaEthernet2.0
#     address_family:
#       - afi: ipv4
#         cost: 10
#         dead_interval: 20
#         hello_interval: 5
#       - afi: ipv6
#         cost: 20

# Using rendered

- name: Render the commands for provided configuration
  rucdev.ix.ix_ospf_interfaces:
    config:
      - name: GigaEthernet2.0
        address_family:
          - afi: ipv4
            cost: 10
            interface_type: point-to-point
          - afi: ipv6
            cost: 20
    state: rendered

# Task Output:
# rendered:
#   - interface GigaEthernet2.0
#   - ip ospf cost 10
#   - ip ospf network point-to-point
#   - ipv6 ospf cost 20

# Using parsed

- name: Parse the provided configuration
  rucdev.ix.ix_ospf_interfaces:
    running_config: |
      interface GigaEthernet2.0
        ip address 192.0.2.1/24
        ipv6 ospf cost 20
        ip ospf cost 10
        ip ospf dead-interval 20
        ip ospf hello-interval 5
        shutdown
      !
    state: parsed

# Task Output:
# parsed:
#   - name: GigaEthernet2.0
#     address_family:
#       - afi: ipv4
#         cost: 10
#         dead_interval: 20
#         hello_interval: 5
#       - afi: ipv6
#         cost: 20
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

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.ospf_interfaces.ospf_interfaces import (
    OspfInterfacesArgs,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.config.ospf_interfaces.ospf_interfaces import (
    OspfInterfaces,
)


def main() -> None:
    """Run the module.

    :returns: the result form module invocation
    """
    module = AnsibleModule(
        argument_spec=OspfInterfacesArgs.argument_spec,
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

    result = OspfInterfaces(module).execute_module()
    module.exit_json(**result)


if __name__ == "__main__":
    main()
