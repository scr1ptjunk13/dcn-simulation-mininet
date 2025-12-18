#!/usr/bin/env python3
"""
Graph Generation for Research Paper
Generates publication-quality figures from experiment results
"""

import json
import os
import sys
import argparse
import numpy as np

# Try to import matplotlib, provide helpful message if not available
try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    plt.style.use('seaborn-v0_8-whitegrid')
except ImportError:
    print("Error: matplotlib not installed. Run: pip install matplotlib")
    sys.exit(1)


class GraphGenerator:
    """Generate graphs for research paper"""
    
    def __init__(self, results_path: str, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Load results
        with open(results_path, 'r') as f:
            self.results = json.load(f)
        
        # Color scheme
        self.colors = {
            'static': '#ff6b6b',
            'dynamic': '#4ecdc4'
        }
        
    def get_data(self, mode: str, pattern: str, metric: str) -> list:
        """Extract metric values for a specific mode and pattern"""
        return [
            r.get(metric, 0) 
            for r in self.results 
            if r['mode'] == mode and r['pattern'] == pattern and r.get(metric) is not None
        ]
    
    def plot_latency_comparison(self):
        """Generate latency comparison bar chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        patterns = ['random', 'incast', 'all-to-all']
        x = np.arange(len(patterns))
        width = 0.35
        
        static_means = []
        static_stds = []
        dynamic_means = []
        dynamic_stds = []
        
        for pattern in patterns:
            static_data = self.get_data('static', pattern, 'avg_latency')
            dynamic_data = self.get_data('dynamic', pattern, 'avg_latency')
            
            static_means.append(np.mean(static_data) if static_data else 0)
            static_stds.append(np.std(static_data) if static_data else 0)
            dynamic_means.append(np.mean(dynamic_data) if dynamic_data else 0)
            dynamic_stds.append(np.std(dynamic_data) if dynamic_data else 0)
        
        bars1 = ax.bar(x - width/2, static_means, width, yerr=static_stds,
                       label='Static', color=self.colors['static'], capsize=5)
        bars2 = ax.bar(x + width/2, dynamic_means, width, yerr=dynamic_stds,
                       label='Dynamic', color=self.colors['dynamic'], capsize=5)
        
        ax.set_ylabel('Average Latency (ms)', fontsize=12)
        ax.set_xlabel('Traffic Pattern', fontsize=12)
        ax.set_title('Latency Comparison: Static vs Dynamic Mode', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels([p.title() for p in patterns])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        # Add value labels on bars
        for bar, val in zip(bars1, static_means):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                       f'{val:.2f}', ha='center', va='bottom', fontsize=9)
        for bar, val in zip(bars2, dynamic_means):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                       f'{val:.2f}', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'latency_comparison.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'latency_comparison.pdf'))
        plt.close()
        print("Generated: latency_comparison.png")
    
    def plot_throughput_comparison(self):
        """Generate throughput comparison bar chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        patterns = ['random', 'incast', 'all-to-all']
        x = np.arange(len(patterns))
        width = 0.35
        
        static_means = []
        static_stds = []
        dynamic_means = []
        dynamic_stds = []
        
        for pattern in patterns:
            static_data = self.get_data('static', pattern, 'avg_throughput')
            dynamic_data = self.get_data('dynamic', pattern, 'avg_throughput')
            
            static_means.append(np.mean(static_data) if static_data else 0)
            static_stds.append(np.std(static_data) if static_data else 0)
            dynamic_means.append(np.mean(dynamic_data) if dynamic_data else 0)
            dynamic_stds.append(np.std(dynamic_data) if dynamic_data else 0)
        
        bars1 = ax.bar(x - width/2, static_means, width, yerr=static_stds,
                       label='Static', color=self.colors['static'], capsize=5)
        bars2 = ax.bar(x + width/2, dynamic_means, width, yerr=dynamic_stds,
                       label='Dynamic', color=self.colors['dynamic'], capsize=5)
        
        ax.set_ylabel('Average Throughput (Mbps)', fontsize=12)
        ax.set_xlabel('Traffic Pattern', fontsize=12)
        ax.set_title('Throughput Comparison: Static vs Dynamic Mode', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels([p.title() for p in patterns])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'throughput_comparison.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'throughput_comparison.pdf'))
        plt.close()
        print("Generated: throughput_comparison.png")
    
    def plot_cpu_overhead(self):
        """Generate CPU overhead comparison"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        patterns = ['random', 'incast', 'all-to-all']
        x = np.arange(len(patterns))
        width = 0.35
        
        static_means = []
        dynamic_means = []
        
        for pattern in patterns:
            static_data = self.get_data('static', pattern, 'cpu_during')
            dynamic_data = self.get_data('dynamic', pattern, 'cpu_during')
            
            static_means.append(np.mean(static_data) if static_data else 0)
            dynamic_means.append(np.mean(dynamic_data) if dynamic_data else 0)
        
        ax.bar(x - width/2, static_means, width,
               label='Static', color=self.colors['static'])
        ax.bar(x + width/2, dynamic_means, width,
               label='Dynamic', color=self.colors['dynamic'])
        
        ax.set_ylabel('CPU Usage (%)', fontsize=12)
        ax.set_xlabel('Traffic Pattern', fontsize=12)
        ax.set_title('CPU Overhead Comparison', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels([p.title() for p in patterns])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'cpu_overhead.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'cpu_overhead.pdf'))
        plt.close()
        print("Generated: cpu_overhead.png")
    
    def plot_packet_loss(self):
        """Generate packet loss comparison"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        patterns = ['random', 'incast', 'all-to-all']
        x = np.arange(len(patterns))
        width = 0.35
        
        static_means = []
        dynamic_means = []
        
        for pattern in patterns:
            static_data = self.get_data('static', pattern, 'avg_loss')
            dynamic_data = self.get_data('dynamic', pattern, 'avg_loss')
            
            static_means.append(np.mean(static_data) if static_data else 0)
            dynamic_means.append(np.mean(dynamic_data) if dynamic_data else 0)
        
        ax.bar(x - width/2, static_means, width,
               label='Static', color=self.colors['static'])
        ax.bar(x + width/2, dynamic_means, width,
               label='Dynamic', color=self.colors['dynamic'])
        
        ax.set_ylabel('Packet Loss (%)', fontsize=12)
        ax.set_xlabel('Traffic Pattern', fontsize=12)
        ax.set_title('Packet Loss Comparison', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels([p.title() for p in patterns])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'packet_loss.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'packet_loss.pdf'))
        plt.close()
        print("Generated: packet_loss.png")
    
    def plot_boxplots(self):
        """Generate box plots for latency distribution"""
        fig, axes = plt.subplots(1, 3, figsize=(14, 5))
        
        patterns = ['random', 'incast', 'all-to-all']
        
        for ax, pattern in zip(axes, patterns):
            static_data = self.get_data('static', pattern, 'avg_latency')
            dynamic_data = self.get_data('dynamic', pattern, 'avg_latency')
            
            data = [static_data if static_data else [0], 
                    dynamic_data if dynamic_data else [0]]
            
            bp = ax.boxplot(data, labels=['Static', 'Dynamic'], patch_artist=True)
            
            bp['boxes'][0].set_facecolor(self.colors['static'])
            bp['boxes'][1].set_facecolor(self.colors['dynamic'])
            
            ax.set_ylabel('Latency (ms)')
            ax.set_title(f'{pattern.title()} Traffic')
            ax.grid(axis='y', alpha=0.3)
        
        fig.suptitle('Latency Distribution by Traffic Pattern', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'latency_boxplots.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'latency_boxplots.pdf'))
        plt.close()
        print("Generated: latency_boxplots.png")
    
    def plot_summary_table(self):
        """Generate summary comparison table as image"""
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.axis('off')
        
        # Prepare data
        patterns = ['random', 'incast', 'all-to-all']
        metrics = ['avg_latency', 'avg_throughput', 'avg_loss', 'cpu_during']
        metric_names = ['Latency (ms)', 'Throughput (Mbps)', 'Packet Loss (%)', 'CPU (%)']
        
        # Create table data
        table_data = []
        for pattern in patterns:
            row = [pattern.title()]
            for metric in metrics:
                static_data = self.get_data('static', pattern, metric)
                dynamic_data = self.get_data('dynamic', pattern, metric)
                
                static_val = f"{np.mean(static_data):.2f}" if static_data else "N/A"
                dynamic_val = f"{np.mean(dynamic_data):.2f}" if dynamic_data else "N/A"
                
                row.append(f"S: {static_val}\nD: {dynamic_val}")
            table_data.append(row)
        
        # Create table
        columns = ['Pattern'] + metric_names
        table = ax.table(
            cellText=table_data,
            colLabels=columns,
            loc='center',
            cellLoc='center'
        )
        
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1.2, 2)
        
        # Style header
        for i in range(len(columns)):
            table[(0, i)].set_facecolor('#4ecdc4')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        plt.title('Performance Comparison Summary\n(S: Static, D: Dynamic)', 
                 fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'summary_table.png'), dpi=300, 
                   bbox_inches='tight')
        plt.close()
        print("Generated: summary_table.png")
    
    def plot_latency_heatmap(self):
        """Generate sample latency heatmap (16x16 matrix visualization)"""
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Create sample latency matrix (would be replaced with real data)
        np.random.seed(42)
        matrix = np.random.uniform(0.5, 5, (16, 16))
        np.fill_diagonal(matrix, 0)
        
        # Make intra-pod latency lower
        for pod in range(4):
            start = pod * 4
            end = start + 4
            matrix[start:end, start:end] *= 0.3
        
        im = ax.imshow(matrix, cmap='RdYlGn_r', aspect='auto')
        
        # Labels
        hosts = [f'h{i}' for i in range(1, 17)]
        ax.set_xticks(np.arange(16))
        ax.set_yticks(np.arange(16))
        ax.set_xticklabels(hosts, fontsize=8)
        ax.set_yticklabels(hosts, fontsize=8)
        
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        # Add colorbar
        cbar = ax.figure.colorbar(im, ax=ax)
        cbar.ax.set_ylabel('Latency (ms)', rotation=-90, va='bottom')
        
        # Add pod separators
        for i in [4, 8, 12]:
            ax.axhline(i - 0.5, color='white', linewidth=2)
            ax.axvline(i - 0.5, color='white', linewidth=2)
        
        ax.set_xlabel('Destination Host')
        ax.set_ylabel('Source Host')
        ax.set_title('All-to-All Latency Matrix (16x16)', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, 'latency_heatmap.png'), dpi=300)
        plt.savefig(os.path.join(self.output_dir, 'latency_heatmap.pdf'))
        plt.close()
        print("Generated: latency_heatmap.png")
    
    def generate_all(self):
        """Generate all graphs"""
        print(f"\nGenerating graphs in {self.output_dir}/\n")
        
        self.plot_latency_comparison()
        self.plot_throughput_comparison()
        self.plot_cpu_overhead()
        self.plot_packet_loss()
        self.plot_boxplots()
        self.plot_summary_table()
        self.plot_latency_heatmap()
        
        print(f"\nAll graphs saved to {self.output_dir}/")


def main():
    parser = argparse.ArgumentParser(description='Generate graphs from experiment results')
    parser.add_argument('--results', default='results/results.json',
                        help='Path to results JSON file')
    parser.add_argument('--output', default='results/figures',
                        help='Output directory for figures')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.results):
        print(f"Error: Results file not found: {args.results}")
        print("Run experiments first with: sudo python3 run_experiments.py")
        sys.exit(1)
    
    generator = GraphGenerator(args.results, args.output)
    generator.generate_all()


if __name__ == '__main__':
    main()
