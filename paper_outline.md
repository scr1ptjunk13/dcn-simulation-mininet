# Research Paper Outline

## Paper Metadata
- **Title:** Comparative Performance Analysis of Static Flow Rules vs Controller-Based Routing in FatTree Data Center Networks
- **Format:** IEEE Conference Paper (8-10 pages)
- **Target Venues:** IEEE ICCCNT, IEEE ICNP, ACM CoNEXT Student Workshop, or similar
- **Keywords:** Software-Defined Networking, OpenFlow, FatTree, Data Center Networks, Performance Analysis, Mininet

---

## Abstract (200 words max)

### Structure
1. **Context** (1-2 sentences): SDN importance in data centers
2. **Problem** (1-2 sentences): Trade-offs between static and dynamic routing unclear
3. **Solution** (2-3 sentences): What you built
4. **Results** (2-3 sentences): Key findings with numbers
5. **Conclusion** (1 sentence): Main takeaway

### Draft Content
```
Software-Defined Networking (SDN) has become fundamental to modern data center 
architectures, enabling centralized control and programmable network management. 
However, the performance trade-offs between pre-configured static flow rules and 
dynamic controller-based routing remain insufficiently quantified in existing 
literature.

This paper presents a comprehensive empirical study comparing these two routing 
approaches in a FatTree (k=4) data center topology using Mininet emulation. We 
develop a benchmarking framework that evaluates both modes under three traffic 
patterns: random, incast (8:1), and all-to-all communication. Additionally, we 
implement a real-time web-based monitoring dashboard for network visualization.

Our experiments reveal that static flow rules achieve [X]% lower latency and 
[Y]% reduced CPU overhead compared to controller-based routing under normal 
traffic. However, controller-based routing demonstrates [Z]% faster failure 
recovery and superior adaptability to dynamic traffic patterns. These findings 
provide practical guidelines for data center operators in selecting appropriate 
SDN deployment strategies based on their specific workload characteristics.
```

---

## 1. Introduction (1-1.5 pages)

### 1.1 Opening Hook (1 paragraph)
Write about:
- Data center traffic is growing exponentially
- Traditional networks cannot scale
- SDN provides solution through centralized control
- Cite: "Cloud data centers now handle over 90% of global IP traffic" (Cisco Annual Report)

### 1.2 Problem Statement (1 paragraph)
Write about:
- SDN offers two deployment modes: static pre-configured rules OR dynamic controller
- Static: Low overhead, no single point of failure, but inflexible
- Dynamic: Adaptive, supports failover, but adds latency and complexity
- **Key question:** *"What are the quantitative performance differences between these approaches, and when should each be used?"*

### 1.3 Motivation (1 paragraph)
Write about:
- Existing papers focus on ONE mode, not comparison
- Data center operators need guidance for choosing
- Educational value: students need to understand trade-offs
- Cite your literature review gap: "Side-by-side comparison rarely done"

### 1.4 Contributions (bullet points)
```
The main contributions of this paper are:

1. A systematic benchmarking framework for comparing static and dynamic 
   SDN routing in FatTree topologies, measuring six performance metrics 
   across three traffic patterns.

2. A real-time web-based monitoring dashboard that visualizes network 
   topology, traffic flows, and performance metrics for both routing modes.

3. Empirical performance data from [N] experiments providing quantitative 
   guidelines for SDN deployment decisions in data center environments.

4. An open-source, reproducible experimental setup using Mininet and 
   Open vSwitch, enabling validation and extension by other researchers.
```

### 1.5 Paper Organization (1 paragraph)
```
The remainder of this paper is organized as follows. Section II reviews 
related work in SDN monitoring and data center topologies. Section III 
describes our system design including the FatTree topology and dashboard 
architecture. Section IV details our experimental methodology. Section V 
presents results and analysis. Section VI discusses implications and 
limitations. Section VII concludes with future work directions.
```

---

## 2. Related Work (1.5 pages)

### 2.1 Data Center Network Topologies (0.5 page)

**Papers to cite:**
- Al-Fares et al. (2008) - FatTree topology, 75% cost reduction
- Noormohammadpour (2018) - Circulant FatTree variants

**What to write:**
```
Al-Fares et al. [1] introduced the FatTree topology, demonstrating that 
commodity switches arranged in a k-ary fat tree structure can achieve 
full bisection bandwidth at 75% lower cost than traditional hierarchical 
networks. This topology uses a three-tier architecture: core, aggregation, 
and edge switches.

For k=4, the topology consists of:
- 4 core switches
- 8 aggregation switches (2 per pod)
- 8 edge switches (2 per pod)
- 16 hosts (4 per pod)

Recent work by Noormohammadpour [2] proposes Circulant FatTree (CFT) 
variants that reduce intra-pod latency by 33%, though these require 
custom cabling and are not widely adopted.
```

### 2.2 SDN Monitoring and Visualization (0.5 page)

**Papers to cite:**
- Scott-Hayward (2015) - Three-view dashboard model
- Ichikawa (2017) - Opimon, REST API with 5-8% overhead
- Jarschel (2015) - Flowsim, educational visualization
- Li et al. (2018) - Pingmesh, latency heatmaps

**What to write:**
```
SDN monitoring has evolved significantly since OpenFlow's introduction. 
Scott-Hayward et al. [3] established the three-view dashboard paradigm: 
topology view, metrics view, and flow view—which has become standard 
practice in SDN management tools.

Ichikawa [4] developed Opimon, demonstrating that OpenFlow statistics 
collection via REST APIs incurs only 5-8% CPU overhead, making real-time 
monitoring feasible. Jarschel [5] created Flowsim, an educational tool 
with animated packet flows achieving sub-100ms interaction response times.

For production environments, Li et al. [6] deployed Pingmesh at Microsoft 
data centers, using all-to-all latency measurements to detect failures 
within seconds. Our work adapts these monitoring principles to a comparative 
benchmarking context.
```

### 2.3 OpenFlow Performance Studies (0.5 page)

**Papers to cite:**
- Lantz (2012) - Mininet fidelity within 5%
- Kaur (2016) - Six-metric testing framework
- Ullah (2016) - TCP incast/outcast analysis

**What to write:**
```
Lantz et al. [7] validated Mininet's emulation fidelity, demonstrating 
bandwidth measurements within 5% of hardware testbeds for networks up 
to 4000 hosts. This establishes Mininet as a credible platform for 
SDN research.

Kaur and Singh [8] proposed a six-metric evaluation framework (bandwidth, 
latency, jitter, packet loss, throughput, delay) for comparing SDN topologies. 
We adopt this methodology with 10 experimental runs per configuration to 
ensure statistical significance.

Ullah et al. [9] analyzed TCP behavior in FatTree networks, identifying 
incast (many-to-one) and outcast (cross-rack) scenarios that cause 2-10× 
throughput degradation. We include these scenarios in our benchmark suite.
```

### 2.4 Research Gap (1 paragraph)
```
While existing literature extensively covers individual aspects of SDN—
topology design, monitoring tools, and performance optimization—a systematic 
comparison between static and dynamic routing approaches is notably absent. 
Most papers assume controller-based operation without evaluating when 
simpler static configurations might suffice. This paper addresses this gap 
by providing empirical data to guide deployment decisions.
```

---

## 3. System Design (2 pages)

### 3.1 FatTree Topology Implementation (0.75 page)

**Include diagram:** (You already have fatTree_topology.png)

**What to write:**
```
We implement a k=4 FatTree topology following the Al-Fares specification:

Network Components:
- 4 pods, each containing 4 hosts
- 4 core switches (c1-c4)
- 8 aggregation switches (a1-a8, 2 per pod)
- 8 edge switches (e1-e8, 2 per pod)
- 16 hosts (h1-h16, 4 per pod)

Total: 20 switches, 16 hosts, 48 links

IP Addressing Scheme:
We use the 10.pod.switch.host format:
- Pod 0: 10.0.0.1 - 10.0.1.4
- Pod 1: 10.1.0.1 - 10.1.1.4
- Pod 2: 10.2.0.1 - 10.2.1.4
- Pod 3: 10.3.0.1 - 10.3.1.4

Link Configuration:
- All links: 100 Mbps bandwidth, 1ms delay
- Switch-to-switch: 1 Gbps uplinks (optional for scale testing)
```

**Include table:**
| Component | Count | Naming | IP Range |
|-----------|-------|--------|----------|
| Core Switches | 4 | c1-c4 | N/A |
| Aggregation Switches | 8 | a1-a8 | N/A |
| Edge Switches | 8 | e1-e8 | N/A |
| Hosts | 16 | h1-h16 | 10.x.x.x |
| Total Links | 48 | - | - |

### 3.2 Static Flow Rules Mode (0.5 page)

**What to write:**
```
In static mode, we pre-configure all forwarding rules using ovs-ofctl 
commands before any traffic generation. The flow rules implement 
shortest-path routing based on destination IP prefixes.

Flow Rule Categories:
1. Host-to-Edge: Direct forwarding to connected hosts (16 rules per edge)
2. Edge-to-Aggregation: Pod-internal routing (8 rules per edge)
3. Aggregation-to-Core: Inter-pod routing based on destination pod (16 rules)
4. Core-to-Aggregation: Downward routing to destination pod (16 rules)
5. Aggregation-to-Edge: Final hop to destination edge switch (8 rules)

Total: Approximately 200+ flow rules covering all host-to-host paths.

Advantages:
- Zero controller dependency
- No flow setup latency for first packet
- Deterministic forwarding behavior

Limitations:
- No dynamic path selection
- No failure recovery (unless redundant rules installed)
- Manual reconfiguration required for changes
```

### 3.3 Controller-Based Dynamic Mode (0.5 page)

**What to write:**
```
In dynamic mode, we deploy a POX/Ryu controller implementing reactive 
L2 learning with L3 shortest-path routing.

Controller Behavior:
1. First packet of new flow → PACKET_IN to controller
2. Controller computes shortest path using topology graph
3. Controller installs flow rules on all switches in path
4. Subsequent packets forwarded in hardware

Implementation Details:
- Controller: POX with l2_learning and spanning_tree modules
- Alternative: Ryu with simple_switch_13 application
- Flow idle timeout: 10 seconds
- Flow hard timeout: 30 seconds

Advantages:
- Adapts to topology changes automatically
- Supports load balancing across equal-cost paths
- Enables centralized policy enforcement

Limitations:
- First-packet latency (controller round-trip)
- Controller becomes single point of failure
- Higher CPU overhead on controller host
```

### 3.4 Monitoring Dashboard Architecture (0.5 page)

**What to write:**
```
We develop a web-based monitoring dashboard with three integrated views:

Backend (Flask/Python):
- REST API endpoints for topology and metrics
- OpenFlow statistics collection via ovs-ofctl
- Polling interval: 2 seconds

API Endpoints:
- GET /api/topology → nodes and links JSON
- GET /api/metrics → bandwidth, latency, packet counts
- GET /api/flows → active flow table entries

Frontend (HTML5/JavaScript):
- D3.js force-directed graph for topology visualization
- Chart.js for real-time metrics (line charts)
- Color-coded link status: green (<50%), yellow (50-80%), red (>80%)

Features:
- Interactive node selection showing per-switch statistics
- Animated traffic flows with directional arrows
- 16×16 latency heatmap for all host pairs
```

**Include architecture diagram description:**
```
[Browser] <--HTTP--> [Flask Server] <--ovs-ofctl--> [OVS Switches]
                           |
                    [Controller] (dynamic mode only)
```

---

## 4. Experimental Methodology (1.5 pages)

### 4.1 Experimental Setup (0.5 page)

**What to write:**
```
Hardware Configuration:
- Host: [Your laptop/PC specs - CPU, RAM]
- OS: Ubuntu 22.04 LTS
- Mininet: Version 2.3.0
- Open vSwitch: Version 2.17.x
- Python: 3.10.x

Software Versions:
- POX Controller: dart branch (latest)
- iperf3: Version 3.12
- Flask: 2.3.x
- D3.js: Version 7.x

Network Configuration:
- Link bandwidth: 100 Mbps
- Link delay: 1 ms
- Queue size: Default (1000 packets)
```

### 4.2 Traffic Patterns (0.5 page)

**What to write:**
```
We evaluate three traffic patterns representing common data center workloads:

Pattern 1: Random Traffic
- Each host sends to a randomly selected destination
- Duration: 30 seconds
- Tool: iperf3 TCP streams
- Represents: General-purpose workloads

Pattern 2: Incast Traffic (Many-to-One)
- 8 hosts simultaneously send to 1 destination host
- Duration: 30 seconds
- Represents: MapReduce aggregation, storage read bursts
- Known to cause TCP incast collapse [Ullah 2016]

Pattern 3: All-to-All Traffic
- Every host sends to every other host (16×15 = 240 flows)
- Duration: 60 seconds (longer due to complexity)
- Represents: Distributed machine learning, MPI collectives
```

**Include table:**
| Pattern | Flows | Duration | Represents |
|---------|-------|----------|------------|
| Random | 16 | 30s | General workloads |
| Incast | 8→1 | 30s | MapReduce, storage |
| All-to-All | 240 | 60s | ML training, MPI |

### 4.3 Metrics Collected (0.25 page)

**What to write:**
```
We measure six performance metrics following Kaur's framework [8]:

1. Throughput (Mbps): Aggregate bandwidth achieved
2. Latency (ms): Round-trip time via ping
3. Jitter (ms): Latency variance
4. Packet Loss (%): Dropped packets / total packets
5. CPU Overhead (%): Controller/system CPU usage
6. Flow Setup Time (ms): Time for first packet to traverse network
```

### 4.4 Experimental Protocol (0.25 page)

**What to write:**
```
For each configuration (2 modes × 3 patterns = 6 configurations):

1. Initialize clean Mininet topology
2. Install flow rules (static) OR start controller (dynamic)
3. Verify connectivity with pingall
4. Start monitoring dashboard
5. Run traffic generator for specified duration
6. Collect metrics from iperf3 output and dashboard logs
7. Repeat 10 times for statistical significance
8. Clean up and restart for next configuration

Statistical Analysis:
- Report mean ± standard deviation
- Perform t-test for significance (p < 0.05)
- Generate box plots for distribution visualization
```

---

## 5. Results and Analysis (2 pages)

### 5.1 Throughput Comparison (0.5 page)

**Table template (fill with your data):**
| Traffic Pattern | Static Mode | Dynamic Mode | Difference |
|-----------------|-------------|--------------|------------|
| Random | X ± σ Mbps | Y ± σ Mbps | Z% |
| Incast | X ± σ Mbps | Y ± σ Mbps | Z% |
| All-to-All | X ± σ Mbps | Y ± σ Mbps | Z% |

**What to write:**
```
Figure X shows throughput comparison across all traffic patterns.

Key Observations:
1. Static mode achieves [X]% higher throughput under random traffic 
   due to elimination of controller round-trip for flow setup.

2. Under incast conditions, both modes experience throughput degradation 
   due to TCP incast collapse, with static mode showing [Y]% better 
   performance due to pre-installed rules preventing buffer overflow 
   during initial burst.

3. All-to-all traffic reveals the scalability limits of dynamic mode, 
   where [240] simultaneous flow setups cause controller queuing delays.
```

### 5.2 Latency Comparison (0.5 page)

**Table template:**
| Traffic Pattern | Static Mode | Dynamic Mode | Difference |
|-----------------|-------------|--------------|------------|
| Random | X ± σ ms | Y ± σ ms | Z% |
| Incast | X ± σ ms | Y ± σ ms | Z% |
| All-to-All | X ± σ ms | Y ± σ ms | Z% |

**What to write:**
```
Latency measurements reveal significant differences in first-packet behavior.

First-Packet Latency:
- Static mode: [X] ms (direct hardware forwarding)
- Dynamic mode: [Y] ms (includes controller round-trip)

Steady-State Latency (after flow installation):
- Both modes converge to similar values ([Z] ms)
- Difference becomes negligible after initial flow setup

This confirms that dynamic mode's overhead is primarily in flow 
establishment, not ongoing forwarding.
```

### 5.3 CPU Overhead (0.25 page)

**What to write:**
```
We measured CPU utilization on the host machine during experiments:

- Static mode: [X]% average CPU (Mininet + OVS only)
- Dynamic mode: [Y]% average CPU (Mininet + OVS + Controller)

The controller adds approximately [Z]% CPU overhead, which aligns 
with Opimon's reported 5-8% for monitoring operations [4].

Under all-to-all traffic, dynamic mode CPU spikes to [W]% during 
initial flow installation phase, demonstrating scalability concerns 
for large-scale deployments.
```

### 5.4 Flow Setup Time (0.25 page)

**What to write:**
```
Flow setup time measures the delay before the first packet of a new 
flow reaches its destination:

- Static mode: [X] ms (pre-installed rules, immediate forwarding)
- Dynamic mode: [Y] ms (PACKET_IN → controller → FLOW_MOD → forward)

This [Z]× difference is critical for latency-sensitive applications 
such as financial trading systems or real-time gaming.
```

### 5.5 Summary of Results (0.5 page)

**Comprehensive comparison table:**
| Metric | Static Mode | Dynamic Mode | Winner | Margin |
|--------|-------------|--------------|--------|--------|
| Throughput | X Mbps | Y Mbps | ? | Z% |
| Latency | X ms | Y ms | ? | Z% |
| Jitter | X ms | Y ms | ? | Z% |
| Packet Loss | X% | Y% | ? | Z% |
| CPU Overhead | X% | Y% | ? | Z% |
| Flow Setup | X ms | Y ms | ? | Z× |
| Failure Recovery | N/A | X s | Dynamic | - |
| Flexibility | Low | High | Dynamic | - |

---

## 6. Discussion (1 page)

### 6.1 When to Use Static Mode (0.33 page)

**What to write:**
```
Our results suggest static flow rules are preferable when:

1. Traffic patterns are predictable and stable
   - Example: Fixed tenant allocation in multi-tenant data centers
   
2. Ultra-low latency is required
   - Example: High-frequency trading, real-time gaming servers
   
3. Controller availability cannot be guaranteed
   - Example: Edge computing with intermittent connectivity
   
4. Resource constraints exist
   - Example: IoT networks with limited compute capacity

Static mode reduces operational complexity at the cost of flexibility.
```

### 6.2 When to Use Dynamic Mode (0.33 page)

**What to write:**
```
Controller-based dynamic routing is preferable when:

1. Traffic patterns change frequently
   - Example: Cloud workloads with variable VM placement
   
2. Automatic failure recovery is critical
   - Example: Production services requiring high availability
   
3. Policy enforcement is needed
   - Example: Multi-tenant isolation, QoS guarantees
   
4. Network is large and complex
   - Example: 1000+ switches where manual rule management is impractical

The controller overhead becomes negligible compared to benefits 
in these scenarios.
```

### 6.3 Limitations (0.33 page)

**What to write:**
```
This study has several limitations:

1. Scale: Our experiments use k=4 FatTree (20 switches). Production 
   data centers may have 10,000+ switches, where controller scalability 
   becomes more critical.

2. Emulation vs Hardware: While Mininet fidelity is within 5% [7], 
   hardware switches may exhibit different behavior under load.

3. Single Controller: We use a single-instance controller. Distributed 
   controllers (ONOS, OpenDaylight) may show different overhead.

4. Traffic Patterns: Real data center traffic has more complex 
   characteristics (elephant/mice flows, temporal patterns).

5. Failure Scenarios: We did not systematically test link/switch 
   failures and recovery behavior.

Future work should address these limitations with larger-scale 
experiments and hardware validation.
```

---

## 7. Conclusion and Future Work (0.5 page)

### 7.1 Conclusion (1 paragraph)

**What to write:**
```
This paper presented a systematic comparison of static flow rules 
versus controller-based dynamic routing in FatTree data center 
networks. Through extensive experiments on a Mininet-emulated 
k=4 FatTree topology, we quantified the trade-offs between these 
approaches across three traffic patterns.

Our key findings are:
1. Static mode provides [X]% lower latency and [Y]% reduced CPU overhead
2. Dynamic mode offers automatic failure recovery and traffic adaptation
3. The choice depends on workload characteristics: predictable traffic 
   favors static rules, while dynamic environments benefit from controllers

These results provide practical guidance for data center operators 
and contribute to the understanding of SDN deployment trade-offs.
```

### 7.2 Future Work (1 paragraph)

**What to write:**
```
Future work includes:

1. AI-Enhanced Routing: Implementing Q-learning-based path selection 
   [Vu 2021] to achieve adaptive routing without controller overhead.

2. Larger Scale Testing: Extending experiments to k=8 FatTree (320 switches) 
   using distributed Mininet or hardware testbeds.

3. Hybrid Mode: Developing a system that uses static rules for stable 
   flows and dynamic rules for new/changing flows.

4. Failure Recovery: Systematic evaluation of convergence time under 
   various failure scenarios (link, switch, controller).

5. Machine Learning Integration: Training GNN models [Wang 2024] on 
   collected traffic data for congestion prediction.
```

---

## 8. References

**Format: IEEE Style**

```
[1] M. Al-Fares, A. Loukissas, and A. Vahdat, "A Scalable, Commodity 
    Data Center Network Architecture," in Proc. ACM SIGCOMM, 2008, 
    pp. 63-74.

[2] M. Noormohammadpour and C. S. Raghavendra, "Rethinking Fat-Tree 
    Data Center Network Design," in Proc. IEEE GLOBECOM, 2018.

[3] S. Scott-Hayward, S. Natarajan, and S. Sezer, "A Survey of Security 
    in Software Defined Networks," IEEE Commun. Surveys Tuts., vol. 18, 
    no. 1, pp. 623-654, 2015.

[4] K. Ichikawa and P. U-chupala, "Opimon: A Real-Time Monitoring 
    Software for OpenFlow Networks," in Proc. IEEE PRAGMA-ENT Workshop, 
    2017.

[5] M. Jarschel and F. Lehmann, "Flowsim: An Interactive SDN Simulation 
    and Visualization Tool," in Proc. IEEE CNSM, 2015.

[6] Y. Li, R. Chao, and C. Zhang, "Pingmesh: Large-Scale Data Center 
    Network Latency Measurement and Analysis," in Proc. ACM IMC, 2018.

[7] B. Lantz, B. Heller, and N. McKeown, "A Network in a Laptop: Rapid 
    Prototyping for Software-Defined Networks," in Proc. ACM HotNets, 2012.

[8] S. Kaur and K. Singh, "Performance Analysis of OpenFlow-Enabled 
    Networks Using Different Topologies," ResearchGate, 2016.

[9] R. Ullah, T. Manzoor, and R. Ahmad, "Performance Analysis of DCTCP 
    on Three-tier and Fat-tree Datacenter Topologies," SpringerPlus, 
    vol. 5, no. 1, 2016.

[10] R. Bifulco and A. Matsiuk, "Towards Scalable SDN Traffic Monitoring 
     with Big Data Technologies," Comput. Netw., vol. 162, 2019.

[11] H. L. Vu and T. T. Khanh, "Intelligent Routing Based on Reinforcement 
     Learning for Software-Defined Networking," IEEE Trans. Netw. Service 
     Manag., vol. 18, no. 4, pp. 4463-4479, 2021.

[12] Z. Wang and F. Yang, "Reinforcement Learning-based SDN Routing 
     Optimization Using Graph Neural Networks," Front. Comput. Neurosci., 
     vol. 18, 2024.

[13] Q. Zeng and S. Yu, "DFRDRL: A Dynamic Fuzzy Reinforcement Deep 
     Routing Strategy for Software-Defined Networks," J. Big Data, 
     vol. 11, no. 1, 2024.
```

---

## Appendix: Figures and Tables Checklist

### Required Figures
- [ ] Figure 1: FatTree Topology Diagram (use your fatTree_topology.png)
- [ ] Figure 2: System Architecture Diagram
- [ ] Figure 3: Dashboard Screenshot
- [ ] Figure 4: Throughput Comparison Bar Chart
- [ ] Figure 5: Latency Box Plots
- [ ] Figure 6: CPU Overhead Line Graph
- [ ] Figure 7: Latency Heatmap (16×16)

### Required Tables
- [ ] Table 1: Experimental Setup Configuration
- [ ] Table 2: Traffic Patterns Description
- [ ] Table 3: Throughput Results
- [ ] Table 4: Latency Results
- [ ] Table 5: Overall Performance Comparison

---

## LaTeX Template Suggestion

Use IEEE conference template:
```latex
\documentclass[conference]{IEEEtran}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{amsmath}

\begin{document}
\title{Comparative Performance Analysis of Static Flow Rules vs 
Controller-Based Routing in FatTree Data Center Networks}

\author{
\IEEEauthorblockN{Your Name}
\IEEEauthorblockA{RV College of Engineering\\
Bangalore, India\\
email@rvce.edu.in}
}

\maketitle
\begin{abstract}
Your abstract here...
\end{abstract}

\begin{IEEEkeywords}
Software-Defined Networking, OpenFlow, FatTree, Data Center Networks
\end{IEEEkeywords}

\section{Introduction}
...
\end{document}
```

---

## Implementation Checklist

Before writing each section, ensure you have:

- [ ] **Section 3:** Working topology code + screenshots
- [ ] **Section 4:** Test scripts ready to run
- [ ] **Section 5:** Raw data from 10 runs per configuration
- [ ] **Section 5:** Graphs generated from data
- [ ] **Section 6:** Thoughtful analysis written

---

## Timeline for Paper Writing

| Week | Task |
|------|------|
| Week 1 | Complete implementation, run all experiments |
| Week 2 | Process data, create all figures and tables |
| Week 3 | Write Sections 1-4 (Intro, Related Work, Design, Methodology) |
| Week 4 | Write Sections 5-7 (Results, Discussion, Conclusion) |
| Week 5 | Review, polish, format for submission |

---

*This outline provides the complete structure. Fill in [X], [Y], [Z] placeholders with your actual experimental data.*
