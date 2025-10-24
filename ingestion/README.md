# Real-Time Cosmic Data Ingestion

This directory contains scripts for ingesting real-time cosmic event data from various astronomical sources.

## Overview

The ingestion system fetches real-time data from:
- **GCN (Gamma-ray Burst Coordinate Network)**: NASA's network for GRB, neutrino, and other high-energy events
- **LIGO GraceDB**: Gravitational wave alerts from LIGO/Virgo/KAGRA
- **NASA DONKI**: Solar flare data from the Space Weather Database

## Scripts

### 1. GCN Live Ingestion (`gcn_live.py`)

Fetches real-time event metadata from NASA GCN API.

```bash
# Run continuously (default: 5-minute intervals)
python gcn_live.py

# Run once
python gcn_live.py --once

# Custom polling interval (seconds)
python gcn_live.py --poll-interval 600

# Custom API URL
python gcn_live.py --api-url http://localhost:8000
```

**Features:**
- Polls NASA GCN API every 5 minutes (configurable)
- Fetches notices from the last 24 hours
- Supports GRB, neutrino, and gravitational wave events
- Extracts coordinates and event metadata
- Normalizes data to standard format

### 2. LIGO Live Ingestion (`ligo_live.py`)

Fetches gravitational wave alerts from GraceDB API.

```bash
# Run continuously (default: 10-minute intervals)
python ligo_live.py

# With LIGO API token
python ligo_live.py --ligo-token YOUR_TOKEN

# Or set environment variable
export LIGO_API_TOKEN=your_token_here
python ligo_live.py
```

**Features:**
- Polls GraceDB API every 10 minutes (configurable)
- Fetches events from the last 7 days
- Filters for CBC (compact binary coalescence) and BURST events
- Extracts sky map coordinates and event metadata
- Requires LIGO API token for full access

### 3. Solar Live Ingestion (`solar_live.py`)

Fetches solar flare data from NASA DONKI API.

```bash
# Run continuously (default: 30-minute intervals)
python solar_live.py

# With NASA API key
python solar_live.py --nasa-key YOUR_KEY

# Or set environment variable
export NASA_API_KEY=your_key_here
python solar_live.py
```

**Features:**
- Polls NASA DONKI API every 30 minutes (configurable)
- Fetches flares from the last 7 days
- Extracts flare class, coordinates, and timing
- Converts flare class to energy estimates
- Uses DEMO_KEY by default (rate limited)

## Installation

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

### Environment Variables

- `LIGO_API_TOKEN`: LIGO GraceDB API token (optional but recommended)
- `NASA_API_KEY`: NASA API key (optional, defaults to DEMO_KEY)
- `API_URL`: Target API URL (defaults to http://localhost:8000)

### API Keys

1. **LIGO API Token**: Register at https://gracedb.ligo.org/
2. **NASA API Key**: Get free key at https://api.nasa.gov/

## Usage Examples

### Run All Ingestion Scripts

```bash
# Terminal 1: GCN events
python gcn_live.py --verbose

# Terminal 2: LIGO events  
python ligo_live.py --ligo-token YOUR_TOKEN --verbose

# Terminal 3: Solar events
python solar_live.py --nasa-key YOUR_KEY --verbose
```

### One-time Data Fetch

```bash
# Fetch recent GCN events once
python gcn_live.py --once

# Fetch recent LIGO events once
python ligo_live.py --once

# Fetch recent solar flares once
python solar_live.py --once
```

### Custom Configuration

```bash
# Custom polling intervals
python gcn_live.py --poll-interval 300    # 5 minutes
python ligo_live.py --poll-interval 600  # 10 minutes
python solar_live.py --poll-interval 1800 # 30 minutes

# Custom API endpoint
python gcn_live.py --api-url https://api.cosmicpulse.com
```

## Data Format

All scripts normalize data to a standard format:

```json
{
  "id": "unique_event_id",
  "stream": "GRB|NEUTRINO|GW|CBC|BURST|SOL",
  "event_time": "2024-01-01T12:00:00Z",
  "p_area_sqdeg": 100.5,
  "status": "active",
  "ra": 123.45,
  "dec": 67.89,
  "energy": 1e-6,
  "revision": 1,
  "raw": {
    "source": "gcn_live|ligo_live|solar_live",
    "original_data": {...}
  }
}
```

## Monitoring

Each script provides detailed logging:

```bash
# Enable verbose logging
python gcn_live.py --verbose

# Check logs
tail -f logs/gcn_live.log
```

## Error Handling

- Automatic retry on API failures
- Graceful handling of rate limits
- Duplicate event detection
- Connection timeout handling

## Performance

- **GCN**: ~5-10 events per day
- **LIGO**: ~1-5 events per month
- **Solar**: ~10-50 flares per day

## Troubleshooting

### Common Issues

1. **API Rate Limits**: Increase polling intervals
2. **Authentication Errors**: Check API keys
3. **Network Issues**: Check internet connection
4. **Duplicate Events**: Scripts track processed events

### Debug Mode

```bash
# Enable debug logging
python gcn_live.py --verbose --once
```

## Integration

The ingestion scripts integrate with the CosmicPulse API:

1. **Health Check**: `GET /health`
2. **Post Events**: `POST /events`
3. **Error Handling**: Automatic retry logic
4. **Data Validation**: Schema validation

## Security

- API keys stored in environment variables
- No sensitive data logged
- Rate limiting compliance
- Secure HTTP connections