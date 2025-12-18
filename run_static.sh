#!/bin/bash
# Run FatTree topology in STATIC mode (no controller)
# Uses pre-installed flow rules for routing

echo "=========================================="
echo "  FatTree DCN - STATIC MODE"
echo "=========================================="
echo ""
echo "This mode uses pre-configured OpenFlow rules."
echo "No SDN controller is required."
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: Please run as root (sudo)"
    exit 1
fi

# Clean up any previous runs
mn -c 2>/dev/null

# Change to project directory
cd "$(dirname "$0")"

# Run the topology
echo "Starting FatTree topology..."
python3 src/topology/fattree.py --mode static

echo ""
echo "Network stopped."
