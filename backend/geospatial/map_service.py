"""Spatial analysis, OSM road network graph, and accessible rescue route planner."""

from __future__ import annotations

import heapq
import math
from typing import Any, Dict, List, Optional, Tuple

from shapely.geometry import LineString, Point, Polygon

from geospatial.georeferencing import haversine_meters


# Representative Patna / Kosi flood-corridor road network nodes & edges (OSM-aligned coordinates)
PATNA_ROAD_NODES: Dict[str, Tuple[float, float]] = {
    "N1_Kankarbagh_Main": (25.6012, 85.1585),
    "N2_Rajendra_Nagar": (25.6065, 85.1642),
    "N3_PMCH_Ashok_Rajpath": (25.6208, 85.1592),
    "N4_Gandhi_Maidan": (25.6190, 85.1415),
    "N5_Bypass_NH30_East": (25.5880, 85.1740),
    "N6_Danapur_Cantt": (25.6310, 85.0520),
    "N7_AIIMS_Phulwari": (25.5625, 85.0410),
    "N8_Zero_Mile_Hub": (25.5820, 85.1920),
    "N9_Didarganj_Bridge": (25.5735, 85.2240),
    "N10_Ganga_Path_Ghat": (25.6260, 85.1720),
    "N11_Kankarbagh_Pump_Low": (25.5945, 85.1530),
    "N12_Kumhrar_Bypass": (25.5990, 85.1845),
}

PATNA_ROAD_EDGES: List[Tuple[str, str, str]] = [
    ("N11_Kankarbagh_Pump_Low", "N1_Kankarbagh_Main", "Kankarbagh Colony Road"),
    ("N1_Kankarbagh_Main", "N2_Rajendra_Nagar", "Rajendra Nagar Flyover Approach"),
    ("N2_Rajendra_Nagar", "N3_PMCH_Ashok_Rajpath", "Bari Path Elevated Link"),
    ("N2_Rajendra_Nagar", "N4_Gandhi_Maidan", "Fraser Road Corridor"),
    ("N4_Gandhi_Maidan", "N3_PMCH_Ashok_Rajpath", "Ashok Rajpath"),
    ("N1_Kankarbagh_Main", "N12_Kumhrar_Bypass", "Old Bypass Road"),
    ("N12_Kumhrar_Bypass", "N5_Bypass_NH30_East", "NH-30 Service Lane"),
    ("N5_Bypass_NH30_East", "N8_Zero_Mile_Hub", "NH-30 Zero Mile"),
    ("N8_Zero_Mile_Hub", "N9_Didarganj_Bridge", "NH-31 East Corridor"),
    ("N11_Kankarbagh_Pump_Low", "N5_Bypass_NH30_East", "Low-Lying Drainage Link"),
    ("N4_Gandhi_Maidan", "N6_Danapur_Cantt", "Bailey Road Elevated"),
    ("N6_Danapur_Cantt", "N7_AIIMS_Phulwari", "Khagaul-AIIMS Corridor"),
    ("N5_Bypass_NH30_East", "N7_AIIMS_Phulwari", "New Bypass Southern Corridor"),
    ("N3_PMCH_Ashok_Rajpath", "N10_Ganga_Path_Ghat", "JP Ganga Path"),
]


def _nearest_node(lat: float, lon: float) -> str:
    return min(PATNA_ROAD_NODES.keys(), key=lambda k: haversine_meters(lat, lon, *PATNA_ROAD_NODES[k]))


def find_accessible_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    blocked_polygons: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Compute shortest accessible route avoiding flooded/blocked polygons via Dijkstra."""
    polys: List[Polygon] = []
    for p in blocked_polygons or []:
        coords = p.get("coordinates", [[]])
        if coords and len(coords[0]) >= 3:
            polys.append(Polygon([(pt[0], pt[1]) for pt in coords[0]]))

    adj: Dict[str, List[Tuple[str, float, bool, str]]] = {k: [] for k in PATNA_ROAD_NODES}
    blocked_segments: List[str] = []

    for u, v, road_name in PATNA_ROAD_EDGES:
        ulat, ulon = PATNA_ROAD_NODES[u]
        vlat, vlon = PATNA_ROAD_NODES[v]
        dist_km = haversine_meters(ulat, ulon, vlat, vlon) / 1000.0
        seg_line = LineString([(ulon, ulat), (vlon, vlat)])
        is_blocked = any(seg_line.intersects(poly) for poly in polys)
        if is_blocked:
            blocked_segments.append(road_name)
        adj[u].append((v, dist_km, is_blocked, road_name))
        adj[v].append((u, dist_km, is_blocked, road_name))

    start = _nearest_node(origin_lat, origin_lon)
    goal = _nearest_node(dest_lat, dest_lon)

    def dijkstra(allow_blocked: bool) -> Tuple[Optional[float], List[str], List[str]]:
        pq: List[Tuple[float, str]] = [(0.0, start)]
        dist: Dict[str, float] = {start: 0.0}
        prev: Dict[str, Tuple[str, str]] = {}
        while pq:
            d, cur = heapq.heappop(pq)
            if cur == goal:
                break
            if d > dist.get(cur, float("inf")):
                continue
            for nxt, w, is_blk, rname in adj[cur]:
                if is_blk and not allow_blocked:
                    continue
                nd = d + w
                if nd < dist.get(nxt, float("inf")):
                    dist[nxt] = nd
                    prev[nxt] = (cur, rname)
                    heapq.heappush(pq, (nd, nxt))
        if goal not in dist:
            return None, [], []
        path_nodes = [goal]
        roads: List[str] = []
        cur = goal
        while cur in prev:
            pnode, rname = prev[cur]
            path_nodes.append(pnode)
            roads.append(rname)
            cur = pnode
        path_nodes.reverse()
        roads.reverse()
        return dist[goal], path_nodes, roads

    clean_dist, clean_nodes, clean_roads = dijkstra(allow_blocked=False)
    if clean_dist is not None:
        coords = [[origin_lon, origin_lat]] + [[PATNA_ROAD_NODES[n][1], PATNA_ROAD_NODES[n][0]] for n in clean_nodes] + [[dest_lon, dest_lat]]
        return {
            "route_status": "accessible_detour" if blocked_segments else "accessible",
            "distance_km": round(clean_dist, 2),
            "estimated_eta_min": round(max(4.0, (clean_dist / 24.0) * 60.0), 1),
            "road_segments": clean_roads,
            "blocked_segments_avoided": list(set(blocked_segments)),
            "geojson": {"type": "LineString", "coordinates": coords},
        }

    # No dry road path exists -> flag boat/amphibious access required
    _, fb_nodes, fb_roads = dijkstra(allow_blocked=True)
    coords = [[origin_lon, origin_lat]] + [[PATNA_ROAD_NODES[n][1], PATNA_ROAD_NODES[n][0]] for n in fb_nodes] + [[dest_lon, dest_lat]]
    direct_km = haversine_meters(origin_lat, origin_lon, dest_lat, dest_lon) / 1000.0
    return {
        "route_status": "boat_required_road_inaccessible",
        "distance_km": round(direct_km, 2),
        "estimated_eta_min": round(max(8.0, (direct_km / 12.0) * 60.0), 1),
        "road_segments": fb_roads,
        "blocked_segments_avoided": list(set(blocked_segments)),
        "geojson": {"type": "LineString", "coordinates": coords},
    }


def analyze_zone_accessibility(
    zone_lat: float,
    zone_lon: float,
    facilities: List[Dict[str, Any]],
    blocked_polygons: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Find nearest accessible hospital and shelter and compute access difficulty (0-100)."""
    hospitals = [f for f in facilities if f["facility_type"] == "hospital"]
    shelters = [f for f in facilities if f["facility_type"] == "shelter"]

    def best_facility(cands: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        scored = []
        for f in cands:
            route = find_accessible_route(zone_lat, zone_lon, f["latitude"], f["longitude"], blocked_polygons)
            penalty = 0.0 if route["route_status"] != "boat_required_road_inaccessible" else 50.0
            if not f.get("accessible_by_road", True):
                penalty += 25.0
            scored.append((route["distance_km"] + penalty, f, route))
        if not scored:
            return None
        scored.sort(key=lambda x: x[0])
        _, best_f, best_route = scored[0]
        return {
            **best_f,
            "route": best_route,
        }

    nearest_hosp = best_facility(hospitals)
    nearest_shelt = best_facility(shelters)

    # Deterministic access difficulty score [0, 100]
    access_difficulty = 20.0
    if nearest_hosp:
        if nearest_hosp["route"]["route_status"] == "boat_required_road_inaccessible":
            access_difficulty += 50.0
        elif nearest_hosp["route"]["route_status"] == "accessible_detour":
            access_difficulty += 25.0
        access_difficulty += min(30.0, nearest_hosp["route"]["distance_km"] * 2.5)
    else:
        access_difficulty = 85.0

    return {
        "nearest_hospital": nearest_hosp,
        "nearest_shelter": nearest_shelt,
        "access_difficulty_score": round(min(100.0, access_difficulty), 1),
    }
