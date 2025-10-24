"""
Cross-match API
Endpoints for catalog cross-matching and host galaxy identification
"""
import os
import sys
import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from db import get_db
from storage_s3 import get_storage_client

# Add parent directory to import processing module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'processing'))

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Cross-match"])


@router.get(
    "/{event_id}/crossmatch",
    summary="Get catalog cross-matches for event"
)
async def get_event_crossmatch(
    event_id: UUID,
    radius: float = Query(2.0, ge=0.1, le=10.0, description="Search radius in degrees"),
    max_results: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    catalog: str = Query("sample", description="Catalog to use: 'sample' or 'glade'"),
    use_skymap: bool = Query(True, description="Use skymap for P(host) if available"),
    db: Session = Depends(get_db)
):
    """
    Cross-match event with galaxy catalog
    
    Returns top candidates sorted by score (combination of angular distance and skymap probability).
    
    Query Parameters:
    - radius: Search radius in degrees (0.1-10.0, default: 2.0)
    - max_results: Maximum matches to return (1-100, default: 20)
    - catalog: Catalog to use ('sample' or 'glade')
    - use_skymap: Use skymap probability for scoring if available
    
    Returns:
    - List of candidates with name, position, redshift, separation, and score
    """
    # Get event
    event_query = text("""
        SELECT id, ra, dec, p_area_sqdeg, raw
        FROM alerts
        WHERE id = :event_id
    """)
    
    event = db.execute(event_query, {"event_id": event_id}).mappings().first()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Check for coordinates
    ra = event['ra']
    dec = event['dec']
    
    if ra is None or dec is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event has no sky coordinates (RA/Dec)"
        )
    
    # Try to load skymap if use_skymap is True
    skymap_prob = None
    skymap_nside = None
    
    if use_skymap:
        # Check for skymap artifact
        skymap_query = text("""
            SELECT uri FROM artifacts
            WHERE alert_id = :event_id AND type = 'skymap_fits'
            ORDER BY created_at DESC LIMIT 1
        """)
        
        skymap_result = db.execute(skymap_query, {"event_id": event_id}).first()
        
        if skymap_result:
            try:
                import tempfile
                from processing.skymap import load_skymap
                
                storage = get_storage_client()
                bucket, key = storage.parse_s3_url(skymap_result[0])
                
                # Download skymap
                temp_file = tempfile.NamedTemporaryFile(suffix='.fits.gz', delete=False)
                temp_file.close()
                
                local_path = storage.get_object(bucket, key, temp_file.name)
                
                # Load skymap
                prob, metadata = load_skymap(local_path)
                skymap_prob = prob / prob.sum()  # Normalize
                skymap_nside = metadata['nside']
                
                logger.info(f"Loaded skymap for cross-match (NSIDE={skymap_nside})")
                
                # Cleanup
                os.unlink(local_path)
                
            except Exception as e:
                logger.warning(f"Failed to load skymap for cross-match: {e}")
                skymap_prob = None
                skymap_nside = None
    
    # Perform cross-match
    try:
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'processing'))
        from crossmatch import match_event_to_catalog
        
        # Prepare event data
        event_data = {
            'ra': ra,
            'dec': dec,
            'error_radius': radius
        }
        
        # Use the appropriate catalog
        matches = match_event_to_catalog(
            event_data=event_data,
            catalog_name=catalog,
            max_results=max_results
        )
        
        # Format response
        results = []
        for match in matches:
            # Handle different catalog formats
            if catalog == "glade":
                # GLADE+ format
                result = {
                    "name": match.get('name', 'Unknown'),
                    "ra": match['ra'],
                    "dec": match['dec'],
                    "z": match.get('z'),
                    "mag": match.get('b_mag'),
                    "j_mag": match.get('j_mag'),
                    "k_mag": match.get('k_mag'),
                    "type": "galaxy",
                    "sep_deg": match['angular_distance_arcmin'] / 60.0,
                    "sep_arcmin": match['angular_distance_arcmin'],
                    "sep_arcsec": match['angular_distance_arcmin'] * 60.0,
                    "score": match['score'],
                    "distance_mpc": match.get('distance_mpc'),
                    "distance_err_mpc": match.get('distance_err_mpc'),
                    "glade_id": match.get('glade_id')
                }
            else:
                # Sample catalog format
                result = {
                    "name": match['name'],
                    "ra": match['ra'],
                    "dec": match['dec'],
                    "z": match['z'],  # Distance in Mpc or redshift
                    "mag": match.get('mag'),
                    "type": match.get('type'),
                    "sep_deg": match['sep_deg'],
                    "sep_arcmin": match['sep_arcmin'],
                    "sep_arcsec": match['sep_arcsec'],
                    "score": match['score'],
                    "p_host": match.get('p_host')
                }
            results.append(result)
        
        logger.info(f"Returning {len(results)} cross-match candidates for event {event_id}")
        
        return results
        
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cross-match module not available: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Cross-match failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cross-match failed: {str(e)}"
        )


@router.get(
    "/catalogs/",
    summary="Get available catalogs"
)
async def get_available_catalogs():
    """
    Get information about available cross-match catalogs
    
    Returns:
    - Dictionary of available catalogs with metadata
    """
    try:
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'processing'))
        from crossmatch import get_available_catalogs
        
        catalogs = get_available_catalogs()
        
        return {
            "catalogs": catalogs,
            "total": len(catalogs)
        }
        
    except Exception as e:
        logger.error(f"Failed to get catalog info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get catalog info: {str(e)}"
        )

