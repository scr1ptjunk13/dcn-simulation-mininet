#!/bin/bash
# Run FatTree topology in DYNAMIC mode (with controller)
# Requires POX or Ryu controller running separately

echo "=========================================="
echo "  FatTree DCN - DYNAMIC MODE"
echo "=========================================="
echo ""
echo "This mode requires an SDN controller."
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: Please run as root (sudo)"
    exit 1
fi

# Default controller address
CONTROLLER="${1:-127.0.0.1:6653}"

echo "Controller address: $CONTROLLER"
echo ""
echo "Make sure your controller is running!"
echo "For POX:  ./pox.py forwarding.l2_learning"
echo "For Ryu:  ryu-manager simple_switch_13.py"
echo ""
read -p "Press Enter to continue or Ctrl+C to cancel..."

# Clean up any previous runs
mn -c 2>/dev/null

# Change to project directory
cd "$(dirname "$0")"

# Run the topology
echo "Starting FatTree topology..."
python3 src/topology/fattree.py --mode dynamic --controller "$CONTROLLER"

echo ""
echo "Network stopped."
