#!/bin/bash
# CosmicPulse Docker Services Stop Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🛑 Stopping CosmicPulse infrastructure services..."
echo ""

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Error: docker-compose.yml not found in current directory"
    exit 1
fi

# Stop services
docker-compose down

echo ""
echo "✓ All services stopped successfully!"
echo ""
echo "💾 Data volumes are preserved. To remove volumes (delete all data):"
echo "   docker-compose down -v"
echo ""
echo "🔄 To restart services:"
echo "   ./start.sh"
echo "   or: docker-compose up -d"
echo ""

