#!/usr/bin/env python3
"""
Flask Dashboard Backend for SDN Monitoring
Provides REST API for topology, metrics, and flow statistics
"""

import subprocess
import re
import json
import time
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import threading

app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')
CORS(app)

# Global state
network_state = {
    'mode': 'unknown',
    'switches': [],
    'hosts': [],
    'last_update': None
}

# FatTree topology definition
TOPOLOGY = {
    'k': 4,
    'pods': 4,
    'core_switches': ['s17', 's18', 's19', 's20'],
    'agg_switches': ['s9', 's10', 's11', 's12', 's13', 's14', 's15', 's16'],
    'edge_switches': ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'],
    'hosts': {
        'h1': '10.0.0.2', 'h2': '10.0.0.3', 'h3': '10.0.1.2', 'h4': '10.0.1.3',
        'h5': '10.1.0.2', 'h6': '10.1.0.3', 'h7': '10.1.1.2', 'h8': '10.1.1.3',
        'h9': '10.2.0.2', 'h10': '10.2.0.3', 'h11': '10.2.1.2', 'h12': '10.2.1.3',
        'h13': '10.3.0.2', 'h14': '10.3.0.3', 'h15': '10.3.1.2', 'h16': '10.3.1.3'
    },
    'links': [
        # Host to Edge
        {'source': 'h1', 'target': 's1'}, {'source': 'h2', 'target': 's1'},
        {'source': 'h3', 'target': 's2'}, {'source': 'h4', 'target': 's2'},
        {'source': 'h5', 'target': 's3'}, {'source': 'h6', 'target': 's3'},
        {'source': 'h7', 'target': 's4'}, {'source': 'h8', 'target': 's4'},
        {'source': 'h9', 'target': 's5'}, {'source': 'h10', 'target': 's5'},
        {'source': 'h11', 'target': 's6'}, {'source': 'h12', 'target': 's6'},
        {'source': 'h13', 'target': 's7'}, {'source': 'h14', 'target': 's7'},
        {'source': 'h15', 'target': 's8'}, {'source': 'h16', 'target': 's8'},
        # Edge to Aggregation (Pod 0)
        {'source': 's1', 'target': 's9'}, {'source': 's1', 'target': 's10'},
        {'source': 's2', 'target': 's9'}, {'source': 's2', 'target': 's10'},
        # Edge to Aggregation (Pod 1)
        {'source': 's3', 'target': 's11'}, {'source': 's3', 'target': 's12'},
        {'source': 's4', 'target': 's11'}, {'source': 's4', 'target': 's12'},
        # Edge to Aggregation (Pod 2)
        {'source': 's5', 'target': 's13'}, {'source': 's5', 'target': 's14'},
        {'source': 's6', 'target': 's13'}, {'source': 's6', 'target': 's14'},
        # Edge to Aggregation (Pod 3)
        {'source': 's7', 'target': 's15'}, {'source': 's7', 'target': 's16'},
        {'source': 's8', 'target': 's15'}, {'source': 's8', 'target': 's16'},
        # Aggregation to Core
        {'source': 's9', 'target': 's17'}, {'source': 's9', 'target': 's18'},
        {'source': 's10', 'target': 's19'}, {'source': 's10', 'target': 's20'},
        {'source': 's11', 'target': 's17'}, {'source': 's11', 'target': 's18'},
        {'source': 's12', 'target': 's19'}, {'source': 's12', 'target': 's20'},
        {'source': 's13', 'target': 's17'}, {'source': 's13', 'target': 's18'},
        {'source': 's14', 'target': 's19'}, {'source': 's14', 'target': 's20'},
        {'source': 's15', 'target': 's17'}, {'source': 's15', 'target': 's18'},
        {'source': 's16', 'target': 's19'}, {'source': 's16', 'target': 's20'},
    ]
}


def run_command(cmd: str) -> str:
    """Run shell command and return output"""
    try:
        result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=5)
        return result.stdout
    except Exception as e:
        return f"Error: {e}"


def get_switch_stats(switch: str) -> dict:
    """Get OpenFlow statistics for a switch"""
    stats = {
        'name': switch,
        'flows': 0,
        'ports': [],
        'total_bytes': 0,
        'total_packets': 0
    }
    
    # Get flow count
    flow_output = run_command(f'ovs-ofctl dump-flows {switch}')
    if 'Error' not in flow_output:
        stats['flows'] = len([l for l in flow_output.split('\n') if 'cookie' in l])
    
    # Get port statistics
    port_output = run_command(f'ovs-ofctl dump-ports {switch}')
    if 'Error' not in port_output:
        for line in port_output.split('\n'):
            if 'port' in line and ':' in line:
                port_match = re.search(r'port\s+(\d+|LOCAL):', line)
                if port_match:
                    port_id = port_match.group(1)
                    
                    # Extract rx/tx stats
                    rx_pkts = re.search(r'rx pkts=(\d+)', port_output)
                    tx_pkts = re.search(r'tx pkts=(\d+)', port_output)
                    rx_bytes = re.search(r'rx bytes=(\d+)', port_output)
                    tx_bytes = re.search(r'tx bytes=(\d+)', port_output)
                    
                    port_stats = {
                        'port': port_id,
                        'rx_packets': int(rx_pkts.group(1)) if rx_pkts else 0,
                        'tx_packets': int(tx_pkts.group(1)) if tx_pkts else 0,
                        'rx_bytes': int(rx_bytes.group(1)) if rx_bytes else 0,
                        'tx_bytes': int(tx_bytes.group(1)) if tx_bytes else 0
                    }
                    stats['ports'].append(port_stats)
                    stats['total_bytes'] += port_stats['rx_bytes'] + port_stats['tx_bytes']
                    stats['total_packets'] += port_stats['rx_packets'] + port_stats['tx_packets']
    
    return stats


def get_all_flows(switch: str) -> list:
    """Get all flow entries for a switch"""
    flows = []
    output = run_command(f'ovs-ofctl dump-flows {switch}')
    
    if 'Error' not in output:
        for line in output.split('\n'):
            if 'cookie' in line:
                flow = {'raw': line.strip()}
                
                # Parse key fields
                if 'n_packets=' in line:
                    match = re.search(r'n_packets=(\d+)', line)
                    flow['packets'] = int(match.group(1)) if match else 0
                
                if 'n_bytes=' in line:
                    match = re.search(r'n_bytes=(\d+)', line)
                    flow['bytes'] = int(match.group(1)) if match else 0
                
                if 'priority=' in line:
                    match = re.search(r'priority=(\d+)', line)
                    flow['priority'] = int(match.group(1)) if match else 0
                
                flows.append(flow)
    
    return flows


# API Routes

@app.route('/')
def index():
    """Serve the dashboard page"""
    return render_template('index.html')


@app.route('/api/topology')
def api_topology():
    """Get network topology"""
    nodes = []
    
    # Core switches (top layer)
    for i, sw in enumerate(TOPOLOGY['core_switches']):
        nodes.append({
            'id': sw,
            'type': 'core',
            'label': sw.upper(),
            'x': 200 + i * 150,
            'y': 50
        })
    
    # Aggregation switches (middle layer)
    for i, sw in enumerate(TOPOLOGY['agg_switches']):
        pod = i // 2
        nodes.append({
            'id': sw,
            'type': 'aggregation',
            'label': sw.upper(),
            'pod': pod,
            'x': 100 + i * 100,
            'y': 150
        })
    
    # Edge switches (lower layer)
    for i, sw in enumerate(TOPOLOGY['edge_switches']):
        pod = i // 2
        nodes.append({
            'id': sw,
            'type': 'edge',
            'label': sw.upper(),
            'pod': pod,
            'x': 100 + i * 100,
            'y': 250
        })
    
    # Hosts (bottom layer)
    for i, (host, ip) in enumerate(TOPOLOGY['hosts'].items()):
        pod = i // 4
        nodes.append({
            'id': host,
            'type': 'host',
            'label': host,
            'ip': ip,
            'pod': pod,
            'x': 50 + i * 55,
            'y': 350
        })
    
    return jsonify({
        'nodes': nodes,
        'links': TOPOLOGY['links'],
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/metrics')
def api_metrics():
    """Get current network metrics"""
    all_switches = (TOPOLOGY['core_switches'] + 
                   TOPOLOGY['agg_switches'] + 
                   TOPOLOGY['edge_switches'])
    
    metrics = {
        'switches': {},
        'total_flows': 0,
        'total_bytes': 0,
        'total_packets': 0,
        'timestamp': datetime.now().isoformat()
    }
    
    for switch in all_switches:
        stats = get_switch_stats(switch)
        metrics['switches'][switch] = stats
        metrics['total_flows'] += stats['flows']
        metrics['total_bytes'] += stats['total_bytes']
        metrics['total_packets'] += stats['total_packets']
    
    return jsonify(metrics)


@app.route('/api/flows/<switch>')
def api_flows(switch: str):
    """Get flow table for a specific switch"""
    flows = get_all_flows(switch)
    return jsonify({
        'switch': switch,
        'flows': flows,
        'count': len(flows),
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/flows')
def api_all_flows():
    """Get flow tables for all switches"""
    all_switches = (TOPOLOGY['core_switches'] + 
                   TOPOLOGY['agg_switches'] + 
                   TOPOLOGY['edge_switches'])
    
    result = {
        'switches': {},
        'total_flows': 0,
        'timestamp': datetime.now().isoformat()
    }
    
    for switch in all_switches:
        flows = get_all_flows(switch)
        result['switches'][switch] = {
            'flows': flows,
            'count': len(flows)
        }
        result['total_flows'] += len(flows)
    
    return jsonify(result)


@app.route('/api/switch/<switch>')
def api_switch(switch: str):
    """Get detailed stats for a specific switch"""
    stats = get_switch_stats(switch)
    flows = get_all_flows(switch)
    
    return jsonify({
        'switch': switch,
        'stats': stats,
        'flows': flows,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/health')
def api_health():
    """Check if network is healthy"""
    all_switches = (TOPOLOGY['core_switches'] + 
                   TOPOLOGY['agg_switches'] + 
                   TOPOLOGY['edge_switches'])
    
    health = {
        'status': 'healthy',
        'switches_up': 0,
        'switches_down': 0,
        'details': {}
    }
    
    for switch in all_switches:
        output = run_command(f'ovs-vsctl show')
        if switch in output:
            health['switches_up'] += 1
            health['details'][switch] = 'up'
        else:
            health['switches_down'] += 1
            health['details'][switch] = 'down'
            health['status'] = 'degraded'
    
    health['timestamp'] = datetime.now().isoformat()
    return jsonify(health)


@app.route('/api/link-utilization')
def api_link_utilization():
    """Get link utilization (estimated from port stats)"""
    utilization = []
    
    for link in TOPOLOGY['links']:
        # Simplified: just indicate link exists
        utilization.append({
            'source': link['source'],
            'target': link['target'],
            'utilization': 0,  # Would need continuous monitoring to calculate
            'status': 'active'
        })
    
    return jsonify({
        'links': utilization,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/mode')
def api_mode():
    """Get current network mode (static/dynamic)"""
    # Check if a controller is connected
    output = run_command('ovs-vsctl show')
    
    mode = 'static'
    controller_connected = False
    
    if 'is_connected: true' in output:
        mode = 'dynamic'
        controller_connected = True
    
    return jsonify({
        'mode': mode,
        'controller_connected': controller_connected,
        'timestamp': datetime.now().isoformat()
    })


def main():
    """Run the Flask server"""
    print("=" * 60)
    print("SDN Data Center Network Monitoring Dashboard")
    print("=" * 60)
    print("Starting server at http://localhost:5000")
    print("API Endpoints:")
    print("  GET /api/topology       - Network topology")
    print("  GET /api/metrics        - Current metrics")
    print("  GET /api/flows          - All flow tables")
    print("  GET /api/flows/<switch> - Flow table for switch")
    print("  GET /api/switch/<switch>- Switch details")
    print("  GET /api/health         - Health check")
    print("  GET /api/mode           - Current mode")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)


if __name__ == '__main__':
    main()
