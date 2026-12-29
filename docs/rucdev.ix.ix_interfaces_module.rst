.. _rucdev.ix.ix_interfaces_module:


***********************
rucdev.ix.ix_interfaces
***********************

**Resource module to configure interface.**


Version added: 0.2.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- This module manages the interface attributes of Nec Univerge IX network devices.
- The MTU of IPv4 (``ip mtu``) is set with *mtu* of *ipv4* in :ref:`rucdev.ix.ix_l3_interfaces <rucdev.ix.ix_l3_interfaces_module>`.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="2">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>config</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>A dictionary of interface options</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>bandwidth</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Bandwidth of the interface (<code>bandwidth</code>) in kbps, from 1 to 10000000. IX uses it for the MIB and for calculations such as the OSPF cost, and does not limit the traffic to it.</div>
                        <div>IX restarts the interface when this value changes, which interrupts its traffic. The module warns when it changes the value, also in check mode. Take care with the interface that you reach the device through.</div>
                        <div><em>state=replaced</em>, <em>state=overridden</em> and <em>state=deleted</em> remove a <code>bandwidth</code> that is not given (<code>no bandwidth</code>).</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>description</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Interface description.</div>
                        <div>It must not start with a space. IX removes the leading spaces, so the running-config would never match it. Trailing spaces are kept.</div>
                        <div>It must have only ASCII characters, as the Command Reference Manual says for all commands. IX takes other characters, such as Japanese ones, without an error but stores them garbled, so the running-config would never match it. The module fails for such a description.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>enabled</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">boolean</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>no</li>
                                    <li><div style="color: blue"><b>yes</b>&nbsp;&larr;</div></li>
                        </ul>
                </td>
                <td>
                        <div>Administrative state of the interface.</div>
                        <div>Set the value to <code>true</code> to administratively enable the interface or <code>false</code> to disable it.</div>
                        <div><em>state=deleted</em>, and <em>state=overridden</em> for the interfaces that are not in <em>config</em>, shut the interface down (<code>shutdown</code>) if the running-config shows <code>no shutdown</code> for it, as <span class='module'>cisco.ios.ios_interfaces</span> does. Give the interface that you reach the device through in <em>config</em> of <em>state=overridden</em>.</div>
                        <div>Some interfaces, such as Loopback and Null, show neither <code>shutdown</code> nor <code>no shutdown</code> in the running-config, and IX rejects both for them. For such an interface, <code>true</code> (also the default) sends nothing, and <code>false</code> sends <code>shutdown</code>, so IX&#x27;s rejection fails the task. The module does not return <em>enabled</em> for such an interface, for example with <em>state=gathered</em>.</div>
                        <div>This applies only to an interface that the running-config already shows. When the task creates a Loopback, the module sends <code>no shutdown</code> for <code>true</code>, as for any new interface, and IX rejects it. The first run of <em>state=merged</em>, <em>state=replaced</em> or <em>state=overridden</em> therefore fails after IX has created the interface, and the next run succeeds.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>name</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Full name of interface, like GigaEthernet1.1</div>
                </td>
            </tr>

            <tr>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>running_config</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>This option is used only with state <em>parsed</em>.</div>
                </td>
            </tr>
            <tr>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>state</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li><div style="color: blue"><b>merged</b>&nbsp;&larr;</div></li>
                                    <li>replaced</li>
                                    <li>overridden</li>
                                    <li>deleted</li>
                                    <li>rendered</li>
                                    <li>gathered</li>
                                    <li>parsed</li>
                        </ul>
                </td>
                <td>
                        <div>The state the configuration should be left in</div>
                        <div>The states <em>rendered</em>, <em>gathered</em> and <em>parsed</em> does not perform any change on the device.</div>
                        <div>The state <em>rendered</em> will transform the configuration in <code>config</code> option to platform specific CLI commands which will be returned in the <em>rendered</em> key within the result. For state <em>rendered</em> active connection to remote host is not required.</div>
                        <div>The state <em>gathered</em> will fetch the running configuration from device and transform it into structured data in the format as per the resource module argspec and the value is returned in the <em>gathered</em> key within the result.</div>
                        <div>The state <em>parsed</em> reads the configuration from <code>running_config</code> option and transforms it into JSON format as per the resource module parameters and the value is returned in the <em>parsed</em> key within the result. The value of <code>running_config</code> option should be the same format as the output of command <em>show running-config | section ^interface</em> executed on device. For state <em>parsed</em> active connection to remote host is not required.</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - Tested against NEC IX 2105 version 10.2.39
   - Tested against NEC IX 2215 version 10.11.17 (*bandwidth*).
   - Write *name* as the running-config shows it, such as ``GigaEthernet1.0``. The module fails when the type in the name is written in another case, such as ``gigaethernet1.0``.
   - IX also takes some other names for an interface and shows them under its own name, such as ``FastEthernet0/1.0`` for ``GigaEthernet1.0`` on IX2215. The module does not check such names. They never match the running-config, so the module sends the configuration on every run, and *state=overridden* removes the configuration of the interface before sending it again.



Examples
--------

.. code-block:: yaml

    # Using merged

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   no ip address
    #   shutdown

    - name: Merge provided configuration with device configuration
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet2.0
            description: Configured by Ansible
        state: merged

    # Commands sent (enabled defaults to true):
    # - interface GigaEthernet2.0
    # - description Configured by Ansible
    # - no shutdown

    # Using merged to change the bandwidth

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   no ip address
    #   no shutdown

    - name: Set the bandwidth that IX uses for the MIB and cost calculations
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet2.0
            bandwidth: 100000
        state: merged

    # Commands sent (IX restarts the interface, and the module warns about it):
    # - interface GigaEthernet2.0
    # - bandwidth 100000

    # Using replaced

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   description Configured by Ansible
    #   no ip address
    #   no shutdown

    - name: Replace the configuration of GigaEthernet2.0
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet2.0
            description: Replaced by Ansible
            enabled: false
        state: replaced

    # Commands sent:
    # - interface GigaEthernet2.0
    # - description Replaced by Ansible
    # - shutdown

    # Using overridden

    # overridden removes the description of every interface that is not in config
    # and shuts it down if it shows "no shutdown". Give the interface that you reach
    # the device through (here GigaEthernet0.0), or the task shuts it down.
    # Loopback0.0 shows neither "shutdown" nor "no shutdown", so it only loses its
    # description.

    # Before state:
    # -------------
    # interface GigaEthernet0.0
    #   ip address 192.168.1.1/24
    #   no shutdown
    # !
    # interface GigaEthernet1.0
    #   description Uplink
    #   no ip address
    #   no shutdown
    # !
    # interface GigaEthernet2.0
    #   no ip address
    #   shutdown
    # !
    # interface Loopback0.0
    #   description Router ID
    #   ip address 10.255.0.1/32

    - name: Override the configuration of every interface
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet0.0
            enabled: true
          - name: GigaEthernet2.0
            description: Configured by Ansible
        state: overridden

    # Commands sent:
    # - interface GigaEthernet1.0
    # - no description Uplink
    # - shutdown
    # - interface Loopback0.0
    # - no description Router ID
    # - interface GigaEthernet2.0
    # - description Configured by Ansible
    # - no shutdown

    # Using deleted

    # deleted removes the description and the bandwidth, and shuts the interface down.

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   description Configured by Ansible
    #   no ip address
    #   no shutdown

    - name: Delete the configuration of GigaEthernet2.0
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet2.0
        state: deleted

    # Commands sent:
    # - interface GigaEthernet2.0
    # - no description Configured by Ansible
    # - shutdown

    # Using gathered

    # Before state:
    # -------------
    # interface GigaEthernet0.0
    #   ip address 192.168.1.1/24
    #   no shutdown
    # !
    # interface GigaEthernet2.0
    #   description Configured by Ansible
    #   no ip address
    #   shutdown
    # !
    # interface Loopback0.0
    #   no ip address

    - name: Gather the configuration of the interfaces
      rucdev.ix.ix_interfaces:
        state: gathered

    # Task Output (Loopback0.0 shows neither "shutdown" nor "no shutdown"):
    # gathered:
    #   - name: GigaEthernet0.0
    #     enabled: true
    #   - name: GigaEthernet2.0
    #     description: Configured by Ansible
    #     enabled: false
    #   - name: Loopback0.0

    # Using rendered

    - name: Render the commands for provided configuration
      rucdev.ix.ix_interfaces:
        config:
          - name: GigaEthernet2.0
            description: Configured by Ansible
            enabled: false
        state: rendered

    # Task Output:
    # rendered:
    #   - interface GigaEthernet2.0
    #   - description Configured by Ansible
    #   - shutdown

    # Using parsed

    - name: Parse the provided configuration
      rucdev.ix.ix_interfaces:
        running_config: |
          interface GigaEthernet2.0
            description Configured by Ansible
            no ip address
            shutdown
          !
        state: parsed

    # Task Output:
    # parsed:
    #   - name: GigaEthernet2.0
    #     description: Configured by Ansible
    #     enabled: false



Return Values
-------------
Common return values are documented `here <https://docs.ansible.com/projects/ansible/latest/reference_appendices/common_return_values.html#common-return-values>`_, the following are the fields unique to this module:

.. raw:: html

    <table border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Key</th>
            <th>Returned</th>
            <th width="100%">Description</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>after</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>when changed</td>
                <td>
                            <div>The resulting configuration model invocation.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">The configuration returned will always be in the same format
     of the parameters above.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>before</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>The configuration prior to the model invocation.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">The configuration returned will always be in the same format
     of the parameters above.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>commands</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>The set of commands pushed to the remote device.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;command 1&#x27;, &#x27;command 2&#x27;, &#x27;command 3&#x27;]</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Yushi Takeda (@Rucdev)
