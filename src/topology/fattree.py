#!/usr/bin/env python3
"""
FatTree Topology Implementation for SDN Research
Supports both static flow rules and dynamic controller modes

Topology: k=4 FatTree
- 4 Core switches (c1-c4 / s17-s20)
- 8 Aggregation switches (a1-a8 / s9-s16)
- 8 Edge switches (e1-e8 / s1-s8)
- 16 Hosts (h1-h16)

Usage:
    sudo python3 fattree.py --mode static    # No controller, uses static flow rules
    sudo python3 fattree.py --mode dynamic   # Uses POX/Ryu controller
    sudo python3 fattree.py --mode dynamic --controller 127.0.0.1:6653
"""

import argparse
import sys
import os
import time
import subprocess
from mininet.net import Mininet
from mininet.node import Controller, RemoteController, OVSKernelSwitch, Host
from mininet.cli import CLI
from mininet.log import setLogLevel, info, error
from mininet.link import TCLink, Link


# FatTree Configuration
K = 4  # k-ary FatTree
NUM_PODS = K
NUM_CORE = (K // 2) ** 2
NUM_AGG_PER_POD = K // 2
NUM_EDGE_PER_POD = K // 2
NUM_HOSTS_PER_EDGE = K // 2

# Derived counts
TOTAL_CORE = NUM_CORE  # 4
TOTAL_AGG = NUM_PODS * NUM_AGG_PER_POD  # 8
TOTAL_EDGE = NUM_PODS * NUM_EDGE_PER_POD  # 8
TOTAL_SWITCHES = TOTAL_CORE + TOTAL_AGG + TOTAL_EDGE  # 20
TOTAL_HOSTS = NUM_PODS * NUM_EDGE_PER_POD * NUM_HOSTS_PER_EDGE  # 16


class FatTreeTopology:
    """FatTree Data Center Network Topology"""
    
    def __init__(self, mode='static', controller_ip='127.0.0.1', controller_port=6653,
                 link_bw=100, link_delay='1ms', use_tc=True):
        self.mode = mode
        self.controller_ip = controller_ip
        self.controller_port = controller_port
        self.link_bw = link_bw  # Mbps
        self.link_delay = link_delay
        self.use_tc = use_tc  # Enable/disable traffic control (bandwidth limiting)
        
        self.net = None
        self.hosts = {}
        self.edge_switches = {}
        self.agg_switches = {}
        self.core_switches = {}
        
    def create_network(self):
        """Create the Mininet network"""
        info('*** Creating FatTree Topology (k=4)\n')
        info(f'*** Mode: {self.mode.upper()}\n')
        
        self.net = Mininet(
            topo=None,
            build=False,
            ipBase='10.0.0.0/8',
            link=TCLink if self.use_tc else Link
        )
        
        # Add controller based on mode
        if self.mode == 'dynamic':
            info(f'*** Adding Remote Controller at {self.controller_ip}:{self.controller_port}\n')
            self.net.addController(
                'c0',
                controller=RemoteController,
                ip=self.controller_ip,
                port=self.controller_port
            )
        else:
            info('*** Static mode: No controller (flow rules will be installed manually)\n')
            # No controller needed for static mode - switches use failMode='standalone'
        
        self._create_switches()
        self._create_hosts()
        self._create_links()
        
        return self.net
    
    def _create_switches(self):
        """Create all switches in the FatTree"""
        info('*** Adding switches\n')
        
        # Switch options for static mode:
        # Use 'secure' failMode - drops all traffic by default (no NORMAL rule)
        # This prevents broadcast storms in loop topologies during startup
        sw_opts = {'failMode': 'secure'} if self.mode == 'static' else {}
        
        # Edge switches: s1-s8 (2 per pod)
        for pod in range(NUM_PODS):
            for sw in range(NUM_EDGE_PER_POD):
                sw_id = pod * NUM_EDGE_PER_POD + sw + 1
                switch = self.net.addSwitch(f's{sw_id}', cls=OVSKernelSwitch, **sw_opts)
                self.edge_switches[sw_id] = switch
                info(f'    Edge switch s{sw_id} (Pod {pod})\n')
        
        # Aggregation switches: s9-s16 (2 per pod)
        for pod in range(NUM_PODS):
            for sw in range(NUM_AGG_PER_POD):
                sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + sw + 1
                switch = self.net.addSwitch(f's{sw_id}', cls=OVSKernelSwitch, **sw_opts)
                self.agg_switches[sw_id] = switch
                info(f'    Aggregation switch s{sw_id} (Pod {pod})\n')
        
        # Core switches: s17-s20
        for sw in range(NUM_CORE):
            sw_id = TOTAL_EDGE + TOTAL_AGG + sw + 1
            switch = self.net.addSwitch(f's{sw_id}', cls=OVSKernelSwitch, **sw_opts)
            self.core_switches[sw_id] = switch
            info(f'    Core switch s{sw_id}\n')
    
    def _create_hosts(self):
        """Create hosts with proper IP addressing (10.pod.switch.host)"""
        info('*** Adding hosts\n')
        
        host_id = 1
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                for host in range(NUM_HOSTS_PER_EDGE):
                    # IP: 10.pod.edge.host+2 (host IDs start from 2)
                    ip = f'10.{pod}.{edge}.{host + 2}'
                    h = self.net.addHost(
                        f'h{host_id}',
                        cls=Host,
                        ip=ip,
                        defaultRoute=None
                    )
                    self.hosts[host_id] = h
                    info(f'    Host h{host_id}: {ip} (Pod {pod}, Edge {edge})\n')
                    host_id += 1
    
    def _create_links(self):
        """Create all links in the FatTree"""
        info('*** Adding links\n')
        
        # Only apply TC options if use_tc is enabled
        link_opts = {'bw': self.link_bw, 'delay': self.link_delay} if self.use_tc else {}
        
        # Host to Edge links
        host_id = 1
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                edge_sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                for host in range(NUM_HOSTS_PER_EDGE):
                    self.net.addLink(
                        self.edge_switches[edge_sw_id],
                        self.hosts[host_id],
                        **link_opts
                    )
                    info(f'    s{edge_sw_id} <-> h{host_id}\n')
                    host_id += 1
        
        # Edge to Aggregation links
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                edge_sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                for agg in range(NUM_AGG_PER_POD):
                    agg_sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                    self.net.addLink(
                        self.edge_switches[edge_sw_id],
                        self.agg_switches[agg_sw_id],
                        **link_opts
                    )
                    info(f'    s{edge_sw_id} <-> s{agg_sw_id}\n')
        
        # Aggregation to Core links
        for pod in range(NUM_PODS):
            for agg in range(NUM_AGG_PER_POD):
                agg_sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                # Each aggregation switch connects to k/2 core switches
                for core in range(NUM_CORE // NUM_AGG_PER_POD):
                    core_sw_id = TOTAL_EDGE + TOTAL_AGG + agg * (NUM_CORE // NUM_AGG_PER_POD) + core + 1
                    self.net.addLink(
                        self.agg_switches[agg_sw_id],
                        self.core_switches[core_sw_id],
                        **link_opts
                    )
                    info(f'    s{agg_sw_id} <-> s{core_sw_id}\n')
    
    def install_static_flows(self):
        """Install static flow rules for all switches"""
        if self.mode != 'static':
            return
        
        info('*** Installing static flow rules\n')
        time.sleep(2)  # Wait for switches to be ready
        
        # Install ARP flooding rules
        self._install_arp_rules()
        
        # Install IP forwarding rules
        self._install_ip_rules()
        
        info('*** Static flow rules installed\n')
    
    def _install_arp_rules(self):
        """Install ARP rules - flood only within edge switch to local hosts, not upward.
        
        KEY INSIGHT: FatTree has loops. Using NORMAL or flooding ARP upward
        causes broadcast storms. Instead, we:
        1. Edge switches: flood ARP only to LOCAL HOSTS (ports 1-2), not to aggregation
        2. Aggregation/Core: forward ARP based on destination subnet (like IP)
        """
        info('*** Installing ARP rules (loop-safe)\n')
        
        # Edge switches: handle ARP carefully to avoid loops
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                local_subnet = f'10.{pod}.{edge}.'
                
                # ARP from host port 1 -> to local host on port 2, OR uplink if non-local
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=1,arp_tpa={local_subnet}2,actions=output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=1,arp_tpa={local_subnet}3,actions=output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=1,actions=output:3'.split(), check=False)  # non-local -> uplink
                
                # ARP from host port 2 -> to local host on port 1, OR uplink if non-local
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=2,arp_tpa={local_subnet}2,actions=output:1'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=2,arp_tpa={local_subnet}3,actions=output:1'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=2,actions=output:3'.split(), check=False)  # non-local -> uplink
                
                # ARP from aggregation (ports 3,4) -> to both local hosts
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=3,actions=output:1,output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=4,actions=output:1,output:2'.split(), check=False)
        
        # Aggregation switches: forward ARP based on destination pod
        # Ports: 1,2 = edge switches, 3,4 = core switches
        for pod in range(NUM_PODS):
            for agg in range(NUM_AGG_PER_POD):
                sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                pod_prefix = f'10.{pod}.'
                
                # ARP from edge for LOCAL pod -> forward to other edge
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=1,arp_tpa={pod_prefix}0.0/16,actions=output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=110,arp,in_port=2,arp_tpa={pod_prefix}0.0/16,actions=output:1'.split(), check=False)
                # ARP from edge for NON-LOCAL pod -> forward to core
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=1,actions=output:3'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=2,actions=output:3'.split(), check=False)
                # ARP from core -> forward to both edge switches
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=3,actions=output:1,output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,in_port=4,actions=output:1,output:2'.split(), check=False)
        
        # Core switches: route ARP to destination pod (not flood!)
        # Port N connects to pod N-1's aggregation switch
        for sw_id in self.core_switches:
            for pod in range(NUM_PODS):
                port = pod + 1
                pod_prefix = f'10.{pod}.'
                subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=100,arp,arp_tpa={pod_prefix}0.0/16,actions=output:{port}'.split(), check=False)
    
    def _install_ip_rules(self):
        """Install IP forwarding rules based on FatTree routing"""
        info('*** Installing IP forwarding rules\n')
        
        # Edge switches: route to hosts and uplink to aggregation
        host_id = 1
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                edge_sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                
                # Rules for local hosts (ports 1-2)
                for host in range(NUM_HOSTS_PER_EDGE):
                    ip = f'10.{pod}.{edge}.{host + 2}'
                    port = host + 1
                    cmd = f'ovs-ofctl add-flow s{edge_sw_id} priority=100,ip,nw_dst={ip},actions=output:{port}'
                    subprocess.run(cmd.split(), check=False)
                    host_id += 1
                
                # Rules for same-pod traffic (via aggregation)
                agg_port = NUM_HOSTS_PER_EDGE + 1  # Port 3
                cmd = f'ovs-ofctl add-flow s{edge_sw_id} priority=50,ip,nw_dst=10.{pod}.0.0/16,actions=output:{agg_port}'
                subprocess.run(cmd.split(), check=False)
                
                # Default: send to aggregation for inter-pod traffic
                cmd = f'ovs-ofctl add-flow s{edge_sw_id} priority=10,ip,actions=output:{agg_port}'
                subprocess.run(cmd.split(), check=False)
        
        # Aggregation switches: route to edge or core
        for pod in range(NUM_PODS):
            for agg in range(NUM_AGG_PER_POD):
                agg_sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                
                # Rules for local pod (down to edge switches)
                for edge in range(NUM_EDGE_PER_POD):
                    edge_port = edge + 1
                    subnet = f'10.{pod}.{edge}.0/24'
                    cmd = f'ovs-ofctl add-flow s{agg_sw_id} priority=100,ip,nw_dst={subnet},actions=output:{edge_port}'
                    subprocess.run(cmd.split(), check=False)
                
                # Default: send to core for inter-pod traffic
                core_port = NUM_EDGE_PER_POD + 1  # Port 3
                cmd = f'ovs-ofctl add-flow s{agg_sw_id} priority=10,ip,actions=output:{core_port}'
                subprocess.run(cmd.split(), check=False)
        
        # Core switches: route to destination pod
        for core in range(NUM_CORE):
            core_sw_id = TOTAL_EDGE + TOTAL_AGG + core + 1
            
            # Route to each pod
            for pod in range(NUM_PODS):
                port = pod + 1
                subnet = f'10.{pod}.0.0/16'
                cmd = f'ovs-ofctl add-flow s{core_sw_id} priority=100,ip,nw_dst={subnet},actions=output:{port}'
                subprocess.run(cmd.split(), check=False)
        
        # Add drop rule for unmatched traffic on all switches (prevents accidental flooding)
        info('*** Installing drop rules for unmatched traffic\n')
        all_switches = list(self.edge_switches.keys()) + list(self.agg_switches.keys()) + list(self.core_switches.keys())
        for sw_id in all_switches:
            subprocess.run(f'ovs-ofctl add-flow s{sw_id} priority=0,actions=drop'.split(), check=False)
    
    def start(self):
        """Build and start the network using Mininet's efficient batch startup"""
        info('*** Starting network\n')
        
        # Use Mininet's built-in start() which handles batch switch startup efficiently
        self.net.start()
        
        # For static mode, install flow rules after network is up
        if self.mode == 'static':
            self.install_static_flows()
        
        info('*** Network started\n')
        return self.net
    
    def test_connectivity(self):
        """Run pingall to verify connectivity"""
        info('*** Testing connectivity with pingall\n')
        self.net.pingAll()
    
    def run_cli(self):
        """Start the Mininet CLI"""
        info('*** Starting CLI\n')
        CLI(self.net)
    
    def stop(self):
        """Stop the network"""
        info('*** Stopping network\n')
        self.net.stop()
    
    def get_topology_info(self):
        """Return topology information as dict (for dashboard API)"""
        nodes = []
        links = []
        
        # Add switches
        for sw_id in self.edge_switches:
            pod = (sw_id - 1) // NUM_EDGE_PER_POD
            nodes.append({
                'id': f's{sw_id}',
                'type': 'edge',
                'pod': pod,
                'label': f'Edge {sw_id}'
            })
        
        for sw_id in self.agg_switches:
            pod = (sw_id - TOTAL_EDGE - 1) // NUM_AGG_PER_POD
            nodes.append({
                'id': f's{sw_id}',
                'type': 'aggregation',
                'pod': pod,
                'label': f'Agg {sw_id}'
            })
        
        for sw_id in self.core_switches:
            nodes.append({
                'id': f's{sw_id}',
                'type': 'core',
                'pod': -1,
                'label': f'Core {sw_id}'
            })
        
        # Add hosts
        host_id = 1
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                for host in range(NUM_HOSTS_PER_EDGE):
                    ip = f'10.{pod}.{edge}.{host + 2}'
                    nodes.append({
                        'id': f'h{host_id}',
                        'type': 'host',
                        'pod': pod,
                        'ip': ip,
                        'label': f'h{host_id}'
                    })
                    
                    # Link to edge switch
                    edge_sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                    links.append({
                        'source': f'h{host_id}',
                        'target': f's{edge_sw_id}'
                    })
                    host_id += 1
        
        # Add switch-to-switch links
        for pod in range(NUM_PODS):
            for edge in range(NUM_EDGE_PER_POD):
                edge_sw_id = pod * NUM_EDGE_PER_POD + edge + 1
                for agg in range(NUM_AGG_PER_POD):
                    agg_sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                    links.append({
                        'source': f's{edge_sw_id}',
                        'target': f's{agg_sw_id}'
                    })
        
        for pod in range(NUM_PODS):
            for agg in range(NUM_AGG_PER_POD):
                agg_sw_id = TOTAL_EDGE + pod * NUM_AGG_PER_POD + agg + 1
                for core in range(NUM_CORE // NUM_AGG_PER_POD):
                    core_sw_id = TOTAL_EDGE + TOTAL_AGG + agg * (NUM_CORE // NUM_AGG_PER_POD) + core + 1
                    links.append({
                        'source': f's{agg_sw_id}',
                        'target': f's{core_sw_id}'
                    })
        
        return {'nodes': nodes, 'links': links}


def main():
    parser = argparse.ArgumentParser(description='FatTree DCN Topology')
    parser.add_argument('--mode', choices=['static', 'dynamic'], default='static',
                        help='Routing mode: static (flow rules) or dynamic (controller)')
    parser.add_argument('--controller', default='127.0.0.1:6653',
                        help='Controller address for dynamic mode (ip:port)')
    parser.add_argument('--bw', type=int, default=100,
                        help='Link bandwidth in Mbps (default: 100)')
    parser.add_argument('--delay', default='1ms',
                        help='Link delay (default: 1ms)')
    parser.add_argument('--no-tc', action='store_true',
                        help='Disable traffic control (avoids kernel warnings)')
    parser.add_argument('--test', action='store_true',
                        help='Run pingall test and exit')
    
    args = parser.parse_args()
    
    # Parse controller address
    controller_ip, controller_port = args.controller.split(':')
    controller_port = int(controller_port)
    
    setLogLevel('info')
    
    # Create and start topology
    # Disable TC by default for static mode to avoid kernel warnings
    use_tc = not args.no_tc and args.mode == 'dynamic'
    
    topo = FatTreeTopology(
        mode=args.mode,
        controller_ip=controller_ip,
        controller_port=controller_port,
        link_bw=args.bw,
        link_delay=args.delay,
        use_tc=use_tc
    )
    
    try:
        topo.create_network()
        topo.start()
        
        if args.test:
            time.sleep(3)  # Wait for network to stabilize
            topo.test_connectivity()
        else:
            topo.run_cli()
    except Exception as e:
        error(f'Error: {e}\n')
        import traceback
        traceback.print_exc()
    finally:
        topo.stop()


if __name__ == '__main__':
    main()
