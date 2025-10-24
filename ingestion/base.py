"""
Base module for ingestion services
Shared helpers to POST normalized alerts to API /events
"""
import os
import sys
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import requests

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)


class APIClient:
    """Client for posting events and artifacts to CosmicPulse API"""
    
    def __init__(self, api_url: Optional[str] = None):
        """
        Initialize API client
        
        Args:
            api_url: Base URL of the API (default: http://localhost:8000)
        """
        self.api_url = api_url or os.getenv("API_URL", "http://localhost:8000")
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })
        
    def post_event(self, alert_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Post a new event alert to the API
        
        Args:
            alert_data: Normalized alert data matching AlertIn schema
            
        Returns:
            Response from API with created event or None on failure
        """
        try:
            url = f"{self.api_url}/events"
            response = self.session.post(url, json=alert_data)
            response.raise_for_status()
            
            event = response.json()
            logger.info(f"✓ Posted event {event['id']} to API")
            return event
            
        except requests.exceptions.RequestException as e:
            logger.error(f"✗ Failed to post event: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            return None
    
    def post_artifact(
        self,
        event_id: str,
        artifact_type: str,
        uri: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Register an artifact for an event
        
        Args:
            event_id: Event UUID
            artifact_type: Type of artifact (skymap, spectrum, etc.)
            uri: URI where artifact is stored (s3://, http://, etc.)
            metadata: Optional metadata about the artifact
            
        Returns:
            Response from API or None on failure
        """
        try:
            url = f"{self.api_url}/events/{event_id}/artifacts"
            
            # Send as JSON body
            artifact_data = {
                "type": artifact_type,
                "uri": uri,
                "meta": metadata or {}
            }
            
            response = self.session.post(url, json=artifact_data)
            response.raise_for_status()
            
            artifact = response.json()
            logger.info(f"✓ Registered artifact {artifact_type} for event {event_id}")
            return artifact
            
        except requests.exceptions.RequestException as e:
            # If endpoint doesn't exist yet, log but don't fail
            if hasattr(e, 'response') and e.response is not None and e.response.status_code == 404:
                logger.warning(f"Artifact endpoint not available, skipping registration")
                return None
            logger.error(f"✗ Failed to register artifact: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            return None
    
    def health_check(self) -> bool:
        """
        Check if API is accessible
        
        Returns:
            True if API is healthy, False otherwise
        """
        try:
            url = f"{self.api_url}/health"
            response = self.session.get(url, timeout=5)
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"API health check failed: {e}")
            return False


def normalize_alert(
    stream: str,
    event_time: str,
    ra: Optional[float] = None,
    dec: Optional[float] = None,
    energy: Optional[float] = None,
    p_area_sqdeg: Optional[float] = None,
    revision: int = 0,
    status: str = "active",
    raw: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Normalize alert data to API schema
    
    Args:
        stream: Event stream/source (LIGO, Fermi, GOES, etc.)
        event_time: Event time in ISO format (str or datetime)
        ra: Right ascension in degrees
        dec: Declination in degrees
        energy: Energy in keV (for EM events)
        p_area_sqdeg: Probability area in square degrees
        revision: Revision number
        status: Event status (active, retracted, superseded)
        raw: Raw event data as dict
        
    Returns:
        Normalized alert dict matching AlertIn schema
    """
    # Ensure event_time is a string in ISO format with proper timezone
    if hasattr(event_time, 'isoformat'):
        event_time = event_time.isoformat()
    
    # Ensure timezone is in the format Pydantic expects: +00:00 not +00
    if isinstance(event_time, str) and event_time.endswith('+00'):
        event_time = event_time + ':00'
    elif isinstance(event_time, str) and 'Z' in event_time:
        event_time = event_time.replace('Z', '+00:00')
    
    return {
        "stream": stream,
        "event_time": event_time,
        "ra": ra,
        "dec": dec,
        "energy": energy,
        "p_area_sqdeg": p_area_sqdeg,
        "revision": revision,
        "status": status,
        "raw": raw or {}
    }


def setup_logging(level: str = "INFO", name: Optional[str] = None):
    """
    Set up logging for ingestion services
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        name: Logger name (defaults to script name)
    """
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    if name:
        return logging.getLogger(name)
    return logging.getLogger()


def process_and_upload_skymap(
    skymap_path: str,
    event_id: str,
    client: APIClient
) -> Optional[str]:
    """
    Process skymap and upload to object storage, then register with API
    
    Args:
        skymap_path: Path to HEALPix FITS file
        event_id: Event ID to associate artifact with
        client: API client instance
        
    Returns:
        S3 URI of uploaded skymap or None on failure
    """
    try:
        from processing.skymap import process_skymap_pipeline
        
        logger.info(f"Processing skymap for event {event_id}")
        
        # Process skymap with new storage parameters
        result = process_skymap_pipeline(
            skymap_path=skymap_path,
            event_id=event_id,
            upload_storage=True,
            storage_config={
                "bucket": "cosmicpulse"
            }
        )
        
        # Register FITS skymap artifact with API
        if result.get("skymap_uri"):
            # Convert numpy types to native Python types for JSON serialization
            metadata_dict = {
                "format": "healpix_fits",
                "nside": int(result.get("metadata", {}).get("nside", 0)) if result.get("metadata", {}).get("nside") else None,
                "area_50": float(result.get("area_50", 0)) if result.get("area_50") else None,
                "area_90": float(result.get("area_90", 0)) if result.get("area_90") else None,
            }
            
            # Add credible regions with type conversion
            regions = result.get("credible_regions", {})
            if regions:
                credible_regions = {}
                for level, data in regions.items():
                    credible_regions[str(level)] = {
                        "area_sqdeg": float(data.get("area_sqdeg", 0)),
                        "n_pixels": int(data.get("n_pixels", 0))
                    }
                metadata_dict["credible_regions"] = credible_regions
            
            client.post_artifact(
                event_id=event_id,
                artifact_type="skymap_fits",
                uri=result["skymap_uri"],
                metadata=metadata_dict
            )
            
            # Register PNG thumbnail if available
            if result.get("png_uri"):
                client.post_artifact(
                    event_id=event_id,
                    artifact_type="skymap_png",
                    uri=result["png_uri"],
                    metadata={
                        "format": "png",
                        "projection": "mollweide",
                        "thumbnail": True
                    }
                )
        
        return result.get("skymap_uri")
        
    except ImportError as e:
        logger.warning(f"Processing module not available: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to process skymap: {e}")
        return None

