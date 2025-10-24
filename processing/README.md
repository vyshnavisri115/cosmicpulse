# Processing Pipelines

Data processing and analysis pipelines for cosmic events.

## Structure

```
processing/
├── normalize.py         # Event normalization and standardization
├── skymap.py            # Sky localization map processing
├── crossmatch.py        # Cross-match with catalogs
├── observability.py     # Calculate observability and follow-up priority
├── priority_score.py    # Event prioritization algorithm
├── pipelines/           # Orchestrated processing pipelines
│   ├── gravitational_wave.py
│   ├── solar_event.py
│   └── base_pipeline.py
├── utils/               # Processing utilities
│   ├── coordinates.py   # Coordinate transformations
│   ├── probability.py   # Probability calculations
│   └── astro_utils.py   # Astronomical utilities
├── config.py
├── requirements.txt
└── tests/
```

## Components

### Normalize
Standardizes events from different sources into a unified format:
- Coordinate system normalization (ICRS, Galactic, etc.)
- Time format standardization (UTC, MJD, GPS)
- Uncertainty representation
- Metadata extraction

### Skymap
Processes localization probability maps:
- Parse HEALPix FITS files
- Generate contour levels (50%, 90%, 95%)
- Calculate sky area and distance estimates
- Render visualization data

### Crossmatch
Matches events with astronomical catalogs:
- Galaxy catalogs (GLADE+, GLADE)
- Star catalogs (Gaia, 2MASS)
- Known transient databases
- Archival observations
- Calculate spatial and temporal coincidence

### Observability
Calculates follow-up observation feasibility:
- Altitude and airmass for observatories
- Moon distance and illumination
- Sun distance (twilight constraints)
- Weather predictions
- Telescope availability

### Priority Score
Assigns priority scores based on:
- Scientific significance
- Localization quality
- Multi-messenger coincidence
- Novelty and rarity
- Observability window

## Getting Started

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Process an event through the pipeline
python -m pipelines.gravitational_wave --event-id GW12345
```

## Pipeline Workflow

```
Raw Event
    ↓
Normalize
    ↓
Skymap Processing (if applicable)
    ↓
Crossmatch with Catalogs
    ↓
Calculate Observability
    ↓
Assign Priority Score
    ↓
Store Results & Trigger Alerts
```

## Dependencies

- `astropy`: Astronomical calculations
- `healpy`: HEALPix sky map operations
- `numpy`, `scipy`: Numerical processing
- `astroquery`: Catalog queries
- `skyfield`: Observability calculations

## Configuration

```env
# Catalog data sources
GLADE_CATALOG_PATH=/data/catalogs/glade_plus.fits
GAIA_CATALOG_PATH=/data/catalogs/gaia_dr3/

# Processing parameters
MAX_CROSSMATCH_RADIUS=10.0  # degrees
OBSERVABILITY_HORIZON=30.0   # degrees altitude
PRIORITY_THRESHOLD=0.5

# Observatory locations (lat, lon, elevation)
OBSERVATORIES=observatory1:lat,lon,elev;observatory2:lat,lon,elev
```

## Example Usage

```python
from pipelines.gravitational_wave import GWPipeline

pipeline = GWPipeline()
result = pipeline.process(event_data)

print(f"Sky area (90%): {result.sky_area_90} sq deg")
print(f"Distance: {result.distance_mean} ± {result.distance_std} Mpc")
print(f"Top galaxies: {result.crossmatched_galaxies[:5]}")
print(f"Priority score: {result.priority_score}")
```

