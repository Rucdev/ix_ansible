.. _rucdev.ix.ix_facts_module:


******************
rucdev.ix.ix_facts
******************

**Get facts about ix devices.**


Version added: 0.2.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Collects facts from network devices running the ix operating system. This module places the facts gathered in the fact tree keyed by the respective resource name.  The facts module will always collect a base set of facts from the device and can enable or disable collection of additional facts.




Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>gather_network_resources</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>The resources to collect facts for, or <code>all</code> for every resource.</div>
                        <div>The resources are <code>device</code>, <code>hostname</code>, <code>interfaces</code>, <code>l2_interfaces</code>, <code>l3_interfaces</code>, <code>ospf_interfaces</code>, <code>ospfv2</code>, <code>ospfv3</code> and <code>static_routes</code>. Any other name fails.</div>
                        <div>A value with an initial <code>!</code> excludes that resource, for example <code>!interfaces</code>. When every value is an exclusion, the other resources are collected.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>gather_subset</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">list</span>
                         / <span style="color: purple">elements=string</span>
                    </div>
                </td>
                <td>
                        <b>Default:</b><br/><div style="color: blue">["min"]</div>
                </td>
                <td>
                        <div>Accepted for compatibility with other network collections, but not used. This collection does not gather legacy facts, so only the resources in <code>gather_network_resources</code> are collected.</div>
                </td>
            </tr>
    </table>
    <br/>




Examples
--------

.. code-block:: yaml

    # Collect the facts of every resource
    - rucdev.ix.ix_facts:
        gather_network_resources: all

    # Collect only the interfaces facts
    - rucdev.ix.ix_facts:
        gather_network_resources:
          - interfaces

    # Collect the facts of every resource except interfaces
    - rucdev.ix.ix_facts:
        gather_network_resources:
          - all
          - "!interfaces"




Status
------


Authors
~~~~~~~

- Yushi Takeda (@Rucdev)
