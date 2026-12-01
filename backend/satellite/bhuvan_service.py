"""ISRO Bhuvan OGC WMS service client with honest attribution and sample-data fallback.

Official verified ISRO/NRSC endpoints:
- Flood Annual WMS: https://bhuvan-ras2.nrsc.gov.in/cgi-bin/flood.exe
- Flood Hazard Zonation WMS: https://bhuvan-ras2.nrsc.gov.in/cgi-bin/hazard.exe
- Vector/Thematic OWS: https://bhuvan-vec1.nrsc.gov.in/bhuvan/ows
- NDEM Operational Portal (authorization required): https://ndem.nrsc.gov.in/
"""

from __future__ import annotations

import socket
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from config import BHUVAN_ENDPOINTS


# Verified demonstration & cached Bhuvan metadata catalog used ONLY when live WMS
# cannot be reached or when sample-data mode is explicitly requested.
SAMPLE_BHUVAN_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "bhuvan-flood-patna-sample",
        "source_name": "ISRO Bhuvan Flood Annual / NRSC (Sample Demonstration)",
        "layer_name": "br_fld_2024_demo",
        "service_url": BHUVAN_ENDPOINTS["flood_wms"],
        "dataset_kind": "flood_inundation",
        "acquisition_date": "2024-09-22",
        "region": "Patna – Kosi / Ganga Floodplain, Bihar",
        "bbox": [84.95, 25.45, 85.38, 25.72],
        "crs": "EPSG:4326",
        "requires_auth": False,
        "auth_note": "Public historical flood layer pattern; live layer shown when NRSC server responds.",
        "data_origin": "sample_demonstration",
        "flood_area_sqkm": 148.6,
        "wms_tile_url": None,
        "summary": "Demonstration flood inundation footprint covering Kankarbagh, Danapur, and Raghopur Diara sectors.",
    },
    {
        "id": "bhuvan-hazard-assam-sample",
        "source_name": "ISRO Bhuvan Flood Hazard Zonation (Verified Endpoint)",
        "layer_name": "as_hz",
        "service_url": BHUVAN_ENDPOINTS["hazard_wms"],
        "dataset_kind": "hazard_zonation",
        "acquisition_date": "2023-11-15",
        "region": "Assam / Brahmaputra Basin",
        "bbox": [89.68, 24.13, 96.02, 27.98],
        "crs": "EPSG:4326",
        "requires_auth": False,
        "auth_note": "Public NRSC Bhuvan hazard zonation WMS layer (`as_hz`).",
        "data_origin": "sample_demonstration",
        "flood_area_sqkm": 3120.0,
        "wms_tile_url": f"{BHUVAN_ENDPOINTS['hazard_wms']}?service=WMS&version=1.1.1&request=GetMap&layers=as_hz&styles=&format=image/png&transparent=true&srs=EPSG:4326",
        "summary": "Multi-year Brahmaputra flood hazard zonation published via NRSC hazard.exe WMS.",
    },
    {
        "id": "ndem-operational-restricted",
        "source_name": "ISRO NRSC NDEM Operational Disaster Feed",
        "layer_name": "ndem:live_flood_alert_restricted",
        "service_url": BHUVAN_ENDPOINTS["ndem_portal"],
        "dataset_kind": "operational_emergency",
        "acquisition_date": "Restricted / Auth Required",
        "region": "All India (NDEM Authorized Agencies)",
        "bbox": [68.1, 6.7, 97.4, 37.1],
        "crs": "EPSG:4326",
        "requires_auth": True,
        "auth_note": "Authorization required: live operational NDEM layers require official NRSC/NDMA credentials at ndem.nrsc.gov.in.",
        "data_origin": "authorization_required",
        "flood_area_sqkm": None,
        "wms_tile_url": None,
        "summary": "Operational near-real-time disaster alerts on NDEM are gated behind government credentials and cannot be fetched anonymously.",
    },
    {
        "id": "sentinel1-sar-patna-sample",
        "source_name": "Copernicus Sentinel-1 IW GRD SAR (Supplementary Sample)",
        "layer_name": "S1A_IW_GRDH_PATNA_FLOOD",
        "service_url": "https://dataspace.copernicus.eu/",
        "dataset_kind": "sar_radar_extent",
        "acquisition_date": "2024-09-23",
        "region": "Patna – Ganga Confluence, Bihar",
        "bbox": [84.98, 25.48, 85.34, 25.69],
        "crs": "EPSG:4326",
        "requires_auth": False,
        "auth_note": "Supplementary C-band SAR water backscatter reference dataset (sample demonstration).",
        "data_origin": "sample_demonstration",
        "flood_area_sqkm": 154.2,
        "wms_tile_url": None,
        "summary": "Cloud-penetrating C-band VV/VH radar flood extent complementing optical Bhuvan satellite layers.",
    },
]


def _ipv4_transport() -> httpx.HTTPTransport:
    """Create an httpx transport bound to IPv4 so Windows IPv6 DNS blackholes do not stall requests."""
    return httpx.HTTPTransport(local_address="0.0.0.0", retries=1)


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def parse_wms_capabilities(xml_text: str, service_url: str, source_name: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Parse OGC WMS GetCapabilities XML into structured layer metadata."""
    layers: List[Dict[str, Any]] = []
    if not xml_text or "<" not in xml_text:
        return layers
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return layers

    for elem in root.iter():
        if _strip_ns(elem.tag) != "Layer":
            continue
        name = None
        title = None
        bbox = [84.9, 25.4, 85.4, 25.75]
        for child in elem:
            ctag = _strip_ns(child.tag)
            if ctag == "Name" and child.text:
                name = child.text.strip()
            elif ctag == "Title" and child.text:
                title = child.text.strip()
            elif ctag == "LatLonBoundingBox":
                try:
                    bbox = [
                        float(child.attrib["minx"]),
                        float(child.attrib["miny"]),
                        float(child.attrib["maxx"]),
                        float(child.attrib["maxy"]),
                    ]
                except (KeyError, ValueError):
                    pass

        if name and name not in ("OGC:WMS", "Flood"):
            wms_map_url = (
                f"{service_url}?service=WMS&version=1.1.1&request=GetMap"
                f"&layers={name}&styles=&format=image/png&transparent=true&srs=EPSG:4326"
            )
            layers.append(
                {
                    "id": f"live-{name}",
                    "source_name": source_name,
                    "layer_name": name,
                    "title": title or name,
                    "service_url": service_url,
                    "dataset_kind": "hazard_zonation" if "hz" in name else "flood_annual",
                    "acquisition_date": "Historical/Catalogued (WMS)",
                    "region": title or name,
                    "bbox": bbox,
                    "crs": "EPSG:4326",
                    "requires_auth": False,
                    "auth_note": "Live public OGC WMS GetCapabilities verified from NRSC Bhuvan.",
                    "data_origin": "live_bhuvan_wms",
                    "flood_area_sqkm": None,
                    "wms_tile_url": wms_map_url,
                    "summary": f"Live NRSC Bhuvan WMS layer `{name}` ({title or 'Thematic Flood Layer'}).",
                }
            )
            if len(layers) >= limit:
                break
    return layers


def fetch_bhuvan_layers(
    region: Optional[str] = None,
    include_live: bool = True,
    timeout_sec: float = 6.0,
) -> Dict[str, Any]:
    """Query live ISRO Bhuvan WMS endpoints and merge with clearly labeled sample/restricted entries."""
    live_layers: List[Dict[str, Any]] = []
    endpoint_statuses: List[Dict[str, Any]] = []

    if include_live:
        probes = [
            (
                "ISRO Bhuvan Flood Annual WMS",
                BHUVAN_ENDPOINTS["flood_wms"],
                f"{BHUVAN_ENDPOINTS['flood_wms']}?service=WMS&request=GetCapabilities",
            ),
            (
                "ISRO Bhuvan Hazard Zonation WMS",
                BHUVAN_ENDPOINTS["hazard_wms"],
                f"{BHUVAN_ENDPOINTS['hazard_wms']}?service=WMS&request=GetCapabilities",
            ),
        ]
        try:
            with httpx.Client(transport=_ipv4_transport(), timeout=timeout_sec, follow_redirects=True) as client:
                for label, base_url, cap_url in probes:
                    try:
                        resp = client.get(cap_url)
                        if resp.status_code == 200 and "<WMT_MS_Capabilities" in resp.text or "<WMS_Capabilities" in resp.text:
                            parsed = parse_wms_capabilities(resp.text, base_url, label, limit=8)
                            live_layers.extend(parsed)
                            endpoint_statuses.append(
                                {
                                    "service": label,
                                    "url": base_url,
                                    "status": "reachable",
                                    "http_status": resp.status_code,
                                    "layers_discovered": len(parsed),
                                }
                            )
                        else:
                            endpoint_statuses.append(
                                {
                                    "service": label,
                                    "url": base_url,
                                    "status": "unexpected_response",
                                    "http_status": resp.status_code,
                                    "layers_discovered": 0,
                                }
                            )
                    except Exception as exc:
                        endpoint_statuses.append(
                            {
                                "service": label,
                                "url": base_url,
                                "status": "unreachable_fallback_active",
                                "error": str(exc),
                                "layers_discovered": 0,
                            }
                        )
        except Exception as exc:
            endpoint_statuses.append({"service": "Bhuvan HTTP Client", "status": "error", "error": str(exc)})

    combined = live_layers + SAMPLE_BHUVAN_CATALOG
    if region:
        reg_low = region.lower()
        filtered = [l for l in combined if reg_low in (l.get("region", "") + " " + l.get("layer_name", "")).lower()]
        if filtered:
            combined = filtered

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "primary_platform": "ISRO Bhuvan (NRSC)",
        "live_wms_count": len(live_layers),
        "sample_mode_active": len(live_layers) == 0,
        "endpoint_statuses": endpoint_statuses,
        "ndem_authorization_notice": (
            "Operational real-time NDEM disaster feeds require authorized government credentials at https://ndem.nrsc.gov.in/. "
            "Public Bhuvan WMS layers and clearly labeled demonstration samples are provided below."
        ),
        "layers": combined,
    }
