#!/bin/bash
# Render notebooks for all recent events with skymaps

API_URL="${API_URL:-http://localhost:8000}"

echo "=================================================="
echo "CosmicPulse - Batch Notebook Renderer"
echo "=================================================="
echo "API URL: $API_URL"
echo

# Check if API is available
if ! curl -s -f "$API_URL/health" > /dev/null 2>&1; then
    echo "✗ API is not available at $API_URL"
    echo "  Make sure the API is running."
    exit 1
fi

echo "✓ API is healthy"
echo

# Get events with artifacts
echo "Fetching events with artifacts..."
EVENT_IDS=$(curl -s "$API_URL/events" | python3 -c "
import sys, json
data = json.load(sys.stdin)
# Print event IDs that might have artifacts (LIGO stream)
for item in data.get('items', []):
    if item.get('stream') == 'LIGO':
        print(item['id'])
" 2>/dev/null)

if [ -z "$EVENT_IDS" ]; then
    echo "No LIGO events found with potential artifacts"
    exit 0
fi

# Count events
EVENT_COUNT=$(echo "$EVENT_IDS" | wc -l | tr -d ' ')
echo "Found $EVENT_COUNT LIGO event(s) to process"
echo

# Render notebooks
COUNT=0
while IFS= read -r event_id; do
    if [ ! -z "$event_id" ]; then
        COUNT=$((COUNT + 1))
        echo "[$COUNT/$EVENT_COUNT] Rendering notebook for $event_id..."
        
        if python render_template.py "$event_id" --api-url "$API_URL" 2>&1 | grep -q "✓ Notebook rendered"; then
            echo "  ✓ Success"
        else
            echo "  ✗ Failed"
        fi
    fi
done <<< "$EVENT_IDS"

echo
echo "=================================================="
echo "✓ Batch rendering complete"
echo "  Generated: $COUNT notebook(s)"
echo "=================================================="
echo
echo "To open all notebooks:"
echo "  jupyter lab"
echo

