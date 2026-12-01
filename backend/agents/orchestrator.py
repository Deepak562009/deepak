"""LangGraph multi-agent orchestrator coordinating all 6 specialized BhuvanRakshak AI agents."""

from __future__ import annotations

import uuid
from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from agents.state import DisasterGraphState
from agents.vision_agent import run_vision_agent
from agents.damage_agent import run_damage_agent
from agents.geo_agent import run_geo_agent
from agents.spatial_agent import run_spatial_agent
from agents.risk_agent import run_risk_agent
from agents.rescue_agent import run_rescue_agent


def build_orchestrator_graph():
    """Compile the LangGraph StateGraph for BhuvanRakshak AI."""
    graph = StateGraph(DisasterGraphState)
    graph.add_node("vision_detection", run_vision_agent)
    graph.add_node("damage_assessment", run_damage_agent)
    graph.add_node("georeferencing", run_geo_agent)
    graph.add_node("spatial_analysis", run_spatial_agent)
    graph.add_node("risk_prioritisation", run_risk_agent)
    graph.add_node("emergency_response", run_rescue_agent)

    graph.add_edge(START, "vision_detection")
    graph.add_edge("vision_detection", "damage_assessment")
    graph.add_edge("damage_assessment", "georeferencing")
    graph.add_edge("georeferencing", "spatial_analysis")
    graph.add_edge("spatial_analysis", "risk_prioritisation")
    graph.add_edge("risk_prioritisation", "emergency_response")
    graph.add_edge("emergency_response", END)
    return graph.compile()


_COMPILED_GRAPH = build_orchestrator_graph()


def run_agent_pipeline(initial_state: Dict[str, Any]) -> DisasterGraphState:
    """Execute the full 6-agent LangGraph workflow synchronously and return final state."""
    run_id = initial_state.get("run_id") or f"RUN-{uuid.uuid4().hex[:8].upper()}"
    state: DisasterGraphState = {
        **initial_state,
        "run_id": run_id,
        "agent_records": [],
    }
    return _COMPILED_GRAPH.invoke(state)
