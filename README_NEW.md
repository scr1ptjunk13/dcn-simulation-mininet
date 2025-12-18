# SDN Data Center Network Simulation

## Comparative Performance Analysis of Static vs Dynamic Routing in FatTree Networks

A Mininet-based research project comparing static OpenFlow rules versus controller-based dynamic routing in FatTree data center topologies.

![FatTree Topology](fatTree_topology.png)

---

## Project Overview

This project implements a comprehensive benchmarking framework for evaluating SDN routing strategies in data center networks. It provides:

- **FatTree Topology** (k=4): 20 switches, 16 hosts
- **Two Routing Modes**: Static flow rules vs Dynamic controller-based
- **Three Traffic Patterns**: Random, Incast (8:1), All-to-All
- **Real-time Dashboard**: Web-based network monitoring and visualization
- **Automated Experiments**: Reproducible benchmarking with statistical analysis

---

## Quick Start

### Prerequisites

```bash
# Install Mininet (Ubuntu/Debian)
sudo apt update
sudo apt install mininet openvswitch-switch

# Install Python dependencies
pip3 install -r requirements.txt
```

### Run the Network

**Static Mode (No Controller):**
```bash
sudo ./run_static.sh
```

**Dynamic Mode (With Controller):**
```bash
# Terminal 1: Start POX controller
cd ~/pox
./pox.py forwarding.l2_learning

# Terminal 2: Start topology
sudo ./run_dynamic.sh
```

### Start Dashboard

```bash
./run_dashboard.sh
# Open http://localhost:5000
```

### Run Experiments

```bash
sudo ./run_experiments.sh 10  # 10 iterations per configuration
```

---

## Project Structure

```
dcn_simulation_using_mininet/
├── src/
│   ├── topology/
│   │   └── fattree.py          # FatTree topology implementation
│   ├── benchmark/
│   │   └── traffic_generator.py # Traffic pattern generators
│   ├── dashboard/
│   │   ├── app.py              # Flask REST API
│   │   └── templates/
│   │       └── index.html      # Web dashboard UI
│   ├── experiments/
│   │   └── run_experiments.py  # Automated experiment runner
│   └── analysis/
│       └── generate_graphs.py  # Graph generation for paper
├── results/                    # Experiment results (generated)
├── run_static.sh              # Run in static mode
├── run_dynamic.sh             # Run in dynamic mode
├── run_dashboard.sh           # Start monitoring dashboard
├── run_experiments.sh         # Run all experiments
├── flowSetup.sh               # Legacy static flow rules
├── requirements.txt           # Python dependencies
├── paper_outline.md           # Research paper template
└── README.md
```

---

## Network Topology

### FatTree (k=4)

| Component | Count | Names | Description |
|-----------|-------|-------|-------------|
| Core Switches | 4 | s17-s20 | Top-tier switches |
| Aggregation Switches | 8 | s9-s16 | Middle-tier (2 per pod) |
| Edge Switches | 8 | s1-s8 | Bottom-tier (2 per pod) |
| Hosts | 16 | h1-h16 | End hosts (4 per pod) |
| Links | 48 | - | 100 Mbps, 1ms delay |

### IP Addressing

Format: `10.pod.switch.host`

| Pod | Hosts | IP Range |
|-----|-------|----------|
| Pod 0 | h1-h4 | 10.0.0.2 - 10.0.1.3 |
| Pod 1 | h5-h8 | 10.1.0.2 - 10.1.1.3 |
| Pod 2 | h9-h12 | 10.2.0.2 - 10.2.1.3 |
| Pod 3 | h13-h16 | 10.3.0.2 - 10.3.1.3 |

---

## Routing Modes

### Static Mode

- Pre-configured OpenFlow rules (~200 rules)
- No controller dependency
- Zero flow setup latency
- Deterministic forwarding

```bash
# Run static mode
sudo python3 src/topology/fattree.py --mode static
```

### Dynamic Mode

- Requires SDN controller (POX/Ryu)
- Reactive L2/L3 learning
- Automatic failure recovery
- Adaptive routing

```bash
# Run dynamic mode
sudo python3 src/topology/fattree.py --mode dynamic --controller 127.0.0.1:6653
```

---

## Traffic Patterns

| Pattern | Description | Use Case |
|---------|-------------|----------|
| **Random** | Each host → random destination | General workloads |
| **Incast** | 8 hosts → 1 host simultaneously | MapReduce, Storage |
| **All-to-All** | Every host → every other host | ML Training, MPI |

---

## Dashboard Features

- **Topology Visualization**: Interactive D3.js graph
- **Real-time Metrics**: Flow counts, packet stats
- **Switch Details**: Click any switch for flow table
- **Traffic Charts**: Live bandwidth monitoring
- **Mode Detection**: Shows static/dynamic status

---

## Running Experiments

### Full Benchmark Suite

```bash
# Run 10 iterations of each configuration (60 total experiments)
sudo ./run_experiments.sh 10

# Results saved to results/
```

### Generate Graphs

```bash
python3 src/analysis/generate_graphs.py --results results/results.json
# Figures saved to results/figures/
```

### Output Files

| File | Description |
|------|-------------|
| `results/results.json` | Raw experiment data |
| `results/summary.csv` | Summary statistics |
| `results/report.md` | Markdown report |
| `results/figures/*.png` | Publication-ready graphs |

---

## Metrics Collected

| Metric | Description | Unit |
|--------|-------------|------|
| Latency | Round-trip time | ms |
| Throughput | Bandwidth achieved | Mbps |
| Packet Loss | Dropped packets | % |
| Jitter | Latency variance | ms |
| CPU Overhead | System CPU usage | % |
| Flow Setup Time | First-packet delay | ms |

---

## Research Paper

See `paper_outline.md` for complete IEEE paper template including:

- Abstract draft
- Section-by-section content guide
- Tables and figures checklist
- References in IEEE format

---

## Commands Reference

### Mininet CLI

```bash
# Inside Mininet CLI
mininet> pingall           # Test all connectivity
mininet> iperf h1 h16      # Bandwidth test
mininet> h1 ping h16       # Ping test
mininet> dump              # Show all nodes
mininet> links             # Show all links
mininet> dpctl dump-flows  # Show flow tables
```

### OpenFlow Commands

```bash
# Show switch flows
sudo ovs-ofctl dump-flows s1

# Show port statistics
sudo ovs-ofctl dump-ports s1

# Add a flow
sudo ovs-ofctl add-flow s1 ip,nw_dst=10.0.0.2,actions=output:1

# Delete all flows
sudo ovs-ofctl del-flows s1
```

---

## Troubleshooting

### Network not starting

```bash
# Clean up previous runs
sudo mn -c
sudo killall controller
```

### Controller connection failed

```bash
# Check controller is running
pgrep -a pox

# Check port 6653 is open
sudo netstat -tlnp | grep 6653
```

### Dashboard not loading

```bash
# Install dependencies
pip3 install flask flask-cors

# Check if network is running
sudo ovs-vsctl show
```

---

## Authors

- Student Name
- Course: CS374TFE - Intelligent Software Defined Networks
- Institution: RV College of Engineering

---

## License

This project is for educational and research purposes.

---

## References

1. Al-Fares et al. (2008) - FatTree Topology
2. Lantz et al. (2012) - Mininet Validation
3. Scott-Hayward (2015) - SDN Monitoring

See `paper_outline.md` for complete reference list.
