"""
Event Normalization Module
Converts various event formats to internal CosmicPulse format
"""
from datetime import datetime
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


def normalize_gcn(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize GCN (General Coordinates Network) payload to internal format
    
    Supports various GCN notice types:
    - LIGO/Virgo/KAGRA gravitational wave alerts
    - Fermi GBM gamma-ray bursts
    - Swift BAT detections
    - IceCube neutrino events
    
    Args:
        payload: Raw GCN alert payload (dict)
        
    Returns:
        Normalized event dict with standard fields:
        - stream: Source identifier
        - event_id: Unique event identifier
        - event_time: UTC timestamp of event
        - received_time: When we received it
        - ra: Right Ascension (degrees, J2000)
        - dec: Declination (degrees, J2000)
        - error_radius: Position uncertainty (degrees)
        - energy: Event energy (if applicable)
        - p_area_sqdeg: 90% probability area (sq degrees)
        - classification: Event type classification
        - significance: Detection significance
        - raw: Original payload
    """
    # Detect event type from payload
    event_type = _detect_event_type(payload)
    
    if event_type == "gravitational_wave":
        return _normalize_gw(payload)
    elif event_type == "gamma_ray_burst":
        return _normalize_grb(payload)
    elif event_type == "neutrino":
        return _normalize_neutrino(payload)
    elif event_type == "solar":
        return _normalize_solar(payload)
    else:
        return _normalize_generic(payload)


def normalize_event(stream: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize event based on stream type
    
    Args:
        stream: Stream identifier (LIGO, Fermi, Swift, IceCube, etc.)
        payload: Raw event payload
        
    Returns:
        Normalized event dict
    """
    stream_lower = stream.lower()
    
    if stream_lower in ["ligo", "virgo", "kagra", "lvk"]:
        return _normalize_gw(payload)
    elif stream_lower in ["fermi", "swift", "integral"]:
        return _normalize_grb(payload)
    elif stream_lower in ["icecube", "antares", "km3net"]:
        return _normalize_neutrino(payload)
    elif stream_lower in ["goes", "sdo", "stereo"]:
        return _normalize_solar(payload)
    else:
        return _normalize_generic(payload)


def _detect_event_type(payload: Dict[str, Any]) -> str:
    """Detect event type from payload structure"""
    # Check for gravitational wave indicators
    if any(key in payload for key in ["far", "p_astro", "HasNS", "HasRemnant"]):
        return "gravitational_wave"
    
    # Check for GRB indicators
    if any(key in payload for key in ["trigger_id", "grb_name", "fluence", "trigger_type"]):
        return "gamma_ray_burst"
    
    # Check for neutrino indicators
    if any(key in payload for key in ["neutrino_energy", "signalness", "nu_id"]):
        return "neutrino"
    
    # Check for solar indicators
    if any(key in payload for key in ["xray_class", "active_region", "goes_class"]):
        return "solar"
    
    return "generic"


def _normalize_gw(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize gravitational wave alert"""
    return {
        "stream": "LIGO",
        "event_id": payload.get("event_id", payload.get("graceid", "unknown")),
        "event_time": _parse_time(payload.get("event_time", payload.get("trigger_time"))),
        "received_time": datetime.utcnow().isoformat(),
        "ra": payload.get("ra"),
        "dec": payload.get("dec"),
        "error_radius": payload.get("error_radius"),
        "energy": None,  # Not applicable for GW
        "p_area_sqdeg": payload.get("area_90", payload.get("p_area_sqdeg")),
        "classification": payload.get("classification", {}),
        "significance": payload.get("p_astro"),
        "distance_mpc": payload.get("distance", {}).get("mean") if isinstance(
            payload.get("distance"), dict
        ) else payload.get("distance"),
        "far": payload.get("far"),  # False Alarm Rate
        "properties": {
            "has_ns": payload.get("HasNS"),
            "has_remnant": payload.get("HasRemnant"),
            "instruments": payload.get("instruments", []),
        },
        "skymap_url": payload.get("skymap_url"),
        "raw": payload,
    }


def _normalize_grb(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize gamma-ray burst alert"""
    return {
        "stream": payload.get("instrument", "Fermi"),
        "event_id": payload.get("event_id", payload.get("grb_name", payload.get("trigger_id"))),
        "event_time": _parse_time(payload.get("event_time", payload.get("trigger_time"))),
        "received_time": datetime.utcnow().isoformat(),
        "ra": payload.get("ra"),
        "dec": payload.get("dec"),
        "error_radius": payload.get("error_radius", payload.get("error")),
        "energy": _extract_energy(payload),
        "p_area_sqdeg": _calculate_area_from_error(payload.get("error_radius", 1.0)),
        "classification": {"type": "GRB", "duration": payload.get("duration", {}).get("t90")},
        "significance": payload.get("detection_significance", payload.get("snr")),
        "properties": {
            "fluence": payload.get("fluence"),
            "peak_flux": payload.get("peak_flux"),
            "duration_t90": payload.get("duration", {}).get("t90"),
            "spectral_index": payload.get("spectral_index"),
        },
        "raw": payload,
    }


def _normalize_neutrino(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize neutrino alert"""
    return {
        "stream": "IceCube",
        "event_id": payload.get("event_id", payload.get("nu_id", "unknown")),
        "event_time": _parse_time(payload.get("event_time", payload.get("detection_time"))),
        "received_time": datetime.utcnow().isoformat(),
        "ra": payload.get("ra"),
        "dec": payload.get("dec"),
        "error_radius": payload.get("error_radius", payload.get("angular_error")),
        "energy": payload.get("neutrino_energy", payload.get("energy")),
        "p_area_sqdeg": _calculate_area_from_error(
            payload.get("error_radius", payload.get("angular_error", 1.0))
        ),
        "classification": {"type": "neutrino"},
        "significance": payload.get("signalness", payload.get("significance")),
        "properties": {
            "energy_tev": payload.get("neutrino_energy"),
            "signalness": payload.get("signalness"),
        },
        "raw": payload,
    }


def _normalize_solar(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize solar event alert"""
    return {
        "stream": "GOES",
        "event_id": payload.get("event_id", f"SOL{payload.get('start_time', 'unknown')}"),
        "event_time": _parse_time(payload.get("peak_time", payload.get("event_time"))),
        "received_time": datetime.utcnow().isoformat(),
        "ra": None,  # Solar events don't have RA/Dec
        "dec": None,
        "error_radius": None,
        "energy": payload.get("integrated_flux", payload.get("energy")),
        "p_area_sqdeg": None,
        "classification": {
            "xray_class": payload.get("xray_class", payload.get("classification")),
            "optical_class": payload.get("optical_class"),
        },
        "significance": _xray_class_to_significance(payload.get("xray_class")),
        "properties": {
            "active_region": payload.get("active_region"),
            "location": payload.get("location", {}),
            "cme_association": payload.get("cme_association"),
            "cme_speed": payload.get("cme_speed"),
        },
        "raw": payload,
    }


def _normalize_generic(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize generic event (fallback)"""
    return {
        "stream": payload.get("stream", "unknown"),
        "event_id": payload.get("event_id", payload.get("id", "unknown")),
        "event_time": _parse_time(payload.get("event_time", payload.get("time"))),
        "received_time": datetime.utcnow().isoformat(),
        "ra": payload.get("ra"),
        "dec": payload.get("dec"),
        "error_radius": payload.get("error_radius", payload.get("error")),
        "energy": payload.get("energy"),
        "p_area_sqdeg": payload.get("p_area_sqdeg"),
        "classification": payload.get("classification", {}),
        "significance": payload.get("significance"),
        "raw": payload,
    }


# Helper functions

def _parse_time(time_value: Any) -> Optional[str]:
    """Parse various time formats to ISO format string"""
    if time_value is None:
        return None
    
    if isinstance(time_value, str):
        # Already a string, attempt to validate/convert
        try:
            dt = datetime.fromisoformat(time_value.replace('Z', '+00:00'))
            return dt.isoformat()
        except:
            return time_value
    
    if isinstance(time_value, datetime):
        return time_value.isoformat()
    
    if isinstance(time_value, (int, float)):
        # Assume Unix timestamp
        return datetime.fromtimestamp(time_value).isoformat()
    
    return str(time_value)


def _extract_energy(payload: Dict[str, Any]) -> Optional[float]:
    """Extract energy from various payload formats"""
    # Try direct energy field
    if "energy" in payload:
        return payload["energy"]
    
    # Try energy range (use mean)
    if "energy_range" in payload:
        energy_range = payload["energy_range"]
        if isinstance(energy_range, dict):
            min_e = energy_range.get("min", 0)
            max_e = energy_range.get("max", 0)
            return (min_e + max_e) / 2.0 if (min_e or max_e) else None
    
    # Try fluence as proxy
    if "fluence" in payload:
        return payload["fluence"]
    
    return None


def _calculate_area_from_error(error_radius_deg: float) -> float:
    """
    Calculate approximate sky area from error radius
    
    Uses circular approximation: Area = π * r^2
    """
    import math
    if error_radius_deg is None or error_radius_deg <= 0:
        return None
    return math.pi * error_radius_deg ** 2


def _xray_class_to_significance(xray_class: Optional[str]) -> Optional[float]:
    """
    Convert X-ray class to numerical significance
    
    X-ray classes: A, B, C, M, X (increasing intensity by factor of 10)
    Returns: log10 of the flux
    """
    if not xray_class or not isinstance(xray_class, str):
        return None
    
    # Parse class like "X2.3" or "M5.1"
    import re
    match = re.match(r'([ABCMX])(\d+\.?\d*)', xray_class.upper())
    if not match:
        return None
    
    class_letter, magnitude = match.groups()
    magnitude = float(magnitude)
    
    # Base significance by class
    class_base = {
        'A': -8,
        'B': -7,
        'C': -6,
        'M': -5,
        'X': -4,
    }
    
    base = class_base.get(class_letter, -6)
    return base + magnitude / 10.0

