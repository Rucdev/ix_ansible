.. _rucdev.ix.ix_tunnels_module:


********************
rucdev.ix.ix_tunnels
********************

**Resource module to configure the tunnel settings of Tunnel interfaces.**


Version added: 0.4.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- This module manages the ``tunnel`` settings of the ``interface TunnelN.N`` blocks of NEC IX routers, such as ``tunnel mode gre ip`` and ``tunnel destination``.
- The modes are GRE, EtherIP and the IP-in-IP tunnels (IPv4 or IPv6 over IPv4 or IPv6). The IPsec, MAP-E, L2TP, mGRE and IPv6 Provisioning modes are not managed.
- The address, description and state of the interface are managed by :ref:`rucdev.ix.ix_l3_interfaces <rucdev.ix.ix_l3_interfaces_module>` and :ref:`rucdev.ix.ix_interfaces <rucdev.ix.ix_interfaces_module>`.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="3">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="3">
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
                        <div>A list of the tunnel settings of Tunnel interfaces.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>adjust_mtu</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The MTU adjustment of the tunnel (<code>tunnel adjust-mtu</code>). The IX default is <code>auto</code>.</div>
                        <div>IX does not accept it in <em>mode=ether-ip</em>.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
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
                                    <li>yes</li>
                        </ul>
                </td>
                <td>
                        <div><code>false</code> turns the adjustment off (<code>no tunnel adjust-mtu</code>), which IX shows in the running-config.</div>
                        <div><code>true</code> without <em>size</em> means <code>auto</code>, the default.</div>
                        <div><code>false</code> cannot be given together with <em>size</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>size</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The MTU size, 576 to 2046.</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>checksum</b>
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
                        <div>Whether the GRE checksum is enabled (<code>tunnel checksum</code>). <em>mode=gre</em> only.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>delivery</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>ip</li>
                                    <li>ipv6</li>
                        </ul>
                </td>
                <td>
                        <div>The delivery protocol of <em>mode=gre</em> and <em>mode=ether-ip</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>destination</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The address of the other end of the tunnel, or its host name.</div>
                        <div>IX shows a host name as <code>tunnel destination fqdn NAME</code>.</div>
                        <div>IPv6 addresses are compared as IX shows them (lower case, compressed).</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>df_bit</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>auto</li>
                                    <li>ignore</li>
                                    <li>off</li>
                                    <li>on</li>
                        </ul>
                </td>
                <td>
                        <div>How the DF bit of the tunnel packets is set (<code>tunnel df-bit</code>). The IX default is <code>off</code>.</div>
                        <div>IX accepts it only in <em>mode=gre</em> with <em>delivery=ip</em>, <em>mode=4-over-4</em> and <em>mode=6-over-4</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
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
                        <div>The GRE keepalive (<code>tunnel keepalive</code>). <em>mode=gre</em> only.</div>
                        <div>IX keeps one keepalive line, and entering it again replaces the whole line, so the module always sends all of the given values.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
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
                                    <li>yes</li>
                        </ul>
                </td>
                <td>
                        <div>Whether the keepalive is enabled. Giving any other value enables it.</div>
                        <div><code>false</code> cannot be given together with the other values.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>period</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The interval of the keepalive in seconds. The IX default is 10.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>recoveries</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The number of requests to detect that the peer is up again. The IX default is 3.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>retries</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The number of requests to detect that the peer is down. The IX default is 3.</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>key</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The GRE key (<code>tunnel key</code>). <em>mode=gre</em> only.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>mode</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>gre</li>
                                    <li>ether-ip</li>
                                    <li>4-over-4</li>
                                    <li>4-over-6</li>
                                    <li>6-over-4</li>
                                    <li>6-over-6</li>
                        </ul>
                </td>
                <td>
                        <div>The tunnel mode (<code>tunnel mode</code>).</div>
                        <div><code>gre</code> and <code>ether-ip</code> need <em>delivery</em>.</div>
                        <div>Changing it clears the other tunnel settings on IX; see the notes.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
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
                        <div>The name of the Tunnel interface, for example <code>Tunnel0.0</code>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>outgoing_interface</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The interface that the tunnel packets are sent from (<code>tunnel outgoing-interface</code>).</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>sequence_number</b>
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
                        <div>Whether the GRE sequence number is enabled (<code>tunnel sequence-number</code>). <em>mode=gre</em> only.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>source</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The source address of the tunnel, or the interface whose address is used, for example <code>GigaEthernet1.0</code>.</div>
                </td>
            </tr>

            <tr>
                <td colspan="3">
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
                        <div>The value of this option should be the output received from the IX device by executing the command <b>show running-config interface</b>.</div>
                        <div>The state <em>parsed</em> reads the configuration from <code>running_config</code> option and transforms it into Ansible structured data as per the resource module&#x27;s argspec and the value is then returned in the <em>parsed</em> key within the result.</div>
                </td>
            </tr>
            <tr>
                <td colspan="3">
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
   - Tested against NEC IX2215 Version 10.11.18.
   - This module works with connection ``network_cli``.
   - Tunnels in a mode that the module does not manage (for example ``tunnel mode ipsec`` or ``tunnel mode map-e``) are not reported by *gathered* and *parsed*, and *overridden* and *deleted* leave them alone. Giving one in *config* changes its mode.
   - IX takes no tunnel setting without a mode, and accepts only some options in each mode. The module fails if an option is given without *mode*, or in a mode that IX rejects it in. With *state=merged*, the mode already configured counts when *mode* is not given.
   - Changing the mode or the delivery protocol clears every tunnel setting but ``tunnel outgoing-interface`` on IX. The module sends the new mode first and then every setting of *config* again.
   - Removing the tunnel settings of an interface sends ``no tunnel mode``, which removes all of them.
   - IX never shows the defaults (``tunnel df-bit off``, ``tunnel adjust-mtu auto`` and the keepalive period 10, retries 3 and recoveries 3), so a value equal to one is treated as not set. *rendered* keeps them as given.
   - Write *name* as the running-config shows it, such as ``Tunnel0.0``. The module fails for a name of another interface type, and for a type written in another case.
   - Removing a Tunnel interface with ``no interface`` is outside this module. On IX the removal takes effect after a restart, and an interface created again with the same name before that gets its old tunnel settings back (IX2215 10.11.18).



Examples
--------

.. code-block:: yaml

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
                            <div>The resulting configuration after the module invocation.</div>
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
                            <div>The configuration prior to the module invocation.</div>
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
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;interface Tunnel0.0&#x27;, &#x27;tunnel mode gre ip&#x27;, &#x27;tunnel destination 192.0.2.2&#x27;]</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>gathered</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>when <em>state</em> is <code>gathered</code></td>
                <td>
                            <div>Facts about the network resource gathered from the remote device as structured data.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">This output will always be in the same format as the module argspec.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>parsed</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>when <em>state</em> is <code>parsed</code></td>
                <td>
                            <div>The device native config provided in <em>running_config</em> option parsed into structured data as per module argspec.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">This output will always be in the same format as the module argspec.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>rendered</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                    </div>
                </td>
                <td>when <em>state</em> is <code>rendered</code></td>
                <td>
                            <div>The provided configuration in the task rendered in device-native format (offline).</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;interface Tunnel0.0&#x27;, &#x27;tunnel mode gre ip&#x27;]</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Chihiro Nakayama (@nakayumc0278)
