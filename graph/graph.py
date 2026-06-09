"""
IncidentIQ — LangGraph State Machine

Full pipeline:

  START
    │
    ▼
  log_analysis ──(error)──► END
    │
    ▼
  history_search
    │
    ▼
  runbook_rag
    │
    ▼
  root_cause ──(error)──► post_mortem ──► END
    │
    ▼
  human_review  ◄── INTERRUPT: graph pauses, waits for engineer
    │
    ▼
  remediation
    │
    ▼
  post_mortem
    │
    ▼
   END

Checkpointer: MemorySaver (in-memory, sufficient for portfolio demo).
Each incident run uses a unique thread_id so state is isolated per incident.
"""

import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from graph.state import IncidentState
from graph.edges import route_after_log_analysis, route_after_root_cause
from graph.nodes import (
    log_analysis_node,
    history_search_node,
    runbook_rag_node,
    root_cause_node,
    human_review_node,
    remediation_node,
    post_mortem_node,
)

# ── Checkpointer ─────────────────────────────────────────────────────────────
# MemorySaver holds graph state in RAM between interrupt and resume.
# For production: swap with SqliteSaver or AsyncPostgresSaver.
_checkpointer = MemorySaver()


def build_graph():
    """
    Constructs and compiles the IncidentIQ LangGraph pipeline.
    Returns a CompiledStateGraph ready to invoke.
    """
    g = StateGraph(IncidentState)

    # ── Register nodes ───────────────────────────────────────────
    g.add_node("log_analysis",   log_analysis_node)
    g.add_node("history_search", history_search_node)
    g.add_node("runbook_rag",    runbook_rag_node)
    g.add_node("root_cause",     root_cause_node)
    g.add_node("human_review",   human_review_node)
    g.add_node("remediation",    remediation_node)
    g.add_node("post_mortem",    post_mortem_node)

    # ── Entry point ───────────────────────────────────────────────
    g.add_edge(START, "log_analysis")

    # ── After log analysis: error → END, success → history_search ─
    g.add_conditional_edges(
        "log_analysis",
        route_after_log_analysis,
        {
            "continue"  : "history_search",
            "error_end" : END
        }
    )

    # ── Linear research phase ─────────────────────────────────────
    g.add_edge("history_search", "runbook_rag")
    g.add_edge("runbook_rag",    "root_cause")

    # ── After root cause: error → partial post-mortem, success → HITL
    g.add_conditional_edges(
        "root_cause",
        route_after_root_cause,
        {
            "continue"       : "human_review",
            "partial_report" : "post_mortem"
        }
    )

    # ── HITL → remediation → post-mortem → END ───────────────────
    g.add_edge("human_review", "remediation")
    g.add_edge("remediation",  "post_mortem")
    g.add_edge("post_mortem",  END)

    # ── Compile with checkpointer ─────────────────────────────────
    # The checkpointer is REQUIRED for interrupt() to work.
    # Without it, the graph cannot serialise state across the pause.
    return g.compile(checkpointer=_checkpointer)


# ── Helpers for Streamlit UI ──────────────────────────────────────────────────

def make_config(thread_id: str) -> dict:
    """
    LangGraph config dict. thread_id scopes the checkpointer state
    so each incident run is independent.
    """
    return {"configurable": {"thread_id": thread_id}}


def new_incident_id() -> str:
    return f"INC-{uuid.uuid4().hex[:8].upper()}"


def build_initial_state(incident_id: str, raw_logs: str) -> dict:
    """
    Returns the minimal initial state needed to start the pipeline.
    LangGraph fills the rest of the TypedDict fields as nodes run.
    """
    return {
        "incident_id"              : incident_id,
        "raw_logs"                 : raw_logs,
        "anomaly_pattern"          : "",
        "error_summary"            : "",
        "severity"                 : "",
        "affected_service"         : "",
        "log_keywords"             : [],
        "similar_past_incidents"   : [],
        "web_search_results"       : [],
        "relevant_runbook_sections": [],
        "runbook_source"           : "",
        "probable_causes"          : [],
        "recommended_fix"          : "",
        "human_approved"           : None,
        "human_feedback"           : None,
        "remediation_action"       : "",
        "remediation_status"       : "",
        "post_mortem_report"       : "",
        "current_step"             : "start",
        "error_message"            : None
    }