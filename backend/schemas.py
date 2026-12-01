"""Pydantic request and response schemas for BhuvanRakshak AI REST APIs."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    full_name: str
    role: str
    organization: str


class AnalyzeRequest(BaseModel):
    upload_id: int = Field(..., gt=0)
    event_id: Optional[int] = None
    disaster_type: str = Field(default="flood", pattern="^(flood|cyclone|earthquake|landslide)$")
    region_name: Optional[str] = None
    run_full_agents: bool = True


class NavICTelemetryIn(BaseModel):
    upload_id: Optional[int] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    altitude_m: Optional[float] = Field(default=None, ge=-100, le=20000)
    constellation: Optional[str] = None
    receiver_model: Optional[str] = None
    hdop: Optional[float] = Field(default=None, ge=0.1, le=50.0)
    reported_accuracy_m: Optional[float] = Field(default=None, ge=0.05, le=5000.0)
    raw_nmea: Optional[str] = None


class GeorefEvaluationRequest(BaseModel):
    drone_lat: float = Field(..., ge=-90, le=90)
    drone_lon: float = Field(..., ge=-180, le=180)
    altitude_m: float = Field(..., gt=0, le=5000)
    gimbal_pitch_deg: float = Field(default=-60.0, ge=-90.0, le=0.0)
    heading_deg: float = Field(default=0.0, ge=0.0, le=360.0)
    image_width: int = Field(default=1280, gt=0)
    image_height: int = Field(default=720, gt=0)
    gcp_pairs: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of {pixel_x, pixel_y, ref_lat, ref_lon, label}",
    )


class ResourceCreateRequest(BaseModel):
    resource_type: str = Field(
        ...,
        pattern="^(rescue_team|ambulance|rescue_boat|medical_team|emergency_supplies)$",
    )
    unit_name: str = Field(..., min_length=2, max_length=128)
    quantity_available: int = Field(..., ge=0, le=10000)
    capacity_per_unit: int = Field(default=10, ge=1, le=5000)
    base_location: str = Field(..., min_length=2, max_length=128)
    latitude: float = Field(..., ge=6.0, le=38.0)
    longitude: float = Field(..., ge=68.0, le=98.0)
    status: str = Field(default="available", pattern="^(available|staged|deployed)$")


class RecommendationApprovalRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected|needs_revision)$")
    approval_notes: str = Field(default="", max_length=1000)
