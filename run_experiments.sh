#!/bin/bash
# Run automated experiments for research paper

echo "=========================================="
echo "  Automated Experiment Runner"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: Please run as root (sudo)"
    exit 1
fi

# Default settings
ITERATIONS="${1:-10}"
OUTPUT="${2:-results}"

echo "Settings:"
echo "  Iterations per config: $ITERATIONS"
echo "  Output directory: $OUTPUT"
echo ""
echo "This will run:"
echo "  - 2 modes (static, dynamic)"
echo "  - 3 patterns (random, incast, all-to-all)"
echo "  - $ITERATIONS iterations each"
echo "  - Total: $((2 * 3 * ITERATIONS)) experiments"
echo ""
echo "Estimated time: ~$((2 * 3 * ITERATIONS * 2)) minutes"
echo ""
read -p "Press Enter to start or Ctrl+C to cancel..."

# Change to project directory
cd "$(dirname "$0")"

# Clean up
mn -c 2>/dev/null

# Create output directory
mkdir -p "$OUTPUT"

# Run experiments
echo ""
echo "Starting experiments..."
python3 src/experiments/run_experiments.py --iterations "$ITERATIONS" --output "$OUTPUT"

echo ""
echo "Experiments completed!"
echo "Results saved to: $OUTPUT/"
echo ""
echo "To generate graphs, run:"
echo "  python3 src/analysis/generate_graphs.py --results $OUTPUT/results.json"
