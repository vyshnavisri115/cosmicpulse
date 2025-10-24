"""
Observability Calculation Module
Compute altitude, airmass, and dark time windows for observations
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional

import numpy as np
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation, AltAz, get_sun, get_moon
import astropy.units as u

logger = logging.getLogger(__name__)


# Pre-defined observatory locations
OBSERVATORIES = {
    "Mauna Kea": {
        "lat": 19.8207,
        "lon": -155.4681,
        "elevation": 4207,
        "timezone": "US/Hawaii",
    },
    "Palomar": {
        "lat": 33.3563,
        "lon": -116.8650,
        "elevation": 1712,
        "timezone": "America/Los_Angeles",
    },
    "La Silla": {
        "lat": -29.2563,
        "lon": -70.7380,
        "elevation": 2400,
        "timezone": "America/Santiago",
    },
    "Paranal": {
        "lat": -24.6275,
        "lon": -70.4044,
        "elevation": 2635,
        "timezone": "America/Santiago",
    },
    "Cerro Tololo": {
        "lat": -30.1692,
        "lon": -70.8064,
        "elevation": 2200,
        "timezone": "America/Santiago",
    },
    "Kitt Peak": {
        "lat": 31.9583,
        "lon": -111.5967,
        "elevation": 2096,
        "timezone": "America/Phoenix",
    },
    "Roque de los Muchachos": {
        "lat": 28.7624,
        "lon": -17.8792,
        "elevation": 2396,
        "timezone": "Atlantic/Canary",
    },
    "Siding Spring": {
        "lat": -31.2733,
        "lon": 149.0661,
        "elevation": 1165,
        "timezone": "Australia/Sydney",
    },
}


def get_observatory_location(
    name: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    elevation: Optional[float] = None,
) -> EarthLocation:
    """
    Get observatory location as EarthLocation object
    
    Args:
        name: Observatory name from pre-defined list
        lat: Latitude (degrees) if custom location
        lon: Longitude (degrees) if custom location  
        elevation: Elevation (meters) if custom location
        
    Returns:
        EarthLocation object
    """
    if name and name in OBSERVATORIES:
        obs = OBSERVATORIES[name]
        location = EarthLocation(
            lat=obs["lat"] * u.deg,
            lon=obs["lon"] * u.deg,
            height=obs["elevation"] * u.m,
        )
        logger.info(f"Using observatory: {name}")
        return location
    
    elif lat is not None and lon is not None:
        location = EarthLocation(
            lat=lat * u.deg,
            lon=lon * u.deg,
            height=(elevation or 0) * u.m,
        )
        logger.info(f"Using custom location: lat={lat}, lon={lon}")
        return location
    
    else:
        # Default to Palomar
        logger.warning("No location specified, using Palomar as default")
        return get_observatory_location(name="Palomar")


def compute_observability(
    ra: float,
    dec: float,
    observatory: str = "Palomar",
    start_time: Optional[datetime] = None,
    duration_hours: float = 24.0,
    time_resolution_minutes: float = 10.0,
    min_altitude: float = 30.0,
) -> Dict[str, Any]:
    """
    Compute observability for a sky position
    
    Args:
        ra: Right Ascension (degrees)
        dec: Declination (degrees)
        observatory: Observatory name or location dict
        start_time: Start time (UTC), defaults to now
        duration_hours: Duration to compute (hours)
        time_resolution_minutes: Time step (minutes)
        min_altitude: Minimum altitude for observation (degrees)
        
    Returns:
        Dict with observability data:
        - times: Array of datetime objects
        - altitudes: Altitude values (degrees)
        - azimuths: Azimuth values (degrees)
        - airmasses: Airmass values
        - observable: Boolean array (altitude > min_altitude)
        - max_altitude: Maximum altitude
        - transit_time: Time of transit (highest altitude)
    """
    # Get observatory location
    if isinstance(observatory, str):
        location = get_observatory_location(name=observatory)
    elif isinstance(observatory, dict):
        location = get_observatory_location(**observatory)
    else:
        location = observatory
    
    # Set up time array
    if start_time is None:
        start_time = datetime.utcnow()
    
    start = Time(start_time)
    n_points = int(duration_hours * 60 / time_resolution_minutes)
    times = start + np.linspace(0, duration_hours, n_points) * u.hour
    
    # Target coordinates
    target = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame='icrs')
    
    # Compute altitude and azimuth
    altaz_frame = AltAz(obstime=times, location=location)
    target_altaz = target.transform_to(altaz_frame)
    
    altitudes = target_altaz.alt.deg
    azimuths = target_altaz.az.deg
    
    # Compute airmass (secant formula, approximation)
    # airmass = 1 / cos(zenith_angle) for alt > 0
    zenith_angles = 90.0 - altitudes
    airmasses = np.where(
        altitudes > 0,
        1.0 / np.cos(np.radians(zenith_angles)),
        np.inf
    )
    
    # Observable flag
    observable = altitudes >= min_altitude
    
    # Find maximum altitude and transit time
    max_alt_idx = np.argmax(altitudes)
    max_altitude = altitudes[max_alt_idx]
    transit_time = times[max_alt_idx].datetime
    
    # Convert times to datetime objects
    time_array = [t.datetime for t in times]
    
    results = {
        'ra': ra,
        'dec': dec,
        'observatory': observatory,
        'times': time_array,
        'altitudes': altitudes.tolist(),
        'azimuths': azimuths.tolist(),
        'airmasses': airmasses.tolist(),
        'observable': observable.tolist(),
        'max_altitude': float(max_altitude),
        'transit_time': transit_time.isoformat(),
        'min_altitude_constraint': min_altitude,
    }
    
    logger.info(
        f"Observability computed: max_alt={max_altitude:.1f}°, "
        f"transit={transit_time.strftime('%Y-%m-%d %H:%M')}"
    )
    
    return results


def compute_dark_time_windows(
    ra: float,
    dec: float,
    observatory: str = "Palomar",
    start_time: Optional[datetime] = None,
    duration_hours: float = 24.0,
    min_altitude: float = 30.0,
    max_sun_altitude: float = -12.0,  # Astronomical twilight
    max_moon_illumination: float = 0.5,  # 50% illuminated
    min_moon_distance: float = 30.0,  # degrees
) -> Dict[str, Any]:
    """
    Compute dark time windows suitable for observations
    
    Considers:
    - Target altitude
    - Sun position (twilight)
    - Moon illumination and position
    
    Args:
        ra, dec: Target position (degrees)
        observatory: Observatory name
        start_time: Start time
        duration_hours: Duration to check
        min_altitude: Minimum target altitude
        max_sun_altitude: Maximum sun altitude (negative = below horizon)
        max_moon_illumination: Maximum acceptable moon illumination (0-1)
        min_moon_distance: Minimum moon-target distance (degrees)
        
    Returns:
        Dict with dark time windows and constraints
    """
    # Get observatory location
    location = get_observatory_location(name=observatory)
    
    # Set up time array (finer resolution for dark time)
    if start_time is None:
        start_time = datetime.utcnow()
    
    start = Time(start_time)
    times = start + np.linspace(0, duration_hours, int(duration_hours * 6)) * u.hour
    
    # Target coordinates
    target = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame='icrs')
    
    # Compute target altitude
    altaz_frame = AltAz(obstime=times, location=location)
    target_altaz = target.transform_to(altaz_frame)
    target_alt = target_altaz.alt.deg
    
    # Compute sun altitude
    sun = get_sun(times)
    sun_altaz = sun.transform_to(altaz_frame)
    sun_alt = sun_altaz.alt.deg
    
    # Compute moon position and illumination
    moon = get_moon(times)
    moon_altaz = moon.transform_to(altaz_frame)
    moon_separation = target.separation(moon).deg
    
    # Moon illumination (simplified - use phase)
    # In reality, would need more complex calculation
    moon_illumination = np.abs(np.sin(np.linspace(0, 2 * np.pi * duration_hours / 24.0, len(times))))
    
    # Determine dark time conditions
    target_up = target_alt >= min_altitude
    sun_down = sun_alt <= max_sun_altitude
    moon_ok = (moon_illumination <= max_moon_illumination) | (moon_separation >= min_moon_distance)
    
    # Combined dark time flag
    dark_time = target_up & sun_down & moon_ok
    
    # Find continuous windows
    windows = []
    in_window = False
    window_start = None
    
    for i, is_dark in enumerate(dark_time):
        if is_dark and not in_window:
            # Start of window
            in_window = True
            window_start = times[i].datetime
        elif not is_dark and in_window:
            # End of window
            in_window = False
            window_end = times[i].datetime
            duration = (window_end - window_start).total_seconds() / 3600.0
            windows.append({
                'start': window_start.isoformat(),
                'end': window_end.isoformat(),
                'duration_hours': duration,
            })
    
    # Handle window extending beyond duration
    if in_window:
        window_end = times[-1].datetime
        duration = (window_end - window_start).total_seconds() / 3600.0
        windows.append({
            'start': window_start.isoformat(),
            'end': window_end.isoformat(),
            'duration_hours': duration,
        })
    
    # Calculate total observable time
    total_dark_hours = np.sum(dark_time) * (duration_hours / len(times))
    
    results = {
        'ra': ra,
        'dec': dec,
        'observatory': observatory,
        'windows': windows,
        'total_dark_hours': float(total_dark_hours),
        'n_windows': len(windows),
        'constraints': {
            'min_altitude': min_altitude,
            'max_sun_altitude': max_sun_altitude,
            'max_moon_illumination': max_moon_illumination,
            'min_moon_distance': min_moon_distance,
        },
        'times': [t.datetime.isoformat() for t in times],
        'target_altitude': target_alt.tolist(),
        'sun_altitude': sun_alt.tolist(),
        'moon_separation': moon_separation.tolist(),
        'dark_time': dark_time.tolist(),
    }
    
    logger.info(
        f"Dark time analysis: {len(windows)} window(s), "
        f"total {total_dark_hours:.1f}h dark time"
    )
    
    return results


def get_next_observable_window(
    ra: float,
    dec: float,
    observatory: str = "Palomar",
    start_time: Optional[datetime] = None,
    search_days: int = 7,
) -> Optional[Dict[str, Any]]:
    """
    Find the next observable window for a target
    
    Args:
        ra, dec: Target position
        observatory: Observatory name
        start_time: Start search time
        search_days: How many days to search
        
    Returns:
        Dict with next window info or None if not observable
    """
    result = compute_dark_time_windows(
        ra, dec,
        observatory=observatory,
        start_time=start_time,
        duration_hours=search_days * 24,
    )
    
    windows = result.get('windows', [])
    
    if windows:
        return windows[0]  # Return first (soonest) window
    else:
        return None


def visibility_curve(
    ra: float,
    dec: float,
    site_lat: float,
    site_lon: float,
    site_alt_m: float = 0,
    hours: float = 24,
    start_time: Optional[datetime] = None,
) -> Dict[str, List]:
    """
    Compute visibility curve for geometric observability
    
    Simple altitude calculation over time with sun and moon positions.
    
    Args:
        ra: Right Ascension (degrees)
        dec: Declination (degrees)
        site_lat: Observatory latitude (degrees)
        site_lon: Observatory longitude (degrees)
        site_alt_m: Observatory altitude (meters)
        hours: Duration to compute (hours, default: 24)
        start_time: Start time (UTC), defaults to now
        
    Returns:
        Dict with arrays:
        - time: ISO formatted time strings
        - altitude: Target altitude in degrees
        - sun_altitude: Sun altitude in degrees
        - moon_altitude: Moon altitude in degrees
    """
    # Create observatory location
    location = EarthLocation(
        lat=site_lat * u.deg,
        lon=site_lon * u.deg,
        height=site_alt_m * u.m
    )
    
    # Set up time array (10 minute resolution)
    if start_time is None:
        start_time = datetime.utcnow()
    
    start = Time(start_time)
    n_points = int(hours * 6)  # 10-minute intervals
    times = start + np.linspace(0, hours, n_points) * u.hour
    
    # Target coordinates
    target = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame='icrs')
    
    # Compute target altitude
    altaz_frame = AltAz(obstime=times, location=location)
    target_altaz = target.transform_to(altaz_frame)
    target_altitude = target_altaz.alt.deg
    
    # Compute sun altitude
    sun = get_sun(times)
    sun_altaz = sun.transform_to(altaz_frame)
    sun_altitude = sun_altaz.alt.deg
    
    # Compute moon altitude
    moon = get_moon(times)
    moon_altaz = moon.transform_to(altaz_frame)
    moon_altitude = moon_altaz.alt.deg
    
    # Convert to lists for JSON serialization
    result = {
        'time': [t.datetime.isoformat() for t in times],
        'altitude': target_altitude.tolist(),
        'sun_altitude': sun_altitude.tolist(),
        'moon_altitude': moon_altitude.tolist(),
    }
    
    logger.info(
        f"Visibility curve computed: {hours}h duration, "
        f"max_alt={target_altitude.max():.1f}°"
    )
    
    return result

