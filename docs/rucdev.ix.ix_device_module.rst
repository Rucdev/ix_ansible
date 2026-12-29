.. _rucdev.ix.ix_device_module:


*******************
rucdev.ix.ix_device
*******************

**Resource module to configure physical devices (device blocks).**


Version added: 0.2.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- This module manages the ``device`` blocks of NEC IX routers, i.e. physical port settings such as speed, duplex and MDI/MDIX (for example ``device GigaEthernet0``).
- Logical interfaces (``interface GigaEthernet0.0``) are managed by :ref:`rucdev.ix.ix_interfaces <rucdev.ix.ix_interfaces_module>` and :ref:`rucdev.ix.ix_l3_interfaces <rucdev.ix.ix_l3_interfaces_module>`.
- This module was called ``ix_device_interfaces`` before 0.3.0. The old name still works as a deprecated redirect and will be removed in 1.0.0.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="4">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="4">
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
                        <div>A list of device configurations.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>duplex</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>auto</li>
                                    <li>full</li>
                                    <li>half</li>
                        </ul>
                </td>
                <td>
                        <div>The duplex mode of the device.</div>
                        <div><code>half</code> cannot be used with <em>speed=1000</em>. The module fails if the <em>speed</em> or <em>duplex</em> given would leave the device with both (with <em>state=merged</em>, counting the value already on the device). IX accepts them but warns that the combination is not supported, and keeps running at 1000 full.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>keepalive</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Keepalive settings of the device. The IX defaults are 4 seconds and 3 times.</div>
                        <div><code>down_notification_time</code> and <code>down_notification_count</code> must be given together, because IX has no command that sets only one of them.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>down_notification_count</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The notification count of the keepalive.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>down_notification_time</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The notification time of the keepalive.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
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
                                    <li>yes</li>
                        </ul>
                </td>
                <td>
                        <div>Whether keepalive is enabled. <code>false</code> sends <code>no keepalive</code>, which disables keepalive. On Ethernet, IX then keeps the link up.</div>
                        <div><code>false</code> cannot be given together with <code>down_notification_time</code> and <code>down_notification_count</code>.</div>
                        <div><code>true</code> without the times means the IX defaults. With <em>merged</em>, it keeps the configured times.</div>
                        <div>The running-config shows only <code>no keepalive</code>, so <em>gathered</em> and <em>parsed</em> report <code>enabled</code> only when it is <code>false</code>.</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>mdix</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>mdi</li>
                                    <li>mdix</li>
                        </ul>
                </td>
                <td>
                        <div>The MDI/MDIX mode of the device.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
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
                        <div>The name of the device, e.g. GigaEthernet0, GigaEthernet2.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>output_buffer</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The number of output buffers.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>sflow</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The sFlow configuration of the device.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>max_header_size</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The maximum header size of the sFlow.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>polling_interval</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The polling interval of the sFlow.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>sampling_rate</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The sampling rate of the sFlow.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>in</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The sampling rate in.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>out</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The sampling rate out.</div>
                </td>
            </tr>


            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>speed</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>10</li>
                                    <li>100</li>
                                    <li>1000</li>
                                    <li>2500</li>
                                    <li>5000</li>
                                    <li>10000</li>
                                    <li>auto</li>
                        </ul>
                </td>
                <td>
                        <div>The speed of the device.</div>
                        <div><code>2500</code> and <code>5000</code> are for IX2310 only, and <code>10000</code> is for IX3315 and IX2310 only. Other models reject them, and the module fails.</div>
                        <div><code>1000</code> cannot be used with <em>duplex=half</em>; see <em>duplex</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>vlan_groups</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The port-based VLAN groups (<code>vlan-group</code>) of a device with switch ports, such as GigaEthernet2 of IX2215.</div>
                        <div>Each group becomes the logical interfaces <code>&lt;name&gt;:&lt;group&gt;.&lt;subinterface&gt;</code>, for example <code>GigaEthernet2:1.0</code>. The ports that are in no group stay in the base interface, for example <code>GigaEthernet2.0</code>. Configure the logical interfaces with <span class='module'>rucdev.ix.ix_interfaces</span> and <span class='module'>rucdev.ix.ix_l3_interfaces</span>.</div>
                        <div>A port belongs to one group. The module fails if a port is given in two groups of a device, or a group is given twice.</div>
                        <div>With <em>state=merged</em>, giving a port that is in another group moves it to the given group, as IX does.</div>
                        <div>Removing a port from its group puts it back to the base interface, so it is bridged with the other ports there. A port that moves to another group is not removed from its old group first, so it does not pass through the base interface.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>group</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The number of the group. IX2215 and IX2235 accept 1 to 8, and IX2107 accepts 1 to 4.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>ports</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=integer</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The switch ports in the group. At least one is required.</div>
                        <div>The order does not matter; IX shows the ports in ascending order.</div>
                </td>
            </tr>


            <tr>
                <td colspan="4">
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
                        <div>The value of this option should be the output received from the IX device by executing the command <b>show running-config device</b>.</div>
                        <div>The state <em>parsed</em> reads the configuration from <code>running_config</code> option and transforms it into Ansible structured data as per the resource module&#x27;s argspec and the value is then returned in the <em>parsed</em> key within the result.</div>
                </td>
            </tr>
            <tr>
                <td colspan="4">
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
                        <div>The state the configuration should be left in.</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - Tested against NEC IX2215 Version 10.11.17. *vlan_groups* was tested against NEC IX2215 Version 10.11.18.
   - This module works with connection ``network_cli``.
   - On IX, ``vlan-group N port P`` adds P to group N, and ``no vlan-group N port P`` removes only P; IX removes a group when its last port leaves it. The module sends only the ports that change.
   - Removing a group (``no vlan-group N``) keeps the configuration of its logical interfaces, such as ``interface GigaEthernet2:1.0``. Remove them with the interface modules if they are no longer needed.
   - On devices with switch ports (for example GigaEthernet2 on IX2215), IX writes ``speed``, ``duplex`` and ``mdi-mdix`` once per port (``port N speed 100``). The module sets them for all ports and reads back a single value.
   - Settings that are not shown in the running-config are not reported, so ``deleted`` and ``overridden`` only negate settings that are explicitly configured.
   - IX never shows default values in the running-config, so a value equal to the default (``speed auto``, ``duplex auto``, ``keepalive 4 3`` and ``sflow max-header-size 128``) is treated as not set. Giving one is idempotent, and changing a setting back to its default sends the ``no`` command instead. ``rendered`` keeps the defaults as given.
   - ``mdix`` is not treated this way, because its default depends on the model and the device. Giving the default ``mdix`` of a device where it is not configured sends the command and reports a change every time. To keep the default, leave ``mdix`` out (use ``replaced`` or ``deleted`` to remove a configured value).
   - Removing ``keepalive`` sends ``keepalive 4 3`` (the IX defaults) instead of ``no keepalive``, because ``no keepalive`` disables keepalive. This also clears a ``no keepalive`` on the device. To disable keepalive, set ``enabled`` of ``keepalive`` to ``false``.
   - IX does not accept ``no device``, so there is no ``purged`` state.
   - Write *name* as the running-config shows it, such as ``GigaEthernet2``. The module fails when the type in the name is written in another case, such as ``gigaethernet2``.
   - If IX takes another name for a device and shows it under its own name, the module does not check it. Such a name never matches the running-config, so the module sends the configuration on every run, and *state=overridden* sets the device back to the defaults before sending it again.



Examples
--------

.. code-block:: yaml

    # Using merged

    # Before state:
    # -------------
    # device GigaEthernet2
    # !

    - name: Set speed and duplex of GigaEthernet2
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            speed: "100"
            duplex: full
        state: merged

    # Commands sent:
    # - device GigaEthernet2
    # - duplex full
    # - speed 100

    # After state (GigaEthernet2 of IX2215 has 8 switch ports):
    # ------------
    # device GigaEthernet2
    #   port 1 speed 100
    #   port 1 duplex full
    #   ...
    #   port 8 speed 100
    #   port 8 duplex full

    - name: Disable keepalive of GigaEthernet2
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            keepalive:
              enabled: false
        state: merged

    # Commands sent:
    # - device GigaEthernet2
    # - no keepalive

    # Using merged with vlan_groups

    # Before state:
    # -------------
    # device GigaEthernet2
    #   vlan-group 1 port 1 2
    # !

    - name: Add port 3 to group 1 and put ports 4 and 5 in group 2
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            vlan_groups:
              - group: 1
                ports: [1, 2, 3]
              - group: 2
                ports: [4, 5]
        state: merged

    # Commands sent:
    # - device GigaEthernet2
    # - vlan-group 1 port 3
    # - vlan-group 2 port 4 5

    # After state:
    # ------------
    # device GigaEthernet2
    #   vlan-group 1 port 1 2 3
    #   vlan-group 2 port 4 5

    # Using replaced with vlan_groups

    # Before state:
    # -------------
    # device GigaEthernet2
    #   vlan-group 1 port 1 2 3
    #   vlan-group 2 port 4 5

    - name: Move port 3 to group 2 and take port 5 out of the groups
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            vlan_groups:
              - group: 1
                ports: [1, 2]
              - group: 2
                ports: [3, 4]
        state: replaced

    # Commands sent (port 3 moves with the addition alone):
    # - device GigaEthernet2
    # - vlan-group 2 port 3
    # - no vlan-group 2 port 5

    # After state:
    # ------------
    # device GigaEthernet2
    #   vlan-group 1 port 1 2
    #   vlan-group 2 port 3 4

    # Using replaced

    # Before state:
    # -------------
    # device GigaEthernet2
    #   port 1 speed 100
    #   port 1 duplex full
    #   ...
    #   port 8 speed 100
    #   port 8 duplex full
    #   no keepalive

    - name: Keep only mdi-mdix on GigaEthernet2
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            mdix: mdi
        state: replaced

    # Commands sent:
    # - device GigaEthernet2
    # - no duplex full
    # - mdi-mdix mdi
    # - no speed 100
    # - keepalive 4 3

    # Using overridden

    # Before state:
    # -------------
    # device GigaEthernet0
    # !
    # device GigaEthernet1
    #   speed 100
    #   duplex full
    # !
    # device GigaEthernet2
    #   no keepalive

    - name: Override the configuration of every device
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            mdix: mdi
        state: overridden

    # Commands sent:
    # - device GigaEthernet1
    # - no duplex full
    # - no speed 100
    # - device GigaEthernet2
    # - mdi-mdix mdi
    # - keepalive 4 3

    # Using deleted

    # Before state:
    # -------------
    # device GigaEthernet2
    #   port 1 mdi-mdix mdi
    #   ...
    #   port 8 mdi-mdix mdi

    - name: Remove explicit settings from GigaEthernet2
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
        state: deleted

    # Commands sent:
    # - device GigaEthernet2
    # - no mdi-mdix mdi

    # Using gathered

    # Before state:
    # -------------
    # device GigaEthernet0
    # !
    # device GigaEthernet2
    #   port 1 speed 100
    #   port 1 duplex full
    #   ...
    #   port 8 speed 100
    #   port 8 duplex full
    #   no keepalive

    - name: Gather device configuration
      rucdev.ix.ix_device:
        state: gathered

    # Task Output:
    # gathered:
    #   - name: GigaEthernet0
    #   - name: GigaEthernet2
    #     duplex: full
    #     keepalive:
    #       enabled: false
    #     speed: "100"

    # Using rendered

    - name: Render the commands for provided configuration
      rucdev.ix.ix_device:
        config:
          - name: GigaEthernet2
            speed: "100"
            duplex: full
            keepalive:
              enabled: false
        state: rendered

    # Task Output:
    # rendered:
    #   - device GigaEthernet2
    #   - duplex full
    #   - speed 100
    #   - no keepalive

    # Using parsed

    - name: Parse the provided configuration
      rucdev.ix.ix_device:
        running_config: |
          device GigaEthernet1
            speed 100
            duplex full
            no keepalive
          !
          device GigaEthernet2
            vlan-group 1 port 1 2
            vlan-group 2 port 3
          !
        state: parsed

    # Task Output:
    # parsed:
    #   - name: GigaEthernet1
    #     duplex: full
    #     keepalive:
    #       enabled: false
    #     speed: "100"
    #   - name: GigaEthernet2
    #     vlan_groups:
    #       - group: 1
    #         ports: [1, 2]
    #       - group: 2
    #         ports: [3]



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

- Chihiro Nakayama (@nakayumc0278)
