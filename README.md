# Ansible Collection - rucdev.ix

The `rucdev.ix` collection provides modules and plugins to automate
NEC UNIVERGE IX series routers over SSH (CLI).
It includes `ix_command` and `ix_config` for running commands and pushing
configuration lines, `ix_facts` for gathering facts, and resource modules
(`ix_interfaces`, `ix_l3_interfaces`, `ix_ospfv2`, `ix_static_routes`, ...)
that manage parts of the configuration declaratively.

## Installation

Install the collection from
[Ansible Galaxy](https://galaxy.ansible.com/ui/repo/published/rucdev/ix/):

```bash
ansible-galaxy collection install rucdev.ix
```

Or list it in a `requirements.yml` file:

```yaml
collections:
  - name: rucdev.ix
```

## Requirements

- `ansible-core` >= 2.20.0
- `ansible.netcommon` >= 8.6.0 (installed automatically as a dependency)

## Using this collection

Connect with `ansible.netcommon.network_cli` and set `ansible_network_os`
to `rucdev.ix.ix`:

```yaml
# inventory.yml
all:
  hosts:
    ix01:
      ansible_host: 192.0.2.1
      ansible_user: admin
      ansible_password: "{{ vault_ix_password }}"
      ansible_connection: ansible.netcommon.network_cli
      ansible_network_os: rucdev.ix.ix
```

```yaml
# playbook.yml
- name: Show the IX version
  hosts: all
  gather_facts: false
  tasks:
    - name: Run show version
      rucdev.ix.ix_command:
        commands:
          - show version
      register: result

    - name: Print the output
      ansible.builtin.debug:
        var: result.stdout_lines
```

See the module documentation linked below for each module's options and examples.

## Tested devices

The modules have been tested against the following devices.
The `notes` section of each module lists the exact model and firmware it was tested with.

- NEC IX2215 (firmware 10.10, 10.11)
- NEC IX2105 (firmware 10.2)

## Reporting issues

Please report bugs and feature requests on
[GitHub Issues](https://github.com/Rucdev/ix_ansible/issues).

## Contributing

See [CONTRIBUTING.md](https://github.com/Rucdev/ix_ansible/blob/main/CONTRIBUTING.md)
for how to set up a development environment and run the linters and tests.

<!--start requires_ansible-->
## Ansible version compatibility

This collection has been tested against the following Ansible versions: **>=2.20.0**.

Plugins and modules within a collection may be tested with only specific Ansible versions.
A collection may contain metadata that identifies these versions.
PEP440 is the schema used to describe the versions of Ansible.
<!--end requires_ansible-->

<!--start collection content-->
### Cliconf plugins
Name | Description
--- | ---
[rucdev.ix.ix](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_cliconf.rst)|Use ix cliconf to run command on NEC IX platform

### Modules
Name | Description
--- | ---
[rucdev.ix.ix_command](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_command_module.rst)|Run commands on remote NEC IX devices.
[rucdev.ix.ix_config](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_config_module.rst)|Manage configuration on device of NEC IX
[rucdev.ix.ix_device](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_device_module.rst)|Resource module to configure physical devices (device blocks).
[rucdev.ix.ix_facts](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_facts_module.rst)|Get facts about ix devices.
[rucdev.ix.ix_hostname](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_hostname_module.rst)|Resource module to configure hostname.
[rucdev.ix.ix_interfaces](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_interfaces_module.rst)|Resource module to configure interface.
[rucdev.ix.ix_l3_interfaces](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_l3_interfaces_module.rst)|Resource module to configure L3 interfaces.
[rucdev.ix.ix_ospf_interfaces](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_ospf_interfaces_module.rst)|Resource module to configure OSPF interfaces.
[rucdev.ix.ix_ospfv2](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_ospfv2_module.rst)|Resource module to configure OSPF.
[rucdev.ix.ix_ospfv3](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_ospfv3_module.rst)|Resource module to configure OSPF.
[rucdev.ix.ix_static_routes](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_static_routes_module.rst)|Resource module to configure static routes.
[rucdev.ix.ix_tunnels](https://github.com/Rucdev/ix_ansible/blob/main/docs/rucdev.ix.ix_tunnels_module.rst)|Resource module to configure the tunnel settings of Tunnel interfaces.

<!--end collection content-->
