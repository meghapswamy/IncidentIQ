"""
Conditional edge routing functions for the IncidentIQ graph.
Each function inspects state and returns a string key that
LangGraph uses to pick the next node.
"""

from graph.state import IncidentState


def route_after_log_analysis(state: IncidentState) -> str:
    """
    After Node 1: if log analysis failed hard (unparseable logs),
    end the pipeline early rather than propagating garbage downstream.
    """
    if state.get("error_message") and state.get("current_step") == "log_analysis_failed":
        print("  [Edge] Log analysis failed — routing to END")
        return "error_end"
    return "continue"


def route_after_root_cause(state: IncidentState) -> str:
    """
    After Node 4: if root cause analysis failed,
    skip HITL + remediation and go straight to post-mortem
    so at least a partial report is generated.
    """
    if state.get("error_message") and state.get("current_step") == "root_cause_failed":
        print("  [Edge] Root cause failed — routing to post_mortem for partial report")
        return "partial_report"
    return "continue"