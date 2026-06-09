from typing import TypedDict, List, Optional


class RootCause(TypedDict):
    cause: str          # e.g. "Memory leak in payment-service pod"
    confidence: int     # 0-100
    explanation: str    # Why this is suspected


class IncidentState(TypedDict):
    """
    Single source of truth passed between every LangGraph node.
    Each node reads what it needs and writes its output back here.
    """

    # ── INPUT ──────────────────────────────────────────────────
    incident_id: str            # Auto-generated UUID for this run
    raw_logs: str               # Raw log content uploaded by user

    # ── LOG ANALYSIS NODE ──────────────────────────────────────
    anomaly_pattern: str        # Core error pattern extracted (e.g. "OOMKilled")
    error_summary: str          # 2-3 sentence plain English summary
    severity: str               # "HIGH" | "MEDIUM" | "LOW"
    affected_service: str       # Which service/component is failing
    log_keywords: List[str]     # Key terms for downstream search queries

    # ── HISTORY SEARCH NODE ────────────────────────────────────
    similar_past_incidents: List[str]   # Relevant past incidents from ChromaDB
    web_search_results: List[str]       # Tavily results for this error pattern

    # ── RUNBOOK RAG NODE ───────────────────────────────────────
    relevant_runbook_sections: List[str]    # Matched runbook content chunks
    runbook_source: str                     # Which runbook file matched

    # ── ROOT CAUSE NODE ────────────────────────────────────────
    probable_causes: List[RootCause]    # Top 3 causes with confidence
    recommended_fix: str                # Single best recommended action

    # ── HUMAN-IN-THE-LOOP ──────────────────────────────────────
    # None = waiting, True = approved, False = rejected
    human_approved: Optional[bool]
    human_feedback: Optional[str]       # Engineer's optional comment

    # ── REMEDIATION NODE ───────────────────────────────────────
    remediation_action: str     # What simulated action was taken
    remediation_status: str     # "SUCCESS" | "FAILED" | "SKIPPED"

    # ── POST-MORTEM NODE ───────────────────────────────────────
    post_mortem_report: str     # Full markdown incident report

    # ── ROUTING & ERRORS ───────────────────────────────────────
    current_step: str           # Tracks which node just ran (for UI progress)
    error_message: Optional[str]  # Any pipeline error — routes to fallback