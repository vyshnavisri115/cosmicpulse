# CosmicPulse API Documentation

FastAPI backend for multi-messenger astronomy event processing.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd api

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file with your configuration:

```bash
# Database
DATABASE_URL=postgresql://cosmic:cosmic@localhost:5432/cosmicpulse

# Redis
REDIS_URL=redis://localhost:6379

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=cosmic
MINIO_SECRET_KEY=cosmic123
```

### 3. Start the Server

```bash
# Using the run script
./run.sh

# Or manually
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Access the API

- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## 📋 API Endpoints

### Health Check

**GET /health**

Check API health and database connectivity.

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "database": "connected",
  "timestamp": "2025-10-13T18:00:00Z"
}
```

### List Events

**GET /events**

Retrieve a paginated list of cosmic events.

Query Parameters:
- `page` (int, default: 1) - Page number
- `page_size` (int, default: 20, max: 100) - Items per page
- `stream` (string, optional) - Filter by stream (LIGO, Fermi, GOES)
- `status` (string, optional) - Filter by status (active, retracted, superseded)

```bash
curl "http://localhost:8000/events?page=1&page_size=10&stream=LIGO"
```

Response:
```json
{
  "items": [
    {
      "id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
      "stream": "LIGO",
      "event_time": "2025-10-13T14:23:12.456Z",
      "ra": 183.67,
      "dec": -23.45,
      "energy": null,
      "p_area_sqdeg": 124.8,
      "revision": 0,
      "status": "active",
      "raw": {...}
    }
  ],
  "total": 3,
  "page": 1,
  "page_size": 10,
  "total_pages": 1
}
```

### Get Event Details

**GET /events/{event_id}**

Retrieve detailed information about a specific event including all artifacts.

```bash
curl http://localhost:8000/events/a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d
```

Response:
```json
{
  "id": "a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d",
  "stream": "LIGO",
  "event_time": "2025-10-13T14:23:12.456Z",
  "ra": 183.67,
  "dec": -23.45,
  "p_area_sqdeg": 124.8,
  "status": "active",
  "raw": {...},
  "artifacts": [
    {
      "id": "d4e5f6a7-b8c9-4d0e-1f2a-3b4c5d6e7f8a",
      "type": "skymap",
      "uri": "minio://skymaps/S251013a/bayestar.fits.gz",
      "meta": {...}
    }
  ]
}
```

### Get Event Artifacts

**GET /events/{event_id}/artifacts**

Retrieve all artifacts (skymaps, spectra, plots) for an event.

```bash
curl http://localhost:8000/events/a1b2c3d4-e5f6-4a5b-8c9d-0e1f2a3b4c5d/artifacts
```

### Ingest Event

**POST /events**

Ingest a new cosmic event alert.

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "stream": "LIGO",
    "event_time": "2025-10-13T14:23:12.456Z",
    "ra": 183.67,
    "dec": -23.45,
    "p_area_sqdeg": 124.8,
    "status": "active",
    "raw": {
      "event_id": "S251013a",
      "event_type": "gravitational_wave",
      "classification": {"BBH": 0.89}
    }
  }'
```

### Ingest Sample Data

**POST /events/ingest-sample**

Insert 3 sample cosmic events for testing (idempotent - won't duplicate).

```bash
curl -X POST http://localhost:8000/events/ingest-sample
```

Response:
```json
{
  "message": "Successfully inserted 3 sample event(s)",
  "inserted": 3,
  "total": 3
}
```

## 🏗️ Project Structure

```
api/
├── __init__.py          # Package initialization
├── main.py              # FastAPI application & routes
├── config.py            # Configuration management
├── db.py                # Database connection & session
├── schemas.py           # Pydantic models for validation
├── requirements.txt     # Python dependencies
├── pyproject.toml       # Project metadata
├── run.sh               # Start script
├── API.md               # This file
└── README.md            # Original README
```

## 🧪 Testing

### Manual Testing

```bash
# Health check
curl http://localhost:8000/health

# Insert sample data
curl -X POST http://localhost:8000/events/ingest-sample

# List events
curl http://localhost:8000/events

# Get specific event (replace with actual ID)
curl http://localhost:8000/events/{event-id}
```

### Automated Testing

```bash
pytest tests/
```

## 📊 Data Models

### AlertIn (Request)
- `stream` (str) - Source stream identifier
- `event_time` (datetime) - Event occurrence time
- `ra` (float, optional) - Right Ascension (0-360°)
- `dec` (float, optional) - Declination (-90 to 90°)
- `energy` (float, optional) - Event energy
- `p_area_sqdeg` (float, optional) - 90% probability area
- `revision` (int, default: 0) - Alert revision number
- `status` (str, default: "active") - Alert status
- `raw` (dict) - Original alert data (JSONB)

### AlertOut (Response)
All AlertIn fields plus:
- `id` (UUID) - Unique identifier
- `received_at` (datetime) - When received by system
- `created_at` (datetime) - Database creation time
- `updated_at` (datetime) - Last update time

### ArtifactOut
- `id` (UUID) - Unique identifier
- `alert_id` (UUID) - Associated alert
- `type` (str) - Artifact type (skymap, spectrum, plot, etc.)
- `uri` (str) - Storage location
- `meta` (dict, optional) - Metadata (format, size, etc.)
- `created_at` (datetime) - Creation time

## 🔧 Configuration

Configuration is managed via environment variables. See `config.py` for all options.

Key settings:
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `MINIO_ENDPOINT` - MinIO server endpoint
- `MINIO_ACCESS_KEY` - MinIO access key
- `MINIO_SECRET_KEY` - MinIO secret key

## 🚨 Error Handling

All endpoints return appropriate HTTP status codes:
- `200` - Success
- `201` - Created
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

Error response format:
```json
{
  "error": "NotFound",
  "message": "Event {id} not found",
  "detail": null
}
```

## 🔐 Security

**Development Mode:**
- CORS is enabled for localhost
- No authentication required

**Production:**
- Enable HTTPS
- Add authentication (JWT, OAuth2)
- Restrict CORS origins
- Enable rate limiting
- Use secrets management

## 📈 Performance

- Database connection pooling (10 connections, max overflow 20)
- Automatic connection health checks
- Query optimization with proper indexes
- JSONB GIN indexes for fast JSON queries

## 🔄 Next Steps

1. ✅ Basic CRUD operations
2. ⬜ WebSocket support for real-time updates
3. ⬜ Authentication & authorization
4. ⬜ Rate limiting
5. ⬜ Caching with Redis
6. ⬜ Background tasks with Celery
7. ⬜ API versioning
8. ⬜ Prometheus metrics
9. ⬜ OpenAPI schema validation
10. ⬜ Integration with ingestion services

