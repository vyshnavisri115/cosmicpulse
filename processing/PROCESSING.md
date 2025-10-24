# CosmicPulse Processing Modules

Data processing pipelines for multi-messenger astronomy events.

## 📋 Modules

### 1. `normalize.py` - Event Normalization

Converts various event formats to a standardized internal format.

**Key Functions:**
- `normalize_gcn(payload)` - Normalize GCN alerts
- `normalize_event(stream, payload)` - Normalize based on stream type

**Supported Event Types:**
- Gravitational waves (LIGO/Virgo/KAGRA)
- Gamma-ray bursts (Fermi/Swift/INTEGRAL)
- Neutrino events (IceCube/ANTARES)
- Solar flares (GOES/SDO)

**Example:**
```python
from processing.normalize import normalize_gcn

payload = {
    "event_id": "S251013a",
    "trigger_time": "2025-10-13T14:23:12.456Z",
    "ra": 183.67,
    "dec": -23.45,
    "classification": {"BBH": 0.89},
    # ... more fields
}

normalized = normalize_gcn(payload)
# Returns standardized dict with:
# - stream, event_id, event_time
# - ra, dec, error_radius
# - energy, p_area_sqdeg
# - classification, significance
# - raw (original payload)
```

**Output Format:**
```python
{
    "stream": "LIGO",
    "event_id": "S251013a",
    "event_time": "2025-10-13T14:23:12.456000+00:00",
    "received_time": "2025-10-13T23:00:00",
    "ra": 183.67,
    "dec": -23.45,
    "error_radius": null,
    "energy": null,
    "p_area_sqdeg": 124.8,
    "classification": {...},
    "significance": 0.99,
    "raw": {...}
}
```

---

### 2. `skymap.py` - Skymap Processing

Load, process, and visualize HEALPix probability skymaps.

**Key Functions:**
- `load_skymap(filepath)` - Load HEALPix FITS file
- `compute_credible_regions(prob, levels)` - Calculate 50%, 90%, 95% regions
- `export_skymap_png(prob, output_path)` - Generate PNG visualization
- `process_skymap_pipeline(...)` - Complete processing pipeline
- `upload_to_minio(...)` - Upload to MinIO storage

**Example:**
```python
from processing.skymap import process_skymap_pipeline

result = process_skymap_pipeline(
    skymap_path="event_skymap.fits.gz",
    event_id="S251013a",
    upload_minio=True,
    minio_config={
        'endpoint': 'localhost:9000',
        'access_key': 'cosmic',
        'secret_key': 'cosmic123',
        'bucket': 'skymaps'
    }
)

print(f"50% area: {result['area_50']:.1f} sq deg")
print(f"90% area: {result['area_90']:.1f} sq deg")
print(f"PNG: {result['png_uri']}")
```

**Features:**
- HEALPix FITS file loading
- Credible region computation (50%, 90%, 95%)
- Mollweide/Cartesian/Orthographic projections
- Automatic contour plotting
- MinIO integration for artifact storage

---

### 3. `crossmatch.py` - Catalog Cross-matching

Match events with astronomical catalogs to find potential host galaxies or counterparts.

**Key Functions:**
- `load_catalog(catalog_path)` - Load CSV catalog
- `crossmatch_galaxies(ra, dec, ...)` - Find nearby galaxies
- `crossmatch_with_error(ra, dec, error_radius, ...)` - Error-aware matching
- `angular_distance(ra1, dec1, ra2, dec2)` - Calculate angular separation

**Example:**
```python
from processing.crossmatch import crossmatch_galaxies

matches = crossmatch_galaxies(
    ra=183.67,
    dec=-23.45,
    max_distance=10.0,  # degrees
    max_results=10
)

for match in matches:
    print(f"{match['name']}: {match['angular_distance']:.3f}° away")
    print(f"  Distance: {match['distance']} Mpc")
    print(f"  Type: {match['type']}")
```

**Catalog Format (CSV):**
```csv
name,ra,dec,distance,type,magnitude
M31,10.68,41.27,0.78,spiral,3.44
NGC1068,40.67,-0.01,14.4,spiral,8.87
...
```

**Features:**
- Angular distance calculation (haversine formula)
- Position uncertainty handling
- Association probability scoring
- Sample galaxy catalog included
- Extensible to any CSV catalog

---

### 4. `observability.py` - Observability Calculations

Compute when and where a target is observable from ground-based observatories.

**Key Functions:**
- `compute_observability(ra, dec, observatory, ...)` - Altitude vs time
- `compute_dark_time_windows(...)` - Find observable dark time
- `get_observatory_location(name)` - Get observatory coordinates
- `get_next_observable_window(...)` - Find next opportunity

**Pre-defined Observatories:**
- Mauna Kea, Palomar, La Silla, Paranal
- Cerro Tololo, Kitt Peak, Roque de los Muchachos
- Siding Spring

**Example:**
```python
from processing.observability import (
    compute_observability,
    compute_dark_time_windows
)

# Compute altitude over 24 hours
obs = compute_observability(
    ra=183.67,
    dec=-23.45,
    observatory="Palomar",
    duration_hours=24.0,
    min_altitude=30.0
)

print(f"Max altitude: {obs['max_altitude']:.1f}°")
print(f"Transit time: {obs['transit_time']}")

# Find dark time windows
dark = compute_dark_time_windows(
    ra=183.67,
    dec=-23.45,
    observatory="Palomar",
    duration_hours=24.0,
    max_sun_altitude=-12.0,  # Astronomical twilight
    max_moon_illumination=0.5
)

print(f"Dark time: {dark['total_dark_hours']:.1f} hours")
for window in dark['windows']:
    print(f"  {window['start']} - {window['end']}")
```

**Features:**
- Altitude and azimuth calculation
- Airmass computation
- Sun position (twilight constraints)
- Moon position and illumination
- Dark time window identification
- Multiple observatory support
- Custom location support

---

## 🚀 Installation

```bash
cd processing
pip install -r requirements.txt
```

**Dependencies:**
- numpy, scipy - Scientific computing
- astropy - Astronomical calculations
- healpy - HEALPix operations
- fitsio - FITS file handling
- matplotlib - Visualization
- minio - Object storage

---

## 📊 Example Usage

See `examples.py` for complete examples:

```bash
cd /path/to/cosmicpulse
python3 processing/examples.py
```

---

## 🔗 Integration with API

These modules are designed to be called from the FastAPI backend:

```python
# In API endpoint
from processing.normalize import normalize_gcn
from processing.crossmatch import crossmatch_galaxies
from processing.observability import compute_observability

@app.post("/events/process")
async def process_event(event_data: dict):
    # Normalize
    normalized = normalize_gcn(event_data)
    
    # Crossmatch
    if normalized.get('ra') and normalized.get('dec'):
        matches = crossmatch_galaxies(
            ra=normalized['ra'],
            dec=normalized['dec'],
            max_results=10
        )
        
        # Compute observability
        obs = compute_observability(
            ra=normalized['ra'],
            dec=normalized['dec'],
            observatory="Palomar"
        )
        
        return {
            "normalized": normalized,
            "crossmatches": matches,
            "observability": obs
        }
```

---

## 🧪 Testing

Run the examples to test all modules:

```bash
# Test all modules
python3 processing/examples.py

# Test individual modules
python3 -c "from processing.normalize import normalize_gcn; print('OK')"
python3 -c "from processing.crossmatch import crossmatch_galaxies; print('OK')"
python3 -c "from processing.observability import compute_observability; print('OK')"
python3 -c "from processing.skymap import load_skymap; print('OK')"
```

---

## 📁 Directory Structure

```
processing/
├── __init__.py              # Module exports
├── normalize.py             # Event normalization
├── skymap.py                # HEALPix processing
├── crossmatch.py            # Catalog matching
├── observability.py         # Observability calculations
├── config.py                # Configuration
├── requirements.txt         # Dependencies
├── examples.py              # Usage examples
├── PROCESSING.md            # This file
├── README.md                # Original README
├── data/                    # Data directory (created automatically)
├── cache/                   # Cache directory
└── output/                  # Output directory
```

---

## 🔧 Configuration

Edit `config.py` or set environment variables:

```bash
# MinIO
export MINIO_ENDPOINT=localhost:9000
export MINIO_ACCESS_KEY=cosmic
export MINIO_SECRET_KEY=cosmic123

# Default observatory
export DEFAULT_OBSERVATORY=Palomar

# Logging
export LOG_LEVEL=INFO
```

---

## 🎯 Future Enhancements

- [ ] Real-time skymap streaming
- [ ] Advanced probability calculations
- [ ] Multi-catalog cross-matching
- [ ] Machine learning classification
- [ ] Distributed processing with Dask
- [ ] GPU acceleration for large skymaps
- [ ] Advanced visualization (3D)
- [ ] Integration with VOEvent protocols

---

## 📚 References

- **HEALPix**: https://healpix.sourceforge.io/
- **Astropy**: https://www.astropy.org/
- **GCN**: https://gcn.nasa.gov/
- **LIGO/Virgo**: https://www.ligo.org/

