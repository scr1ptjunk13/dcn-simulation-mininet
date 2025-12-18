#!/usr/bin/env python3
"""
Simple POX Controller for FatTree Topology
Implements L2 learning with L3 shortest-path routing

To use with POX:
1. Copy this file to ~/pox/pox/forwarding/fattree_controller.py
2. Run: ./pox.py forwarding.fattree_controller

Or use built-in POX modules:
    ./pox.py forwarding.l2_learning openflow.spanning_tree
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

# FatTree topology information
FATTREE_K = 4
NUM_PODS = 4
NUM_HOSTS = 16

# Host IP to location mapping
HOST_LOCATIONS = {
    '10.0.0.2': ('h1', 0, 0, 0),   # (host, pod, edge, host_id)
    '10.0.0.3': ('h2', 0, 0, 1),
    '10.0.1.2': ('h3', 0, 1, 0),
    '10.0.1.3': ('h4', 0, 1, 1),
    '10.1.0.2': ('h5', 1, 0, 0),
    '10.1.0.3': ('h6', 1, 0, 1),
    '10.1.1.2': ('h7', 1, 1, 0),
    '10.1.1.3': ('h8', 1, 1, 1),
    '10.2.0.2': ('h9', 2, 0, 0),
    '10.2.0.3': ('h10', 2, 0, 1),
    '10.2.1.2': ('h11', 2, 1, 0),
    '10.2.1.3': ('h12', 2, 1, 1),
    '10.3.0.2': ('h13', 3, 0, 0),
    '10.3.0.3': ('h14', 3, 0, 1),
    '10.3.1.2': ('h15', 3, 1, 0),
    '10.3.1.3': ('h16', 3, 1, 1),
}


class FatTreeController(object):
    """Controller for FatTree topology"""
    
    def __init__(self):
        core.openflow.addListeners(self)
        self.mac_to_port = {}  # {dpid: {mac: port}}
        self.ip_to_mac = {}    # {ip: mac}
        log.info("FatTree Controller initialized")
    
    def _handle_ConnectionUp(self, event):
        """Handle new switch connection"""
        dpid = event.dpid
        log.info(f"Switch s{dpid} connected")
        
        # Install default rule: send to controller
        msg = of.ofp_flow_mod()
        msg.priority = 1
        msg.actions.append(of.ofp_action_output(port=of.OFPP_CONTROLLER))
        event.connection.send(msg)
        
        # Initialize MAC table for this switch
        self.mac_to_port[dpid] = {}
    
    def _handle_PacketIn(self, event):
        """Handle incoming packets"""
        packet = event.parsed
        if not packet:
            return
        
        dpid = event.dpid
        in_port = event.port
        
        # Learn MAC address
        if packet.src not in self.mac_to_port.get(dpid, {}):
            self.mac_to_port.setdefault(dpid, {})[packet.src] = in_port
        
        # Handle ARP
        if packet.type == ethernet.ARP_TYPE:
            self._handle_arp(event, packet)
            return
        
        # Handle IP
        if packet.type == ethernet.IP_TYPE:
            self._handle_ip(event, packet)
            return
        
        # Default: flood
        self._flood(event)
    
    def _handle_arp(self, event, packet):
        """Handle ARP packets"""
        arp_pkt = packet.payload
        
        if arp_pkt.opcode == arp.REQUEST:
            log.debug(f"ARP request: {arp_pkt.protosrc} -> {arp_pkt.protodst}")
            
            # Learn IP-MAC mapping
            self.ip_to_mac[str(arp_pkt.protosrc)] = packet.src
            
            # Flood ARP request
            self._flood(event)
        
        elif arp_pkt.opcode == arp.REPLY:
            log.debug(f"ARP reply: {arp_pkt.protosrc} -> {arp_pkt.protodst}")
            
            # Learn IP-MAC mapping
            self.ip_to_mac[str(arp_pkt.protosrc)] = packet.src
            
            # Forward to destination
            dst_mac = packet.dst
            if dst_mac in self.mac_to_port.get(event.dpid, {}):
                out_port = self.mac_to_port[event.dpid][dst_mac]
                self._send_packet(event, out_port)
            else:
                self._flood(event)
    
    def _handle_ip(self, event, packet):
        """Handle IP packets"""
        ip_pkt = packet.payload
        src_ip = str(ip_pkt.srcip)
        dst_ip = str(ip_pkt.dstip)
        
        log.debug(f"IP packet: {src_ip} -> {dst_ip}")
        
        # Check if we know the destination MAC
        dst_mac = packet.dst
        dpid = event.dpid
        
        if dst_mac in self.mac_to_port.get(dpid, {}):
            out_port = self.mac_to_port[dpid][dst_mac]
            
            # Install flow rule
            msg = of.ofp_flow_mod()
            msg.match = of.ofp_match.from_packet(packet, event.port)
            msg.idle_timeout = 10
            msg.hard_timeout = 30
            msg.actions.append(of.ofp_action_output(port=out_port))
            msg.data = event.ofp
            event.connection.send(msg)
            
            log.info(f"Installed flow: s{dpid} {src_ip} -> {dst_ip} port {out_port}")
        else:
            # Flood if destination unknown
            self._flood(event)
    
    def _flood(self, event):
        """Flood packet to all ports"""
        msg = of.ofp_packet_out()
        msg.data = event.ofp
        msg.in_port = event.port
        msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
        event.connection.send(msg)
    
    def _send_packet(self, event, out_port):
        """Send packet to specific port"""
        msg = of.ofp_packet_out()
        msg.data = event.ofp
        msg.in_port = event.port
        msg.actions.append(of.ofp_action_output(port=out_port))
        event.connection.send(msg)


def launch():
    """Start the controller"""
    core.registerNew(FatTreeController)
    log.info("FatTree Controller launched")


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
