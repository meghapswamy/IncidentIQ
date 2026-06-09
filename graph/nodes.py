"""
LangGraph nodes — one function per agent.
Each function receives the full IncidentState and returns
a dict of ONLY the fields it writes. LangGraph merges the
returned dict back into state automatically.
"""

import json
import uuid
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from graph.state import IncidentState
from config import GROQ_API_KEY, GROQ_MODEL, MAX_LOG_CHARS
from tools.tavily_search import search_web
from tools.chromadb_store import search_runbooks, search_past_incidents, add_past_incident
from tools.telegram_notify import send_approval_request, send_resolution_update


# ── shared LLM instance ──────────────────────────────────────────────────────
llm = ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=0)


def _call_llm(system_prompt: str, user_prompt: str) -> str:
    """Call Groq and return the raw text response."""
    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ])
    return response.content.strip()


def _parse_json(text: str) -> dict:
    """
    Safely parse JSON from LLM response.
    Handles cases where the model wraps output in markdown code blocks.
    """
    # Strip markdown fences if present
    clean = text.strip()
    if clean.startswith("```"):
        clean = clean.split("```")[1]
        if clean.startswith("json"):
            clean = clean[4:]
    return json.loads(clean.strip())


# ── NODE 1: Log Analysis ─────────────────────────────────────────────────────

def log_analysis_node(state: IncidentState) -> dict:
    """
    Reads raw_logs. Extracts anomaly pattern, severity,
    affected service, and keywords for downstream agents.
    """
    print("\n[Node 1] Log Analysis Agent running...")

    # Trim logs to avoid token overflow
    logs = state["raw_logs"][:MAX_LOG_CHARS]

    system_prompt = """You are a senior Site Reliability Engineer (SRE) 
with 10 years of experience analyzing production system logs.
Your job is to extract structured incident information from raw logs.
Always respond with valid JSON only. No markdown, no explanation."""

    user_prompt = f"""Analyze these production logs and extract the following as JSON:

{{
  "anomaly_pattern": "The core error or anomaly in one line (e.g., OOMKilled, ENOSPC, Connection refused port 5432)",
  "error_summary": "2-3 sentence plain English explanation of what went wrong and its likely production impact",
  "severity": "HIGH or MEDIUM or LOW based on production impact (HIGH = service down, MEDIUM = degraded, LOW = warning)",
  "affected_service": "The specific service, process, or component that is failing",
  "log_keywords": ["3 to 5 technical keywords for web search queries"]
}}

LOGS:
{logs}"""

    try:
        raw = _call_llm(system_prompt, user_prompt)
        parsed = _parse_json(raw)

        print(f"  ✓ Anomaly: {parsed.get('anomaly_pattern')}")
        print(f"  ✓ Severity: {parsed.get('severity')}")
        print(f"  ✓ Service: {parsed.get('affected_service')}")

        return {
            "anomaly_pattern": parsed.get("anomaly_pattern", "Unknown"),
            "error_summary": parsed.get("error_summary", ""),
            "severity": parsed.get("severity", "MEDIUM"),
            "affected_service": parsed.get("affected_service", "Unknown"),
            "log_keywords": parsed.get("log_keywords", []),
            "current_step": "log_analysis_complete",
            "error_message": None
        }

    except Exception as e:
        print(f"  ✗ Log analysis failed: {e}")
        return {
            "anomaly_pattern": "Parse error",
            "error_summary": str(e),
            "severity": "MEDIUM",
            "affected_service": "Unknown",
            "log_keywords": [],
            "current_step": "log_analysis_failed",
            "error_message": str(e)
        }


# ── NODE 2: History Search ────────────────────────────────────────────────────

def history_search_node(state: IncidentState) -> dict:
    """
    Two searches run here:
      1. Tavily web search — finds known fixes from Stack Overflow,
         GitHub Issues, and tech blogs for this error pattern.
      2. ChromaDB past incidents — finds similar incidents this system
         has already resolved (starts empty, grows over time).
    """
    print("\n[Node 2] History Search Agent running...")

    anomaly   = state["anomaly_pattern"]
    service   = state["affected_service"]
    keywords  = state["log_keywords"]

    # ── 1. Web search ────────────────────────────────────────────
    # Build a specific, searchable query — not just the raw error
    keyword_str = " ".join(keywords[:3])
    search_query = f"{anomaly} {service} fix resolution {keyword_str}"

    print(f"  Searching web: '{search_query}'")
    web_results = search_web(search_query)
    print(f"  ✓ Web results: {len(web_results)} snippets")

    # ── 2. ChromaDB past incidents ───────────────────────────────
    chroma_query = f"{anomaly} {service}"
    past = search_past_incidents(chroma_query)
    print(f"  ✓ Past incidents found: {len(past)}")

    past_texts = [p["text"] for p in past] if past else ["No similar past incidents found."]

    return {
        "web_search_results": web_results,
        "similar_past_incidents": past_texts,
        "current_step": "history_search_complete",
        "error_message": None
    }


# ── NODE 3: Runbook RAG ───────────────────────────────────────────────────────

def runbook_rag_node(state: IncidentState) -> dict:
    """
    Semantic search over the embedded runbook knowledge base in ChromaDB.
    Returns the most relevant runbook sections for this anomaly.
    The Root Cause Agent uses these as grounding context.
    """
    print("\n[Node 3] Runbook RAG Agent running...")

    # Build a rich query combining anomaly + service + keywords
    keywords  = " ".join(state["log_keywords"])
    rag_query = f"{state['anomaly_pattern']} {state['affected_service']} {keywords}"

    print(f"  Querying runbooks: '{rag_query[:80]}...'")
    results = search_runbooks(rag_query)

    if not results:
        print("  ✗ No runbook sections matched")
        return {
            "relevant_runbook_sections": ["No matching runbook found."],
            "runbook_source": "none",
            "current_step": "runbook_rag_complete",
            "error_message": None
        }

    # Sort by distance (lower = more similar) and extract text
    results.sort(key=lambda r: r["distance"])
    sections = [r["text"] for r in results]
    top_source = results[0]["source"]   # e.g. "oom_memory"

    print(f"  ✓ Top match: runbook '{top_source}' (distance: {results[0]['distance']:.3f})")
    print(f"  ✓ Sections retrieved: {len(sections)}")

    return {
        "relevant_runbook_sections": sections,
        "runbook_source": top_source,
        "current_step": "runbook_rag_complete",
        "error_message": None
    }


# ── NODE 4: Root Cause Analysis ───────────────────────────────────────────────

def root_cause_node(state: IncidentState) -> dict:
    """
    The most LLM-heavy node. Synthesises everything collected so far:
      - Anomaly pattern + error summary (from Node 1)
      - Web search results       (from Node 2)
      - Past incidents           (from Node 2)
      - Runbook sections         (from Node 3)
    Outputs top 3 probable causes with confidence scores + recommended fix.
    """
    print("\n[Node 4] Root Cause Agent running...")

    # ── Assemble grounding context ────────────────────────────────
    web_context = "\n".join([
        f"- {r}" for r in state["web_search_results"]
    ]) or "No web results available."

    past_context = "\n".join([
        f"- {p}" for p in state["similar_past_incidents"]
    ]) or "No past incidents found."

    runbook_context = "\n\n".join(
        state["relevant_runbook_sections"]
    ) or "No runbook sections found."

    system_prompt = """You are a principal SRE with deep expertise in diagnosing 
production incidents. You reason from evidence — logs, runbooks, historical data, 
and web knowledge — to identify root causes with confidence scores.
Always respond with valid JSON only. No markdown, no explanation."""

    user_prompt = f"""You are investigating a production incident. Synthesise all 
available evidence and identify the top 3 probable root causes.

INCIDENT SUMMARY:
{state['error_summary']}

ANOMALY PATTERN: {state['anomaly_pattern']}
AFFECTED SERVICE: {state['affected_service']}
SEVERITY: {state['severity']}

RUNBOOK GUIDANCE:
{runbook_context[:1200]}

SIMILAR PAST INCIDENTS:
{past_context[:600]}

WEB SEARCH FINDINGS:
{web_context[:800]}

Respond with this exact JSON structure:
{{
  "probable_causes": [
    {{
      "cause": "Concise cause description",
      "confidence": 85,
      "explanation": "Why this is suspected based on the evidence above"
    }},
    {{
      "cause": "Second most likely cause",
      "confidence": 60,
      "explanation": "Supporting evidence"
    }},
    {{
      "cause": "Third possible cause",
      "confidence": 35,
      "explanation": "Why this is less likely but worth checking"
    }}
  ],
  "recommended_fix": "The single most actionable immediate fix the engineer should execute"
}}"""

    try:
        raw = _call_llm(system_prompt, user_prompt)
        parsed = _parse_json(raw)

        causes = parsed.get("probable_causes", [])
        fix    = parsed.get("recommended_fix", "Manual investigation required.")

        print(f"  ✓ Top cause: {causes[0]['cause']} ({causes[0]['confidence']}%)")
        print(f"  ✓ Recommended fix: {fix[:80]}...")

        return {
            "probable_causes": causes,
            "recommended_fix": fix,
            "current_step": "root_cause_complete",
            "error_message": None
        }

    except Exception as e:
        print(f"  ✗ Root cause analysis failed: {e}")
        return {
            "probable_causes": [{"cause": "Analysis failed", "confidence": 0,
                                  "explanation": str(e)}],
            "recommended_fix": "Manual investigation required.",
            "current_step": "root_cause_failed",
            "error_message": str(e)
        }


# ── NODE 5: Human-in-the-Loop ─────────────────────────────────────────────────

def human_review_node(state: IncidentState) -> dict:
    """
    Pauses the pipeline for engineer approval before any remediation runs.
    Uses LangGraph's interrupt() — the graph suspends here and resumes
    only when the Streamlit UI submits the engineer's decision.
    Telegram sends the alert so the engineer knows to check the dashboard.
    """
    from langgraph.types import interrupt

    print("\n[Node 5] Human Review...")

    # Guard: LangGraph re-runs this node from top on resume.
    # Only send Telegram on first entry, not the resume pass.
    already_notified = state.get("current_step") == "human_review_complete"

    if not already_notified:
        print("  Sending Telegram alert...")
        send_approval_request(
            incident_id    = state["incident_id"],
            summary        = state["error_summary"],
            severity       = state["severity"],
            recommended_fix= state["recommended_fix"],
            causes         = state["probable_causes"]
        )
        print("  ✓ Telegram alert sent")
    else:
        print("  ✓ Telegram already sent — skipping (resume pass)")

    # ── Graph suspends here ───────────────────────────────────────
    # LangGraph serialises state to the checkpointer (MemorySaver).
    # The Streamlit UI calls graph.invoke() with Command(resume=...)
    # to wake the graph back up with the engineer's decision.
    human_response = interrupt({
        "incident_id"    : state["incident_id"],
        "severity"       : state["severity"],
        "error_summary"  : state["error_summary"],
        "recommended_fix": state["recommended_fix"],
        "probable_causes": state["probable_causes"],
        "message"        : "Approve or reject the recommended remediation."
    })

    approved = human_response.get("approved", False)
    feedback = human_response.get("feedback", "")

    print(f"  ✓ Engineer decision: {'APPROVED' if approved else 'REJECTED'}")

    return {
        "human_approved" : approved,
        "human_feedback" : feedback,
        "current_step"   : "human_review_complete",
        "error_message"  : None
    }


# ── NODE 6: Remediation ───────────────────────────────────────────────────────

def remediation_node(state: IncidentState) -> dict:
    """
    Executes a simulated remediation action if the engineer approved.
    In a real deployment this would call kubectl, systemctl, or a
    runbook automation API. Here it's simulated for safety.
    """
    print("\n[Node 6] Remediation Agent running...")

    if not state.get("human_approved"):
        print("  ✗ Remediation rejected by engineer — skipping")
        return {
            "remediation_action" : "No action taken — rejected by engineer.",
            "remediation_status" : "SKIPPED",
            "current_step"       : "remediation_skipped",
            "error_message"      : None
        }

    # Map runbook source to a simulated remediation command
    SIMULATED_ACTIONS = {
        "oom_memory"         : "kubectl rollout restart deployment/{service} && kubectl set resources deployment/{service} --limits=memory=2Gi",
        "high_cpu"           : "kubectl rollout undo deployment/{service} && kubectl scale deployment/{service} --replicas=5",
        "disk_full"          : "journalctl --vacuum-size=500M && docker system prune -f && logrotate -f /etc/logrotate.conf",
        "connection_failure" : "systemctl restart {service} && systemctl enable {service}",
        "db_connection_pool" : "psql -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state='idle' AND query_start < now() - interval '10 minutes';\"",
    }

    source  = state.get("runbook_source", "unknown")
    service = state.get("affected_service", "unknown-service")
    action  = SIMULATED_ACTIONS.get(
        source,
        f"Manually investigate {service} per recommended fix: {state['recommended_fix']}"
    ).replace("{service}", service)

    print(f"  ✓ [SIMULATED] Action: {action[:100]}...")

    send_resolution_update(
        incident_id=state["incident_id"],
        status="SUCCESS",
        action=action
    )

    return {
        "remediation_action" : action,
        "remediation_status" : "SUCCESS",
        "current_step"       : "remediation_complete",
        "error_message"      : None
    }


# ── NODE 7: Post-Mortem ───────────────────────────────────────────────────────

def post_mortem_node(state: IncidentState) -> dict:
    """
    Generates a full markdown post-mortem report.
    Also stores this resolved incident in ChromaDB so future incidents
    can learn from it — this is the self-improvement loop.
    """
    print("\n[Node 7] Post-Mortem Agent running...")

    causes_text = "\n".join([
        f"{i+1}. **{c['cause']}** — Confidence: {c['confidence']}%\n   {c['explanation']}"
        for i, c in enumerate(state["probable_causes"])
    ])

    system_prompt = """You are a senior SRE writing a post-mortem incident report.
Write in clear, professional markdown. Be factual and concise.
Do not add sections beyond what is requested."""

    user_prompt = f"""Write a production post-mortem report in markdown using 
exactly these sections: Summary, Timeline, Root Cause, Impact, Resolution, 
Action Items (3 bullet preventions).

INCIDENT DATA:
- Incident ID: {state['incident_id']}
- Severity: {state['severity']}
- Affected Service: {state['affected_service']}
- Anomaly: {state['anomaly_pattern']}
- Summary: {state['error_summary']}
- Root Causes Investigated:
{causes_text}
- Remediation Action: {state['remediation_action']}
- Remediation Status: {state['remediation_status']}
- Engineer Feedback: {state.get('human_feedback') or 'None'}"""

    try:
        report = _call_llm(system_prompt, user_prompt)

        # ── Store in ChromaDB for future incident learning ────────
        add_past_incident(
            incident_id = state["incident_id"],
            summary     = f"{state['anomaly_pattern']} on {state['affected_service']}. {state['error_summary']}",
            resolution  = state["remediation_action"]
        )
        print(f"  ✓ Incident stored in ChromaDB for future learning")
        print(f"  ✓ Post-mortem report generated ({len(report)} chars)")

        return {
            "post_mortem_report" : report,
            "current_step"       : "pipeline_complete",
            "error_message"      : None
        }

    except Exception as e:
        print(f"  ✗ Post-mortem generation failed: {e}")
        return {
            "post_mortem_report" : f"Post-mortem generation failed: {e}",
            "current_step"       : "post_mortem_failed",
            "error_message"      : str(e)
        }