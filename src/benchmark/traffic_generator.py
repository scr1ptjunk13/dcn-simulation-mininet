#!/usr/bin/env python3
"""
Traffic Generator for FatTree Benchmarking
Generates different traffic patterns for performance testing

Patterns:
1. Random: Each host sends to a random destination
2. Incast: Multiple hosts send to one destination (8:1)
3. All-to-All: Every host sends to every other host
"""

import random
import time
import subprocess
import json
from datetime import datetime
from typing import List, Dict, Tuple


class TrafficGenerator:
    """Generate traffic patterns for benchmarking"""
    
    def __init__(self, net, num_hosts=16):
        self.net = net
        self.num_hosts = num_hosts
        self.results = []
    
    def get_host(self, host_id: int):
        """Get host object from network"""
        return self.net.get(f'h{host_id}')
    
    def run_iperf_server(self, host_id: int, port: int = 5201) -> subprocess.Popen:
        """Start iperf3 server on a host"""
        host = self.get_host(host_id)
        # Kill any existing iperf on this host
        host.cmd('pkill -9 iperf3')
        time.sleep(0.5)
        # Start server in background
        cmd = f'iperf3 -s -p {port} -D'
        host.cmd(cmd)
        return None
    
    def run_iperf_client(self, src_id: int, dst_id: int, duration: int = 10,
                         port: int = 5201) -> Dict:
        """Run iperf3 client and return results"""
        src = self.get_host(src_id)
        dst = self.get_host(dst_id)
        dst_ip = dst.IP()
        
        # Run iperf3 with JSON output
        cmd = f'iperf3 -c {dst_ip} -p {port} -t {duration} -J'
        output = src.cmd(cmd)
        
        try:
            result = json.loads(output)
            return {
                'src': f'h{src_id}',
                'dst': f'h{dst_id}',
                'throughput_mbps': result['end']['sum_received']['bits_per_second'] / 1e6,
                'retransmits': result['end']['sum_sent'].get('retransmits', 0),
                'duration': duration
            }
        except (json.JSONDecodeError, KeyError) as e:
            return {
                'src': f'h{src_id}',
                'dst': f'h{dst_id}',
                'throughput_mbps': 0,
                'retransmits': 0,
                'error': str(e),
                'duration': duration
            }
    
    def run_ping(self, src_id: int, dst_id: int, count: int = 10) -> Dict:
        """Run ping and return latency statistics"""
        src = self.get_host(src_id)
        dst = self.get_host(dst_id)
        dst_ip = dst.IP()
        
        cmd = f'ping -c {count} {dst_ip}'
        output = src.cmd(cmd)
        
        # Parse ping output
        result = {
            'src': f'h{src_id}',
            'dst': f'h{dst_id}',
            'count': count,
            'min_ms': 0,
            'avg_ms': 0,
            'max_ms': 0,
            'stddev_ms': 0,
            'packet_loss': 100
        }
        
        for line in output.split('\n'):
            if 'packet loss' in line:
                # Extract packet loss percentage
                parts = line.split(',')
                for part in parts:
                    if 'packet loss' in part:
                        loss = part.strip().split('%')[0].split()[-1]
                        result['packet_loss'] = float(loss)
            elif 'rtt min/avg/max' in line or 'min/avg/max' in line:
                # Extract RTT stats: rtt min/avg/max/mdev = 0.123/0.456/0.789/0.012 ms
                parts = line.split('=')[-1].strip().split('/')
                if len(parts) >= 4:
                    result['min_ms'] = float(parts[0])
                    result['avg_ms'] = float(parts[1])
                    result['max_ms'] = float(parts[2])
                    result['stddev_ms'] = float(parts[3].split()[0])
        
        return result
    
    def pattern_random(self, duration: int = 30, num_flows: int = 16) -> List[Dict]:
        """Random traffic pattern: each host sends to a random destination"""
        print(f"[*] Running RANDOM traffic pattern ({num_flows} flows, {duration}s)")
        
        results = []
        servers = set()
        flow_pairs = []
        
        # Generate random src-dst pairs
        for i in range(1, num_flows + 1):
            dst = random.choice([j for j in range(1, self.num_hosts + 1) if j != i])
            flow_pairs.append((i, dst))
            servers.add(dst)
        
        # Start servers
        print("  Starting iperf servers...")
        for dst in servers:
            self.run_iperf_server(dst, port=5201)
        time.sleep(2)
        
        # Run clients in parallel (using background processes)
        print("  Running iperf clients...")
        for src, dst in flow_pairs:
            result = self.run_iperf_client(src, dst, duration=duration)
            results.append(result)
            print(f"    h{src} -> h{dst}: {result.get('throughput_mbps', 0):.2f} Mbps")
        
        # Cleanup servers
        for dst in servers:
            self.get_host(dst).cmd('pkill -9 iperf3')
        
        return results
    
    def pattern_incast(self, duration: int = 30, num_senders: int = 8,
                       target_host: int = 1) -> List[Dict]:
        """Incast traffic pattern: multiple hosts send to one destination"""
        print(f"[*] Running INCAST traffic pattern ({num_senders}:1 to h{target_host}, {duration}s)")
        
        results = []
        
        # Start server on target
        print(f"  Starting iperf server on h{target_host}...")
        self.run_iperf_server(target_host, port=5201)
        time.sleep(2)
        
        # Select senders (excluding target)
        senders = [i for i in range(1, self.num_hosts + 1) if i != target_host][:num_senders]
        
        # Run clients
        print("  Running iperf clients...")
        for src in senders:
            result = self.run_iperf_client(src, target_host, duration=duration)
            results.append(result)
            print(f"    h{src} -> h{target_host}: {result.get('throughput_mbps', 0):.2f} Mbps")
        
        # Cleanup
        self.get_host(target_host).cmd('pkill -9 iperf3')
        
        return results
    
    def pattern_all_to_all(self, duration: int = 60) -> List[Dict]:
        """All-to-all traffic pattern: every host sends to every other host"""
        print(f"[*] Running ALL-TO-ALL traffic pattern ({duration}s)")
        
        results = []
        
        # Start servers on all hosts
        print("  Starting iperf servers on all hosts...")
        for i in range(1, self.num_hosts + 1):
            self.run_iperf_server(i, port=5201)
        time.sleep(2)
        
        # Run sequential tests (all parallel would overload)
        print("  Running latency tests (ping)...")
        for src in range(1, self.num_hosts + 1):
            for dst in range(1, self.num_hosts + 1):
                if src != dst:
                    result = self.run_ping(src, dst, count=5)
                    results.append(result)
        
        # Cleanup
        for i in range(1, self.num_hosts + 1):
            self.get_host(i).cmd('pkill -9 iperf3')
        
        return results
    
    def run_latency_matrix(self, count: int = 5) -> Dict:
        """Generate 16x16 latency matrix"""
        print(f"[*] Generating latency matrix ({self.num_hosts}x{self.num_hosts})")
        
        matrix = [[0.0 for _ in range(self.num_hosts)] for _ in range(self.num_hosts)]
        
        for src in range(1, self.num_hosts + 1):
            for dst in range(1, self.num_hosts + 1):
                if src != dst:
                    result = self.run_ping(src, dst, count=count)
                    matrix[src-1][dst-1] = result['avg_ms']
                    print(f"    h{src} -> h{dst}: {result['avg_ms']:.2f} ms")
        
        return {
            'matrix': matrix,
            'hosts': [f'h{i}' for i in range(1, self.num_hosts + 1)]
        }


def run_benchmark(net, pattern: str = 'random', duration: int = 30) -> Dict:
    """Run a benchmark with the specified pattern"""
    generator = TrafficGenerator(net)
    
    start_time = datetime.now()
    
    if pattern == 'random':
        results = generator.pattern_random(duration=duration)
    elif pattern == 'incast':
        results = generator.pattern_incast(duration=duration)
    elif pattern == 'all-to-all':
        results = generator.pattern_all_to_all(duration=duration)
    elif pattern == 'latency-matrix':
        results = generator.run_latency_matrix()
    else:
        raise ValueError(f"Unknown pattern: {pattern}")
    
    end_time = datetime.now()
    
    return {
        'pattern': pattern,
        'duration': duration,
        'start_time': start_time.isoformat(),
        'end_time': end_time.isoformat(),
        'results': results
    }


if __name__ == '__main__':
    print("Traffic generator module. Import and use with Mininet network object.")
