#!/bin/bash
# CosmicPulse Docker Services Startup Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🚀 Starting CosmicPulse infrastructure services..."
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker first."
    exit 1
fi

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Error: docker-compose.yml not found in current directory"
    exit 1
fi

# Start services
echo "📦 Starting services with docker-compose..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 5

# Check service health
echo ""
echo "🔍 Service Status:"
docker-compose ps

echo ""
echo "✨ CosmicPulse infrastructure services are starting!"
echo ""
echo "📊 Service URLs:"
echo "   PostgreSQL:     postgresql://cosmic:cosmic@localhost:5432/cosmicpulse"
echo "   Redis:          redis://localhost:6379"
echo "   MinIO API:      http://localhost:9000"
echo "   MinIO Console:  http://localhost:9001 (cosmic / cosmic123)"
echo "   PgAdmin:        http://localhost:5050 (admin@cosmicpulse.local / cosmic)"
echo ""
echo "📝 Useful commands:"
echo "   View logs:      docker-compose logs -f"
echo "   Stop services:  docker-compose down"
echo "   Restart:        docker-compose restart"
echo "   Remove volumes: docker-compose down -v  (⚠️  deletes all data)"
echo ""
echo "💡 Next steps:"
echo "   1. Wait ~10 seconds for all services to be fully ready"
echo "   2. Initialize MinIO buckets: ./minio/init.sh"
echo "   3. Connect to PgAdmin at http://localhost:5050"
echo "   4. Start your API and ingestion services"
echo ""

