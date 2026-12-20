#!/usr/bin/python
# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The module file for ix_tunnels."""

DOCUMENTATION = """
---
module: ix_tunnels
short_description: Resource module to configure the tunnel settings of Tunnel interfaces.
description:
  - This module manages the C(tunnel) settings of the C(interface TunnelN.N) blocks
    of NEC IX routers, such as C(tunnel mode gre ip) and C(tunnel destination).
  - The modes are GRE, EtherIP and the IP-in-IP tunnels (IPv4 or IPv6 over IPv4
    or IPv6). The IPsec, MAP-E, L2TP, mGRE and IPv6 Provisioning modes are not
    managed.
  - The address, description and state of the interface are managed by
    M(rucdev.ix.ix_l3_interfaces) and M(rucdev.ix.ix_interfaces).
version_added: "0.6.0"
author:
  - "Chihiro Nakayama (@nakayumc0278)"
notes:
  - Tested against NEC IX2215 Version 10.11.18.
  - This module works with connection C(network_cli).
  - Tunnels in a mode that the module does not manage (for example C(tunnel mode
    ipsec) or C(tunnel mode map-e)) are not reported by I(gathered) and
    I(parsed), and I(overridden) and I(deleted) leave them alone. Giving one in
    I(config) changes its mode.
  - IX takes no tunnel setting without a mode, and accepts only some options in
    each mode. The module fails if an option is given without I(mode), or in a
    mode that IX rejects it in. With I(state=merged), the mode already configured
    counts when I(mode) is not given.
  - Changing the mode or the delivery protocol clears every tunnel setting but
    C(tunnel outgoing-interface) on IX. The module sends the new mode first and
    then every setting of I(config) again.
  - Removing the tunnel settings of an interface sends C(no tunnel mode), which
    removes all of them.
  - IX never shows the defaults (C(tunnel df-bit off), C(tunnel adjust-mtu auto)
    and the keepalive period 10, retries 3 and recoveries 3), so a value equal to
    one is treated as not set. I(rendered) keeps them as given.
  - Write I(name) as the running-config shows it, such as C(Tunnel0.0). The module
    fails for a name of another interface type, and for a type written in another
    case.
  - Removing a Tunnel interface with C(no interface) is outside this module. On IX
    the removal takes effect after a restart, and an interface created again with
    the same name before that gets its old tunnel settings back (IX2215 10.11.18).
options:
  config:
    description: A list of the tunnel settings of Tunnel interfaces.
    type: list
    elements: dict
    suboptions:
      name:
        description:
          - The name of the Tunnel interface, for example C(Tunnel0.0).
        type: str
        required: true
      mode:
        description:
          - The tunnel mode (C(tunnel mode)).
          - C(gre) and C(ether-ip) need I(delivery).
          - Changing it clears the other tunnel settings on IX; see the notes.
        type: str
        choices:
          - gre
          - ether-ip
          - 4-over-4
          - 4-over-6
          - 6-over-4
          - 6-over-6
      delivery:
        description:
          - The delivery protocol of I(mode=gre) and I(mode=ether-ip).
        type: str
        choices:
          - ip
          - ipv6
      destination:
        description:
          - The address of the other end of the tunnel, or its host name.
          - IX shows a host name as C(tunnel destination fqdn NAME).
          - IPv6 addresses are compared as IX shows them (lower case, compressed).
        type: str
      source:
        description:
          - The source address of the tunnel, or the interface whose address is used,
            for example C(GigaEthernet1.0).
        type: str
      outgoing_interface:
        description:
          - The interface that the tunnel packets are sent from
            (C(tunnel outgoing-interface)).
        type: str
      adjust_mtu:
        description:
          - The MTU adjustment of the tunnel (C(tunnel adjust-mtu)). The IX default is
            C(auto).
          - IX does not accept it in I(mode=ether-ip).
        type: dict
        suboptions:
          enabled:
            description:
              - C(false) turns the adjustment off (C(no tunnel adjust-mtu)), which IX
                shows in the running-config.
              - C(true) without I(size) means C(auto), the default.
              - C(false) cannot be given together with I(size).
            type: bool
          size:
            description:
              - The MTU size, 576 to 2046.
            type: int
      df_bit:
        description:
          - How the DF bit of the tunnel packets is set (C(tunnel df-bit)). The IX
            default is C(off).
          - IX accepts it only in I(mode=gre) with I(delivery=ip), I(mode=4-over-4)
            and I(mode=6-over-4).
        type: str
        choices:
          - auto
          - ignore
          - "off"
          - "on"
      key:
        description:
          - The GRE key (C(tunnel key)). I(mode=gre) only.
        type: int
      checksum:
        description:
          - Whether the GRE checksum is enabled (C(tunnel checksum)). I(mode=gre) only.
        type: bool
      sequence_number:
        description:
          - Whether the GRE sequence number is enabled (C(tunnel sequence-number)).
            I(mode=gre) only.
        type: bool
      keepalive:
        description:
          - The GRE keepalive (C(tunnel keepalive)). I(mode=gre) only.
          - IX keeps one keepalive line, and entering it again replaces the whole
            line, so the module always sends all of the given values.
        type: dict
        suboptions:
          enabled:
            description:
              - Whether the keepalive is enabled. Giving any other value enables it.
              - C(false) cannot be given together with the other values.
            type: bool
          period:
            description:
              - The interval of the keepalive in seconds. The IX default is 10.
            type: int
          retries:
            description:
              - The number of requests to detect that the peer is down. The IX default
                is 3.
            type: int
          recoveries:
            description:
              - The number of requests to detect that the peer is up again. The IX
                default is 3.
            type: int
  running_config:
    description:
      - This option is used only with state I(parsed).
      - The value of this option should be the output received from the IX device
        by executing the command B(show running-config interface).
      - The state I(parsed) reads the configuration from C(running_config) option and
        transforms it into Ansible structured data as per the resource module's argspec
        and the value is then returned in the I(parsed) key within the result.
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
# interface Tunnel0.0
#   no ip address
#   shutdown

- name: Make Tunnel0.0 a GRE tunnel over IPv4
  rucdev.ix.ix_tunnels:
    config:
      - name: Tunnel0.0
        mode: gre
        delivery: ip
        destination: 192.0.2.2
        source: GigaEthernet1.0
        key: 100
        keepalive:
          period: 20
    state: merged

# Commands sent:
# - interface Tunnel0.0
# - tunnel mode gre ip
# - tunnel destination 192.0.2.2
# - tunnel source GigaEthernet1.0
# - tunnel key 100
# - tunnel keepalive period 20

# After state:
# ------------
# interface Tunnel0.0
#   tunnel mode gre ip
#   tunnel destination 192.0.2.2
#   tunnel source GigaEthernet1.0
#   tunnel key 100
#   tunnel keepalive period 20
#   no ip address
#   shutdown

# Using replaced

# Before state:
# -------------
# interface Tunnel0.0
#   tunnel mode gre ip
#   tunnel destination 192.0.2.2
#   tunnel source GigaEthernet1.0
#   tunnel key 100
#   tunnel keepalive period 20

- name: Make Tunnel0.0 an EtherIP tunnel
  rucdev.ix.ix_tunnels:
    config:
      - name: Tunnel0.0
        mode: ether-ip
        delivery: ip
        destination: 192.0.2.2
        source: GigaEthernet1.0
    state: replaced

# Commands sent (the new mode clears the GRE settings on IX):
# - interface Tunnel0.0
# - tunnel mode ether-ip ip
# - tunnel destination 192.0.2.2
# - tunnel source GigaEthernet1.0

# Using overridden

# Before state:
# -------------
# interface Tunnel0.0
#   tunnel mode ether-ip ip
#   tunnel destination 192.0.2.2
# !
# interface Tunnel1.0
#   tunnel mode 6-over-4
#   tunnel destination 198.51.100.1

- name: Keep only the tunnel settings of Tunnel1.0
  rucdev.ix.ix_tunnels:
    config:
      - name: Tunnel1.0
        mode: 6-over-4
        destination: 198.51.100.1
        df_bit: "on"
    state: overridden

# Commands sent:
# - interface Tunnel0.0
# - no tunnel mode
# - interface Tunnel1.0
# - tunnel df-bit on

# Using deleted

# Before state:
# -------------
# interface Tunnel1.0
#   tunnel mode 6-over-4
#   tunnel destination 198.51.100.1
#   tunnel df-bit on

- name: Remove the tunnel settings of Tunnel1.0
  rucdev.ix.ix_tunnels:
    config:
      - name: Tunnel1.0
    state: deleted

# Commands sent:
# - interface Tunnel1.0
# - no tunnel mode

# Using gathered

# Before state:
# -------------
# interface Tunnel0.0
#   tunnel mode gre ipv6
#   tunnel adjust-mtu 1400
#   tunnel destination 2001:db8::2
#   tunnel source 2001:db8::1
#   tunnel checksum

- name: Gather the tunnel settings
  rucdev.ix.ix_tunnels:
    state: gathered

# Task Output:
# gathered:
#   - name: Tunnel0.0
#     mode: gre
#     delivery: ipv6
#     adjust_mtu:
#       size: 1400
#     destination: "2001:db8::2"
#     source: "2001:db8::1"
#     checksum: true

# Using rendered

- name: Render the commands for the provided configuration
  rucdev.ix.ix_tunnels:
    config:
      - name: Tunnel0.0
        mode: gre
        delivery: ip
        destination: vpn.example.com
        adjust_mtu:
          enabled: false
    state: rendered

# Task Output:
# rendered:
#   - interface Tunnel0.0
#   - tunnel mode gre ip
#   - tunnel destination fqdn vpn.example.com
#   - no tunnel adjust-mtu

# Using parsed

- name: Parse the provided configuration
  rucdev.ix.ix_tunnels:
    running_config: |
      interface Tunnel0.0
        tunnel mode gre ip
        tunnel destination 192.0.2.2
        tunnel key 100
        tunnel keepalive retries 5
        ip address 10.0.0.1/30
        no shutdown
    state: parsed

# Task Output:
# parsed:
#   - name: Tunnel0.0
#     mode: gre
#     delivery: ip
#     destination: 192.0.2.2
#     key: 100
#     keepalive:
#       enabled: true
#       retries: 5
"""

RETURN = """
before:
  description: The configuration prior to the module invocation.
  returned: always
  type: list
  sample: >
    The configuration returned will always be in the same format
     of the parameters above.
after:
  description: The resulting configuration after the module invocation.
  returned: when changed
  type: list
  sample: >
    The configuration returned will always be in the same format
     of the parameters above.
commands:
  description: The set of commands pushed to the remote device.
  returned: always
  type: list
  sample:
    - interface Tunnel0.0
    - tunnel mode gre ip
    - tunnel destination 192.0.2.2
rendered:
  description: The provided configuration in the task rendered in device-native format (offline).
  returned: when I(state) is C(rendered)
  type: list
  sample:
    - interface Tunnel0.0
    - tunnel mode gre ip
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

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.argspec.tunnels.tunnels import (
    TunnelsArgs,
)
from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.config.tunnels.tunnels import (
    Tunnels,
)


def main() -> None:
    """Run the module.

    :returns: the result form module invocation
    """
    module = AnsibleModule(
        argument_spec=TunnelsArgs.argument_spec,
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

    result = Tunnels(module).execute_module()
    module.exit_json(**result)


if __name__ == "__main__":
    main()
