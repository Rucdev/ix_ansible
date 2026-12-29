# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests of the ix_facts module."""

from __future__ import annotations

import re

from textwrap import dedent
from unittest.mock import MagicMock, patch

from ansible_collections.rucdev.ix.plugins.module_utils.network.ix.facts.facts import (
    FACT_RESOURCE_SUBSETS,
)
from ansible_collections.rucdev.ix.plugins.modules import ix_facts
from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    set_module_args,
)

from .ix_module import TestIxModule

# Every resource has facts in this config, so each gathered resource shows up
# in ansible_network_resources.
RUNNING_CONFIG = dedent("""\
    hostname Router1
    !
    ip route default 192.0.2.254
    !
    ip router ospf 1
      router-id 192.0.2.1
      network 192.0.2.0/24 area 0
      area 0
    !
    ipv6 router ospf 1
      router-id 192.0.2.1
      network GigaEthernet1.0 area 0
      area 0
    !
    device GigaEthernet1
      speed 100
    !
    interface GigaEthernet1.0
      description lan
      ip address 192.0.2.1/24
      ip ospf cost 10
      no shutdown
    !
    interface GigaEthernet1.1
      encapsulation dot1q 10 tpid 8100
      auto-connect
      no ip address
      bridge-group 1
      shutdown
    !
    """)

ALL_RESOURCES = sorted(FACT_RESOURCE_SUBSETS)
ALL_BUT_INTERFACES = [name for name in ALL_RESOURCES if name != "interfaces"]


class TestIxFactsModule(TestIxModule):
    """Unit tests of the ix_facts module."""

    module = ix_facts

    def setUp(self) -> None:
        """Patch the connection that the facts classes read the config from."""
        super().setUp()

        self.connection = MagicMock()
        self.connection.configure_get.return_value = RUNNING_CONFIG
        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.facts.facts."
            "get_resource_connection",
            return_value=self.connection,
        )
        self.mock_get_resource_connection.start()

    def tearDown(self) -> None:
        """Stop the patches."""
        super().tearDown()
        self.mock_get_resource_connection.stop()

    def gather(self, resources: list | str) -> dict:
        """Run the module and return its ansible_facts."""
        set_module_args({"gather_network_resources": resources})
        return self.execute_module(changed=False)["ansible_facts"]

    def assert_gathered(self, facts: dict, resources: list) -> None:
        """Check that exactly these resources were gathered."""
        assert sorted(facts["ansible_net_gather_network_resources"]) == resources
        assert sorted(facts["ansible_network_resources"]) == resources

    def sent_commands(self) -> set:
        """Return the commands that the facts classes sent."""
        return {call.args[0] for call in self.connection.configure_get.call_args_list}

    def test_ix_facts_all(self) -> None:
        """All gathers every resource."""
        self.assert_gathered(self.gather("all"), ALL_RESOURCES)

    def test_ix_facts_all_with_exclusion(self) -> None:
        """A value with an initial ! leaves that resource out of all."""
        self.assert_gathered(self.gather(["all", "!interfaces"]), ALL_BUT_INTERFACES)

    def test_ix_facts_exclusion_only(self) -> None:
        """Exclusions alone gather every other resource."""
        self.assert_gathered(self.gather(["!interfaces"]), ALL_BUT_INTERFACES)

    def test_ix_facts_exclusion_skips_command(self) -> None:
        """An excluded resource does not read its part of the config."""
        facts = self.gather(["!device"])
        self.assert_gathered(
            facts,
            [name for name in ALL_RESOURCES if name != "device"],
        )
        assert "show running-config device" not in self.sent_commands()

    def test_ix_facts_device_multigig(self) -> None:
        """A device at 2500, 5000 or 10000 (IX2310, IX3315) does not make ix_facts fail."""
        self.connection.configure_get.return_value = dedent("""\
            device GigaEthernet0
              speed 10000
            !
            device GigaEthernet1
              speed 2500
            !
            device GigaEthernet2
              speed 5000
            !
            """)
        facts = self.gather(["device"])
        assert facts["ansible_network_resources"]["device"] == [
            {"name": "GigaEthernet0", "speed": "10000"},
            {"name": "GigaEthernet1", "speed": "2500"},
            {"name": "GigaEthernet2", "speed": "5000"},
        ]

    def test_ix_facts_unknown_resource(self) -> None:
        """An unknown name fails, with or without an initial !."""
        for name in ("bogus", "!bogus"):
            with self.subTest(name=name):
                set_module_args({"gather_network_resources": [name]})
                result = self.execute_module(failed=True)
                assert result["msg"].startswith("Subset must be one of ["), result
                assert result["msg"].endswith(", got bogus"), result

    def test_ix_facts_warnings(self) -> None:
        """The warnings of the facts classes are emitted with module.warn()."""
        set_module_args({"gather_network_resources": ["hostname"]})
        with patch.object(
            ix_facts.Facts,
            "get_facts",
            return_value=({"ansible_network_resources": {}}, ["facts warning"]),
        ):
            result = self.execute_module_with_warnings(changed=False)
        assert result["ansible_facts"] == {"ansible_network_resources": {}}
        assert result["warnings"] == ["facts warning"]

    def test_ix_facts_documented_resources(self) -> None:
        """DOCUMENTATION names every resource that can be gathered."""
        match = re.search(
            r"The resources are (.*?)\. Any other",
            ix_facts.DOCUMENTATION,
            re.DOTALL,
        )
        assert match, ix_facts.DOCUMENTATION
        assert sorted(re.findall(r"C\((\w+)\)", match.group(1))) == ALL_RESOURCES
