"""
Artifact Management API
Endpoints for skymap tiles, thumbnails, and artifact manifests
"""
import os
import sys
import logging
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from db import get_db
from storage_s3 import get_storage_client

# Add parent directory to import processing module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["Artifacts"])


@router.post(
    "/{event_id}/skymap/tiles",
    summary="Generate and upload skymap tiles"
)
async def generate_skymap_tiles(
    event_id: UUID,
    fits_path: Optional[str] = Query(None, description="Local FITS path or MinIO key"),
    levels: str = Query("0,1,2,3,4", description="Comma-separated zoom levels"),
    db: Session = Depends(get_db)
):
    """
    Generate map tiles from HEALPix FITS skymap
    
    - Downloads FITS from MinIO if key provided
    - Generates tile pyramid for multiple zoom levels
    - Creates thumbnail with contour overlays
    - Uploads all tiles to MinIO
    - Registers artifacts in database
    
    Args:
        event_id: Event UUID
        fits_path: Local FITS path or MinIO key (s3://bucket/key)
        levels: Zoom levels to generate (e.g., "0,1,2,3,4")
    """
    # Check if event exists
    event_check = db.execute(
        text("SELECT id FROM alerts WHERE id = :event_id"),
        {"event_id": event_id}
    ).first()
    
    if not event_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Parse zoom levels
    try:
        zoom_levels = [int(l.strip()) for l in levels.split(',')]
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid zoom levels format. Use comma-separated integers."
        )
    
    # Get storage client
    storage = get_storage_client()
    
    # Download FITS file if it's an S3 key
    local_fits_path = fits_path
    temp_file = None
    
    if fits_path and (fits_path.startswith('s3://') or fits_path.startswith('minio://')):
        try:
            bucket, key = storage.parse_s3_url(fits_path)
            temp_file = tempfile.NamedTemporaryFile(suffix='.fits.gz', delete=False)
            temp_file.close()
            
            logger.info(f"Downloading skymap from {fits_path}")
            local_fits_path = storage.get_object(bucket, key, temp_file.name)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to download skymap: {str(e)}"
            )
    elif not fits_path:
        # Try to find skymap artifact for this event
        artifact_query = text("""
            SELECT uri FROM artifacts
            WHERE alert_id = :event_id AND type = 'skymap_fits'
            ORDER BY created_at DESC LIMIT 1
        """)
        result = db.execute(artifact_query, {"event_id": event_id}).first()
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No skymap artifact found for this event"
            )
        
        fits_path = result[0]
        
        # Download from MinIO
        bucket, key = storage.parse_s3_url(fits_path)
        temp_file = tempfile.NamedTemporaryFile(suffix='.fits.gz', delete=False)
        temp_file.close()
        local_fits_path = storage.get_object(bucket, key, temp_file.name)
    
    # Generate tiles
    try:
        from processing.skymap import generate_tiles
        
        temp_out_dir = tempfile.mkdtemp(prefix=f"tiles_{event_id}_")
        
        tile_metadata = generate_tiles(
            fits_path=local_fits_path,
            out_dir=temp_out_dir,
            event_id=str(event_id),
            levels=zoom_levels
        )
        
        # Upload tiles directory to MinIO
        tiles_dir = Path(temp_out_dir) / "tiles" / str(event_id)
        
        logger.info(f"Uploading {tile_metadata['tile_count']} tiles to MinIO...")
        
        uploaded_uris = storage.put_object_dir(
            local_dir=str(tiles_dir),
            bucket="cosmicpulse",
            prefix=f"tiles/{event_id}"
        )
        
        # Register tile manifest artifact
        import json
        manifest_data = {
            "nside": tile_metadata["nside"],
            "levels": tile_metadata["levels"],
            "tile_size": tile_metadata["tile_size"],
            "tile_count": tile_metadata["tile_count"],
            "bbox": tile_metadata["bbox"],
            "credible_regions": tile_metadata["credible_regions"],
            "scheme": tile_metadata["scheme"],
            "base_path": f"tiles/{event_id}"
        }
        
        # Insert artifact
        artifact_query = text("""
            INSERT INTO artifacts (alert_id, type, uri, meta, created_at)
            VALUES (:alert_id, :type, :uri, :meta, NOW())
            RETURNING id
        """)
        
        db.execute(artifact_query, {
            "alert_id": event_id,
            "type": "skymap_tiles",
            "uri": f"s3://cosmicpulse/tiles/{event_id}",
            "meta": json.dumps(manifest_data)
        })
        
        # Register contours artifact
        contour_data = {
            "contours": tile_metadata["contours"],
            "format": "geojson-like"
        }
        
        db.execute(artifact_query, {
            "alert_id": event_id,
            "type": "skymap_contours",
            "uri": f"s3://cosmicpulse/tiles/{event_id}/contours.json",
            "meta": json.dumps(contour_data)
        })
        
        db.commit()
        
        logger.info(f"✓ Registered tile artifacts for event {event_id}")
        
        # Cleanup temp files
        if temp_file:
            try:
                os.unlink(temp_file.name)
            except:
                pass
        
        return {
            "event_id": str(event_id),
            "tiles_generated": tile_metadata["tile_count"],
            "levels": tile_metadata["levels"],
            "uploaded_to": f"s3://cosmicpulse/tiles/{event_id}",
            "thumbnail": f"s3://cosmicpulse/tiles/{event_id}/thumb.png",
            "manifest": manifest_data
        }
        
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Processing module not available: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Tile generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tile generation failed: {str(e)}"
        )


@router.get(
    "/{event_id}/skymap/manifest",
    summary="Get skymap tile manifest"
)
async def get_skymap_manifest(
    event_id: UUID,
    presigned: bool = Query(True, description="Generate presigned URLs"),
    expires: int = Query(3600, ge=60, le=86400, description="URL expiration (seconds)"),
    db: Session = Depends(get_db)
):
    """
    Get skymap tile manifest with URLs and metadata
    
    Returns JSON manifest for web-based tile viewers:
    - Tile pyramid levels
    - Base URL (presigned or S3)
    - Contour data (50%/90%)
    - NSIDE and scheme info
    """
    # Check if event exists
    event_check = db.execute(
        text("SELECT id FROM alerts WHERE id = :event_id"),
        {"event_id": event_id}
    ).first()
    
    if not event_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Find tile manifest artifact
    artifact_query = text("""
        SELECT id, uri, meta FROM artifacts
        WHERE alert_id = :event_id AND type = 'skymap_tiles'
        ORDER BY created_at DESC LIMIT 1
    """)
    
    result = db.execute(artifact_query, {"event_id": event_id}).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No tile manifest found. Generate tiles first with POST /events/{id}/skymap/tiles"
        )
    
    manifest = result[2]  # meta column
    
    # Generate base URL for tiles
    storage = get_storage_client()
    base_uri = result[1]  # s3://cosmicpulse/tiles/{event_id}
    
    if presigned:
        # Generate presigned URL for thumbnail as example
        try:
            bucket, key_prefix = storage.parse_s3_url(base_uri)
            thumb_url = storage.get_presigned_url(
                bucket,
                f"{key_prefix}/thumb.png",
                expires=expires
            )
            
            # For tiles, we'll provide a template URL
            # Actual tile URLs would be generated client-side or on-demand
            base_url = storage.get_http_url(bucket, key_prefix)
        except Exception as e:
            logger.warning(f"Failed to generate presigned URL: {e}")
            base_url = base_uri
            thumb_url = f"{base_uri}/thumb.png"
    else:
        base_url = base_uri
        thumb_url = f"{base_uri}/thumb.png"
    
    # Get contours
    contour_query = text("""
        SELECT meta FROM artifacts
        WHERE alert_id = :event_id AND type = 'skymap_contours'
        ORDER BY created_at DESC LIMIT 1
    """)
    
    contour_result = db.execute(contour_query, {"event_id": event_id}).first()
    contours = contour_result[0]["contours"] if contour_result else {}
    
    # Build manifest response
    response = {
        "event_id": str(event_id),
        "nside": manifest.get("nside"),
        "levels": manifest.get("levels", []),
        "tile_size": manifest.get("tile_size", 256),
        "scheme": manifest.get("scheme", "equirectangular"),
        "bbox": manifest.get("bbox", {}),
        "credible_regions": manifest.get("credible_regions", {}),
        "base_url": base_url,
        "thumbnail_url": thumb_url,
        "contours": contours,
        "tile_url_template": f"{base_url}/{{level}}/{{x}}_{{y}}.png",
        "expires_in": expires if presigned else None
    }
    
    return response

