# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of IxNetworkTemplate, the base class of the parser templates (#150)."""

from __future__ import annotations

import importlib
import json

from textwrap import dedent
from unittest.mock import MagicMock, patch

import pytest

from ansible.module_utils import basic

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.utils.network_template import (
    _StringTemplate,
)
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    AnsibleExitJsonError,
    exit_json,
    fail_json,
    set_module_args,
)

try:
    from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
        JinjaTemplate,
    )
except ImportError:
    # ansible.netcommon before 8 calls it Template
    from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
        Template as JinjaTemplate,
    )

CONNECTION = (
    "ansible_collections.ansible.netcommon.plugins.module_utils.network.common."
    "rm_base.resource_module_base.get_resource_connection"
)

# A running-config per module, with no value that ast.literal_eval reads as
# something else, but with ints, bools and keys rendered from the line
# ("{{ pid }}", "{{ name }}") in every parser that has them.
CONFIGS = {
    "ix_device": """\
        device GigaEthernet1
          speed 100
          duplex full
          mdi-mdix mdi
          keepalive 10 5
          output-buffer 100
          sflow max-header-size 64
          sflow polling-interval 30
          sflow sampling-rate 512 in
        !
        device GigaEthernet2
          no keepalive
          port 1 speed 1000
          port 1 duplex full
        !
        """,
    "ix_hostname": """\
        hostname ix2215
        !
        """,
    "ix_interfaces": """\
        interface GigaEthernet1.0
          description lan
          ip mtu 1400
          no shutdown
        !
        interface GigaEthernet2.0
          description trail
          shutdown
        !
        """,
    "ix_l3_interfaces": """\
        interface GigaEthernet1.0
          ip address 192.0.2.1/24
          ip address 192.0.2.129/25 secondary
          ipv6 address 2001:db8::1/64
          ipv6 address 2001:db8:1::1/64 anycast
        !
        interface GigaEthernet2.0
          ipv6 address autoconfig receive-default
        !
        interface BRI0.0
          ip unnumbered Loopback0.0
        !
        interface Tunnel0.0
          ip unnumbered
        !
        interface GigaEthernet0.0
          ip address dhcp receive-default distance 10 metric 5
        !
        interface GigaEthernet0.1
          ip address ipcp
        !
        interface Tunnel1.0
          ip address map-e
        !
        interface Tunnel2.0
          ip address v6pv lan GigaEthernet1.0
        !
        """,
    "ix_ospf_interfaces": """\
        interface GigaEthernet1.0
          ip ospf authentication message-digest
          ip ospf message-digest-key 5 md5pass
          ip ospf cost 10
          ip ospf priority 5
          ip ospf hello-interval 5
          ip ospf dead-interval 20
          ip ospf retransmit-interval 7
          ip ospf transmit-delay 2
          ip ospf mtu-ignore
          ip ospf network non-broadcast
          ip ospf neighbor 10.0.91.3 poll-interval 180 priority 10
          ipv6 ospf cost 20
          ipv6 ospf neighbor 1 10.0.91.3 2001:db8:91::3 poll-interval 180 priority 10
        !
        """,
    "ix_ospfv2": """\
        ip router ospf 99
          router-id 10.255.0.1
          compatible rfc1583
          default-metric 10
          distance external 120 inter-area 90 intra-area 80 nssa-external 100
          distribute-list prefix pl1
          network 10.99.0.0/24 area 0
          area 0
          area 0 virtual-link 10.255.0.9 hello-interval 5
          area 1
          area 1 stub no-summary
          area 1 default-cost 5
          area 1 range 10.98.0.0/16 not-advertise
          area 1 range 10.97.0.0/16 advertise
          area 2
          area 2 nssa no-summary stability-interval 10 translate default-metric 7 default-metric-type 1
          nssa-range 10.96.0.0/16 not-advertise tag 100
          originate-default always metric 5 metric-type 1 route-map rm1
          passive-interface GigaEthernet2.0
          redistribute connected route-map rm1
          redistribute static
          redistribute bgp 65001 metric 7 metric-type 1 route-map r3 tag 4294967295
          redistribute rip metric 3
          rib max-entries 1000
          timers delay 3 hold 7
        !
        ip router ospf 100
          router-id 10.255.0.2
          area 3
          area 3 stub
        !
        """,
    "ix_ospfv3": """\
        ipv6 router ospf 99
          router-id 10.255.0.1
          distance external 120 inter-area 90 intra-area 80
          network GigaEthernet2.0 area 0
          area 0
          area 1 stub no-summary
          area 1 default-cost 5
          area 1 range 2001:db8:98::/48
          area 1 range 2001:db8:97::/48 not-advertise
          area 2 stub
          originate-default metric 5 metric-type 1 route-map rm1 tag 7
          passive-interface GigaEthernet2.0
          redistribute connected route-map rm1
          redistribute static metric 10 metric-type 1 route-map rm2 tag 5
          redistribute rip
          redistribute ospf 2 metric 20
          redistribute ospf 3
          timers delay 3 hold 7
        !
        ipv6 router ospf 100
          router-id 10.255.0.2
        !
        """,
    "ix_static_routes": """\
        ip route default 192.168.37.26
        ip route 198.51.100.0/24 192.168.37.26 distance 10 tag 7
        ip route 198.51.100.0/24 Null0.0 distance 250
        ip route 203.0.113.0/24 GigaEthernet2.0 dhcp metric 3
        ip route 192.0.2.0/24 192.168.37.26 connected distance 10 metric 5 tag 7
        ip route vrf blue 198.51.100.0/24 Null0.0
        ipv6 route 2001:db8::/32 GigaEthernet2.0 dhcp tag 4
        ipv6 route 2001:db8:1::/48 GigaEthernet2.0 ra distance 9
        """,
}


def _parsed(module_name: str, config: str) -> object:
    """Run the module with state parsed and return what it parsed."""
    module = importlib.import_module(
        f"ansible_collections.rucdev.ix.plugins.modules.{module_name}",
    )
    set_module_args({"running_config": dedent(config), "state": "parsed"})
    with (
        patch.multiple(
            basic.AnsibleModule,
            exit_json=exit_json,
            fail_json=fail_json,
        ),
        patch(CONNECTION, MagicMock()),
        pytest.raises(AnsibleExitJsonError) as exc,
    ):
        module.main()
    return exc.value.args[0]["parsed"]


def _netcommon_call(
    self: _StringTemplate,
    value: str,
    variables: dict | None = None,
    *,
    fail_on_undefined: bool = True,
) -> object:
    """Render as the template of ansible.netcommon does, with ast.literal_eval."""
    return self._template(value, variables, fail_on_undefined=fail_on_undefined)


@pytest.mark.parametrize("module_name", sorted(CONFIGS))
def test_parsed_types_unchanged(module_name: str) -> None:
    """Every module parses the same values, with the same types, as before #150.

    Values that ast.literal_eval turned into bools and ints ("True", "10",
    and the keys such as "{{ pid }}") are now strings until validate_config,
    so this compares the whole parsed result, types included, with the result
    of the template of ansible.netcommon.
    """
    config = CONFIGS[module_name]
    ours = _parsed(module_name, config)
    with patch.object(_StringTemplate, "__call__", _netcommon_call):
        before = _parsed(module_name, config)
    assert ours
    assert json.dumps(ours, sort_keys=True) == json.dumps(before, sort_keys=True)


def test_comparison_sees_literal_eval() -> None:
    """The comparison above would see a value that ast.literal_eval changes."""
    config = """\
        ip router ospf 99
          distribute-list route-map 1e3
        !
        """
    ours = _parsed("ix_ospfv2", config)
    with patch.object(_StringTemplate, "__call__", _netcommon_call):
        before = _parsed("ix_ospfv2", config)
    assert ours["processes"][0]["distribute_list"]["name"] == "1e3"
    assert before["processes"][0]["distribute_list"]["name"] == "1000.0"


def test_string_template_keeps_strings() -> None:
    """The template returns what Jinja2 renders, without reading it as Python."""
    template = _StringTemplate(JinjaTemplate())
    assert template("{{ x }}", {"x": "1e3"}) == "1e3"
    assert template("{{ x }}", {"x": "None"}) == "None"
    assert template("{{ True if x is defined }}", {"x": "a"}) == "True"
    assert template("{{ x | int }}", {"x": "99"}) == "99"
    assert template("{{ x }}", {"x": ""}) is None
    assert template("{{ x }}", {}, fail_on_undefined=False) is None
    assert template("no variables", {}) == "no variables"
