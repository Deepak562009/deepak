"""Configuration settings for BhuvanRakshak AI backend."""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
SAMPLE_DIR = DATA_DIR / "samples"
MODEL_DIR = DATA_DIR / "models"

for _dir in (DATA_DIR, UPLOAD_DIR, OUTPUT_DIR, SAMPLE_DIR, MODEL_DIR):
    _dir.mkdir(parents=True, exist_ok=True)

# Database configuration: defaults to local SQLite spatial-compatible store when
# PostgreSQL+PostGIS is not running, while supporting full PostgreSQL+PostGIS
# via DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/bhuvanrakshak
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(DATA_DIR / 'bhuvanrakshak.db').as_posix()}",
)

JWT_SECRET = os.getenv("JWT_SECRET", "bhuvanrakshak-dev-secret-change-in-prod-2026")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "150"))
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4"}
ALLOWED_META_EXTENSIONS = {".json", ".csv", ".nmea", ".txt", ".geojson"}

# Configurable demonstration risk thresholds (not official NDMA classification)
RISK_WEIGHTS = {
    "people_impact": 0.35,
    "damage_severity": 0.30,
    "flood_severity": 0.20,
    "access_difficulty": 0.15,
}

RISK_THRESHOLDS = {
    "critical": 80.0,
    "high": 60.0,
    "medium": 30.0,
    "low": 0.0,
}

# Verified official ISRO Bhuvan / NRSC OGC WMS endpoints
BHUVAN_ENDPOINTS = {
    "flood_wms": "https://bhuvan-ras2.nrsc.gov.in/cgi-bin/flood.exe",
    "hazard_wms": "https://bhuvan-ras2.nrsc.gov.in/cgi-bin/hazard.exe",
    "vector_ows": "https://bhuvan-vec1.nrsc.gov.in/bhuvan/ows",
    "vector_wms": "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms",
    "ndem_portal": "https://ndem.nrsc.gov.in/",
    "disaster_portal": "https://bhuvan.nrsc.gov.in/disaster",
}

TARGET_GEOREF_ERROR_METERS = 10.0
