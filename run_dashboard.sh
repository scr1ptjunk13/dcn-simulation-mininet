#!/bin/bash
# Run the monitoring dashboard
# Access at http://localhost:5000

echo "=========================================="
echo "  SDN Monitoring Dashboard"
echo "=========================================="
echo ""

# Change to project directory
cd "$(dirname "$0")"

# Check dependencies
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing Flask..."
    pip3 install flask flask-cors
fi

echo "Starting dashboard server..."
echo "Open http://localhost:5000 in your browser"
echo ""
echo "Press Ctrl+C to stop"
echo ""

python3 src/dashboard/app.py
