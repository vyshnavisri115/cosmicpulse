#!/usr/bin/env python3
"""
Solar Listener - Mock listener for solar flare and CME events
Posts GOES/SDO-like solar alerts
"""
import os
import sys
import argparse
import time
from datetime import datetime, timezone
import random

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base import APIClient, normalize_alert, setup_logging

logger = setup_logging(name="solar_listener")


def generate_solar_flare() -> dict:
    """Generate a mock solar flare event"""
    
    # Solar flare classification (X, M, C, B, A classes)
    classes = ["X", "M", "C", "B", "A"]
    probs = [0.05, 0.15, 0.3, 0.3, 0.2]  # X-class are rarest
    
    flare_class = random.choices(classes, weights=probs)[0]
    flare_magnitude = random.uniform(1.0, 9.9)
    
    classification = f"{flare_class}{flare_magnitude:.1f}"
    
    # Event time
    event_time = datetime.now(timezone.utc).isoformat()
    
    # Peak time (a few minutes after start)
    peak_offset = random.randint(3, 15)
    
    # Active region number
    ar_number = random.randint(3800, 3900)
    
    # Coordinates on the sun (not sky coordinates)
    # Heliographic coordinates
    solar_lon = random.uniform(-90, 90)
    solar_lat = random.uniform(-30, 30)
    
    # X-ray peak flux (watts per square meter)
    flux_map = {
        "X": 1e-4,
        "M": 1e-5,
        "C": 1e-6,
        "B": 1e-7,
        "A": 1e-8
    }
    peak_flux = flux_map[flare_class] * flare_magnitude
    
    # CME association
    cme_associated = flare_class in ["X", "M"] and random.random() > 0.3
    
    raw_event = {
        "event_id": f"SOL{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')}",
        "event_type": "solar_flare",
        "classification": classification,
        "active_region": f"AR{ar_number}",
        "coordinates": {
            "heliographic_lon": solar_lon,
            "heliographic_lat": solar_lat,
            "system": "stonyhurst"
        },
        "peak_time": event_time,
        "xray_class": classification,
        "peak_flux": peak_flux,
        "goes_class": classification,
        "cme_association": cme_associated,
        "source": "GOES-16",
        "noaa_scale": get_noaa_scale(flare_class)
    }
    
    # Convert X-ray flux to energy (very rough approximation)
    # Using characteristic energy of ~1-8 Angstrom band
    energy = peak_flux * 1e10  # Arbitrary scaling
    
    # Solar events don't have RA/Dec (they're on the Sun)
    # But we can calculate Earth-facing position if needed
    
    # Normalize to API schema
    normalized = normalize_alert(
        stream="GOES",
        event_time=event_time,
        ra=None,  # No sky coordinates for solar events
        dec=None,
        energy=energy,
        p_area_sqdeg=None,  # Not applicable for solar events
        revision=0,
        status="active",
        raw=raw_event
    )
    
    return normalized


def generate_cme() -> dict:
    """Generate a mock coronal mass ejection event"""
    
    event_time = datetime.now(timezone.utc).isoformat()
    
    # CME properties
    speed = random.uniform(300, 2500)  # km/s
    angle = random.uniform(0, 360)  # degrees
    width = random.uniform(20, 360)  # degrees (halo CMEs are 360°)
    
    is_halo = width > 120
    
    raw_event = {
        "event_id": f"CME{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')}",
        "event_type": "coronal_mass_ejection",
        "speed_km_s": speed,
        "angle_deg": angle,
        "width_deg": width,
        "is_halo_cme": is_halo,
        "source": "SOHO-LASCO",
        "catalog": "CDAW",
        "earth_directed": is_halo and random.random() > 0.5
    }
    
    normalized = normalize_alert(
        stream="SOHO",
        event_time=event_time,
        ra=None,
        dec=None,
        energy=speed * 1e3,  # Use speed as proxy
        p_area_sqdeg=None,
        revision=0,
        status="active",
        raw=raw_event
    )
    
    return normalized


def get_noaa_scale(flare_class: str) -> str:
    """Get NOAA space weather scale for solar flare"""
    scale_map = {
        "X": "R5-R3",  # Extreme to strong
        "M": "R2-R1",  # Moderate to minor
        "C": "R1",     # Minor
        "B": "None",
        "A": "None"
    }
    return scale_map.get(flare_class, "None")


def post_solar_event(client: APIClient, event_type: str = "flare"):
    """Generate and post a solar event"""
    
    if event_type == "flare":
        logger.info("Generating mock solar flare...")
        event = generate_solar_flare()
        event_desc = f"Solar Flare {event['raw']['classification']}"
    else:
        logger.info("Generating mock CME...")
        event = generate_cme()
        event_desc = f"CME (speed: {event['raw']['speed_km_s']:.0f} km/s)"
    
    logger.info(f"Event: {event_desc}")
    logger.info(f"  Time: {event['event_time']}")
    logger.info(f"  Source: {event['stream']}")
    
    # Post event to API
    result = client.post_event(event)
    
    if result:
        logger.info(f"✓ Event posted with ID: {result['id']}")
        return result
    else:
        logger.error("Failed to post event")
        return None


def listen_once(client: APIClient, count: int = 1, event_type: str = "flare"):
    """Post specified number of solar events once"""
    logger.info(f"Posting {count} solar {event_type} event(s)...")
    
    posted = 0
    for i in range(count):
        if count > 1:
            logger.info(f"\n--- Event {i+1}/{count} ---")
        
        result = post_solar_event(client, event_type=event_type)
        if result:
            posted += 1
        
        # Small delay between events
        if i < count - 1:
            time.sleep(0.5)
    
    logger.info(f"\n✓ Complete. Posted {posted}/{count} events.")
    return posted


def listen_continuous(
    client: APIClient,
    interval: int = 120,
    event_type: str = "flare"
):
    """Continuously post solar events at intervals"""
    logger.info(f"Starting continuous listening (interval: {interval}s)")
    
    iteration = 0
    while True:
        try:
            iteration += 1
            logger.info(f"\n{'='*60}")
            logger.info(f"Iteration {iteration}")
            logger.info(f"{'='*60}")
            
            # Randomly choose flare or CME
            current_type = random.choice(["flare", "cme"]) if event_type == "random" else event_type
            
            post_solar_event(client, event_type=current_type)
            
            logger.info(f"\nSleeping for {interval} seconds...")
            time.sleep(interval)
            
        except KeyboardInterrupt:
            logger.info("\nStopping listener (KeyboardInterrupt)")
            break
        except Exception as e:
            logger.error(f"Error in continuous listening: {e}")
            time.sleep(5)


def main():
    parser = argparse.ArgumentParser(
        description="Solar Listener - Mock solar event ingestion"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Post event(s) once and exit"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of events to post in --once mode"
    )
    parser.add_argument(
        "--type",
        choices=["flare", "cme", "random"],
        default="flare",
        help="Type of solar event to generate"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=120,
        help="Interval between events in continuous mode (seconds)"
    )
    parser.add_argument(
        "--api-url",
        default=os.getenv("API_URL", "http://localhost:8000"),
        help="API base URL"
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
    
    logger.info("=" * 60)
    logger.info("Solar Event Listener Starting")
    logger.info(f"API URL: {args.api_url}")
    logger.info(f"Mode: {'once' if args.once else 'continuous'}")
    logger.info(f"Event type: {args.type}")
    logger.info("=" * 60)
    
    # Initialize API client
    client = APIClient(args.api_url)
    
    # Check API health
    if not client.health_check():
        logger.error("API health check failed. Is the API running?")
        sys.exit(1)
    
    logger.info("✓ API is healthy\n")
    
    # Run listener
    if args.once:
        listen_once(client, count=args.count, event_type=args.type)
    else:
        listen_continuous(client, interval=args.interval, event_type=args.type)


if __name__ == "__main__":
    import logging
    main()

