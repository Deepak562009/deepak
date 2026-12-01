"""NavIC / multi-constellation GNSS telemetry parser and provenance validator.

CRITICAL INTEGRITY RULE:
NavIC (IRNSS) is India's regional satellite navigation constellation (L5 + S-band).
Ordinary GPS coordinates MUST NEVER be labeled as NavIC-derived unless receiver
evidence supports that claim (e.g., NMEA-0183 `GI` talker sentences such as
`$GIGGA`/`$GIRMC`/`$GIGSA` or explicit NavIC/IRNSS receiver hardware metadata).
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional


KNOWN_NAVIC_RECEIVER_KEYWORDS = (
    "navic",
    "irnss",
    "isro",
    "accord",
    "navika",
    "skytraq-px1172",
    "ublox-navic",
    "l5+s",
    "s-band",
)


def _nmea_dm_to_dd(raw_val: str, hemisphere: str) -> Optional[float]:
    """Convert NMEA ddmm.mmmm or dddmm.mmmm into signed decimal degrees."""
    if not raw_val or not hemisphere:
        return None
    try:
        val = float(raw_val)
    except ValueError:
        return None
    degrees = int(val // 100)
    minutes = val - (degrees * 100)
    dd = degrees + minutes / 60.0
    if hemisphere.upper() in ("S", "W"):
        dd = -dd
    return round(dd, 7)


def _verify_nmea_checksum(sentence: str) -> bool:
    """Validate optional NMEA-0183 *XX XOR checksum."""
    sentence = sentence.strip()
    if not sentence.startswith("$"):
        return False
    if "*" not in sentence:
        return True  # Allow checksumless test sentences while noting absence
    body, cs = sentence[1:].split("*", 1)
    cs_clean = re.sub(r"[^0-9A-Fa-f]", "", cs[:2])
    if len(cs_clean) != 2:
        return False
    computed = 0
    for ch in body:
        computed ^= ord(ch)
    return f"{computed:02X}" == cs_clean.upper()


def parse_nmea_sentence(raw_nmea: str) -> Dict[str, Any]:
    """Parse one or more NMEA-0183 sentences and detect NavIC (`GI`) vs GPS (`GP`) vs multi-GNSS (`GN`)."""
    lines = [ln.strip() for ln in raw_nmea.splitlines() if ln.strip().startswith("$")]
    if not lines:
        return {"parsed": False, "error": "No valid NMEA-0183 sentences starting with '$' found."}

    result: Dict[str, Any] = {
        "parsed": False,
        "talkers_seen": [],
        "navic_sentence_detected": False,
        "checksum_valid": True,
        "latitude": None,
        "longitude": None,
        "altitude_m": None,
        "hdop": None,
        "satellites_used": None,
        "fix_quality": None,
    }

    for line in lines:
        if not _verify_nmea_checksum(line):
            result["checksum_valid"] = False
            continue
        payload = line[1:].split("*", 1)[0]
        parts = payload.split(",")
        header = parts[0].upper()
        if len(header) < 5:
            continue
        talker = header[:2]
        msg_type = header[2:]
        if talker not in result["talkers_seen"]:
            result["talkers_seen"].append(talker)
        if talker == "GI":
            result["navic_sentence_detected"] = True

        if msg_type == "GGA" and len(parts) >= 10:
            lat = _nmea_dm_to_dd(parts[2], parts[3])
            lon = _nmea_dm_to_dd(parts[4], parts[5])
            if lat is not None and lon is not None:
                result["latitude"] = lat
                result["longitude"] = lon
                result["parsed"] = True
            result["fix_quality"] = int(parts[6]) if parts[6].isdigit() else None
            result["satellites_used"] = int(parts[7]) if parts[7].isdigit() else None
            try:
                result["hdop"] = float(parts[8]) if parts[8] else None
                result["altitude_m"] = float(parts[9]) if parts[9] else None
            except ValueError:
                pass
        elif msg_type == "RMC" and len(parts) >= 7:
            lat = _nmea_dm_to_dd(parts[3], parts[4])
            lon = _nmea_dm_to_dd(parts[5], parts[6])
            if lat is not None and lon is not None and result["latitude"] is None:
                result["latitude"] = lat
                result["longitude"] = lon
                result["parsed"] = True

    return result


def validate_navic_telemetry(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    altitude_m: Optional[float] = None,
    constellation: Optional[str] = None,
    receiver_model: Optional[str] = None,
    hdop: Optional[float] = None,
    reported_accuracy_m: Optional[float] = None,
    raw_nmea: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate GNSS/NavIC telemetry and determine honest positioning provenance."""
    nmea_info = parse_nmea_sentence(raw_nmea) if raw_nmea else None
    lat = latitude if latitude is not None else (nmea_info.get("latitude") if nmea_info else None)
    lon = longitude if longitude is not None else (nmea_info.get("longitude") if nmea_info else None)
    alt = altitude_m if altitude_m is not None else (nmea_info.get("altitude_m") if nmea_info else None)
    hdop_val = hdop if hdop is not None else (nmea_info.get("hdop") if nmea_info else None)

    receiver_lower = (receiver_model or "").lower()
    const_lower = (constellation or "").lower()

    has_nmea_gi = bool(nmea_info and nmea_info.get("navic_sentence_detected"))
    has_hw_evidence = any(k in receiver_lower for k in KNOWN_NAVIC_RECEIVER_KEYWORDS)
    declares_navic = "navic" in const_lower or "irnss" in const_lower

    if has_nmea_gi or (declares_navic and has_hw_evidence):
        navic_verified = True
        resolved_constellation = "NavIC+Multi-GNSS" if ("gnss" in const_lower or (nmea_info and "GN" in nmea_info.get("talkers_seen", []))) else "NavIC (IRNSS)"
        provenance_note = (
            "NavIC/IRNSS evidence verified via NMEA GI talker sentence and/or compatible L5+S-band receiver metadata."
        )
    elif declares_navic and not (has_nmea_gi or has_hw_evidence):
        navic_verified = False
        resolved_constellation = "Unverified NavIC Claim (Treated as Standard GNSS)"
        provenance_note = (
            "NavIC label rejected for verification: no GI NMEA sentence or compatible NavIC receiver hardware evidence was provided."
        )
    elif "glonass" in const_lower or "galileo" in const_lower or "gnss" in const_lower or (nmea_info and "GN" in nmea_info.get("talkers_seen", [])):
        navic_verified = False
        resolved_constellation = "Multi-Constellation GNSS (Non-NavIC)"
        provenance_note = "Multi-constellation GNSS fix recorded without NavIC/IRNSS receiver evidence."
    elif lat is not None and lon is not None:
        navic_verified = False
        resolved_constellation = "Standard GPS (GP)"
        provenance_note = "Standard GPS coordinates only — NOT labeled as NavIC-derived."
    else:
        navic_verified = False
        resolved_constellation = "Unavailable"
        provenance_note = "No valid GNSS/NavIC coordinates supplied."

    # Estimate positioning accuracy if receiver did not report one explicitly
    if reported_accuracy_m is not None:
        accuracy_m = round(float(reported_accuracy_m), 2)
    elif hdop_val is not None:
        base_uere = 2.5 if navic_verified else 4.0
        accuracy_m = round(max(1.2, hdop_val * base_uere), 2)
    elif lat is not None and lon is not None:
        accuracy_m = 5.0 if navic_verified else 8.5
    else:
        accuracy_m = None

    return {
        "valid": lat is not None and lon is not None,
        "latitude": lat,
        "longitude": lon,
        "altitude_m": alt,
        "hdop": hdop_val,
        "reported_accuracy_m": accuracy_m,
        "constellation": resolved_constellation,
        "navic_verified": navic_verified,
        "receiver_model": receiver_model or "Unspecified GNSS Receiver",
        "provenance_note": provenance_note,
        "nmea_details": nmea_info,
    }
