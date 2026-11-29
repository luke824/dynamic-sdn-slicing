SLICE_BANDWIDTH_PERCENTAGES = {
    "slice1": 100,
    "slice2": 60,
    "slice3": 40,
}
SHARED_LINK_CAPACITY_MBPS = 5
SLICE_QUEUE_IDS = {"slice2": 2, "slice3": 3}


class Slice:
    def __init__(self, name, ports, macs, active, bandwidth_percent=100):
        self.name = name
        self.ports = ports
        self.macs = macs
        self.active = active
        self.bandwidth_percent = bandwidth_percent

