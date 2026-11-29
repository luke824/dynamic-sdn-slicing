# On-Demand SDN Slices

This is the Module 2 project for Engineering Programmable and Sustainable Networks. Users activate and deactivate predefined slices on demand. Each slice definition should identify its traffic flows, its path through the network, and its percentage of link capacity.

This prototype connects seven Mininet hosts through five Open vSwitch switches. A Ryu controller installs OpenFlow 1.3 forwarding rules for three predefined host pairs. All three slices start active.

| Slice | Bidirectional path |
| --- | --- |
| `slice1` | h1 ↔ s1 ↔ s5 ↔ h7 |
| `slice2` | h2 ↔ s2 ↔ s3 ↔ s4 ↔ h6 |
| `slice3` | h3 ↔ s2 ↔ s3 ↔ h4 |

Slices 2 and 3 share the 5 Mbps link between s2 and s3. Their configured caps are 60% (3 Mbps) for slice2 and 40% (2 Mbps) for slice3. Slice1 has its own 10 Mbps path and no competing slice. Host h5 belongs to no slice.

## Run the demo

Use a Linux host or VM with Mininet available to the system Python 3, a running Open vSwitch service with OpenFlow 1.3 and Linux HTB QoS support, Linux traffic control (`tc`), `ping`, `iperf`, and `curl`. The controller needs a Python environment with `ryu-manager` on its path. The repository does not pin package versions. Run the controller and topology in the same VM or host network namespace because the switches connect to loopback.

1. From the repository root in the first terminal, start Ryu. Adding `sdn` to the Python import path lets the controller load its local `slice.py` module.

   ```sh
   PYTHONPATH="$PWD/sdn${PYTHONPATH:+:$PYTHONPATH}" ryu-manager --ofp-tcp-listen-port 6633 --wsapi-host 127.0.0.1 --wsapi-port 8080 sdn/controller.py
   ```

2. From the repository root in a second terminal, start Mininet with the privileges needed to create the network.

   ```sh
   sudo python3 sdn/network_topology.py
   ```

   At the `mininet>` prompt, enable OpenFlow 1.3 on the five bridges and check their controller connections. Wait for all five rows to show `is_connected` as `true`.

   ```text
   mininet> sh for s in s1 s2 s3 s4 s5; do ovs-vsctl set bridge "$s" protocols=OpenFlow13; done
   mininet> sh ovs-vsctl --columns=target,is_connected list Controller
   ```

3. On a fresh topology, before sending traffic between h2 and h6, disable `slice2` from a third terminal.

   ```sh
   curl -i -X PUT 'http://127.0.0.1:8080/controller/slice/slice2?active=false'
   ```

   Check the following pairs at the Mininet prompt. The first ping should time out. The second should receive replies because `slice3` remains active on the shared link.

   ```text
   mininet> h2 ping -c 2 -W 1 h6
   mininet> h3 ping -c 2 -W 1 h4
   ```

4. Re-enable `slice2` in the third terminal.

   ```sh
   curl -i -X PUT 'http://127.0.0.1:8080/controller/slice/slice2?active=true'
   ```

   Back in Mininet, `h2 ping -c 2 h6` should now receive replies. With all slices active, `pingall` should show reachability only within the three host pairs in the table. Other pairs are isolated.

5. Enter `exit` at the Mininet prompt to stop the topology, then press Ctrl-C in the controller terminal.

## Bandwidth shares

When Mininet starts, the topology configures HTB queues on the two egress ports of the shared link: `s2-eth2` toward s3 and `s3-eth1` toward s2. The parent rate matches the 5 Mbps `TCLink` capacity. Ryu selects queue 2 for slice2 and queue 3 for slice3 before outputting packets on those ports. The queue minimum and maximum rates are both set to the configured cap, so unused capacity stays unused instead of being borrowed by the other slice.

| Slice | Share of bottleneck link | Cap |
| --- | ---: | ---: |
| `slice1` | 100% of its separate 10 Mbps path | 10 Mbps (`TCLink`) |
| `slice2` | 60% of the shared 5 Mbps link | 3 Mbps |
| `slice3` | 40% of the shared 5 Mbps link | 2 Mbps |

To check the configured actions and queue counters, use:

```text
mininet> sh ovs-ofctl -O OpenFlow13 dump-flows s2
mininet> sh ovs-ofctl -O OpenFlow13 dump-flows s3
mininet> sh ovs-ofctl -O OpenFlow13 queue-stats s2
mininet> sh ovs-ofctl -O OpenFlow13 queue-stats s3
```

For a concurrent throughput check, start one server for each destination, then start both clients:

```text
mininet> h6 iperf -s -p 5001 &
mininet> h4 iperf -s -p 5002 &
mininet> h2 iperf -c 10.0.0.6 -p 5001 -t 30 &
mininet> h3 iperf -c 10.0.0.4 -p 5002 -t 30 &
```

With both flows offering more than their caps, expect results near 3 Mbps for h2↔h6 and 2 Mbps for h3↔h4, subject to protocol overhead and the runtime environment. These are expected test outcomes; record actual measurements during the demo.

## What the toggle controls

The PUT endpoint changes the controller's in-memory flag. When a switch asks how to handle a packet, Ryu checks the flag before installing a rule for its input port and source/destination MAC addresses. Disabling a slice also removes its installed forwarding rules by cookie, so traffic on that slice stops while other slices keep working. Reactivating it lets Ryu install the rules again when packets arrive.

The topology and controller are in [sdn/network_topology.py](sdn/network_topology.py) and [sdn/controller.py](sdn/controller.py).
