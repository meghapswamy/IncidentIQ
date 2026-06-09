"""
graph/
──────
LangGraph state machine for IncidentIQ.

Modules:
  state.py   — IncidentState TypedDict: shared contract between all nodes
  nodes.py   — 7 agent node functions (one per pipeline stage)
  edges.py   — Conditional routing logic (error handling, fallback paths)
  graph.py   — StateGraph construction, MemorySaver checkpointer, build_graph()

Usage:
  from graph.graph import build_graph, make_config, new_incident_id, build_initial_state
"""
