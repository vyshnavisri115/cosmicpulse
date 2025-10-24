"""
Observability API
Endpoints for computing target visibility from observatories
"""
import os
import sys
import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from db import get_db

# Add parent directory to import processing module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Observability"])

# Site presets (name -> coordinates)
SITE_PRESETS = {
    "paranal": {"lat": -24.6275, "lon": -70.4044, "alt_m": 2635, "name": "Paranal Observatory"},
    "maunakea": {"lat": 19.8207, "lon": -155.4681, "alt_m": 4207, "name": "Mauna Kea"},
    "lco": {"lat": -29.0146, "lon": -70.6926, "alt_m": 2400, "name": "Las Campanas Observatory"},
    "palomar": {"lat": 33.3563, "lon": -116.8650, "alt_m": 1712, "name": "Palomar Observatory"},
    "kittpeak": {"lat": 31.9583, "lon": -111.5967, "alt_m": 2096, "name": "Kitt Peak"},
    "lapalma": {"lat": 28.7624, "lon": -17.8792, "alt_m": 2396, "name": "Roque de los Muchachos"},
    "sso": {"lat": -31.2733, "lon": 149.0661, "alt_m": 1165, "name": "Siding Spring Observatory"},
}


@router.get(
    "/{event_id}/observability",
    summary="Get event observability from observatory"
)
async def get_event_observability(
    event_id: UUID,
    site: str = Query("paranal", description="Site preset (paranal, maunakea, lco, etc.)"),
    hours: float = Query(24, ge=1, le=168, description="Duration in hours (max 7 days)"),
    db: Session = Depends(get_db)
):
    """
    Compute observability for an event from a specific site
    
    Returns altitude vs. time data including:
    - Target altitude over time
    - Sun altitude (for night/day determination)
    - Moon altitude
    
    Query Parameters:
    - site: Observatory preset (paranal, maunakea, lco, palomar, kittpeak, lapalma, sso)
    - hours: Duration to compute (1-168 hours, default: 24)
    """
    # Check if event exists
    event_query = text("""
        SELECT id, ra, dec, event_time, raw
        FROM alerts
        WHERE id = :event_id
    """)
    
    event = db.execute(event_query, {"event_id": event_id}).mappings().first()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Get event coordinates
    ra = event['ra']
    dec = event['dec']
    
    if ra is None or dec is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event has no sky coordinates (RA/Dec)"
        )
    
    # Get site coordinates
    site_lower = site.lower()
    if site_lower not in SITE_PRESETS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown site: {site}. Available: {', '.join(SITE_PRESETS.keys())}"
        )
    
    site_info = SITE_PRESETS[site_lower]
    
    # Compute visibility curve
    try:
        from processing.observability import visibility_curve
        
        # Use event time as start if available, otherwise now
        start_time = None
        if event['event_time']:
            try:
                start_time = event['event_time']
                if hasattr(start_time, 'replace'):
                    # Already a datetime
                    pass
                else:
                    # Parse if string
                    from datetime import datetime
                    start_time = datetime.fromisoformat(str(start_time).replace('Z', '+00:00'))
            except:
                start_time = None
        
        result = visibility_curve(
            ra=ra,
            dec=dec,
            site_lat=site_info['lat'],
            site_lon=site_info['lon'],
            site_alt_m=site_info['alt_m'],
            hours=hours,
            start_time=start_time
        )
        
        # Add site information to response
        result['site'] = site_info['name']
        result['site_code'] = site_lower
        result['event_id'] = str(event_id)
        result['coordinates'] = {
            'ra': ra,
            'dec': dec
        }
        
        return result
        
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Observability module not available: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Observability computation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Observability computation failed: {str(e)}"
        )

