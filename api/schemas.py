"""
Pydantic models for request/response validation
"""
from datetime import datetime
from typing import Optional, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ============================================
# Alert Schemas
# ============================================

class AlertBase(BaseModel):
    """Base alert fields"""
    stream: str = Field(..., description="Source stream (LIGO, Fermi, GOES, etc.)")
    event_time: datetime = Field(..., description="When the cosmic event occurred")
    ra: Optional[float] = Field(None, ge=0, le=360, description="Right Ascension (degrees)")
    dec: Optional[float] = Field(None, ge=-90, le=90, description="Declination (degrees)")
    energy: Optional[float] = Field(None, description="Event energy (units vary by stream)")
    p_area_sqdeg: Optional[float] = Field(None, description="90% probability area (sq degrees)")
    revision: int = Field(default=0, description="Alert revision number")
    status: str = Field(default="active", description="Alert status")
    raw: dict[str, Any] = Field(..., description="Original alert data")


class AlertIn(AlertBase):
    """Alert input for creating new alerts"""
    pass


class AlertUpdate(BaseModel):
    """Alert update - all fields optional"""
    stream: Optional[str] = None
    event_time: Optional[datetime] = None
    ra: Optional[float] = Field(None, ge=0, le=360)
    dec: Optional[float] = Field(None, ge=-90, le=90)
    energy: Optional[float] = None
    p_area_sqdeg: Optional[float] = None
    revision: Optional[int] = None
    status: Optional[str] = None
    raw: Optional[dict[str, Any]] = None


class AlertOut(AlertBase):
    """Alert output with database fields"""
    id: UUID
    received_at: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class AlertWithArtifacts(AlertOut):
    """Alert with associated artifacts"""
    artifacts: list["ArtifactOut"] = []


# ============================================
# Artifact Schemas
# ============================================

class ArtifactBase(BaseModel):
    """Base artifact fields"""
    type: str = Field(..., description="Artifact type (skymap, spectrum, plot, etc.)")
    uri: str = Field(..., description="Storage URI (minio://, s3://, https://)")
    meta: Optional[dict[str, Any]] = Field(None, description="Artifact metadata")


class ArtifactIn(ArtifactBase):
    """Artifact input for creating new artifacts"""
    alert_id: UUID = Field(..., description="Associated alert ID")


class ArtifactOut(ArtifactBase):
    """Artifact output with database fields"""
    id: UUID
    alert_id: UUID
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ============================================
# Campaign Schemas
# ============================================

class CampaignBase(BaseModel):
    """Base campaign fields"""
    name: str = Field(..., description="Campaign name")
    description: Optional[str] = Field(None, description="Campaign description")
    owner: str = Field(..., description="Campaign owner")
    active: bool = Field(default=True, description="Is campaign active")
    config: Optional[dict[str, Any]] = Field(None, description="Campaign configuration")


class CampaignIn(CampaignBase):
    """Campaign input for creating new campaigns"""
    pass


class CampaignOut(CampaignBase):
    """Campaign output with database fields"""
    id: UUID
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ============================================
# Pagination Schemas
# ============================================

class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")


class PaginatedResponse(BaseModel):
    """Paginated response wrapper"""
    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
    
    @classmethod
    def create(cls, items: list, total: int, page: int, page_size: int):
        """Create paginated response"""
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=(total + page_size - 1) // page_size
        )


# ============================================
# Health Check Schema
# ============================================

class HealthCheck(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    database: str = Field(..., description="Database connection status")
    timestamp: datetime = Field(..., description="Current server time")


# ============================================
# Error Schema
# ============================================

class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[Any] = Field(None, description="Additional error details")

