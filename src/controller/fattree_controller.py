#!/usr/bin/env python3
"""
FatTree SDN Controller - Proper routing without flooding

KEY INSIGHT: Flooding causes broadcast storms in loop topologies.
This controller implements deterministic FatTree routing based on
destination IP address - NO FLOODING.

To use with POX:
1. Copy this file to ~/pox/pox/forwarding/fattree_controller.py
2. Run: ./pox.py forwarding.fattree_controller
"""

from pox.core import core
from pox.lib.util import dpid_to_str
from pox.lib.packet.ethernet import ethernet
from pox.lib.packet.ipv4 import ipv4
from pox.lib.packet.arp import arp
from pox.lib.addresses import IPAddr, EthAddr
import pox.openflow.libopenflow_01 as of
from pox.lib.revent import *

log = core.getLogger()

# FatTree k=4 topology
# Switches: s1-s8 (edge), s9-s16 (agg), s17-s20 (core)
# Edge switch ports: 1,2 = hosts, 3,4 = aggregation
# Agg switch ports: 1,2 = edge, 3,4 = core
# Core switch ports: 1,2,3,4 = pods 0,1,2,3


def get_switch_type(dpid):
    """Return switch type: 'edge', 'agg', or 'core'"""
    if 1 <= dpid <= 8:
        return 'edge'
    elif 9 <= dpid <= 16:
        return 'agg'
    else:
        return 'core'


def get_pod_from_ip(ip):
    """Extract pod number from IP (10.pod.edge.host)"""
    parts = ip.split('.')
    return int(parts[1])


def get_edge_from_ip(ip):
    """Extract edge switch index from IP"""
    parts = ip.split('.')
    return int(parts[2])


def get_host_port_from_ip(ip):
    """Get host port on edge switch (1 or 2)"""
    parts = ip.split('.')
    host_id = int(parts[3])  # 2 or 3
    return host_id - 1  # port 1 or 2


def get_edge_switch_for_ip(ip):
    """Get edge switch dpid for destination IP"""
    pod = get_pod_from_ip(ip)
    edge = get_edge_from_ip(ip)
    return pod * 2 + edge + 1  # s1-s8


class FatTreeController(object):
    """Deterministic FatTree routing controller - NO FLOODING"""
    
    def __init__(self):
        core.openflow.addListeners(self)
        self.arp_table = {}  # {ip: mac}
        log.info("FatTree Controller initialized (no-flood mode)")
    
    def _handle_ConnectionUp(self, event):
        """Install proactive flow rules when switch connects"""
        dpid = event.dpid
        sw_type = get_switch_type(dpid)
        log.info(f"Switch s{dpid} ({sw_type}) connected - installing flows")
        
        # Install proactive routing rules based on switch type
        if sw_type == 'edge':
            self._install_edge_rules(event)
        elif sw_type == 'agg':
            self._install_agg_rules(event)
        else:  # core
            self._install_core_rules(event)
        
        # Default: send unknown to controller (low priority)
        msg = of.ofp_flow_mod()
        msg.priority = 1
        msg.actions.append(of.ofp_action_output(port=of.OFPP_CONTROLLER))
        event.connection.send(msg)
    
    def _install_edge_rules(self, event):
        """Install rules for edge switch"""
        dpid = event.dpid
        # Edge switch: s1-s8, pod = (dpid-1)//2, edge_in_pod = (dpid-1)%2
        pod = (dpid - 1) // 2
        edge_idx = (dpid - 1) % 2
        
        # Rule for local hosts (ports 1, 2)
        for host in range(2):
            ip = f"10.{pod}.{edge_idx}.{host + 2}"
            port = host + 1
            
            # IP rule
            msg = of.ofp_flow_mod()
            msg.priority = 100
            msg.match.dl_type = 0x0800  # IP
            msg.match.nw_dst = IPAddr(ip)
            msg.actions.append(of.ofp_action_output(port=port))
            event.connection.send(msg)
            
            # ARP rule for this IP
            msg = of.ofp_flow_mod()
            msg.priority = 100
            msg.match.dl_type = 0x0806  # ARP
            msg.match.nw_dst = IPAddr(ip)
            msg.actions.append(of.ofp_action_output(port=port))
            event.connection.send(msg)
        
        # Rules for OTHER hosts in same pod -> aggregation (port 3)
        # Install explicit rules for each host in same pod but different edge
        other_edge = 1 - edge_idx  # 0->1, 1->0
        for h in range(2):
            ip = f"10.{pod}.{other_edge}.{h + 2}"
            msg = of.ofp_flow_mod()
            msg.priority = 90
            msg.match.dl_type = 0x0800
            msg.match.nw_dst = IPAddr(ip)
            msg.actions.append(of.ofp_action_output(port=3))
            event.connection.send(msg)
            
            msg = of.ofp_flow_mod()
            msg.priority = 90
            msg.match.dl_type = 0x0806
            msg.match.nw_dst = IPAddr(ip)
            msg.actions.append(of.ofp_action_output(port=3))
            event.connection.send(msg)
        
        # Default IP/ARP -> aggregation (port 3) for inter-pod traffic
        msg = of.ofp_flow_mod()
        msg.priority = 10
        msg.match.dl_type = 0x0800
        msg.actions.append(of.ofp_action_output(port=3))
        event.connection.send(msg)
        
        msg = of.ofp_flow_mod()
        msg.priority = 10
        msg.match.dl_type = 0x0806
        msg.actions.append(of.ofp_action_output(port=3))
        event.connection.send(msg)
        
        log.info(f"  s{dpid}: edge rules installed (pod {pod}, edge {edge_idx})")
    
    def _install_agg_rules(self, event):
        """Install rules for aggregation switch"""
        dpid = event.dpid
        # Agg switch: s9-s16, pod = (dpid-9)//2
        pod = (dpid - 9) // 2
        
        # Route to local edge switches (ports 1, 2) - explicit host IPs
        for edge_idx in range(2):
            port = edge_idx + 1
            for h in range(2):
                ip = f"10.{pod}.{edge_idx}.{h + 2}"
                
                msg = of.ofp_flow_mod()
                msg.priority = 100
                msg.match.dl_type = 0x0800
                msg.match.nw_dst = IPAddr(ip)
                msg.actions.append(of.ofp_action_output(port=port))
                event.connection.send(msg)
                
                msg = of.ofp_flow_mod()
                msg.priority = 100
                msg.match.dl_type = 0x0806
                msg.match.nw_dst = IPAddr(ip)
                msg.actions.append(of.ofp_action_output(port=port))
                event.connection.send(msg)
        
        # Default -> core (port 3) for inter-pod
        msg = of.ofp_flow_mod()
        msg.priority = 10
        msg.match.dl_type = 0x0800
        msg.actions.append(of.ofp_action_output(port=3))
        event.connection.send(msg)
        
        msg = of.ofp_flow_mod()
        msg.priority = 10
        msg.match.dl_type = 0x0806
        msg.actions.append(of.ofp_action_output(port=3))
        event.connection.send(msg)
        
        log.info(f"  s{dpid}: agg rules installed (pod {pod})")
    
    def _install_core_rules(self, event):
        """Install rules for core switch"""
        dpid = event.dpid
        
        # Route to each pod (ports 1-4 -> pods 0-3) - explicit host IPs
        for pod in range(4):
            port = pod + 1
            for edge in range(2):
                for h in range(2):
                    ip = f"10.{pod}.{edge}.{h + 2}"
                    
                    msg = of.ofp_flow_mod()
                    msg.priority = 100
                    msg.match.dl_type = 0x0800
                    msg.match.nw_dst = IPAddr(ip)
                    msg.actions.append(of.ofp_action_output(port=port))
                    event.connection.send(msg)
                    
                    msg = of.ofp_flow_mod()
                    msg.priority = 100
                    msg.match.dl_type = 0x0806
                    msg.match.nw_dst = IPAddr(ip)
                    msg.actions.append(of.ofp_action_output(port=port))
                    event.connection.send(msg)
        
        log.info(f"  s{dpid}: core rules installed")
    
    def _handle_PacketIn(self, event):
        """Handle packets sent to controller (should be rare with proactive rules)"""
        packet = event.parsed
        if not packet:
            return
        
        # Learn ARP mappings
        if packet.type == ethernet.ARP_TYPE:
            arp_pkt = packet.payload
            self.arp_table[str(arp_pkt.protosrc)] = packet.src
            log.debug(f"Learned ARP: {arp_pkt.protosrc} -> {packet.src}")
        
        # Don't flood - just drop unknown packets
        # With proactive rules, most traffic should be handled
        log.debug(f"PacketIn on s{event.dpid}: {packet}")


def launch():
    """Start the controller"""
    core.registerNew(FatTreeController)
    log.info("FatTree Controller launched (proactive routing, no flooding)")


# Standalone usage instructions
if __name__ == '__main__':
    print("""
FatTree Controller for POX

Installation:
1. Copy this file to ~/pox/pox/forwarding/fattree_controller.py

2. Run POX with this controller:
   cd ~/pox
   ./pox.py forwarding.fattree_controller

Alternative: Use built-in POX modules:
   ./pox.py forwarding.l2_learning openflow.spanning_tree

Then start Mininet in dynamic mode:
   sudo python3 src/topology/fattree.py --mode dynamic
""")
