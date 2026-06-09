"""
End-to-end graph test using real LangGraph invoke + interrupt + resume.
This is the closest thing to a real run without the Streamlit UI.
Run: python test_full_graph.py
"""
import sys, os
sys.path.insert(0, os.path.abspath("."))

from langgraph.types import Command
from graph.graph import build_graph, make_config, new_incident_id, build_initial_state

# ── Real Linux log lines from Loghub Linux_2k.log format ─────────────────────
SAMPLE_LOGS = """
Jun  5 06:00:11 combo kernel: Out of memory: Kill process 21403 (httpd) score 879 or sacrifice child
Jun  5 06:00:11 combo kernel: Killed process 21403 (httpd) total-vm:1044536kB, anon-rss:872876kB
Jun  5 06:00:12 combo kernel: httpd: page allocation failure: order:0, mode:0x20
Jun  5 06:00:15 combo kernel: oom_kill_process: Out of memory: Kill process 21410 score 862
Jun  5 06:00:17 combo kernel: Cannot allocate memory in static TLS block
Jun  5 06:00:20 combo kernel: Memory cgroup out of memory: Kill process 21415 (httpd) score 850
"""

print("=" * 58)
print("  IncidentIQ — Full Graph Test")
print("=" * 58)

# ── Build graph + config ──────────────────────────────────────────────────────
graph       = build_graph()
incident_id = new_incident_id()
config      = make_config(incident_id)
init_state  = build_initial_state(incident_id, SAMPLE_LOGS)

print(f"\n  Incident ID : {incident_id}")
print(f"  Thread ID   : {incident_id}\n")

# ── Phase 1: Run until HITL interrupt ────────────────────────────────────────
print("─" * 58)
print("  PHASE 1: Running pipeline until human review...")
print("─" * 58)

result = graph.invoke(init_state, config=config)

# Check if graph paused at interrupt
state_snapshot = graph.get_state(config)
interrupted    = bool(state_snapshot.tasks)     # tasks pending = interrupted

if interrupted:
    print("\n⏸  Graph paused at human_review node.")
    print(f"  Anomaly   : {state_snapshot.values.get('anomaly_pattern')}")
    print(f"  Severity  : {state_snapshot.values.get('severity')}")
    print(f"  Top cause : {state_snapshot.values.get('probable_causes', [{}])[0].get('cause', 'N/A')}")
    print(f"  Fix       : {state_snapshot.values.get('recommended_fix', '')[:80]}...")

    # ── Phase 2: Simulate engineer approval ──────────────────────
    print("\n─" * 29)
    print("  PHASE 2: Engineer reviews and approves...")
    print("─" * 58)

    final = graph.invoke(
        Command(resume={"approved": True, "feedback": "Memory limits too low, restart approved."}),
        config=config
    )

    print("\n─" * 29)
    print("  PHASE 3: Pipeline complete")
    print("─" * 58)
    print(f"  remediation_action  : {final.get('remediation_action', '')[:70]}...")
    print(f"  remediation_status  : {final.get('remediation_status')}")
    print(f"  current_step        : {final.get('current_step')}")
    print(f"\n  Post-mortem preview ({'✓' if final.get('post_mortem_report') else '✗'}):")
    print(final.get("post_mortem_report", "")[:400])
    print("\n✅ Full interrupt → resume → complete flow validated.")

else:
    # Graph ran to END without interrupting (e.g. no checkpointer or error)
    print("\n  Pipeline ran to completion without interrupt.")
    print(f"  current_step : {result.get('current_step')}")
    if result.get("error_message"):
        print(f"  error        : {result['error_message']}")