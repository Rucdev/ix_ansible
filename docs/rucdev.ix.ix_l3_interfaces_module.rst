.. _rucdev.ix.ix_l3_interfaces_module:


**************************
rucdev.ix.ix_l3_interfaces
**************************

**Resource module to configure L3 interfaces.**


Version added: 0.2.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- This module provides declarative management of Layer-3 interface on NEC IX devices.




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
                        <div>A dictionary of Layer-3 interface options.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>ipv4</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>IPv4 address to be set for the Layer-3 interface mentioned in <em>name</em> option. The address format is &lt;ipv4 address&gt;/&lt;mask&gt;, the mask is number in range 0-32 eg. 192.168.0.1/24.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>address</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Configure ipv4 address for interfaces.</div>
                        <div>To get the address automatically, use <em>dhcp</em>, <em>ipcp</em>, <em>map_e</em> or <em>v6pv</em>. The module fails for another value, such as <code>dhcp</code>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>dhcp</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Get the address with DHCP (<code>ip address dhcp</code>).</div>
                        <div>IX rejects it on interfaces such as PPP and tunnel interfaces.</div>
                </td>
            </tr>
                                <tr>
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
                        <div>Distance of the learned default route, from 0 to 255. It needs <em>receive_default</em>.</div>
                        <div>The default (0) is treated as not specified, as IX does not show it.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>enable</b>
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
                        <div>Enable DHCP. Giving another option of <em>dhcp</em> without <em>enable</em> enables it too.</div>
                        <div><code>false</code> removes <code>ip address dhcp</code>, also with <em>state=merged</em>. It cannot be given with the other options of <em>dhcp</em>.</div>
                </td>
            </tr>
            <tr>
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
                        <div>Metric of the learned default route, from 1 to 255. It needs <em>receive_default</em>.</div>
                        <div>The default (1) is treated as not specified, as IX does not show it.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>receive_default</b>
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
                        <div>Learn the default route from the DHCP server (<code>receive-default</code>).</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>ipcp</b>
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
                        <div>Get the address with IPCP (<code>ip address ipcp</code>), such as on a PPPoE interface. IX rejects it on an interface without PPP.</div>
                        <div><code>false</code> removes <code>ip address ipcp</code>, also with <em>state=merged</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>map_e</b>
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
                        <div>Get the address with MAP-E (<code>ip address map-e</code>). IX takes it only on tunnel interfaces.</div>
                        <div><code>false</code> removes <code>ip address map-e</code>, also with <em>state=merged</em>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>mtu</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">integer</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>MTU of IPv4 on the interface (<code>ip mtu</code>), in octets.</div>
                        <div>IX has one <code>ip mtu</code> for an interface. It can be given in any entry, with or without <em>address</em>. The module fails when the entries of an interface give different values.</div>
                        <div><em>state=replaced</em>, <em>state=overridden</em> and <em>state=deleted</em> remove an <code>ip mtu</code> that is not given.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>secondary</b>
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
                        <div>Configure the IP address as a secondary address.</div>
                        <div>Leaving it out is the same as <code>false</code> in every state. With <em>state=merged</em>, an address that is a secondary on the device becomes the primary when this is left out, and the module warns, as IX then drops the old primary.</div>
                        <div>Only one IPv4 address of an interface can be the primary. The module fails when more than one address has this left out or set to <code>false</code>.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>source_interface</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Configure <code>ip unnumbered</code>, which uses the IPv4 address of another interface.</div>
                        <div>IX holds either <code>ip unnumbered</code> or the addresses, and replaces one with the other. It cannot be given with <em>address</em> on the same interface, nor with options other than <em>mtu</em> in the same entry.</div>
                        <div>Give <em>name</em>, or <em>set</em> for the form without an interface. With <em>merged</em>, the given form replaces the configured one.</div>
                        <div>IX accepts it only on point-to-point interfaces, such as PPP and tunnel interfaces.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>name</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The interface whose IPv4 address is used, such as Loopback0.0.</div>
                        <div>Write it as IX shows it. IX changes the case of the interface type, such as loopback0.0 to Loopback0.0, and removes spaces at the ends, so a name written otherwise fails the module.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>set</b>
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
                        <div>Configure <code>ip unnumbered</code> without an interface. It cannot be given with <em>name</em>.</div>
                        <div>IX rejects the form without an interface on an interface with <code>ip vrf forwarding</code>.</div>
                        <div><code>false</code> fails the module; remove the entry instead.</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>v6pv</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Get the address with the IPv6 standard provisioning (<code>ip address v6pv</code>). IX takes it only on tunnel interfaces.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>lan</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                         / <span style="color: red">required</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The LAN interface that the address is assigned to. Write it as IX shows it, such as <code>GigaEthernet1.0</code>.</div>
                </td>
            </tr>


            <tr>
                    <td class="elbow-placeholder"></td>
                <td colspan="3">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>ipv6</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>IPv6 address to be set for the Layer-3 logical interface mentioned in <em>name</em> option.</div>
                        <div>The address format is &lt;ipv6 address&gt;/&lt;mask&gt;, the mask is number in range 1-128 eg. fd5d:12c9:2201:1::1/64</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>address</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Configures the IPv6 address for Interface.</div>
                        <div>Write the address in the form that IX shows, such as <code>2001:db8:99::1/64</code> rather than <code>2001:db8:99:0::1/64</code>. The address is compared as written, and IX stores it in its own form, so an address written another way is removed and set again on every run.</div>
                        <div>IX rejects an address while the interface has the same address with another prefix length or written another way. <em>state=replaced</em> and <em>state=overridden</em> remove the old address first. With <em>state=merged</em>, which removes nothing, the task fails.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>anycast</b>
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
                        <div>Configure as an anycast</div>
                        <div>IX rejects an address while the interface has the same address with another anycast. <em>state=replaced</em> and <em>state=overridden</em> remove the address and set it again. With <em>state=merged</em>, which removes nothing, the task fails.</div>
                        <div>The module fails when an address has both <em>anycast=true</em> and <em>eui=true</em>, as IX does not keep eui-64 on an anycast address.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>autoconfig</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Obtain address using auto-configuration.</div>
                        <div>IX rejects autoconfig while the interface has an IPv6 address, and an address while it has autoconfig. <em>state=replaced</em> and <em>state=overridden</em> remove the old one first. With <em>state=merged</em>, which removes nothing else, the task fails, unless autoconfig is removed with <em>enable=false</em> for an address.</div>
                </td>
            </tr>
                                <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>default</b>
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
                        <div>Insert default route.</div>
                </td>
            </tr>
            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>enable</b>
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
                        <div>enable auto-configuration.</div>
                </td>
            </tr>

            <tr>
                    <td class="elbow-placeholder"></td>
                    <td class="elbow-placeholder"></td>
                <td colspan="2">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>eui</b>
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
                        <div>Use eui-64 interface identifier</div>
                        <div>IX rejects an address while the interface has the same address with another eui. <em>state=replaced</em> and <em>state=overridden</em> remove the address and set it again. With <em>state=merged</em>, which removes nothing, the task fails.</div>
                        <div>The module fails when an address has both <em>anycast=true</em> and <em>eui=true</em>. IX takes <code>ipv6 address ... anycast eui-64</code> but keeps only anycast, so the address would be sent again on every run.</div>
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
                        <div>Full name of the interface excluding any logical unit number, i.e. GigaEthernet1.1</div>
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
                        <div>The value of this option should be the output received from the IX device by executing the command <b>show running-config</b>.</div>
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
   - Tested against NEC IX version 10.2.39 on IX 2105.
   - Tested against NEC IX version 10.11.18 on IX 2215 (source_interface).
   - Tested against NEC IX version 10.11.17 on IX 2215 (dhcp, ipcp, map_e and v6pv).
   - IX holds one of the primary IPv4 address, ``ip address dhcp``, ``ip address ipcp``, ``ip address map-e``, ``ip address v6pv`` and ``ip unnumbered`` on an interface, and each replaces the others. The module fails when an interface is given more than one of them. With *state=merged*, the given one replaces the configured one.
   - Secondary addresses stay when the primary address is replaced by *dhcp*, *ipcp*, *map_e* or *v6pv*, and can be given next to them in entries of their own.
   - *state=replaced*, *state=overridden* and *state=deleted* remove *dhcp*, *ipcp*, *map_e* and *v6pv* when they are not given. Take care with the interface that you reach the device through.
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
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet2.0
            ipv4:
              - address: 192.0.2.1/24
              - address: 198.51.100.1/24
                secondary: true
            ipv6:
              - address: 2001:db8::1/64
        state: merged

    # Commands sent:
    # - interface GigaEthernet2.0
    # - ip address 192.0.2.1/24
    # - ip address 198.51.100.1/24 secondary
    # - ipv6 address 2001:db8::1/64

    # Using merged to use the address of another interface

    # Before state:
    # -------------
    # (no ip address or ip unnumbered on BRI0.0)

    - name: Use the IPv4 address of Loopback0.0 on a PPP interface
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: BRI0.0
            ipv4:
              - source_interface:
                  name: Loopback0.0
        state: merged

    # Commands sent:
    # - interface BRI0.0
    # - ip unnumbered Loopback0.0

    # Using merged to get the address automatically

    # Before state:
    # -------------
    # interface GigaEthernet0.0
    #   no ip address
    # !
    # interface GigaEthernet0.1
    #   encapsulation pppoe
    #   no ip address

    - name: Get the IPv4 address with DHCP and with IPCP
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet0.0
            ipv4:
              - dhcp:
                  enable: true
                  receive_default: true
                  metric: 5
          - name: GigaEthernet0.1
            ipv4:
              - ipcp: true
        state: merged

    # Commands sent:
    # - interface GigaEthernet0.0
    # - ip address dhcp receive-default metric 5
    # - interface GigaEthernet0.1
    # - ip address ipcp

    # Using replaced

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   ip address 192.0.2.1/24
    #   ip address 198.51.100.1/24 secondary
    #   ipv6 address 2001:db8::1/64
    #   shutdown

    - name: Replace the configuration of GigaEthernet2.0
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet2.0
            ipv4:
              - address: 192.0.2.1/24
                mtu: 1400
            ipv6:
              - autoconfig:
                  enable: true
        state: replaced

    # Commands sent:
    # - interface GigaEthernet2.0
    # - no ip address 198.51.100.1/24 secondary
    # - no ipv6 address 2001:db8::1/64
    # - ipv6 address autoconfig
    # - ip mtu 1400

    # Using overridden

    # overridden also removes the addresses of every interface that is not in
    # config. Give the interface that you reach the device through (here
    # GigaEthernet0.0), or the task removes its address.

    # Before state:
    # -------------
    # interface GigaEthernet0.0
    #   ip address 192.168.1.1/24
    #   no shutdown
    # !
    # interface GigaEthernet1.0
    #   ip address 192.0.2.1/24
    #   ipv6 address 2001:db8::1/64
    #   no shutdown
    # !
    # interface GigaEthernet2.0
    #   no ip address
    #   shutdown

    - name: Override the configuration of every interface
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet0.0
            ipv4:
              - address: 192.168.1.1/24
          - name: GigaEthernet2.0
            ipv4:
              - address: 198.51.100.1/24
        state: overridden

    # Commands sent:
    # - interface GigaEthernet1.0
    # - no ip address 192.0.2.1/24
    # - no ipv6 address 2001:db8::1/64
    # - interface GigaEthernet2.0
    # - ip address 198.51.100.1/24

    # Using deleted

    # Before state:
    # -------------
    # interface GigaEthernet2.0
    #   ip address 192.0.2.1/24
    #   ip mtu 1400
    #   ipv6 address autoconfig
    #   shutdown

    - name: Delete the configuration of GigaEthernet2.0
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet2.0
        state: deleted

    # Commands sent:
    # - interface GigaEthernet2.0
    # - no ip address 192.0.2.1/24
    # - no ipv6 address autoconfig
    # - no ip mtu 1400

    # Using gathered

    # Before state:
    # -------------
    # interface GigaEthernet0.0
    #   ip address 192.168.1.1/24
    #   no shutdown
    # !
    # interface GigaEthernet2.0
    #   ip address 192.0.2.1/24
    #   ip address 198.51.100.1/24 secondary
    #   ip mtu 1400
    #   ipv6 address 2001:db8::1/64
    #   shutdown

    - name: Gather the configuration of the interfaces
      rucdev.ix.ix_l3_interfaces:
        state: gathered

    # Task Output:
    # gathered:
    #   - name: GigaEthernet0.0
    #     ipv4:
    #       - address: 192.168.1.1/24
    #   - name: GigaEthernet2.0
    #     ipv4:
    #       - address: 192.0.2.1/24
    #       - address: 198.51.100.1/24
    #         secondary: true
    #       - mtu: 1400
    #     ipv6:
    #       - address: 2001:db8::1/64

    # Using rendered

    - name: Render the commands for provided configuration
      rucdev.ix.ix_l3_interfaces:
        config:
          - name: GigaEthernet2.0
            ipv4:
              - address: 192.0.2.1/24
                mtu: 1400
            ipv6:
              - address: 2001:db8::1/64
        state: rendered

    # Task Output:
    # rendered:
    #   - interface GigaEthernet2.0
    #   - ip address 192.0.2.1/24
    #   - ipv6 address 2001:db8::1/64
    #   - ip mtu 1400

    # Using parsed

    - name: Parse the provided configuration
      rucdev.ix.ix_l3_interfaces:
        running_config: |
          interface GigaEthernet2.0
            description Configured by Ansible
            ip address 192.0.2.1/24
            ip address 198.51.100.1/24 secondary
            ip mtu 1400
            ipv6 address 2001:db8::1/64
            shutdown
          !
        state: parsed

    # Task Output:
    # parsed:
    #   - name: GigaEthernet2.0
    #     ipv4:
    #       - address: 192.0.2.1/24
    #       - address: 198.51.100.1/24
    #         secondary: true
    #       - mtu: 1400
    #     ipv6:
    #       - address: 2001:db8::1/64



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
                      <span style="color: purple">dictionary</span>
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
                      <span style="color: purple">dictionary</span>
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

- Yushi Takeda(@Rucdev)
