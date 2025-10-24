#!/bin/bash
# Test script for the CosmicPulse revision system

set -e

API_URL="http://localhost:8000"
EVENT_ID=""

echo "🧪 Testing CosmicPulse Revision System"
echo "======================================"
echo ""

# Test 1: Post initial event (Rev 0)
echo "📤 Test 1: Posting initial event (Preliminary)..."
RESPONSE=$(curl -s -X POST $API_URL/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-16T14:30:00Z",
    "ra": 180.5,
    "dec": -30.25,
    "p_area_sqdeg": 250.0,
    "status": "active",
    "raw": {
      "superevent_id": "S251016test",
      "alert_type": "Preliminary",
      "far": 2.5e-7,
      "classification": {"BNS": 0.5, "NSBH": 0.3, "BBH": 0.2}
    }
  }')

EVENT_ID=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
REVISION=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['revision'])")

echo "   ✓ Event created: $EVENT_ID"
echo "   ✓ Revision: $REVISION (expected: 0)"
echo ""

# Wait a moment
sleep 1

# Test 2: Post first update (Rev 1)
echo "📤 Test 2: Posting first update..."
RESPONSE=$(curl -s -X POST $API_URL/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-16T14:30:00Z",
    "ra": 180.48,
    "dec": -30.22,
    "p_area_sqdeg": 150.0,
    "status": "active",
    "raw": {
      "superevent_id": "S251016test",
      "alert_type": "Update",
      "far": 1.8e-7,
      "classification": {"BNS": 0.6, "NSBH": 0.25, "BBH": 0.15}
    }
  }')

UPDATED_ID=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
REVISION=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['revision'])")

echo "   ✓ Event ID: $UPDATED_ID"
echo "   ✓ Revision: $REVISION (expected: 1)"
echo "   ✓ IDs match: $([ "$EVENT_ID" = "$UPDATED_ID" ] && echo "YES ✅" || echo "NO ❌")"
echo ""

# Wait a moment
sleep 1

# Test 3: Post final update (Rev 2)
echo "📤 Test 3: Posting final update..."
RESPONSE=$(curl -s -X POST $API_URL/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-16T14:30:00Z",
    "ra": 180.46,
    "dec": -30.21,
    "p_area_sqdeg": 95.0,
    "status": "active",
    "raw": {
      "superevent_id": "S251016test",
      "alert_type": "Update - Final Localization",
      "far": 1.2e-7,
      "classification": {"BNS": 0.7, "NSBH": 0.2, "BBH": 0.1}
    }
  }')

REVISION=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['revision'])")

echo "   ✓ Revision: $REVISION (expected: 2)"
echo ""

# Test 4: Fetch revision history
echo "📥 Test 4: Fetching revision history..."
curl -s $API_URL/events/$EVENT_ID/revisions | python3 -m json.tool > /tmp/revisions.json
REV_COUNT=$(cat /tmp/revisions.json | python3 -c "import sys, json; print(len(json.load(sys.stdin)['revisions']))")

echo "   ✓ Found $REV_COUNT revisions (expected: 3)"
echo ""

# Test 5: Verify revision labels
echo "📋 Test 5: Verifying revision labels..."
python3 << EOF
import json
with open('/tmp/revisions.json') as f:
    data = json.load(f)
    for rev in data['revisions']:
        print(f"   Rev {rev['rev']}: {rev['label']} ({rev['created_at']})")
EOF
echo ""

# Test 6: Check database directly
echo "🗄️  Test 6: Checking database..."
docker compose -f docker/docker-compose.yml exec -T postgres \
  psql -U cosmic -d cosmicpulse -c \
  "SELECT rev, created_at, payload->>'alert_type' as alert_type FROM alert_revisions WHERE alert_id = '$EVENT_ID' ORDER BY rev;" \
  2>/dev/null || echo "   ⚠️  Could not query database (may not be running)"
echo ""

# Summary
echo "✅ All tests completed!"
echo ""
echo "Event ID: $EVENT_ID"
echo "Web UI: http://localhost:3000/event/$EVENT_ID"
echo "API: $API_URL/events/$EVENT_ID"
echo "Revisions: $API_URL/events/$EVENT_ID/revisions"
echo ""
echo "Evolution:"
echo "  Rev 0: Preliminary    - 250.0 sq deg"
echo "  Rev 1: Update         - 150.0 sq deg"
echo "  Rev 2: Final          -  95.0 sq deg"
echo ""

