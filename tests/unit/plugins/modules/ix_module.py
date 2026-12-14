# (c) 2016 Red Hat Inc.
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


"""Base class for the unit tests of the ix_* modules."""

from __future__ import annotations

import contextlib
import inspect
import json

from pathlib import Path
from unittest.mock import patch

import pytest

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.rucdev.ix.tests.unit.plugins.modules.utils import (
    AnsibleExitJsonError,
    AnsibleFailJsonError,
    ModuleTestCase,
)

fixture_path = Path(__file__).parent / "fixtures"
fixture_data = {}


def load_fixture(name: str) -> str | dict:
    """Return the content of a fixture file, parsed as JSON when possible."""
    path = fixture_path / name

    if path in fixture_data:
        return fixture_data[path]

    data = path.read_text()

    with contextlib.suppress(Exception):
        data = json.loads(data)

    fixture_data[path] = data
    return data


class TestIxModule(ModuleTestCase):
    """Base class that runs a module and checks the result."""

    def execute_module(
        self,
        *,
        failed: bool = False,
        changed: bool = False,
        commands: list | None = None,
        sort: bool = True,
    ) -> dict:
        """Run the module and check whether it failed or changed and which commands it sent."""
        self.load_fixtures(commands)

        if failed:
            result = self.failed()
            assert result["failed"], result
        else:
            result = self.changed(changed=changed)
            assert result["changed"] == changed, result

        if commands is not None:
            if sort:
                assert sorted(commands) == sorted(result["commands"]), result[
                    "commands"
                ]
            else:
                assert commands == result["commands"], result["commands"]

        return result

    def execute_module_with_warnings(self, **kwargs: object) -> dict:
        """Run execute_module and return the result with the warnings of the module.

        A module emits its warnings with module.warn(), and exit_json adds
        them to the result as "warnings"; this adds them in the same way.
        Passing warnings to exit_json is deprecated and is to be removed in
        ansible-core 2.23, so the module must not do that itself. This works
        with failed=True too: fail_json adds the warnings in the same way.
        """
        with patch.object(AnsibleModule, "warn", autospec=True) as warn:
            result = self.execute_module(**kwargs)
        assert "warnings" not in result, result
        # The warning may be passed by position or by keyword.
        signature = inspect.signature(AnsibleModule.warn)
        result["warnings"] = [
            signature.bind(*call.args, **call.kwargs).arguments["warning"]
            for call in warn.call_args_list
        ]
        # ansible-core accepts only a str as a warning.
        assert all(isinstance(w, str) for w in result["warnings"]), result
        return result

    def failed(self) -> dict:
        """Run the module, expect it to fail and return the result."""
        with pytest.raises(AnsibleFailJsonError) as exc:
            self.module.main()

        result = exc.value.args[0]
        assert result["failed"], result
        return result

    def changed(self, *, changed: bool = False) -> dict:
        """Run the module, check the changed flag and return the result."""
        with pytest.raises(AnsibleExitJsonError) as exc:
            self.module.main()

        result = exc.value.args[0]
        assert result["changed"] == changed, result
        return result

    def load_fixtures(self, commands: list | None = None) -> None:
        """Set what the mocked functions return; subclasses override this."""
