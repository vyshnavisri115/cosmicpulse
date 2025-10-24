#!/usr/bin/env python3
"""
Gravitational Wave Listener - Mock listener for LIGO/Virgo/KAGRA events
Posts GW-like alerts with dummy HEALPix skymaps
"""
import os
import sys
import argparse
import time
import tempfile
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from base import APIClient, normalize_alert, setup_logging, process_and_upload_skymap

logger = setup_logging(name="gw_listener")


def create_dummy_healpix_skymap(nside: int = 64) -> str:
    """
    Create a dummy HEALPix skymap for testing
    
    Args:
        nside: HEALPix resolution parameter (power of 2)
        
    Returns:
        Path to temporary FITS file
    """
    try:
        import healpy as hp
        
        # Calculate number of pixels
        npix = hp.nside2npix(nside)
        
        # Create probability map with a Gaussian "blob" as the signal
        # Center at some arbitrary sky position
        ra_center = 180.0  # degrees
        dec_center = -30.0  # degrees
        
        # Convert to theta, phi (healpy uses colatitude and longitude)
        theta_center = np.radians(90.0 - dec_center)
        phi_center = np.radians(ra_center)
        
        # Get pixel centers
        theta, phi = hp.pix2ang(nside, np.arange(npix))
        
        # Calculate angular distance from center
        vec_center = hp.ang2vec(theta_center, phi_center)
        vecs = hp.ang2vec(theta, phi)
        
        # Dot product gives cosine of angular distance
        cos_dist = np.dot(vecs, vec_center)
        ang_dist = np.arccos(np.clip(cos_dist, -1, 1))
        
        # Create Gaussian probability distribution
        sigma = np.radians(10.0)  # 10 degree spread
        prob = np.exp(-0.5 * (ang_dist / sigma) ** 2)
        
        # Add some noise
        prob += np.random.uniform(0, 0.1, size=npix)
        
        # Normalize
        prob = prob / prob.sum()
        
        # Create temporary FITS file
        temp_file = tempfile.NamedTemporaryFile(
            suffix=".fits.gz",
            delete=False,
            prefix="gw_skymap_"
        )
        temp_file.close()
        
        # Write HEALPix map
        hp.write_map(temp_file.name, prob, overwrite=True, nest=False)
        
        logger.info(f"Created dummy HEALPix skymap: {temp_file.name}")
        logger.info(f"  nside={nside}, npix={npix}")
        logger.info(f"  center: RA={ra_center:.2f}°, Dec={dec_center:.2f}°")
        
        return temp_file.name
        
    except ImportError:
        logger.error("healpy not installed, cannot create skymap")
        return None
    except Exception as e:
        logger.error(f"Failed to create dummy skymap: {e}")
        return None


def generate_gw_event(event_number: int = 1) -> dict:
    """Generate a mock gravitational wave event"""
    
    # Event ID
    event_date = datetime.now(timezone.utc).strftime("%y%m%d")
    event_id = f"S{event_date}{chr(96 + event_number)}"  # S251015a, S251015b, etc.
    
    # Sky position (will be refined with skymap)
    ra = np.random.uniform(0, 360)
    dec = np.random.uniform(-90, 90)
    
    # Probability area (rough estimate, will be refined from skymap)
    p_area = np.random.uniform(50, 500)
    
    # Generate event
    event_time = datetime.now(timezone.utc).isoformat()
    
    # Binary classification probabilities
    classifications = {
        "BBH": np.random.uniform(0.5, 0.95),
        "BNS": np.random.uniform(0.01, 0.3),
        "NSBH": np.random.uniform(0.01, 0.2),
        "Terrestrial": np.random.uniform(0.0, 0.05)
    }
    # Normalize
    total = sum(classifications.values())
    classifications = {k: v/total for k, v in classifications.items()}
    
    raw_event = {
        "event_id": event_id,
        "event_type": "gravitational_wave",
        "detector": "LIGO-Hanford,LIGO-Livingston,Virgo",
        "instruments": ["H1", "L1", "V1"],
        "classification": classifications,
        "far": float(np.random.uniform(1e-10, 1e-7)),  # False alarm rate
        "distance": {
            "mean": float(np.random.uniform(100, 1000)),  # Mpc
            "std": float(np.random.uniform(50, 300)),
            "unit": "Mpc"
        },
        "p_astro": float(np.random.uniform(0.95, 0.9999)),  # Astrophysical probability
        "notice_type": "Preliminary",
        "network_snr": float(np.random.uniform(8, 20))
    }
    
    # Normalize to API schema
    normalized = normalize_alert(
        stream="LIGO",
        event_time=event_time,
        ra=ra,
        dec=dec,
        energy=None,  # GW events don't have energy
        p_area_sqdeg=p_area,
        revision=0,
        status="active",
        raw=raw_event
    )
    
    return normalized


def post_with_fits(client: APIClient, fits_path: Path, ra: float, dec: float, p_area: float = 200.0):
    """Post a GW event with FITS skymap"""
    
    logger.info(f"Creating GW event with FITS skymap: {fits_path}")
    
    # Create event
    event_time = datetime.now(timezone.utc).isoformat()
    event_date = datetime.now(timezone.utc).strftime("%y%m%d")
    event_id = f"S{event_date}test"
    
    # Binary classification probabilities
    classifications = {
        "BBH": 0.45,
        "BNS": 0.35,
        "NSBH": 0.15,
        "Terrestrial": 0.05
    }
    
    raw_event = {
        "superevent_id": event_id,
        "event_type": "gravitational_wave",
        "detector": "LIGO-Hanford,LIGO-Livingston,Virgo",
        "instruments": ["H1", "L1", "V1"],
        "classification": classifications,
        "far": float(np.random.uniform(1e-9, 1e-7)),
        "distance": {
            "mean": 410.0,
            "std": 180.0,
            "unit": "Mpc"
        },
        "p_astro": 0.9876,
        "alert_type": "Preliminary",
        "network_snr": 12.5,
        "skymap_file": str(fits_path)
    }
    
    normalized = normalize_alert(
        stream="LIGO",
        event_time=event_time,
        ra=ra,
        dec=dec,
        energy=None,
        p_area_sqdeg=p_area,
        revision=0,
        status="active",
        raw=raw_event
    )
    
    # Post event
    result = client.post_event(normalized)
    if not result:
        logger.error("Failed to post event")
        return None
    
    api_event_id = result["id"]
    logger.info(f"✓ Event posted with ID: {api_event_id}")
    
    # Upload skymap and trigger tile generation
    if fits_path.exists():
        logger.info(f"Uploading FITS skymap and generating tiles...")
        minio_uri = process_and_upload_skymap(
            skymap_path=str(fits_path),
            event_id=api_event_id,
            client=client
        )
        
        if minio_uri:
            logger.info(f"✓ Skymap processed and tiles generated: {minio_uri}")
        else:
            logger.warning("Skymap processing failed")
    
    return result


def post_gw_event_with_skymap(client: APIClient, with_skymap: bool = True, fits_path: Path = None):
    """Generate and post a GW event, optionally with skymap"""
    
    # If FITS path provided, use it
    if fits_path and fits_path.exists():
        return post_with_fits(
            client,
            fits_path,
            ra=180.5,
            dec=-30.25,
            p_area=200.0
        )
    
    logger.info("Generating mock gravitational wave event...")
    
    # Generate event
    event = generate_gw_event()
    event_id_raw = event["raw"]["event_id"]
    
    logger.info(f"Event: {event_id_raw}")
    logger.info(f"  RA: {event['ra']:.2f}°, Dec: {event['dec']:.2f}°")
    logger.info(f"  P_area: {event['p_area_sqdeg']:.1f} deg²")
    logger.info(f"  FAR: {event['raw']['far']:.2e}")
    
    # Post event to API
    result = client.post_event(event)
    
    if not result:
        logger.error("Failed to post event")
        return None
    
    api_event_id = result["id"]
    logger.info(f"✓ Event posted with ID: {api_event_id}")
    
    # Generate and upload skymap
    if with_skymap:
        logger.info("Creating dummy HEALPix skymap...")
        skymap_path = create_dummy_healpix_skymap(nside=64)
        
        if skymap_path:
            logger.info("Processing and uploading skymap...")
            minio_uri = process_and_upload_skymap(
                skymap_path=skymap_path,
                event_id=api_event_id,
                client=client
            )
            
            if minio_uri:
                logger.info(f"✓ Skymap uploaded: {minio_uri}")
            else:
                logger.warning("Skymap processing failed or disabled")
            
            # Clean up temp file
            try:
                os.unlink(skymap_path)
            except:
                pass
    
    return result


def listen_once(client: APIClient, count: int = 1, with_skymap: bool = True, fits_path: Path = None):
    """Post specified number of GW events once"""
    logger.info(f"Posting {count} gravitational wave event(s)...")
    
    posted = 0
    for i in range(count):
        if count > 1:
            logger.info(f"\n--- Event {i+1}/{count} ---")
        
        result = post_gw_event_with_skymap(client, with_skymap=with_skymap, fits_path=fits_path)
        if result:
            posted += 1
        
        # Small delay between events
        if i < count - 1:
            time.sleep(1)
    
    logger.info(f"\n✓ Complete. Posted {posted}/{count} events.")
    return posted


def listen_continuous(
    client: APIClient,
    interval: int = 300,
    with_skymap: bool = True
):
    """Continuously post GW events at intervals"""
    logger.info(f"Starting continuous listening (interval: {interval}s)")
    
    iteration = 0
    while True:
        try:
            iteration += 1
            logger.info(f"\n{'='*60}")
            logger.info(f"Iteration {iteration}")
            logger.info(f"{'='*60}")
            
            post_gw_event_with_skymap(client, with_skymap=with_skymap)
            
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
        description="GW Listener - Mock gravitational wave event ingestion"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Post event(s) once and exit"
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
        "--count",
        type=int,
        default=1,
        help="Number of events to post in --once mode"
    )
    parser.add_argument(
        "--no-skymap",
        action="store_true",
        help="Skip skymap generation and upload"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="Interval between events in continuous mode (seconds)"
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
    logger.info("Gravitational Wave Listener Starting")
    logger.info(f"API URL: {api_url}")
    if args.fits:
        logger.info(f"FITS file: {args.fits}")
    logger.info(f"Mode: {'once' if args.once else 'continuous'}")
    logger.info(f"Skymap: {'disabled' if args.no_skymap else 'enabled'}")
    logger.info("=" * 60)
    
    # Initialize API client
    client = APIClient(api_url)
    
    # Check API health
    if not client.health_check():
        logger.error("API health check failed. Is the API running?")
        sys.exit(1)
    
    logger.info("✓ API is healthy\n")
    
    # Run listener
    with_skymap = not args.no_skymap
    
    if args.once:
        listen_once(client, count=args.count, with_skymap=with_skymap, fits_path=args.fits)
    else:
        listen_continuous(client, interval=args.interval, with_skymap=with_skymap)


if __name__ == "__main__":
    import logging
    main()

