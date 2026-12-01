"""Shared LangGraph state schema and execution logging helpers for the 6-agent pipeline."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class AgentRecord(TypedDict):
    agent_number: int
    agent_name: str
    status: str
    progress_pct: int
    input_summary: Dict[str, Any]
    output_summary: Dict[str, Any]
    logs: List[str]
    duration_ms: int


class DisasterGraphState(TypedDict, total=False):
    run_id: str
    upload_id: int
    event_id: Optional[int]
    disaster_type: str
    region_name: str
    media_type: str
    media_path: str
    before_path: Optional[str]
    telemetry: Dict[str, Any]
    facilities: List[Dict[str, Any]]
    resources: List[Dict[str, Any]]
    blocked_polygons: List[Dict[str, Any]]

    # Outputs populated sequentially by the 6 specialized agents
    vision_result: Dict[str, Any]
    damage_result: Dict[str, Any]
    georef_result: Dict[str, Any]
    spatial_result: Dict[str, Any]
    risk_result: Dict[str, Any]
    rescue_result: Dict[str, Any]

    agent_records: List[AgentRecord]
