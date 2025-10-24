"""
Catalog Cross-matching Module
Match cosmic events with astronomical catalogs
"""
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import csv

import numpy as np

# Import GLADE+ cross-matching
try:
    from crossmatch_glade import crossmatch_glade, get_glade_catalog_info
    GLADE_AVAILABLE = True
except ImportError:
    GLADE_AVAILABLE = False
    logger.warning("GLADE+ cross-matching not available")

logger = logging.getLogger(__name__)


def load_catalog(catalog_path: str) -> List[Dict[str, Any]]:
    """
    Load catalog from CSV file
    
    Expected CSV columns:
    - name: Source name
    - ra: Right Ascension (degrees)
    - dec: Declination (degrees)
    - distance: Distance (Mpc, optional)
    - type: Object type (galaxy, star, etc.)
    - magnitude: Apparent magnitude (optional)
    
    Args:
        catalog_path: Path to CSV catalog file
        
    Returns:
        List of catalog entries (dicts)
    """
    catalog = []
    
    try:
        with open(catalog_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Convert numeric fields
                entry = {
                    'name': row.get('name', 'Unknown'),
                    'ra': float(row['ra']),
                    'dec': float(row['dec']),
                    'distance': float(row['distance']) if row.get('distance') else None,
                    'type': row.get('type', 'unknown'),
                    'magnitude': float(row['magnitude']) if row.get('magnitude') else None,
                }
                
                # Add any extra fields
                for key, value in row.items():
                    if key not in entry:
                        entry[key] = value
                
                catalog.append(entry)
        
        logger.info(f"Loaded {len(catalog)} entries from {catalog_path}")
        return catalog
        
    except Exception as e:
        logger.error(f"Failed to load catalog {catalog_path}: {e}")
        raise


def angular_distance(
    ra1: float, dec1: float,
    ra2: float, dec2: float
) -> float:
    """
    Calculate angular distance between two sky positions
    
    Uses haversine formula for great circle distance
    
    Args:
        ra1, dec1: First position (degrees)
        ra2, dec2: Second position (degrees)
        
    Returns:
        Angular distance in degrees
    """
    # Convert to radians
    ra1_rad = np.radians(ra1)
    dec1_rad = np.radians(dec1)
    ra2_rad = np.radians(ra2)
    dec2_rad = np.radians(dec2)
    
    # Haversine formula
    delta_ra = ra2_rad - ra1_rad
    delta_dec = dec2_rad - dec1_rad
    
    a = (np.sin(delta_dec / 2) ** 2 +
         np.cos(dec1_rad) * np.cos(dec2_rad) * np.sin(delta_ra / 2) ** 2)
    
    c = 2 * np.arcsin(np.sqrt(a))
    
    # Convert back to degrees
    return np.degrees(c)


def crossmatch_galaxies(
    ra: float,
    dec: float,
    catalog: Optional[List[Dict[str, Any]]] = None,
    catalog_path: Optional[str] = None,
    max_distance: float = 10.0,
    max_results: int = 10,
) -> List[Dict[str, Any]]:
    """
    Cross-match event position with galaxy catalog
    
    Args:
        ra: Event Right Ascension (degrees)
        dec: Event Declination (degrees)
        catalog: Pre-loaded catalog (optional)
        catalog_path: Path to catalog CSV (used if catalog not provided)
        max_distance: Maximum angular distance (degrees)
        max_results: Maximum number of results to return
        
    Returns:
        List of matched catalog entries, sorted by angular distance
        Each entry includes:
        - All catalog fields
        - angular_distance: Distance from event (degrees)
        - angular_distance_arcmin: Distance in arcminutes
    """
    # Load catalog if not provided
    if catalog is None:
        if catalog_path is None:
            # Use default sample catalog
            catalog_path = _create_sample_catalog()
        catalog = load_catalog(catalog_path)
    
    # Calculate distances for all catalog entries
    matches = []
    
    for entry in catalog:
        try:
            dist = angular_distance(ra, dec, entry['ra'], entry['dec'])
            
            if dist <= max_distance:
                match = entry.copy()
                match['angular_distance'] = dist
                match['angular_distance_arcmin'] = dist * 60.0
                match['angular_distance_arcsec'] = dist * 3600.0
                matches.append(match)
        except Exception as e:
            logger.warning(f"Failed to compute distance for {entry.get('name')}: {e}")
            continue
    
    # Sort by distance
    matches.sort(key=lambda x: x['angular_distance'])
    
    # Limit results
    matches = matches[:max_results]
    
    logger.info(f"Found {len(matches)} matches within {max_distance}° of RA={ra}, Dec={dec}")
    
    return matches


def crossmatch_with_error(
    ra: float,
    dec: float,
    error_radius: float,
    catalog: Optional[List[Dict[str, Any]]] = None,
    catalog_path: Optional[str] = None,
    confidence_level: float = 0.90,
    max_results: int = 20,
) -> List[Dict[str, Any]]:
    """
    Cross-match with position uncertainty
    
    Accounts for error radius in determining potential associations
    
    Args:
        ra, dec: Event position (degrees)
        error_radius: Position uncertainty (degrees)
        catalog: Pre-loaded catalog
        catalog_path: Path to catalog CSV
        confidence_level: Confidence level for error circle
        max_results: Maximum results
        
    Returns:
        List of potential matches with probability scores
    """
    # Search radius includes error
    search_radius = error_radius * 3.0  # Conservative search
    
    # Get matches within search radius
    matches = crossmatch_galaxies(
        ra, dec,
        catalog=catalog,
        catalog_path=catalog_path,
        max_distance=search_radius,
        max_results=max_results * 2,  # Get more for filtering
    )
    
    # Calculate association probability
    for match in matches:
        dist = match['angular_distance']
        
        # Simple Gaussian probability
        # P(association) ∝ exp(-(dist²)/(2*σ²))
        sigma = error_radius / 2.0  # Approximate
        prob = np.exp(-(dist ** 2) / (2 * sigma ** 2))
        
        match['association_probability'] = prob
        match['within_error_circle'] = dist <= error_radius
    
    # Sort by probability
    matches.sort(key=lambda x: x['association_probability'], reverse=True)
    
    # Limit results
    matches = matches[:max_results]
    
    return matches


def crossmatch(
    ra: float,
    dec: float,
    radius_deg: float = 2.0,
    catalog_path: Optional[str] = None,
    max_results: int = 20,
    skymap_prob: Optional[np.ndarray] = None,
    skymap_nside: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Cross-match event position with galaxy catalog
    
    Returns top N candidates by angular distance with simple prior score.
    Optionally estimates P(host) using skymap probability near each candidate.
    
    Args:
        ra: Event Right Ascension (degrees)
        dec: Event Declination (degrees)
        radius_deg: Search radius (degrees, default: 2.0)
        catalog_path: Path to catalog CSV (uses sample if None)
        max_results: Maximum number of results
        skymap_prob: Optional HEALPix probability array
        skymap_nside: NSIDE parameter if skymap provided
        
    Returns:
        List of candidates with fields:
        - name, ra, dec, z (redshift/distance), mag
        - sep_arcmin: Angular separation in arcminutes
        - score: Simple prior score based on separation
        - p_host: Probability of being host (if skymap provided)
    """
    # Load catalog
    if catalog_path is None:
        catalog_path = _create_sample_catalog()
    
    catalog = load_catalog(catalog_path)
    
    # Calculate distances and filter
    matches = []
    eps = 0.01  # Small epsilon to avoid division by zero
    
    for entry in catalog:
        try:
            dist_deg = angular_distance(ra, dec, entry['ra'], entry['dec'])
            
            if dist_deg <= radius_deg:
                # Calculate simple prior score: 1 / (sep + eps)
                score = 1.0 / (dist_deg + eps)
                
                match = {
                    'name': entry['name'],
                    'ra': entry['ra'],
                    'dec': entry['dec'],
                    'z': entry.get('distance', entry.get('z')),  # Distance in Mpc or redshift
                    'mag': entry.get('magnitude'),
                    'type': entry.get('type', 'unknown'),
                    'sep_deg': dist_deg,
                    'sep_arcmin': dist_deg * 60.0,
                    'sep_arcsec': dist_deg * 3600.0,
                    'score': score,
                }
                
                # Estimate P(host) from skymap if available
                if skymap_prob is not None and skymap_nside is not None:
                    try:
                        p_host = estimate_host_probability(
                            entry['ra'],
                            entry['dec'],
                            skymap_prob,
                            skymap_nside,
                            aperture_deg=0.1  # Small aperture around galaxy
                        )
                        match['p_host'] = p_host
                        # Combine score with skymap probability
                        match['score'] = score * (1.0 + p_host * 100)  # Weight skymap probability
                    except Exception as e:
                        logger.warning(f"Failed to compute p_host for {entry['name']}: {e}")
                        match['p_host'] = None
                else:
                    match['p_host'] = None
                
                matches.append(match)
                
        except Exception as e:
            logger.warning(f"Failed to process {entry.get('name')}: {e}")
            continue
    
    # Sort by score (descending)
    matches.sort(key=lambda x: x['score'], reverse=True)
    
    # Limit results
    matches = matches[:max_results]
    
    logger.info(f"Cross-match found {len(matches)} candidates within {radius_deg}° of ({ra:.2f}, {dec:.2f})")
    
    return matches


def estimate_host_probability(
    galaxy_ra: float,
    galaxy_dec: float,
    skymap_prob: np.ndarray,
    nside: int,
    aperture_deg: float = 0.1
) -> float:
    """
    Estimate probability that a galaxy is the host using skymap
    
    Computes average probability in a small aperture around the galaxy position.
    
    Args:
        galaxy_ra: Galaxy RA (degrees)
        galaxy_dec: Galaxy Dec (degrees)
        skymap_prob: HEALPix probability array (normalized)
        nside: NSIDE parameter
        aperture_deg: Aperture radius (degrees)
        
    Returns:
        Estimated host probability (0-1)
    """
    try:
        import healpy as hp
        
        # Convert galaxy position to HEALPix pixel
        theta = np.radians(90.0 - galaxy_dec)
        phi = np.radians(galaxy_ra)
        center_pix = hp.ang2pix(nside, theta, phi)
        
        # Get pixels within aperture
        vec = hp.ang2vec(theta, phi)
        pixels_in_aperture = hp.query_disc(
            nside,
            vec,
            np.radians(aperture_deg),
            inclusive=True
        )
        
        # Average probability in aperture
        if len(pixels_in_aperture) > 0:
            p_host = np.mean(skymap_prob[pixels_in_aperture])
        else:
            p_host = skymap_prob[center_pix]
        
        return float(p_host)
        
    except Exception as e:
        logger.error(f"Failed to estimate host probability: {e}")
        return 0.0


def _create_sample_catalog() -> str:
    """
    Create a sample galaxy catalog for testing
    
    Returns:
        Path to created CSV file
    """
    import tempfile
    
    # Sample galaxies (some real, some fictional for testing)
    sample_data = [
        # Famous nearby galaxies
        {"name": "M31 (Andromeda)", "ra": 10.68, "dec": 41.27, "z": 0.78, "distance": 0.78, "type": "spiral", "magnitude": 3.44},
        {"name": "M33 (Triangulum)", "ra": 23.46, "dec": 30.66, "z": 0.84, "distance": 0.84, "type": "spiral", "magnitude": 5.72},
        {"name": "LMC", "ra": 80.89, "dec": -69.76, "z": 0.05, "distance": 0.05, "type": "irregular", "magnitude": 0.9},
        {"name": "SMC", "ra": 13.16, "dec": -72.80, "z": 0.06, "distance": 0.06, "type": "irregular", "magnitude": 2.7},
        {"name": "M87 (Virgo A)", "ra": 187.71, "dec": 12.39, "z": 16.4, "distance": 16.4, "type": "elliptical", "magnitude": 8.6},
        
        # More distant galaxies
        {"name": "NGC1068", "ra": 40.67, "dec": -0.01, "z": 14.4, "distance": 14.4, "type": "spiral", "magnitude": 8.87},
        {"name": "NGC4258", "ra": 184.74, "dec": 47.30, "z": 7.2, "distance": 7.2, "type": "spiral", "magnitude": 8.4},
        {"name": "NGC5128 (Cen A)", "ra": 201.37, "dec": -43.02, "z": 3.8, "distance": 3.8, "type": "elliptical", "magnitude": 6.84},
        {"name": "NGC1313", "ra": 49.57, "dec": -66.50, "z": 4.13, "distance": 4.13, "type": "spiral", "magnitude": 9.0},
        {"name": "NGC6744", "ra": 287.44, "dec": -63.86, "z": 9.4, "distance": 9.4, "type": "spiral", "magnitude": 8.3},
        
        # Additional galaxies for coverage
        {"name": "NGC253", "ra": 11.89, "dec": -25.29, "z": 3.5, "distance": 3.5, "type": "spiral", "magnitude": 7.1},
        {"name": "NGC300", "ra": 13.72, "dec": -37.68, "z": 2.0, "distance": 2.0, "type": "spiral", "magnitude": 8.1},
        {"name": "M81", "ra": 148.89, "dec": 69.07, "z": 3.6, "distance": 3.6, "type": "spiral", "magnitude": 6.94},
        {"name": "M82", "ra": 148.97, "dec": 69.68, "z": 3.5, "distance": 3.5, "type": "irregular", "magnitude": 8.41},
        {"name": "M51", "ra": 202.47, "dec": 47.20, "z": 8.0, "distance": 8.0, "type": "spiral", "magnitude": 8.4},
        
        # Test galaxies near typical GW positions
        {"name": "TEST_GAL_001", "ra": 180.0, "dec": -20.0, "z": 100.0, "distance": 100.0, "type": "spiral", "magnitude": 12.0},
        {"name": "TEST_GAL_002", "ra": 45.0, "dec": 12.0, "z": 50.0, "distance": 50.0, "type": "elliptical", "magnitude": 11.5},
        {"name": "TEST_GAL_003", "ra": 183.5, "dec": -23.0, "z": 420.0, "distance": 420.0, "type": "spiral", "magnitude": 13.2},
        {"name": "TEST_GAL_004", "ra": 184.2, "dec": -24.1, "z": 380.0, "distance": 380.0, "type": "spiral", "magnitude": 13.5},
        {"name": "TEST_GAL_005", "ra": 182.9, "dec": -22.8, "z": 450.0, "distance": 450.0, "type": "elliptical", "magnitude": 14.1},
        
        # Additional galaxies for broader sky coverage
        {"name": "NGC1", "ra": 5.0, "dec": 27.7, "z": 60.0, "distance": 60.0, "type": "spiral", "magnitude": 12.2},
        {"name": "NGC2", "ra": 95.0, "dec": -15.0, "z": 75.0, "distance": 75.0, "type": "elliptical", "magnitude": 11.8},
        {"name": "NGC3", "ra": 220.0, "dec": 35.0, "z": 90.0, "distance": 90.0, "type": "spiral", "magnitude": 12.5},
        {"name": "NGC4", "ra": 310.0, "dec": -55.0, "z": 110.0, "distance": 110.0, "type": "irregular", "magnitude": 13.1},
        
        # Galaxies distributed across all quadrants
        {"name": "GAL_Q1", "ra": 45.0, "dec": 30.0, "z": 200.0, "distance": 200.0, "type": "spiral", "magnitude": 13.5},
        {"name": "GAL_Q2", "ra": 135.0, "dec": 30.0, "z": 200.0, "distance": 200.0, "type": "spiral", "magnitude": 13.5},
        {"name": "GAL_Q3", "ra": 225.0, "dec": -30.0, "z": 200.0, "distance": 200.0, "type": "spiral", "magnitude": 13.5},
        {"name": "GAL_Q4", "ra": 315.0, "dec": -30.0, "z": 200.0, "distance": 200.0, "type": "spiral", "magnitude": 13.5},
        
        # Galaxies near RA~150°, Dec~25° (typical GW event positions)
        {"name": "HOST_CANDIDATE_A", "ra": 152.3, "dec": 25.1, "z": 410.0, "distance": 410.0, "type": "spiral", "magnitude": 13.8},
        {"name": "HOST_CANDIDATE_B", "ra": 152.8, "dec": 25.6, "z": 430.0, "distance": 430.0, "type": "elliptical", "magnitude": 14.2},
        {"name": "HOST_CANDIDATE_C", "ra": 151.9, "dec": 24.8, "z": 395.0, "distance": 395.0, "type": "spiral", "magnitude": 13.5},
        {"name": "HOST_CANDIDATE_D", "ra": 153.1, "dec": 26.0, "z": 450.0, "distance": 450.0, "type": "spiral", "magnitude": 14.5},
        {"name": "DISTANT_GAL_1", "ra": 150.5, "dec": 23.2, "z": 520.0, "distance": 520.0, "type": "irregular", "magnitude": 15.0},
    ]
    
    # Create temporary CSV file
    temp_file = tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.csv',
        delete=False,
        prefix='galaxy_catalog_'
    )
    
    # Write CSV
    writer = csv.DictWriter(temp_file, fieldnames=['name', 'ra', 'dec', 'z', 'distance', 'type', 'magnitude'])
    writer.writeheader()
    writer.writerows(sample_data)
    temp_file.close()
    
    logger.info(f"Created sample catalog with {len(sample_data)} galaxies at {temp_file.name}")
    return temp_file.name


# Global catalog cache
_catalog_cache = None
_catalog_path = None


def get_cached_catalog() -> List[Dict[str, Any]]:
    """Get or create cached catalog"""
    global _catalog_cache, _catalog_path
    
    if _catalog_cache is None:
        _catalog_path = _create_sample_catalog()
        _catalog_cache = load_catalog(_catalog_path)
    
    return _catalog_cache


def crossmatch_glade_catalog(
    ra: float,
    dec: float,
    radius_deg: float = 0.1,
    max_results: int = 10
) -> List[Dict[str, Any]]:
    """
    Cross-match with GLADE+ galaxy catalog
    
    Args:
        ra: Right ascension in degrees
        dec: Declination in degrees
        radius_deg: Search radius in degrees
        max_results: Maximum number of results
        
    Returns:
        List of matching galaxies from GLADE+ catalog
    """
    if not GLADE_AVAILABLE:
        logger.error("GLADE+ cross-matching not available")
        return []
    
    try:
        return crossmatch_glade(ra, dec, radius_deg, max_results)
    except Exception as e:
        logger.error(f"GLADE+ cross-matching failed: {e}")
        return []


def get_available_catalogs() -> Dict[str, Dict[str, Any]]:
    """
    Get information about available catalogs
    
    Returns:
        Dictionary of catalog information
    """
    catalogs = {
        "sample": {
            "name": "Sample Galaxy Catalog",
            "description": "Small sample catalog for testing",
            "size": "~50 galaxies",
            "coverage": "All sky",
            "available": True
        }
    }
    
    if GLADE_AVAILABLE:
        try:
            glade_info = get_glade_catalog_info()
            catalogs["glade"] = {
                "name": "GLADE+ Galaxy Catalog",
                "description": "Comprehensive galaxy catalog with ~3M galaxies",
                "size": f"{glade_info.get('total_galaxies', 'Unknown')} galaxies",
                "coverage": "All sky",
                "magnitude_limit": f"< {glade_info.get('magnitude_range', {}).get('max', 'Unknown')}",
                "redshift_limit": f"< {glade_info.get('redshift_range', {}).get('max', 'Unknown')}",
                "available": glade_info.get('status') == 'loaded'
            }
        except Exception as e:
            logger.warning(f"Could not get GLADE+ catalog info: {e}")
            catalogs["glade"] = {
                "name": "GLADE+ Galaxy Catalog",
                "description": "Comprehensive galaxy catalog with ~3M galaxies",
                "size": "~3M galaxies",
                "coverage": "All sky",
                "available": False,
                "error": str(e)
            }
    
    return catalogs


# Convenience function for API
def match_event_to_catalog(
    event_data: Dict[str, Any],
    catalog_path: Optional[str] = None,
    catalog_name: str = "sample",
    max_results: int = 10,
) -> List[Dict[str, Any]]:
    """
    High-level function to match event with catalog
    
    Args:
        event_data: Event dict with 'ra', 'dec', and optional 'error_radius'
        catalog_path: Path to catalog (uses default if None)
        catalog_name: Name of catalog to use ('sample' or 'glade')
        max_results: Max number of results
        
    Returns:
        List of matched catalog entries
    """
    ra = event_data.get('ra')
    dec = event_data.get('dec')
    
    if ra is None or dec is None:
        logger.warning("Event has no position (ra/dec), cannot crossmatch")
        return []
    
    # Use GLADE+ catalog if requested
    if catalog_name == "glade":
        if not GLADE_AVAILABLE:
            logger.warning("GLADE+ catalog not available, falling back to sample catalog")
            catalog_name = "sample"
        else:
            radius_deg = event_data.get('error_radius', 0.1)
            return crossmatch_glade_catalog(ra, dec, radius_deg, max_results)
    
    # Use sample catalog or custom catalog
    error_radius = event_data.get('error_radius')
    
    if error_radius and error_radius > 0:
        # Use error-aware matching
        return crossmatch_with_error(
            ra, dec, error_radius,
            catalog_path=catalog_path,
            max_results=max_results,
        )
    else:
        # Simple distance-based matching
        return crossmatch_galaxies(
            ra, dec,
            catalog_path=catalog_path,
            max_results=max_results,
        )

