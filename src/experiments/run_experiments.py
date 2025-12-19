#!/usr/bin/env python3
"""
Automated Experiment Runner for Static vs Dynamic SDN Comparison
Runs multiple iterations of each traffic pattern in both modes

Usage:
    sudo python3 run_experiments.py --iterations 10 --output results/
"""

import argparse
import json
import os
import sys
import time
import subprocess
import csv
from datetime import datetime
from typing import Dict, List

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mininet.net import Mininet
from mininet.node import Controller, RemoteController, OVSKernelSwitch, Host
from mininet.cli import CLI
from mininet.log import setLogLevel, info
# TCLink removed to avoid HTB quantum warnings
from mininet.clean import cleanup


class ExperimentRunner:
    """Run automated experiments for research paper"""
    
    def __init__(self, output_dir: str = 'results', iterations: int = 10):
        self.output_dir = output_dir
        self.iterations = iterations
        self.results = []
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
    def create_topology(self, mode: str = 'static') -> Mininet:
        """Create FatTree topology (without TC to avoid kernel warnings)"""
        net = Mininet(
            topo=None,
            build=False,
            ipBase='10.0.0.0/8'
            # Not using TCLink to avoid HTB quantum warnings
        )
        
        # Add controller only for dynamic mode
        # Static mode doesn't need a controller - flows are installed via ovs-ofctl
        if mode == 'dynamic':
            net.addController('c0', controller=RemoteController,
                            ip='127.0.0.1', port=6653)
        # No controller for static mode - avoids port conflicts
        
        # Add switches (20 total: 8 edge, 8 agg, 4 core)
        # Use failMode='standalone' for static mode so switches work without controller
        switches = {}
        # Use 'secure' failMode for static - drops all traffic until flows installed
        # This prevents broadcast storms in loop topologies
        switch_opts = {'failMode': 'secure'} if mode == 'static' else {}
        for i in range(1, 21):
            switches[i] = net.addSwitch(f's{i}', cls=OVSKernelSwitch, **switch_opts)
        
        # Add hosts (16 total)
        hosts = {}
        host_ips = [
            '10.0.0.2', '10.0.0.3', '10.0.1.2', '10.0.1.3',
            '10.1.0.2', '10.1.0.3', '10.1.1.2', '10.1.1.3',
            '10.2.0.2', '10.2.0.3', '10.2.1.2', '10.2.1.3',
            '10.3.0.2', '10.3.0.3', '10.3.1.2', '10.3.1.3'
        ]
        for i, ip in enumerate(host_ips, 1):
            hosts[i] = net.addHost(f'h{i}', ip=ip)
        
        # Add links: Host to Edge
        for i in range(8):
            edge_sw = i + 1
            h1 = i * 2 + 1
            h2 = i * 2 + 2
            net.addLink(switches[edge_sw], hosts[h1])
            net.addLink(switches[edge_sw], hosts[h2])
        
        # Edge to Aggregation links
        for pod in range(4):
            for edge in range(2):
                edge_sw = pod * 2 + edge + 1
                for agg in range(2):
                    agg_sw = 8 + pod * 2 + agg + 1
                    net.addLink(switches[edge_sw], switches[agg_sw])
        
        # Aggregation to Core links
        for pod in range(4):
            for agg in range(2):
                agg_sw = 8 + pod * 2 + agg + 1
                for core in range(2):
                    core_sw = 16 + agg * 2 + core + 1
                    net.addLink(switches[agg_sw], switches[core_sw])
        
        return net
    
    def install_static_flows(self):
        """Install static flow rules (loop-safe)"""
        info('*** Installing static flow rules\n')
        
        # Edge switches (s1-s8): handle local hosts and uplink to aggregation
        for pod in range(4):
            for edge in range(2):
                sw_id = pod * 2 + edge + 1
                sw = f's{sw_id}'
                local_subnet = f'10.{pod}.{edge}.'
                
                # ARP: local destinations to local hosts, non-local to uplink
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=110,arp,in_port=1,arp_tpa={local_subnet}0/24,actions=output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=110,arp,in_port=2,arp_tpa={local_subnet}0/24,actions=output:1'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=1,actions=output:3'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=2,actions=output:3'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=3,actions=output:1,output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=4,actions=output:1,output:2'.split(), check=False)
                
                # IP: route to local hosts
                for h in range(2):
                    ip = f'10.{pod}.{edge}.{h + 2}'
                    port = h + 1
                    subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,ip,nw_dst={ip},actions=output:{port}'.split(), check=False)
                # IP: same-pod traffic via aggregation
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=50,ip,nw_dst=10.{pod}.0.0/16,actions=output:3'.split(), check=False)
                # IP: inter-pod traffic via aggregation
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=10,ip,actions=output:3'.split(), check=False)
        
        # Aggregation switches (s9-s16): route to edge or core
        for pod in range(4):
            for agg in range(2):
                sw_id = 8 + pod * 2 + agg + 1
                sw = f's{sw_id}'
                pod_prefix = f'10.{pod}.'
                
                # ARP: local pod to edge, non-local to core
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=110,arp,in_port=1,arp_tpa={pod_prefix}0.0/16,actions=output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=110,arp,in_port=2,arp_tpa={pod_prefix}0.0/16,actions=output:1'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=1,actions=output:3'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=2,actions=output:3'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=3,actions=output:1,output:2'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,in_port=4,actions=output:1,output:2'.split(), check=False)
                
                # IP: route to edge switches for local pod
                for edge in range(2):
                    subnet = f'10.{pod}.{edge}.0/24'
                    subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,ip,nw_dst={subnet},actions=output:{edge+1}'.split(), check=False)
                # IP: inter-pod traffic to core
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=10,ip,actions=output:3'.split(), check=False)
        
        # Core switches (s17-s20): route to destination pod
        for core in range(4):
            sw_id = 16 + core + 1
            sw = f's{sw_id}'
            
            # ARP and IP: route to destination pod
            for pod in range(4):
                port = pod + 1
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,arp,arp_tpa=10.{pod}.0.0/16,actions=output:{port}'.split(), check=False)
                subprocess.run(f'ovs-ofctl add-flow {sw} priority=100,ip,nw_dst=10.{pod}.0.0/16,actions=output:{port}'.split(), check=False)
        
        # Drop rule for unmatched traffic on all switches
        for i in range(1, 21):
            subprocess.run(f'ovs-ofctl add-flow s{i} priority=0,actions=drop'.split(), check=False)
    
    def measure_cpu(self, duration: int = 5) -> float:
        """Measure CPU usage (with fallback if mpstat not available)"""
        try:
            # Try mpstat first
            result = subprocess.run(
                ['mpstat', '1', str(duration)],
                capture_output=True, text=True
            )
            # Parse mpstat output for average idle
            lines = result.stdout.strip().split('\n')
            for line in reversed(lines):
                if 'Average' in line:
                    parts = line.split()
                    idle = float(parts[-1])
                    return 100 - idle
        except FileNotFoundError:
            # Fallback: read /proc/stat
            try:
                import time
                def get_cpu():
                    with open('/proc/stat') as f:
                        line = f.readline()
                    parts = line.split()
                    idle = int(parts[4])
                    total = sum(int(p) for p in parts[1:])
                    return idle, total
                
                idle1, total1 = get_cpu()
                time.sleep(duration)
                idle2, total2 = get_cpu()
                
                idle_delta = idle2 - idle1
                total_delta = total2 - total1
                if total_delta > 0:
                    return 100 * (1 - idle_delta / total_delta)
            except:
                pass
        return 0.0
    
    def run_ping_test(self, net, src: int, dst: int, count: int = 10) -> Dict:
        """Run ping test between two hosts"""
        h_src = net.get(f'h{src}')
        h_dst = net.get(f'h{dst}')
        
        output = h_src.cmd(f'ping -c {count} {h_dst.IP()}')
        
        result = {
            'src': src, 'dst': dst, 'count': count,
            'min_ms': 0, 'avg_ms': 0, 'max_ms': 0, 'loss': 100
        }
        
        for line in output.split('\n'):
            if 'packet loss' in line:
                loss = float(line.split('%')[0].split()[-1])
                result['loss'] = loss
            elif 'rtt min/avg/max' in line or 'min/avg/max' in line:
                parts = line.split('=')[-1].strip().split('/')
                if len(parts) >= 3:
                    result['min_ms'] = float(parts[0])
                    result['avg_ms'] = float(parts[1])
                    result['max_ms'] = float(parts[2].split()[0])
        
        return result
    
    def run_iperf_test(self, net, src: int, dst: int, duration: int = 10) -> Dict:
        """Run iperf3 test between two hosts"""
        h_src = net.get(f'h{src}')
        h_dst = net.get(f'h{dst}')
        
        # Start server
        h_dst.cmd('pkill -9 iperf3')
        time.sleep(0.5)
        h_dst.cmd('iperf3 -s -D')
        time.sleep(1)
        
        # Run client
        output = h_src.cmd(f'iperf3 -c {h_dst.IP()} -t {duration} -J')
        
        # Stop server
        h_dst.cmd('pkill -9 iperf3')
        
        result = {
            'src': src, 'dst': dst, 'duration': duration,
            'throughput_mbps': 0, 'retransmits': 0
        }
        
        try:
            data = json.loads(output)
            result['throughput_mbps'] = data['end']['sum_received']['bits_per_second'] / 1e6
            result['retransmits'] = data['end']['sum_sent'].get('retransmits', 0)
        except (json.JSONDecodeError, KeyError):
            pass
        
        return result
    
    def run_single_experiment(self, mode: str, pattern: str, iteration: int) -> Dict:
        """Run a single experiment iteration"""
        info(f'\n*** Running {mode.upper()} mode, {pattern} pattern, iteration {iteration}\n')
        
        result = {
            'mode': mode,
            'pattern': pattern,
            'iteration': iteration,
            'timestamp': datetime.now().isoformat(),
            'tests': []
        }
        
        # Create and start network
        cleanup()
        net = self.create_topology(mode)
        net.build()
        net.start()
        
        if mode == 'static':
            time.sleep(2)
            self.install_static_flows()
        
        time.sleep(3)  # Wait for network to stabilize
        
        # Measure initial CPU
        result['cpu_before'] = self.measure_cpu(2)
        
        # Run tests based on pattern
        if pattern == 'random':
            # Random host-to-host tests
            import random
            for i in range(1, 17):
                dst = random.choice([j for j in range(1, 17) if j != i])
                test = self.run_ping_test(net, i, dst, count=5)
                result['tests'].append(test)
        
        elif pattern == 'incast':
            # 8 hosts to 1 host
            for src in range(2, 10):
                test = self.run_iperf_test(net, src, 1, duration=5)
                result['tests'].append(test)
        
        elif pattern == 'all-to-all':
            # Latency matrix (subset for speed)
            for src in [1, 5, 9, 13]:  # One per pod
                for dst in [4, 8, 12, 16]:  # One per pod
                    if src != dst:
                        test = self.run_ping_test(net, src, dst, count=3)
                        result['tests'].append(test)
        
        # Measure CPU during traffic
        result['cpu_during'] = self.measure_cpu(2)
        
        # Calculate summary statistics
        if result['tests']:
            latencies = [t.get('avg_ms', 0) for t in result['tests'] if 'avg_ms' in t]
            throughputs = [t.get('throughput_mbps', 0) for t in result['tests'] if 'throughput_mbps' in t]
            losses = [t.get('loss', 0) for t in result['tests'] if 'loss' in t]
            
            if latencies:
                result['avg_latency'] = sum(latencies) / len(latencies)
                result['min_latency'] = min(latencies)
                result['max_latency'] = max(latencies)
            
            if throughputs:
                result['avg_throughput'] = sum(throughputs) / len(throughputs)
                result['total_throughput'] = sum(throughputs)
            
            if losses:
                result['avg_loss'] = sum(losses) / len(losses)
        
        # Stop network
        net.stop()
        cleanup()
        
        return result
    
    def run_all_experiments(self, mode_filter='both', pattern_filter='all'):
        """Run all experiments"""
        if mode_filter == 'both':
            modes = ['static', 'dynamic']
        else:
            modes = [mode_filter]
        
        if pattern_filter == 'all':
            patterns = ['random', 'incast', 'all-to-all']
        else:
            patterns = [pattern_filter]
        
        total = len(modes) * len(patterns) * self.iterations
        current = 0
        
        info(f'*** Starting {total} experiments\n')
        
        for mode in modes:
            for pattern in patterns:
                for i in range(1, self.iterations + 1):
                    current += 1
                    info(f'\n{"="*60}\n')
                    info(f'*** Experiment {current}/{total}\n')
                    info(f'{"="*60}\n')
                    
                    try:
                        result = self.run_single_experiment(mode, pattern, i)
                        self.results.append(result)
                        
                        # Save intermediate results
                        self.save_results()
                    except Exception as e:
                        info(f'*** Error: {e}\n')
                        import traceback
                        traceback.print_exc()
        
        info('\n*** All experiments completed!\n')
    
    def save_results(self):
        """Save results to files"""
        # Save as JSON
        json_path = os.path.join(self.output_dir, 'results.json')
        with open(json_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        # Save summary as CSV
        csv_path = os.path.join(self.output_dir, 'summary.csv')
        with open(csv_path, 'w', newline='') as f:
            fieldnames = [
                'mode', 'pattern', 'iteration',
                'avg_latency', 'min_latency', 'max_latency',
                'avg_throughput', 'total_throughput',
                'avg_loss', 'cpu_before', 'cpu_during'
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for r in self.results:
                row = {k: r.get(k, '') for k in fieldnames}
                writer.writerow(row)
        
        info(f'*** Results saved to {self.output_dir}/\n')
    
    def generate_report(self):
        """Generate summary report"""
        report_path = os.path.join(self.output_dir, 'report.md')
        
        with open(report_path, 'w') as f:
            f.write('# Experiment Results Report\n\n')
            f.write(f'Generated: {datetime.now().isoformat()}\n\n')
            f.write(f'Total experiments: {len(self.results)}\n\n')
            
            # Group by mode and pattern
            for mode in ['static', 'dynamic']:
                f.write(f'## {mode.upper()} Mode\n\n')
                
                for pattern in ['random', 'incast', 'all-to-all']:
                    results = [r for r in self.results 
                              if r['mode'] == mode and r['pattern'] == pattern]
                    
                    if not results:
                        continue
                    
                    f.write(f'### {pattern.title()} Pattern\n\n')
                    
                    latencies = [r.get('avg_latency', 0) for r in results if r.get('avg_latency')]
                    throughputs = [r.get('avg_throughput', 0) for r in results if r.get('avg_throughput')]
                    losses = [r.get('avg_loss', 0) for r in results if r.get('avg_loss') is not None]
                    cpus = [r.get('cpu_during', 0) for r in results if r.get('cpu_during')]
                    
                    if latencies:
                        avg = sum(latencies) / len(latencies)
                        f.write(f'- **Average Latency:** {avg:.3f} ms\n')
                    
                    if throughputs:
                        avg = sum(throughputs) / len(throughputs)
                        f.write(f'- **Average Throughput:** {avg:.2f} Mbps\n')
                    
                    if losses:
                        avg = sum(losses) / len(losses)
                        f.write(f'- **Average Packet Loss:** {avg:.2f}%\n')
                    
                    if cpus:
                        avg = sum(cpus) / len(cpus)
                        f.write(f'- **Average CPU Usage:** {avg:.1f}%\n')
                    
                    f.write('\n')
        
        info(f'*** Report saved to {report_path}\n')


def main():
    parser = argparse.ArgumentParser(description='Run SDN experiments')
    parser.add_argument('--iterations', type=int, default=10,
                        help='Number of iterations per configuration')
    parser.add_argument('--output', default='results',
                        help='Output directory for results')
    parser.add_argument('--mode', choices=['static', 'dynamic', 'both'],
                        default='both', help='Which mode to test')
    parser.add_argument('--pattern', choices=['random', 'incast', 'all-to-all', 'all'],
                        default='all', help='Which pattern to test')
    
    args = parser.parse_args()
    
    setLogLevel('info')
    
    runner = ExperimentRunner(
        output_dir=args.output,
        iterations=args.iterations
    )
    
    try:
        runner.run_all_experiments(mode_filter=args.mode, pattern_filter=args.pattern)
        runner.generate_report()
    except KeyboardInterrupt:
        info('\n*** Interrupted, saving partial results...\n')
        runner.save_results()
        runner.generate_report()


if __name__ == '__main__':
    main()
