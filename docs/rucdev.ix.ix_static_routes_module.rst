.. _rucdev.ix.ix_static_routes_module:


**************************
rucdev.ix.ix_static_routes
**************************

**Resource module to configure static routes.**


Version added: 0.2.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- This module provides declarative management of static routes (``ip route`` / ``ipv6 route``) on NEC IX devices.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="5">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="5">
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
                        <div>A list of static route configurations, one per VRF (or global).</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="4">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>address_families</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Static routes per address family.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>afi</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>ipv4</li>
                                    <li>ipv6</li>
                        </ul>
                </td>
                <td>
                        <div>Address family.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>routes</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Static routes.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>dest</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Destination prefix, for example <code>192.0.2.0/24</code>, or <code>default</code>.</div>
                        <div>Write an IPv6 prefix in the form that IX shows, such as <code>2001:db8:100::/48</code> rather than <code>2001:DB8:100::/48</code>, <code>2001:db8:100:0::/48</code> or <code>2001:db8:100::1/48</code>. IX writes it in lower case, shortens the zeros and clears the host bits, so with another form <em>state=merged</em> and <em>state=replaced</em> send the route on every run, <em>state=overridden</em> removes the route on every other run, and <em>state=deleted</em> does not find the route and removes nothing.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>next_hops</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Next hops of the route. Each one is a separate route on the device.</div>
                        <div>With <em>state=deleted</em>, omit this to delete every route to <em>dest</em>.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>connected</b>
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
                        <div>(IPv4 only) Inject the route only when the IPv4 subsystem is connected.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>dhcp</b>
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
                        <div>Use the gateway given by DHCP. Requires <em>interface</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>distance</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Administrative distance (0-255).</div>
                        <div>The default (1) is treated as not specified.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>forward_router_address</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Gateway address.</div>
                        <div>For IPv6, <code>&lt;address&gt;%&lt;interface&gt;</code> (for example <code>fe80::1%GigaEthernet0.0</code>) is also accepted. Use this form to give the outgoing interface of an IPv6 route with a gateway.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>interface</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Outgoing interface, for example <code>GigaEthernet0.0</code> or <code>Null0.0</code>.</div>
                        <div>For IPv6, give either <em>forward_router_address</em> or <em>interface</em>, not both. IX rejects an IPv6 route with both, so the module fails before it sends anything. Write the interface in <em>forward_router_address</em> as <code>&lt;address&gt;%&lt;interface&gt;</code> instead.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>metric</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Metric (1-255).</div>
                        <div>The default (1) is treated as not specified.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>ra</b>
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
                        <div>(IPv6 only) Use the address from Router Advertisement as the next hop. Requires <em>interface</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>tag</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Tag for this route.</div>
                        <div>The default (0) is treated as not specified.</div>
                </td>
            </tr>



            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="4">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>vrf</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>VRF name. Omit for the global routing table.</div>
                        <div>IPv4 only. IX has no VRF form of <code>ipv6 route</code>.</div>
                </td>
            </tr>

            <tr>
                <td colspan="5">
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
                        <div>The value of this option should be the output received from the IX device by executing the command <b>show running-config</b>.</div>
                </td>
            </tr>
            <tr>
                <td colspan="5">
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
   - Tested against NEC IX2215 Version 10.10.29.
   - This module works with connection ``network_cli``.
   - A route is identified by *vrf*, *afi*, *dest*, *forward_router_address*, *interface* and the *connected* / *dhcp* / *ra* flags. *distance*, *metric* and *tag* are options of that route.
   - **Default values are treated as not specified.** IX does not show ``distance 1``, ``metric 1`` or ``tag 0`` in the running-config, so *distance=1*, *metric=1* and *tag=0* are ignored, the same as leaving them out.
   - With *state=merged*, options that are not specified keep the value currently on the device. To set an option back to its default, use *state=replaced* or *state=overridden* and leave the option out.
   - *state=overridden* removes every static route that is not listed, including the default route. List the default route if you need to keep it.
   - Write interface names as the running-config shows them, such as ``GigaEthernet1.0``. The module fails when the type in a name is written in another case, such as ``gigaethernet1.0``.
   - IX also takes some other names for an interface and shows them under its own name, such as ``FastEthernet0/1.0`` for ``GigaEthernet1.0`` on IX2215. The module does not check such names. They never match the running-config, so *state=merged* sends the configuration on every run, and *state=replaced* and *state=overridden* can remove it.



Examples
--------

.. code-block:: yaml

    # Using merged

    # Before state:
    # -------------
    # ip route default 192.0.2.254

    - name: Merge provided configuration with device configuration
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: 198.51.100.0/24
                    next_hops:
                      - forward_router_address: 192.0.2.1
                        distance: 10
                        tag: 50
                      - interface: Null0.0
                        distance: 250
        state: merged

    # Commands sent:
    # - ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50
    # - ip route 198.51.100.0/24 Null0.0 distance 250

    # Using merged to change one option

    # Before state:
    # -------------
    # ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

    - name: Change only the metric; distance and tag are kept
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: 198.51.100.0/24
                    next_hops:
                      - forward_router_address: 192.0.2.1
                        metric: 5
        state: merged

    # Commands sent:
    # - ip route 198.51.100.0/24 192.0.2.1 distance 10 metric 5 tag 50

    # Using replaced

    # Before state:
    # -------------
    # ip route 198.51.100.0/24 Null0.0 distance 250
    # ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

    - name: Replace the routes to 198.51.100.0/24
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: 198.51.100.0/24
                    next_hops:
                      - forward_router_address: 192.0.2.2
        state: replaced

    # Commands sent:
    # - ip route 198.51.100.0/24 192.0.2.2
    # - no ip route 198.51.100.0/24 Null0.0
    # - no ip route 198.51.100.0/24 192.0.2.1

    # Using overridden

    # overridden removes every route that is not in config, including the default
    # route. List the default route to keep it.

    # Before state:
    # -------------
    # ip route default 192.0.2.254
    # ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50
    # ip route 203.0.113.0/24 Null0.0

    - name: Override every static route
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: default
                    next_hops:
                      - forward_router_address: 192.0.2.254
                  - dest: 198.51.100.0/24
                    next_hops:
                      - forward_router_address: 192.0.2.2
        state: overridden

    # Commands sent:
    # - ip route 198.51.100.0/24 192.0.2.2
    # - no ip route 198.51.100.0/24 192.0.2.1
    # - no ip route 203.0.113.0/24 Null0.0

    # Using deleted

    # Before state:
    # -------------
    # ip route default 192.0.2.254
    # ip route 198.51.100.0/24 Null0.0 distance 250
    # ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

    - name: Delete every route to 198.51.100.0/24
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: 198.51.100.0/24
        state: deleted

    # Commands sent:
    # - no ip route 198.51.100.0/24 Null0.0
    # - no ip route 198.51.100.0/24 192.0.2.1

    # Using gathered

    # Before state:
    # -------------
    # ip route default 192.0.2.254
    # ip route 198.51.100.0/24 Null0.0 distance 250
    # ip route 198.51.100.0/24 192.0.2.1 distance 10 tag 50

    - name: Gather static routes
      rucdev.ix.ix_static_routes:
        state: gathered

    # Task Output:
    # gathered:
    #   - address_families:
    #       - afi: ipv4
    #         routes:
    #           - dest: default
    #             next_hops:
    #               - forward_router_address: 192.0.2.254
    #           - dest: 198.51.100.0/24
    #             next_hops:
    #               - interface: Null0.0
    #                 distance: 250
    #               - forward_router_address: 192.0.2.1
    #                 distance: 10
    #                 tag: 50

    # Using rendered

    - name: Render the commands for provided configuration
      rucdev.ix.ix_static_routes:
        config:
          - address_families:
              - afi: ipv4
                routes:
                  - dest: 198.51.100.0/24
                    next_hops:
                      - forward_router_address: 192.0.2.1
                        distance: 10
          - vrf: blue
            address_families:
              - afi: ipv4
                routes:
                  - dest: 203.0.113.0/24
                    next_hops:
                      - interface: Null0.0
        state: rendered

    # Task Output:
    # rendered:
    #   - ip route 198.51.100.0/24 192.0.2.1 distance 10
    #   - ip route vrf blue 203.0.113.0/24 Null0.0

    # Using parsed

    - name: Parse the provided configuration
      rucdev.ix.ix_static_routes:
        running_config: |
          ip route default 192.0.2.254
          ip route vrf blue 198.51.100.0/24 Null0.0 distance 250
          ipv6 route 2001:db8::/32 GigaEthernet0.0 ra
        state: parsed

    # Task Output:
    # parsed:
    #   - address_families:
    #       - afi: ipv4
    #         routes:
    #           - dest: default
    #             next_hops:
    #               - forward_router_address: 192.0.2.254
    #       - afi: ipv6
    #         routes:
    #           - dest: 2001:db8::/32
    #             next_hops:
    #               - interface: GigaEthernet0.0
    #                 ra: true
    #   - vrf: blue
    #     address_families:
    #       - afi: ipv4
    #         routes:
    #           - dest: 198.51.100.0/24
    #             next_hops:
    #               - interface: Null0.0
    #                 distance: 250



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
                            <div>The resulting configuration after module execution.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">This output will always be in the same format as the module argspec.</div>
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
                <td>when <em>state</em> is <code>merged</code>, <code>replaced</code>, <code>overridden</code> or <code>deleted</code></td>
                <td>
                            <div>The configuration prior to the module execution.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">This output will always be in the same format as the module argspec.</div>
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
                <td>when <em>state</em> is <code>merged</code>, <code>replaced</code>, <code>overridden</code> or <code>deleted</code></td>
                <td>
                            <div>The set of commands pushed to the remote device.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;sample command 1&#x27;, &#x27;sample command 2&#x27;, &#x27;sample command 3&#x27;]</div>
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
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[&#x27;sample command 1&#x27;, &#x27;sample command 2&#x27;, &#x27;sample command 3&#x27;]</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Chihiro Nakayama (@nakayumc0278)
