#!/usr/bin/python3

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSKernelSwitch, RemoteController
from mininet.cli import CLI
from mininet.link import TCLink
import subprocess

from slice import SHARED_LINK_CAPACITY_MBPS, SLICE_BANDWIDTH_PERCENTAGES


def configure_shared_link_queues(port):
    parent_rate = SHARED_LINK_CAPACITY_MBPS * 1_000_000
    slice2_rate = parent_rate * SLICE_BANDWIDTH_PERCENTAGES["slice2"] // 100
    slice3_rate = parent_rate * SLICE_BANDWIDTH_PERCENTAGES["slice3"] // 100
    subprocess.run(
        [
            "ovs-vsctl", "set", "port", port, "qos=@qos", "--",
            "--id=@qos", "create", "QoS", "type=linux-htb",
            "other-config:max-rate={}".format(parent_rate),
            "queues:2=@slice2", "queues:3=@slice3", "--",
            "--id=@slice2", "create", "Queue",
            "other-config:min-rate={}".format(slice2_rate),
            "other-config:max-rate={}".format(slice2_rate), "--",
            "--id=@slice3", "create", "Queue",
            "other-config:min-rate={}".format(slice3_rate),
            "other-config:max-rate={}".format(slice3_rate),
        ],
        check=True,
    )


class NetworkSlicingTopo(Topo):
    def __init__(self):
        # Initialize topology
        Topo.__init__(self)

        # Create template host, switch, and link
        host_config = dict(inNamespace=True)
        config1 = dict(bw=10)
        config2 = dict(bw=5)
        host_link_config = dict()

        # Network Topology
        #
        #         +---------------------------------------+
        #         |                                       |
        #         |       h2     h3                       |
        #         |         \   /                         |
        # h1 ---- s1 ------- s2 -------+                  |
        #         |                    |                  |
        #         |                    s3 --------------- s5 ---- h7
        #         |                    | \
        #         +--------- s4 -------+  h4
        #                   /  \
        #                  h6   h5

        # Create switch nodes
        for i in range(5):
            sconfig = {"dpid": "%016x" % (i + 1)}
            self.addSwitch("s%d" % (i + 1), **sconfig)

        # Create host nodes
        for i in range(7):
            self.addHost("h%d" % (i + 1), **host_config)

        # Add links
        #defining the ports, for better understanding, it can removed
        self.addLink("s1", "s2", port1=1, port2=1, **config1) 
        self.addLink("s1", "s4", port1=2, port2=1, **config1)
        self.addLink("s1", "s5", port1=3, port2=1, **config1)
        self.addLink("s1", "h1", port1=4, port2=0, **host_link_config)

        self.addLink("s2", "s3", port1=2, port2=1, **config2)
        self.addLink("s2", "h2", port1=3, port2=0, **host_link_config)
        self.addLink("s2", "h3", port1=4, port2=0, **host_link_config)

        self.addLink("s3", "s4", port1=2, port2=2, **config2)
        self.addLink("s3", "s5", port1=3, port2=2, **config2)
        self.addLink("s3", "h4", port1=4, port2=0, **host_link_config)
        
        self.addLink("s4", "h5", port1=3, port2=0, **host_link_config)
        self.addLink("s4", "h6", port1=4, port2=0, **host_link_config)

        self.addLink("s5", "h7", port1=3, port2=0, **host_link_config)


topos = {"networkslicingtopo": (lambda: NetworkSlicingTopo())}

if __name__ == "__main__":
    topo = NetworkSlicingTopo()
    net = Mininet(
        topo=topo,
        switch=OVSKernelSwitch,
        build=False,
        autoSetMacs=True,
        autoStaticArp=True,
        link=TCLink,
    )
    controller = RemoteController("c1", ip="127.0.0.1", port=6633)
    net.addController(controller)
    net.build()
    net.start()
    try:
        # Traffic leaves s2 on port 2 and returns through s3 on port 1.
        configure_shared_link_queues("s2-eth2")
        configure_shared_link_queues("s3-eth1")
        CLI(net)
    finally:
        net.stop()
