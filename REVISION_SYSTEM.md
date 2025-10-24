# CosmicPulse Revision System

## Overview

The CosmicPulse revision system allows events to be updated over time while preserving their complete history. This is critical for multi-messenger astronomy where alerts are often issued as **Preliminary**, then refined with **Updates**, and eventually marked as **Final** or **Retracted**.

## Database Schema

### `alert_revisions` Table

```sql
CREATE TABLE alert_revisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_id UUID NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    rev INT NOT NULL,                               -- Revision number (0, 1, 2, ...)
    payload JSONB NOT NULL,                         -- Complete alert data at this revision
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(alert_id, rev)                           -- Ensure unique revision numbers per alert
);
```

### How It Works

1. **First Alert (Rev 0)**: When a new event is ingested, it's created with `revision=0` and a snapshot is stored in `alert_revisions`.

2. **Updates (Rev 1, 2, ...)**: When an alert with the same external ID is posted again:
   - The system detects it's a revision (same `superevent_id`, `trigger_id`, `event_id`, or `id`)
   - Increments the revision number
   - Updates the main `alerts` table with new data
   - Stores the complete payload snapshot in `alert_revisions`

3. **Revision Labels**: The system automatically assigns human-readable labels:
   - `Rev 0` → **"Preliminary"**
   - `Rev 1+` with `alert_type` containing "final" → **"Final"**
   - `Rev 1+` with `alert_type` containing "retract" → **"Retraction"**
   - Otherwise → **"Update N"**

## API Endpoints

### POST `/events`

**Ingests a new event or creates a revision if the event already exists.**

**Example - Initial Alert:**
```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-16T12:00:00Z",
    "ra": 152.5,
    "dec": 25.35,
    "p_area_sqdeg": 120.5,
    "status": "active",
    "raw": {
      "superevent_id": "S251016a",
      "alert_type": "Preliminary",
      "far": 1.2e-8,
      "classification": {"BNS": 0.7, "NSBH": 0.2, "BBH": 0.1}
    }
  }'
```

**Response:**
```json
{
  "id": "a4e2ac58-77fe-46ae-8d36-bd58c2fdd51b",
  "stream": "LIGO",
  "revision": 0,
  "status": "active",
  "ra": 152.5,
  "dec": 25.35,
  "p_area_sqdeg": 120.5,
  ...
}
```

**Example - Update (Rev 1):**
```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-16T12:00:00Z",
    "ra": 152.48,
    "dec": 25.37,
    "p_area_sqdeg": 85.2,
    "status": "active",
    "raw": {
      "superevent_id": "S251016a",
      "alert_type": "Update",
      "far": 8.5e-9,
      "classification": {"BNS": 0.85, "NSBH": 0.1, "BBH": 0.05}
    }
  }'
```

**Response:**
```json
{
  "id": "a4e2ac58-77fe-46ae-8d36-bd58c2fdd51b",  // ← Same ID!
  "stream": "LIGO",
  "revision": 1,  // ← Incremented
  "status": "active",
  "ra": 152.48,  // ← Updated
  "dec": 25.37,  // ← Updated
  "p_area_sqdeg": 85.2,  // ← Updated
  "updated_at": "2025-10-16T20:03:09.983657Z",  // ← New timestamp
  ...
}
```

### GET `/events/{event_id}/revisions`

**Retrieves the complete revision history for an event.**

**Example:**
```bash
curl http://localhost:8000/events/a4e2ac58-77fe-46ae-8d36-bd58c2fdd51b/revisions
```

**Response:**
```json
{
  "event_id": "a4e2ac58-77fe-46ae-8d36-bd58c2fdd51b",
  "stream": "LIGO",
  "revisions": [
    {
      "id": "c6c482b5-521b-4a57-93bb-97d57f5a36b9",
      "rev": 0,
      "label": "Preliminary",
      "created_at": "2025-10-16T20:03:04.170713+00:00",
      "payload": {
        "superevent_id": "S251016a",
        "alert_type": "Preliminary",
        "far": 1.2e-08,
        "classification": {"BNS": 0.7, "NSBH": 0.2, "BBH": 0.1}
      }
    },
    {
      "id": "d7ad11b3-5a17-4dde-bbd4-5ed2c754ab3e",
      "rev": 1,
      "label": "Update 1",
      "created_at": "2025-10-16T20:03:09.982431+00:00",
      "payload": {
        "superevent_id": "S251016a",
        "alert_type": "Update",
        "far": 8.5e-09,
        "classification": {"BNS": 0.85, "NSBH": 0.1, "BBH": 0.05}
      }
    },
    {
      "id": "5b6697e0-660a-4088-9771-132b95c294e1",
      "rev": 2,
      "label": "Final",
      "created_at": "2025-10-16T20:03:18.068519+00:00",
      "payload": {
        "superevent_id": "S251016a",
        "alert_type": "Update - Final Localization",
        "far": 5.2e-09,
        "classification": {"BNS": 0.92, "NSBH": 0.06, "BBH": 0.02}
      }
    }
  ]
}
```

## Web UI - Revision Timeline

The event detail page (`/event/[id]`) displays a visual timeline of all revisions:

### Features

- **Timeline View**: Vertical timeline with dots and connecting lines
- **Labels**: Human-readable labels (Preliminary → Update → Final)
- **Timestamps**: Local time for each revision
- **Current Marker**: The latest revision is highlighted with a "Current" badge
- **Alert Type**: Displays the alert type from the payload (if available)

### Screenshot (Text Representation)

```
╔══════════════════════════════════════════════════════════════════╗
║ 🕐 Revision Timeline                                             ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  ●  Preliminary                           Rev 0                 ║
║  │  10/16/2025, 4:03:04 PM                • Preliminary         ║
║  │                                                               ║
║  ●  Update 1                              Rev 1                 ║
║  │  10/16/2025, 4:03:09 PM                • Update              ║
║  │                                                               ║
║  ⦿  Final                 [Current]       Rev 2                 ║
║     10/16/2025, 4:03:18 PM                • Update - Final      ║
║                                             Localization         ║
╚══════════════════════════════════════════════════════════════════╝
```

## Use Cases

### Gravitational Wave Alerts (LIGO/Virgo)

1. **Preliminary**: Initial detection, large localization area
   - Revision 0: 120 sq deg, FAR: 1.2e-8 /yr
2. **Update**: Improved localization after additional analysis
   - Revision 1: 85 sq deg, FAR: 8.5e-9 /yr
3. **Final**: Best localization with all data
   - Revision 2: 63 sq deg, FAR: 5.2e-9 /yr

### Gamma-Ray Bursts (Fermi/Swift)

1. **Flight**: Automated detection
2. **Ground**: Ground-based refinement
3. **Final**: Complete analysis with afterglow data
4. **Retraction**: If event was instrumental artifact

## Benefits

1. **Audit Trail**: Complete history of how event parameters evolved
2. **Science**: Researchers can see how localization improved over time
3. **Reproducibility**: Can recreate state of knowledge at any point
4. **Compliance**: Regulatory requirements for data provenance
5. **Follow-up**: Observers know when to re-point telescopes

## Implementation Files

- `storage/models.sql` - Database schema with `alert_revisions` table
- `api/main.py` - Ingestion logic and revision endpoint
- `web/lib/api.ts` - TypeScript types and fetch functions
- `web/pages/event/[id].tsx` - Timeline UI component

## Testing

```bash
# 1. Apply schema
cd /Users/srivyshnavikampelli/Desktop/workspace/cosmicpulse
docker compose -f docker/docker-compose.yml exec -T postgres \
  psql -U cosmic -d cosmicpulse < storage/models.sql

# 2. Post initial event (Rev 0)
curl -X POST http://localhost:8000/events -H "Content-Type: application/json" -d '{...}'

# 3. Post update (Rev 1)
curl -X POST http://localhost:8000/events -H "Content-Type: application/json" -d '{...}'

# 4. Fetch revision history
curl http://localhost:8000/events/{event_id}/revisions

# 5. View in web UI
open http://localhost:3000/event/{event_id}
```

## Status

✅ **Complete**

- Database schema with `alert_revisions` table
- API ingestion logic detects and creates revisions
- API endpoint to retrieve revision history
- Web UI displays timeline with labels
- Tested with LIGO-like events (Preliminary → Update → Final)

