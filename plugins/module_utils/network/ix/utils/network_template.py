# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""The base class of the parser templates of the ix resource modules."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.network_template import (
    NetworkTemplate,
)

try:
    from jinja2.exceptions import UndefinedError
except ImportError:
    # NetworkTemplate raises ImportError itself without jinja2, so this
    # stand-in is never raised; it only lets this file be imported.
    class UndefinedError(Exception):
        """Stand-in for the UndefinedError of jinja2 when jinja2 is missing."""


if TYPE_CHECKING:
    from ansible.module_utils.basic import AnsibleModule
    from jinja2 import Environment


class _JinjaTemplate(Protocol):
    """The parts of the template of ansible.netcommon that are used here."""

    env: Environment

    def contains_vars(self, data: object) -> bool:
        """Return whether data has Jinja2 markers."""


class _StringTemplate:
    """Render a Jinja2 string as ansible.netcommon does, but keep it a string.

    The template of ansible.netcommon passes every rendered value to
    ast.literal_eval, so a value that reads as a Python literal changes: a
    route-map named "1e3" becomes 1000.0, "0x10" becomes 16, "10, 20" becomes
    a tuple and "None" is dropped. The argument spec then turns them into
    strings that no longer match the running-config (#150).

    This keeps the rendered string and leaves the conversion of ints and
    bools to the argument spec: validate_config turns "10" into 10 and "True"
    into True.
    """

    def __init__(self, template: _JinjaTemplate) -> None:
        # the template of ansible.netcommon, for its Jinja2 environment
        self._template = template

    def __call__(
        self,
        value: str,
        variables: dict | None = None,
        *,
        fail_on_undefined: bool = True,
    ) -> str | None:
        """Return value rendered with variables, or None when it renders empty."""
        if not self._template.contains_vars(value):
            return value
        try:
            rendered = self._template.env.from_string(value).render(variables or {})
        except UndefinedError:
            if not fail_on_undefined:
                return None
            raise
        return rendered or None


class IxNetworkTemplate(NetworkTemplate):
    """NetworkTemplate that keeps the values it parses as the strings IX shows."""

    def __init__(
        self,
        lines: list[str] | None = None,
        tmplt: NetworkTemplate | None = None,
        prefix: dict | None = None,
        module: AnsibleModule | None = None,
    ) -> None:
        """Set up the template, rendering values without ast.literal_eval."""
        super().__init__(lines=lines, tmplt=tmplt, prefix=prefix, module=module)
        self._template = _StringTemplate(self._template)
