#!/bin/bash
# Apply database schema and seed data to CosmicPulse PostgreSQL

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

echo "🗄️  CosmicPulse Database Setup"
echo ""

# Check if PostgreSQL is running
if ! docker compose -f docker/docker-compose.yml ps postgres | grep -q "Up"; then
    echo "❌ Error: PostgreSQL container is not running"
    echo "   Start services first: cd docker && ./start.sh"
    exit 1
fi

# Apply schema
echo "📋 Applying schema (models.sql)..."
docker compose -f docker/docker-compose.yml exec -T postgres \
    psql -U cosmic -d cosmicpulse < storage/models.sql

echo ""
echo "✓ Schema applied successfully"
echo ""

# Ask if user wants to load seed data
read -p "Load sample data (seeds.sql)? [Y/n] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
    echo "📦 Loading sample data..."
    docker compose -f docker/docker-compose.yml exec -T postgres \
        psql -U cosmic -d cosmicpulse < storage/seeds.sql
    echo ""
    echo "✓ Sample data loaded"
fi

echo ""
echo "✨ Database ready!"
echo ""
echo "📊 Quick verification queries:"
echo "   docker compose -f docker/docker-compose.yml exec postgres psql -U cosmic -d cosmicpulse"
echo ""
echo "Try these queries:"
echo "   SELECT * FROM v_recent_alerts;"
echo "   SELECT * FROM v_campaign_stats;"
echo "   SELECT stream, COUNT(*) FROM alerts GROUP BY stream;"
echo ""

