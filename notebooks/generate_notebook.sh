#!/bin/bash
# CosmicPulse Notebook Generation Script
# Usage: ./generate_notebook.sh <event_id> [api_url]

set -e

EVENT_ID="$1"
API_URL="${2:-http://localhost:8000}"

if [ -z "$EVENT_ID" ]; then
    echo "Usage: $0 <event_id> [api_url]"
    echo "Example: $0 S251015a"
    echo "Example: $0 cdb8bec8-cc64-4fea-9c19-179eaa2ba76d http://localhost:8000"
    exit 1
fi

echo "🚀 Generating notebook for event: $EVENT_ID"
echo "📡 API URL: $API_URL"

# Check if API is accessible
if ! curl -s "$API_URL/health" > /dev/null 2>&1; then
    echo "⚠️  Warning: API server may not be running at $API_URL"
    echo "   Start the API server with: cd ../api && uvicorn main:app --host 0.0.0.0 --port 8000"
fi

# Generate notebook
python3 render_template.py --event "$EVENT_ID" --api-url "$API_URL"

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Notebook generated successfully!"
    echo "📓 Open with: jupyter notebook event_${EVENT_ID}.ipynb"
    echo "🌐 Or open in browser: http://localhost:8888/notebooks/event_${EVENT_ID}.ipynb"
    echo ""
    echo "📊 Notebook includes:"
    echo "   • Event metadata and raw data"
    echo "   • Machine learning classification"
    echo "   • Sky localization visualization"
    echo "   • Galaxy crossmatch analysis"
    echo "   • Observability predictions"
else
    echo "❌ Failed to generate notebook"
    exit 1
fi
