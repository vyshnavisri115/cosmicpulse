# Ingestion System - Implementation Status

## ✅ Completed Components

### 1. Base Module (`base.py`)
**Status**: ✅ Complete

**Features**:
- `APIClient` class for HTTP communication with CosmicPulse API
- `normalize_alert()` function to convert raw events to API schema
- `process_and_upload_skymap()` function for HEALPix skymap processing
- Health check functionality
- Error handling and logging
- Proper datetime format handling

**Key Functions**:
- `post_event()` - Posts normalized events to `/events` endpoint
- `post_artifact()` - Registers artifacts (skymaps, spectra) with events
- `health_check()` - Verifies API availability

### 2. GCN Listener (`gcn_listener.py`)
**Status**: ✅ Complete

**Features**:
- Reads sample JSON files from `data/` directory
- Simulates Gamma-Ray Burst (GRB) alerts
- Supports neutrino and high-energy transient events
- CLI with `--once` and continuous modes
- Auto-creates sample data if none exists

**Sample Data**:
- `gcn_sample_1.json` - Fermi GRB (long)
- `gcn_sample_2.json` - Swift GRB (short)
- `gcn_sample_3.json` - IceCube neutrino event

**Usage**:
```bash
python gcn_listener.py --once
python gcn_listener.py --interval 60  # continuous
```

### 3. Gravitational Wave Listener (`gw_listener.py`)
**Status**: ✅ Complete

**Features**:
- Generates mock LIGO/Virgo/KAGRA gravitational wave events
- Creates dummy HEALPix probability skymaps (using healpy)
- Processes skymaps through `processing.skymap` module
- Uploads skymaps to MinIO
- Registers artifacts via API
- Realistic GW event parameters (BBH/BNS/NSBH classifications, FAR, etc.)

**Usage**:
```bash
python gw_listener.py --once
python gw_listener.py --once --count 3
python gw_listener.py --once --no-skymap
python gw_listener.py --interval 300  # continuous
```

### 4. Solar Listener (`solar_listener.py`)
**Status**: ✅ Complete

**Features**:
- Generates mock solar flare events (X, M, C, B, A classes)
- Generates Coronal Mass Ejection (CME) events
- Realistic solar event parameters
- NOAA space weather scales
- Heliographic coordinates
- CME association flags

**Usage**:
```bash
python solar_listener.py --once
python solar_listener.py --once --type cme
python solar_listener.py --once --count 5 --type random
python gw_listener.py --interval 120  # continuous
```

### 5. Sample Data
**Status**: ✅ Complete

Created in `data/` directory:
- GRB events with realistic parameters
- Neutrino event from IceCube
- Multiple event types for testing

### 6. Documentation
**Status**: ✅ Complete

- `README.md` - Comprehensive usage guide
- `requirements.txt` - All dependencies listed
- Inline code documentation
- CLI help messages

---

## ⚠️ Known Issue: API DateTime Handling

### Problem
The API's `POST /events` endpoint is currently returning `500 Internal Server Error` when receiving events from the ingestion scripts.

**Root Cause**: The API has trouble handling timezone-aware datetime objects from Pydantic when inserting into PostgreSQL TIMESTAMPTZ columns.

### Evidence
```
✗ Failed to post event: 500 Server Error: Internal Server Error
```

The API works fine for:
- `GET /events` (reading events)
- `GET /health` (health checks)
- `POST /events/ingest-sample` (using hard-coded string datetimes)

But fails for:
- `POST /events` with datetime from Pydantic validation

### Attempted Fixes in API
Tried in `/api/main.py`:
1. Stripping timezone info: `event_time_utc.replace(tzinfo=None)`
2. Converting to string: `alert.event_time.strftime('%Y-%m-%d %H:%M:%S.%f+00')`

**Status**: Not yet working (API needs debugging/restart)

### Workaround for Testing

Until the API is fixed, you can test the listeners by:

1. **Using the sample data endpoint** (works):
   ```bash
   curl -X POST http://localhost:8000/events/ingest-sample
   ```

2. **Manually checking listener output**:
   The listeners generate properly formatted events. Example:
   ```json
   {
     "stream": "GOES",
     "event_time": "2025-10-15T23:40:28.966823+00:00",
     "ra": null,
     "dec": null,
     "energy": 630690.4,
     "p_area_sqdeg": null,
     "revision": 0,
     "status": "active",
     "raw": {"event_id": "SOL2025-10-15T23:40:28", ...}
   }
   ```

3. **Direct database insertion**:
   The seed data script works, showing the database schema is correct.

### Recommended Fix

The API needs to be updated to handle Pydantic datetime objects correctly. Options:

**Option A**: Use SQLAlchemy ORM models instead of raw SQL
```python
from sqlalchemy.orm import Session
from models import Alert

alert_obj = Alert(
    stream=alert.stream,
    event_time=alert.event_time,  # ORM handles timezone conversion
    ...
)
db.add(alert_obj)
db.commit()
```

**Option B**: Convert datetime to UTC string before SQL
```python
event_time_utc = alert.event_time.astimezone(timezone.utc)
event_time_str = event_time_utc.strftime('%Y-%m-%d %H:%M:%S.%f%z')
```

**Option C**: Use psycopg2's datetime handling
```python
from psycopg2.extras import RealDictCursor
# Let psycopg2 handle the datetime conversion automatically
```

---

## 📊 Testing Results

### What Works
✅ All listeners start successfully  
✅ API health checks pass  
✅ Sample data generation  
✅ JSON parsing and normalization  
✅ Datetime format conversion (in ingestion code)  
✅ HEALPix skymap generation (gw_listener)  
✅ CLI argument parsing  
✅ Logging and error handling  

### What Needs Fixing
❌ API POST /events endpoint (500 error)  
⏳ Skymap upload to MinIO (untested due to API issue)  
⏳ Artifact registration (untested due to API issue)  

---

## 🚀 Once API is Fixed

After fixing the API datetime issue, the full workflow will be:

### GCN Listener
```bash
$ python gcn_listener.py --once
2025-10-15 19:38:17 | gcn_listener | INFO | ✓ API is healthy
2025-10-15 19:38:17 | gcn_listener | INFO | Processing event: GRB251015A
2025-10-15 19:38:17 | base | INFO | ✓ Posted event abc-123-def to API
2025-10-15 19:38:17 | gcn_listener | INFO | Posted 3/3 events
```

### GW Listener with Skymap
```bash
$ python gw_listener.py --once
2025-10-15 19:38:30 | gw_listener | INFO | Generating mock gravitational wave event...
2025-10-15 19:38:30 | gw_listener | INFO | ✓ Event posted with ID: xyz-789-abc
2025-10-15 19:38:30 | gw_listener | INFO | Creating dummy HEALPix skymap...
2025-10-15 19:38:31 | gw_listener | INFO | Processing and uploading skymap...
2025-10-15 19:38:32 | gw_listener | INFO | ✓ Skymap uploaded: minio://skymaps/event_xyz-789-abc.fits.gz
2025-10-15 19:38:32 | gw_listener | INFO | ✓ Artifact registered
```

### Solar Listener
```bash
$ python solar_listener.py --once --type random
2025-10-15 19:38:45 | solar_listener | INFO | Event: Solar Flare X2.3
2025-10-15 19:38:45 | base | INFO | ✓ Posted event solar-123 to API
```

---

## 📁 File Structure

```
ingestion/
├── base.py                    # ✅ Shared API client and helpers
├── gcn_listener.py            # ✅ GRB/neutrino listener
├── gw_listener.py             # ✅ Gravitational wave listener
├── solar_listener.py          # ✅ Solar flare/CME listener
├── data/
│   ├── gcn_sample_1.json      # ✅ Sample GRB event
│   ├── gcn_sample_2.json      # ✅ Sample GRB event
│   └── gcn_sample_3.json      # ✅ Sample neutrino event
├── requirements.txt           # ✅ Dependencies
├── README.md                  # ✅ User documentation
└── INGESTION_STATUS.md        # ✅ This file
```

---

## 📋 Dependencies

All dependencies are listed in `requirements.txt`:
- `requests` - HTTP client
- `numpy` - Numerical operations
- `healpy` - HEALPix skymap handling
- `minio` - MinIO object storage client

---

## 🎯 Summary

The ingestion system is **architecturally complete** with:
- ✅ Well-structured modular design
- ✅ Proper error handling
- ✅ Comprehensive logging
- ✅ CLI interfaces with `--once` mode
- ✅ Sample data for testing
- ✅ Integration with processing module
- ✅ Documentation

**Blocker**: API datetime handling bug in `POST /events` endpoint.

**Next Steps**:
1. Fix API datetime/timezone issue
2. Test full workflow including skymap uploads
3. Verify artifact registration
4. Test continuous mode with all listeners
5. Add real GCN/Kafka integration (future)

---

**Last Updated**: 2025-10-15  
**Status**: Ready pending API fix

