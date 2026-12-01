# BhuvanRakshak AI

**"From Space Intelligence to Ground-Level Rescue."**

Agentic AI-Powered Satellite Disaster Assessment and Emergency Response System built with FastAPI, LangGraph, Ultralytics YOLO, OpenCV, Shapely/GeoPandas, React, Tailwind CSS, Recharts, and Leaflet.

## Architecture & Modules
- **Backend (`backend/`)**:
  - `satellite/bhuvan_service.py` & `satellite_processor.py`: Official ISRO Bhuvan OGC WMS (`flood.exe`, `hazard.exe`) GetCapabilities probing, NDEM auth notices, pre/post change detection, and clearly labeled sample-data fallback.
  - `detection/yolo_detector.py` & `video_processor.py`: Ultralytics YOLO + OpenCV aerial detection and annotated MP4 generation.
  - `damage/flood_detection.py` & `damage_analyzer.py`: HSV/LAB flood segmentation and damage indicator scoring with explicit limitations.
  - `geospatial/navic_receiver.py`, `georeferencing.py`, `map_service.py`: NMEA-0183 NavIC (`$GI*`) verification, pinhole camera georeferencing with <=10m GCP error evaluation, and Dijkstra accessible rescue routing.
  - `agents/`: 6 specialized LangGraph `StateGraph` agents (`vision_agent`, `damage_agent`, `geo_agent`, `risk_agent`, `spatial_agent`, `rescue_agent`).
  - `planning/resource_planner.py` & `exports/report_generator.py`: Deterministic resource planning with human approval gate, CSV/GeoJSON/PDF/MP4 exports.
  - `db/postgis_schema.sql` & `docker-compose.yml`: Production PostgreSQL 16 + PostGIS 3.4 schema (with automatic local SQLite fallback when Postgres is not running).

## Running Locally

### Backend
```powershell
backend\.venv\Scripts\uvicorn.exe main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### Frontend
```powershell
cd frontend
npm run dev
```

### Tests
```powershell
backend\.venv\Scripts\pytest.exe backend\tests\test_bhuvanrakshak.py -v
```
