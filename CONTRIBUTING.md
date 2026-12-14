# Contributing to rucdev.ix

Please report bugs and feature requests on
[GitHub Issues](https://github.com/Rucdev/ix_ansible/issues).
This file describes how to set up a development environment and run the
tests.

## Where to clone

The repository root is the root of the `rucdev.ix` collection. The code
imports the collection as `ansible_collections.rucdev.ix`, and `ansible-test`
runs only in a directory at `ansible_collections/rucdev/ix`. Clone the
repository to such a path. In the examples below, `~/src` is the directory
that contains `ansible_collections`:

```bash
git clone https://github.com/Rucdev/ix_ansible.git ~/src/ansible_collections/rucdev/ix
```

If you already have a clone somewhere else, a symlink to it works for pytest
and `ansible-playbook`, but not for `ansible-test`, which resolves the link
and then finds no `ansible_collections` directory above the clone:

```bash
mkdir -p ~/src/ansible_collections/rucdev
ln -s /path/to/ix_ansible ~/src/ansible_collections/rucdev/ix
```

Before the collection moved to the repository root, it was in
`ansible_collections/rucdev/ix/` of the repository. An older clone can still
have that directory, with test output or installed collections in it. Delete
it: git shows it as untracked, and the linters and the build would pick it up.

## Dependencies

Install `ansible.netcommon` next to the collection:

```bash
cd ~/src
ansible-galaxy collection install -p . ansible.netcommon
```

## Unit tests

Run pytest from `~/src`. `python -m` puts the current directory on
`sys.path`, so Python can import `ansible_collections`:

```bash
cd ~/src
python -m pytest ansible_collections/rucdev/ix/tests/unit
```

`ansible-test units` runs the same tests:

```bash
cd ~/src/ansible_collections/rucdev/ix
ansible-test units --venv --python 3.13
```

CI runs pytest with each supported ansible-core version (see
[Supported ansible-core versions](#supported-ansible-core-versions)) on
Python 3.13, and in the `pyproject.toml` environment (see below). With each
ansible-core version, it uses the latest ansible.netcommon. One more job uses
the oldest versions that the collection allows: the oldest supported
ansible-core with the ansible.netcommon version in `galaxy.yml`.

## Sanity tests

```bash
cd ~/src/ansible_collections/rucdev/ix
ansible-test sanity --docker default
```

`--docker` also works with Podman. CI runs this with each supported
ansible-core version.

## Supported ansible-core versions

The collection supports the ansible-core versions that are still maintained
(see the
[ansible-core support matrix](https://docs.ansible.com/projects/ansible/latest/reference_appendices/release_and_maintenance.html#ansible-core-support-matrix)),
and CI runs the sanity and unit tests with each of them. `requires_ansible`
in `meta/runtime.yml` is the oldest of them.

- When a new ansible-core version is released, add it to the matrix of the
  sanity and units jobs in `.github/workflows/ci.yml`, with a
  `tests/sanity/ignore-<version>.txt` for it.
- When a version reaches its end of life, remove it from the matrix, delete
  its ignore file, and raise `requires_ansible` to the oldest version left.
  Move the `include` entry of the units job, which tests the oldest
  versions, to that version as well. Then regenerate the README (see
  [Documentation](#documentation)): its "Ansible version compatibility"
  section shows `requires_ansible`.
- When `galaxy.yml` raises the ansible.netcommon version it requires, change
  that `include` entry of the units job to the new version too.
- ansible-lint checks that `requires_ansible` names a supported version,
  from a list that can lag behind ansible-core. If it rejects one, add the
  version to `supported_ansible_also` in `.ansible-lint`.

## Linters

The lint job in `.github/workflows/ci.yml` runs black, ruff, yamllint,
actionlint, zizmor and ansible-lint, each at a pinned version, and checks that
the code has no inline suppression comments. To run them locally, run the
commands of its steps from the repository root.

## The pyproject.toml environment

`pyproject.toml` holds the settings of black and ruff, and the dependencies of
a uv environment for development: ansible 15.1.0 on Python 3.13. The ansible
package includes ansible-core 2.22.1 and ansible.netcommon 8.8.0, so this
environment does not need the netcommon installed next to the collection. To
run the unit tests in it:

```bash
cd ~/src
uv sync --project ansible_collections/rucdev/ix
uv run --project ansible_collections/rucdev/ix python -m pytest ansible_collections/rucdev/ix/tests/unit
```

## Documentation

The files in `docs/` and the module list in `README.md` are generated from the
module documentation by
[collection_prep](https://github.com/ansible-network/collection_prep). After
you change the documentation of a module, regenerate them from the repository
root:

```bash
uvx --from git+https://github.com/ansible-network/collection_prep collection_prep_add_docs -p .
```

## Building

```bash
ansible-galaxy collection build
```

`build_ignore` in `galaxy.yml` keeps the files that are only for development
out of the tarball. If you add such a file to the repository root, add it
there too.

## Scaffolding a resource module

`run.yml` runs the role `ansible_network.cli_rm_builder.run`, which generates
the files of a resource module from a model. Set `resource` and `docstring`
in it, then run it from the repository root.
