"""
CosmicPulse FastAPI Application
Multi-messenger astronomy event processing API
"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
import uuid
import logging

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from config import settings
from db import get_db, check_db_connection
from storage_s3 import get_storage_client
from schemas import (
    HealthCheck,
    AlertIn,
    AlertOut,
    AlertWithArtifacts,
    ArtifactOut,
    PaginatedResponse,
    ErrorResponse,
)

# Import artifacts router
try:
    from artifacts import router as artifacts_router
    ARTIFACTS_AVAILABLE = True
except ImportError as e:
    logger = logging.getLogger(__name__)
    logger.warning(f"Artifacts module not available: {e}")
    ARTIFACTS_AVAILABLE = False

# Import observability router
try:
    from observability import router as observability_router
    OBSERVABILITY_AVAILABLE = True
except ImportError as e:
    logger = logging.getLogger(__name__)
    logger.warning(f"Observability module not available: {e}")
    OBSERVABILITY_AVAILABLE = False

# Import crossmatch router
try:
    from crossmatch import router as crossmatch_router
    CROSSMATCH_AVAILABLE = True
except ImportError as e:
    logger = logging.getLogger(__name__)
    logger.warning(f"Crossmatch module not available: {e}")
    CROSSMATCH_AVAILABLE = False


# ============================================
# FastAPI Application
# ============================================

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Real-time multi-messenger astronomy event processing and notification platform",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include artifacts router if available
if ARTIFACTS_AVAILABLE:
    app.include_router(artifacts_router)

# Include observability router if available
if OBSERVABILITY_AVAILABLE:
    app.include_router(observability_router)

# Include crossmatch router if available
if CROSSMATCH_AVAILABLE:
    app.include_router(crossmatch_router)

# Include classification router if available
try:
    from classify import router as classify_router
    CLASSIFICATION_AVAILABLE = True
    app.include_router(classify_router, tags=["classification"])
except ImportError as e:
    print(f"Warning: Classification module not available: {e}")
    CLASSIFICATION_AVAILABLE = False


# ============================================
# Health Check
# ============================================

@app.get(
    "/health",
    response_model=HealthCheck,
    tags=["Health"],
    summary="Health check endpoint"
)
async def health_check(db: Session = Depends(get_db)):
    """
    Check API health and database connectivity
    """
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return HealthCheck(
        status="healthy" if db_status == "connected" else "unhealthy",
        version=settings.app_version,
        database=db_status,
        timestamp=datetime.utcnow()
    )


# ============================================
# Events Endpoints
# ============================================

@app.get(
    "/events",
    response_model=PaginatedResponse,
    tags=["Events"],
    summary="List all events"
)
async def list_events(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    stream: Optional[str] = Query(None, description="Filter by stream"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """
    Retrieve a paginated list of cosmic events
    
    - **page**: Page number (default: 1)
    - **page_size**: Items per page (default: 20, max: 100)
    - **stream**: Filter by source stream (LIGO, Fermi, GOES, etc.)
    - **status**: Filter by status (active, retracted, superseded)
    """
    # Build query
    query = """
        SELECT 
            id, stream, received_at, event_time, ra, dec, 
            energy, p_area_sqdeg, revision, status, raw,
            created_at, updated_at
        FROM alerts
        WHERE 1=1
    """
    params = {}
    
    if stream:
        query += " AND stream = :stream"
        params["stream"] = stream
    
    if status:
        query += " AND status = :status"
        params["status"] = status
    
    # Count total
    count_query = f"SELECT COUNT(*) as total FROM ({query}) as subq"
    total = db.execute(text(count_query), params).scalar()
    
    # Paginate
    query += " ORDER BY received_at DESC LIMIT :limit OFFSET :offset"
    params["limit"] = page_size
    params["offset"] = (page - 1) * page_size
    
    results = db.execute(text(query), params).mappings().all()
    
    items = [
        {
            "id": str(row["id"]),
            "stream": row["stream"],
            "received_at": row["received_at"],
            "event_time": row["event_time"],
            "ra": row["ra"],
            "dec": row["dec"],
            "energy": row["energy"],
            "p_area_sqdeg": row["p_area_sqdeg"],
            "revision": row["revision"],
            "status": row["status"],
            "raw": row["raw"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        for row in results
    ]
    
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


@app.post(
    "/events",
    response_model=AlertOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Ingest a new event"
)
async def ingest_event(
    alert: AlertIn,
    db: Session = Depends(get_db)
):
    """
    Ingest a new cosmic event alert
    
    This endpoint accepts event data from various streams (LIGO, Fermi, etc.)
    and stores it in the database. If an event with the same external ID
    already exists, it creates a new revision instead of a new event.
    """
    import json
    
    now = datetime.utcnow()
    
    # Try to extract external ID from raw payload (common fields: id, superevent_id, trigger_id)
    external_id = None
    for key in ['superevent_id', 'id', 'trigger_id', 'event_id']:
        if key in alert.raw:
            external_id = str(alert.raw[key])
            break
    
    # Check if this event already exists (same stream + external_id)
    existing_event = None
    if external_id:
        check_query = text("""
            SELECT id, revision
            FROM alerts
            WHERE stream = :stream
              AND raw->>'superevent_id' = :external_id
               OR raw->>'id' = :external_id
               OR raw->>'trigger_id' = :external_id
               OR raw->>'event_id' = :external_id
            ORDER BY revision DESC
            LIMIT 1
        """)
        existing_event = db.execute(check_query, {
            "stream": alert.stream,
            "external_id": external_id
        }).mappings().first()
    
    # Convert event_time to string for SQL (Postgres TIMESTAMPTZ handles the format)
    event_time_str = alert.event_time.strftime('%Y-%m-%d %H:%M:%S.%f+00') if alert.event_time else now.strftime('%Y-%m-%d %H:%M:%S.%f+00')
    
    if existing_event:
        # This is a revision - update the existing alert
        alert_id = existing_event["id"]
        new_revision = existing_event["revision"] + 1
        
        # Store the new revision in alert_revisions table
        revision_query = text("""
            INSERT INTO alert_revisions (alert_id, rev, payload, created_at)
            VALUES (:alert_id, :rev, :payload, :created_at)
        """)
        db.execute(revision_query, {
            "alert_id": alert_id,
            "rev": new_revision,
            "payload": json.dumps(alert.raw),
            "created_at": now
        })
        
        # Update the main alerts table with new data
        update_query = text("""
            UPDATE alerts
            SET 
                event_time = :event_time,
                ra = :ra,
                dec = :dec,
                energy = :energy,
                p_area_sqdeg = :p_area_sqdeg,
                revision = :revision,
                status = :status,
                raw = :raw,
                updated_at = :updated_at
            WHERE id = :id
            RETURNING *
        """)
        
        result = db.execute(update_query, {
            "id": alert_id,
            "event_time": event_time_str,
            "ra": alert.ra,
            "dec": alert.dec,
            "energy": alert.energy,
            "p_area_sqdeg": alert.p_area_sqdeg,
            "revision": new_revision,
            "status": alert.status,
            "raw": json.dumps(alert.raw),
            "updated_at": now,
        }).mappings().first()
        
    else:
        # This is a new event - create with revision 0
        alert_id = uuid.uuid4()
        
        insert_query = text("""
            INSERT INTO alerts (
                id, stream, received_at, event_time, ra, dec, 
                energy, p_area_sqdeg, revision, status, raw,
                created_at, updated_at
            ) VALUES (
                :id, :stream, :received_at, :event_time, :ra, :dec,
                :energy, :p_area_sqdeg, :revision, :status, :raw,
                :created_at, :updated_at
            )
            RETURNING *
        """)
        
        result = db.execute(insert_query, {
            "id": alert_id,
            "stream": alert.stream,
            "received_at": now,
            "event_time": event_time_str,
            "ra": alert.ra,
            "dec": alert.dec,
            "energy": alert.energy,
            "p_area_sqdeg": alert.p_area_sqdeg,
            "revision": 0,
            "status": alert.status,
            "raw": json.dumps(alert.raw),
            "created_at": now,
            "updated_at": now,
        }).mappings().first()
        
        # Store initial revision
        revision_query = text("""
            INSERT INTO alert_revisions (alert_id, rev, payload, created_at)
            VALUES (:alert_id, :rev, :payload, :created_at)
        """)
        db.execute(revision_query, {
            "alert_id": alert_id,
            "rev": 0,
            "payload": json.dumps(alert.raw),
            "created_at": now
        })
    
    db.commit()
    
    return {
        "id": str(result["id"]),
        "stream": result["stream"],
        "received_at": result["received_at"],
        "event_time": result["event_time"],
        "ra": result["ra"],
        "dec": result["dec"],
        "energy": result["energy"],
        "p_area_sqdeg": result["p_area_sqdeg"],
        "revision": result["revision"],
        "status": result["status"],
        "raw": result["raw"],
        "created_at": result["created_at"],
        "updated_at": result["updated_at"],
    }


@app.get(
    "/events/{event_id}",
    response_model=AlertWithArtifacts,
    tags=["Events"],
    summary="Get event details"
)
async def get_event(
    event_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve detailed information about a specific event
    
    Returns the event along with all associated artifacts (skymaps, spectra, etc.)
    """
    # Get alert
    query = text("""
        SELECT 
            id, stream, received_at, event_time, ra, dec,
            energy, p_area_sqdeg, revision, status, raw,
            created_at, updated_at
        FROM alerts
        WHERE id = :event_id
    """)
    
    result = db.execute(query, {"event_id": event_id}).mappings().first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Get artifacts
    artifacts_query = text("""
        SELECT id, alert_id, type, uri, meta, created_at
        FROM artifacts
        WHERE alert_id = :alert_id
        ORDER BY created_at DESC
    """)
    
    artifacts = db.execute(artifacts_query, {"alert_id": event_id}).mappings().all()
    
    return {
        "id": str(result["id"]),
        "stream": result["stream"],
        "received_at": result["received_at"],
        "event_time": result["event_time"],
        "ra": result["ra"],
        "dec": result["dec"],
        "energy": result["energy"],
        "p_area_sqdeg": result["p_area_sqdeg"],
        "revision": result["revision"],
        "status": result["status"],
        "raw": result["raw"],
        "created_at": result["created_at"],
        "updated_at": result["updated_at"],
        "artifacts": [
            {
                "id": str(art["id"]),
                "alert_id": str(art["alert_id"]),
                "type": art["type"],
                "uri": art["uri"],
                "meta": art["meta"],
                "created_at": art["created_at"],
            }
            for art in artifacts
        ]
    }


@app.get(
    "/events/{event_id}/revisions",
    tags=["Events"],
    summary="Get event revision history"
)
async def get_event_revisions(
    event_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve the complete revision history for an event
    
    Returns all revisions from Preliminary (rev 0) to latest update.
    Each revision includes the complete alert payload at that point in time.
    """
    # Check if event exists
    event_check = db.execute(
        text("SELECT id, stream FROM alerts WHERE id = :event_id"),
        {"event_id": event_id}
    ).mappings().first()
    
    if not event_check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event {event_id} not found"
        )
    
    # Get all revisions
    query = text("""
        SELECT id, alert_id, rev, payload, created_at
        FROM alert_revisions
        WHERE alert_id = :event_id
        ORDER BY rev ASC
    """)
    
    revisions = db.execute(query, {"event_id": event_id}).mappings().all()
    
    return {
        "event_id": str(event_id),
        "stream": event_check["stream"],
        "revisions": [
            {
                "id": str(rev["id"]),
                "rev": rev["rev"],
                "payload": rev["payload"],
                "created_at": rev["created_at"],
                "label": _get_revision_label(rev["rev"], rev["payload"])
            }
            for rev in revisions
        ]
    }


def _get_revision_label(rev: int, payload: dict) -> str:
    """
    Determine a human-readable label for a revision
    """
    if rev == 0:
        return "Preliminary"
    
    # Check for specific alert types in payload
    if isinstance(payload, dict):
        alert_type = payload.get('alert_type', '').lower()
        if 'retract' in alert_type:
            return "Retraction"
        if 'final' in alert_type or 'update' in alert_type:
            if 'final' in alert_type:
                return "Final"
            return f"Update {rev}"
    
    return f"Update {rev}"


@app.post(
    "/events/{event_id}/artifacts",
    response_model=ArtifactOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Register a new artifact for an event"
)
async def register_artifact(
    event_id: UUID,
    artifact: dict,
    db: Session = Depends(get_db)
):
    """
    Register a new artifact for an event
    
    Request body should contain:
    - type: Artifact type (skymap_fits, skymap_png, spectrum, etc.)
    - uri: Storage URI (s3://, http://, etc.)
    - meta: Optional metadata dictionary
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
    
    # Insert artifact
    import json
    artifact_id = uuid.uuid4()
    now = datetime.utcnow()
    
    artifact_type = artifact.get("type")
    uri = artifact.get("uri")
    meta = artifact.get("meta")
    
    if not artifact_type or not uri:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both 'type' and 'uri' fields are required"
        )
    
    query = text("""
        INSERT INTO artifacts (id, alert_id, type, uri, meta, created_at)
        VALUES (:id, :alert_id, :type, :uri, :meta, :created_at)
        RETURNING *
    """)
    
    result = db.execute(query, {
        "id": artifact_id,
        "alert_id": event_id,
        "type": artifact_type,
        "uri": uri,
        "meta": json.dumps(meta) if meta else None,
        "created_at": now,
    }).mappings().first()
    
    db.commit()
    
    return {
        "id": str(result["id"]),
        "alert_id": str(result["alert_id"]),
        "type": result["type"],
        "uri": result["uri"],
        "meta": result["meta"],
        "created_at": result["created_at"],
    }


@app.get(
    "/events/{event_id}/artifacts",
    response_model=List[ArtifactOut],
    tags=["Events"],
    summary="Get event artifacts"
)
async def get_event_artifacts(
    event_id: UUID,
    presigned: bool = Query(True, description="Generate presigned URLs for S3 URIs"),
    expires: int = Query(3600, ge=60, le=86400, description="Presigned URL expiration (seconds)"),
    db: Session = Depends(get_db)
):
    """
    Retrieve all artifacts associated with an event
    
    Artifacts include skymaps, spectra, lightcurves, plots, etc.
    
    - **presigned**: If True, converts s3:// URIs to presigned HTTP URLs
    - **expires**: Presigned URL expiration time in seconds (1 hour default, max 24 hours)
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
    
    # Get artifacts
    query = text("""
        SELECT id, alert_id, type, uri, meta, created_at
        FROM artifacts
        WHERE alert_id = :alert_id
        ORDER BY created_at DESC
    """)
    
    artifacts = db.execute(query, {"alert_id": event_id}).mappings().all()
    
    # Process artifacts and generate presigned URLs if requested
    storage_client = get_storage_client()
    result = []
    
    for art in artifacts:
        uri = art["uri"]
        
        # Convert S3 URIs to presigned URLs if requested
        if presigned and (uri.startswith("s3://") or uri.startswith("minio://")):
            try:
                bucket, key = storage_client.parse_s3_url(uri)
                presigned_url = storage_client.get_presigned_url(bucket, key, expires=expires)
                uri = presigned_url
            except Exception as e:
                logger.warning(f"Failed to generate presigned URL for {uri}: {e}")
                # Keep original URI if presigned generation fails
        
        result.append({
            "id": str(art["id"]),
            "alert_id": str(art["alert_id"]),
            "type": art["type"],
            "uri": uri,
            "meta": art["meta"],
            "created_at": art["created_at"],
        })
    
    return result


# ============================================
# Sample Data Endpoint
# ============================================

@app.post(
    "/events/ingest-sample",
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Ingest sample events"
)
async def ingest_sample_events(db: Session = Depends(get_db)):
    """
    Insert 3 sample cosmic events for testing
    
    This endpoint checks if sample data already exists and only inserts if needed.
    Returns the count of events inserted.
    """
    # Check if sample data already exists
    check_query = text("""
        SELECT COUNT(*) as count 
        FROM alerts 
        WHERE raw->>'event_id' IN ('S251013a', 'GRB251012A', 'SOL2025-10-11T16:35:00')
    """)
    existing_count = db.execute(check_query).scalar()
    
    if existing_count >= 3:
        return {
            "message": "Sample data already exists",
            "inserted": 0,
            "total": existing_count
        }
    
    # Sample events data
    sample_events = [
        {
            "id": uuid.uuid4(),
            "stream": "LIGO",
            "event_time": "2025-10-13 14:23:12.456+00",
            "ra": 183.67,
            "dec": -23.45,
            "energy": None,
            "p_area_sqdeg": 124.8,
            "revision": 0,
            "status": "active",
            "raw": {
                "event_id": "S251013a",
                "event_type": "gravitational_wave",
                "detector": "LIGO-Hanford,LIGO-Livingston,Virgo",
                "classification": {"BBH": 0.89, "BNS": 0.08, "NSBH": 0.02, "Terrestrial": 0.01},
                "far": 1.2e-8,
                "distance": {"mean": 420, "std": 180, "unit": "Mpc"},
                "p_astro": 0.99,
                "notice_type": "Preliminary"
            }
        },
        {
            "id": uuid.uuid4(),
            "stream": "Fermi",
            "event_time": "2025-10-12 08:15:12.789+00",
            "ra": 45.23,
            "dec": 12.89,
            "energy": 2.5e5,
            "p_area_sqdeg": 8.6,
            "revision": 1,
            "status": "active",
            "raw": {
                "event_id": "GRB251012A",
                "event_type": "gamma_ray_burst",
                "trigger_id": 745123456,
                "instrument": "GBM",
                "energy_range": {"min": 50, "max": 300, "unit": "keV"},
                "duration": {"t90": 45.6, "unit": "seconds"},
                "detection_significance": 12.4
            }
        },
        {
            "id": uuid.uuid4(),
            "stream": "GOES",
            "event_time": "2025-10-11 16:35:00+00",
            "ra": None,
            "dec": None,
            "energy": 1.8e-4,
            "p_area_sqdeg": None,
            "revision": 0,
            "status": "active",
            "raw": {
                "event_id": "SOL2025-10-11T16:35:00",
                "event_type": "solar_flare",
                "classification": "X2.3",
                "active_region": "AR3845",
                "peak_time": "2025-10-11T16:42:00Z",
                "xray_class": "X2.3",
                "cme_association": True
            }
        }
    ]
    
    # Insert events
    import json
    now = datetime.utcnow()
    inserted = 0
    
    for event in sample_events:
        # Check if this specific event exists
        exists = db.execute(
            text("SELECT id FROM alerts WHERE raw->>'event_id' = :event_id"),
            {"event_id": event["raw"]["event_id"]}
        ).first()
        
        if not exists:
            db.execute(text("""
                INSERT INTO alerts (
                    id, stream, received_at, event_time, ra, dec,
                    energy, p_area_sqdeg, revision, status, raw,
                    created_at, updated_at
                ) VALUES (
                    :id, :stream, :received_at, :event_time, :ra, :dec,
                    :energy, :p_area_sqdeg, :revision, :status, :raw::jsonb,
                    :created_at, :updated_at
                )
            """), {
                "id": event["id"],
                "stream": event["stream"],
                "received_at": now,
                "event_time": event["event_time"],
                "ra": event["ra"],
                "dec": event["dec"],
                "energy": event["energy"],
                "p_area_sqdeg": event["p_area_sqdeg"],
                "revision": event["revision"],
                "status": event["status"],
                "raw": json.dumps(event["raw"]),
                "created_at": now,
                "updated_at": now,
            })
            inserted += 1
    
    db.commit()
    
    return {
        "message": f"Successfully inserted {inserted} sample event(s)",
        "inserted": inserted,
        "total": existing_count + inserted
    }


# ============================================
# Root Endpoint
# ============================================

@app.get("/", tags=["Root"])
async def root():
    """API root endpoint"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/health"
    }

