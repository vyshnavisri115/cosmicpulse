#!/usr/bin/env python3
"""
GCN Listener - Mock listener that reads sample JSONs from data/ and posts them
Simulates gamma-ray burst (GRB) and other transient alerts
"""
import os
import sys
import json
import argparse
import time
from pathlib import Path
from datetime import datetime, timezone

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base import APIClient, normalize_alert, setup_logging

logger = setup_logging(name="gcn_listener")


def load_sample_events(data_dir: Path):
    """Load sample GCN-like events from JSON files"""
    events = []
    
    if not data_dir.exists():
        logger.warning(f"Data directory {data_dir} does not exist")
        return events
    
    for json_file in data_dir.glob("gcn_*.json"):
        try:
            with open(json_file, 'r') as f:
                event = json.load(f)
                events.append(event)
                logger.info(f"Loaded sample event from {json_file.name}")
        except Exception as e:
            logger.error(f"Failed to load {json_file}: {e}")
    
    return events


def create_default_samples(data_dir: Path):
    """Create default GRB sample events if none exist"""
    data_dir.mkdir(exist_ok=True, parents=True)
    
    samples = [
        {
            "event_id": "GRB251015A",
            "trigger_id": 750123456,
            "event_type": "gamma_ray_burst",
            "instrument": "Fermi-GBM",
            "ra": 123.456,
            "dec": -12.345,
            "error_radius": 5.2,
            "energy_range": {"min": 50, "max": 300, "unit": "keV"},
            "duration": {"t90": 23.4, "unit": "seconds"},
            "detection_significance": 15.8,
            "classification": "long_grb",
            "notice_type": "Ground"
        },
        {
            "event_id": "GRB251015B",
            "trigger_id": 750123457,
            "event_type": "gamma_ray_burst",
            "instrument": "Swift-BAT",
            "ra": 234.567,
            "dec": 45.678,
            "error_radius": 3.1,
            "energy_range": {"min": 15, "max": 150, "unit": "keV"},
            "duration": {"t90": 1.2, "unit": "seconds"},
            "detection_significance": 12.3,
            "classification": "short_grb",
            "notice_type": "Alert"
        }
    ]
    
    for i, sample in enumerate(samples):
        filename = data_dir / f"gcn_sample_{i+1}.json"
        if not filename.exists():
            with open(filename, 'w') as f:
                json.dump(sample, f, indent=2)
            logger.info(f"Created sample file: {filename}")


def parse_gcn_event(raw_event: dict) -> dict:
    """Parse raw GCN event to normalized format"""
    
    # Generate event time
    event_time = datetime.now(timezone.utc).isoformat()
    
    # Calculate probability area from error radius
    import math
    error_radius = raw_event.get("error_radius", 5.0)
    p_area_sqdeg = math.pi * (error_radius ** 2)
    
    # Normalize to API schema
    normalized = normalize_alert(
        stream="Fermi" if "Fermi" in raw_event.get("instrument", "") else "Swift",
        event_time=event_time,
        ra=raw_event.get("ra"),
        dec=raw_event.get("dec"),
        energy=raw_event.get("energy_range", {}).get("max", 100.0) * 1000,  # Convert to eV
        p_area_sqdeg=p_area_sqdeg,
        revision=0,
        status="active",
        raw=raw_event
    )
    
    return normalized


def post_with_fits(client: APIClient, fits_path: Path, ra: float, dec: float, error_radius: float = 5.0):
    """Post a GRB event with FITS skymap"""
    import math
    
    logger.info(f"Creating GRB event with FITS skymap: {fits_path}")
    
    # Calculate probability area from error radius
    p_area_sqdeg = math.pi * (error_radius ** 2)
    
    # Create event
    event_time = datetime.now(timezone.utc).isoformat()
    
    raw_event = {
        "event_id": f"GRB{datetime.now(timezone.utc).strftime('%y%m%d')}A",
        "trigger_id": int(time.time()),
        "event_type": "gamma_ray_burst",
        "instrument": "Fermi-GBM",
        "ra": ra,
        "dec": dec,
        "error_radius": error_radius,
        "energy_range": {"min": 50, "max": 300, "unit": "keV"},
        "duration": {"t90": 23.4, "unit": "seconds"},
        "detection_significance": 15.8,
        "classification": "long_grb",
        "notice_type": "Ground",
        "skymap_file": str(fits_path)
    }
    
    normalized = normalize_alert(
        stream="GCN",
        event_time=event_time,
        ra=ra,
        dec=dec,
        energy=200.0 * 1000,  # 200 keV in eV
        p_area_sqdeg=p_area_sqdeg,
        revision=0,
        status="active",
        raw=raw_event
    )
    
    # Post event
    result = client.post_event(normalized)
    if not result:
        logger.error("Failed to post event")
        return None
    
    event_id = result["id"]
    logger.info(f"✓ Event posted with ID: {event_id}")
    
    # Upload skymap and trigger tile generation
    if fits_path.exists():
        logger.info(f"Uploading FITS skymap and generating tiles...")
        from base import process_and_upload_skymap
        
        minio_uri = process_and_upload_skymap(
            skymap_path=str(fits_path),
            event_id=event_id,
            client=client
        )
        
        if minio_uri:
            logger.info(f"✓ Skymap processed and tiles generated: {minio_uri}")
        else:
            logger.warning("Skymap processing failed")
    
    return result


def listen_once(client: APIClient, data_dir: Path, fits_path: Path = None):
    """Process all sample events once"""
    
    # If FITS path provided, use it directly
    if fits_path and fits_path.exists():
        logger.info(f"Using FITS file: {fits_path}")
        # Extract RA/Dec from filename or use defaults
        result = post_with_fits(
            client,
            fits_path,
            ra=123.456,
            dec=-12.345,
            error_radius=3.0
        )
        return 1 if result else 0
    
    # Otherwise process sample JSON files
    events = load_sample_events(data_dir)
    
    if not events:
        logger.info("No sample events found, creating defaults...")
        create_default_samples(data_dir)
        events = load_sample_events(data_dir)
    
    posted = 0
    for event in events:
        logger.info(f"Processing event: {event.get('event_id', 'unknown')}")
        
        # Parse and normalize
        normalized = parse_gcn_event(event)
        
        # Post to API
        result = client.post_event(normalized)
        if result:
            posted += 1
        
        # Small delay between posts
        time.sleep(0.5)
    
    logger.info(f"Posted {posted}/{len(events)} events")
    return posted


def listen_continuous(client: APIClient, data_dir: Path, interval: int = 60):
    """Continuously monitor and post events"""
    logger.info(f"Starting continuous listening (interval: {interval}s)")
    
    iteration = 0
    while True:
        try:
            iteration += 1
            logger.info(f"--- Iteration {iteration} ---")
            
            listen_once(client, data_dir)
            
            logger.info(f"Sleeping for {interval} seconds...")
            time.sleep(interval)
            
        except KeyboardInterrupt:
            logger.info("Stopping listener (KeyboardInterrupt)")
            break
        except Exception as e:
            logger.error(f"Error in continuous listening: {e}")
            time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description="GCN Listener - Mock GRB event ingestion")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process events once and exit"
    )
    parser.add_argument(
        "--fits",
        type=Path,
        help="Path to FITS skymap file to upload"
    )
    parser.add_argument(
        "--post",
        "--api-url",
        dest="api_url",
        default=os.getenv("API_URL", "http://localhost:8000"),
        help="API base URL (e.g., http://localhost:8000/events)"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Interval between checks in continuous mode (seconds)"
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).parent / "data",
        help="Directory containing sample JSON files"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log level"
    )
    
    args = parser.parse_args()
    
    # Update log level
    logger.setLevel(getattr(logging, args.log_level))
    
    # Clean up API URL if it has /events appended
    api_url = args.api_url.rstrip('/').replace('/events', '')
    
    logger.info("=" * 60)
    logger.info("GCN Listener Starting")
    logger.info(f"API URL: {api_url}")
    if args.fits:
        logger.info(f"FITS file: {args.fits}")
    else:
        logger.info(f"Data directory: {args.data_dir}")
    logger.info(f"Mode: {'once' if args.once else 'continuous'}")
    logger.info("=" * 60)
    
    # Initialize API client
    client = APIClient(api_url)
    
    # Check API health
    if not client.health_check():
        logger.error("API health check failed. Is the API running?")
        sys.exit(1)
    
    logger.info("✓ API is healthy\n")
    
    # Run listener
    if args.once:
        posted = listen_once(client, args.data_dir, fits_path=args.fits)
        logger.info(f"\n✓ Complete. Posted {posted} event(s).")
    else:
        listen_continuous(client, args.data_dir, args.interval)


if __name__ == "__main__":
    import logging
    main()

