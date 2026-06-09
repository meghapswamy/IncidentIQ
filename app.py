"""
IncidentIQ — Streamlit Dashboard
Dark terminal aesthetic · Amber accent · Live pipeline flow
"""

import os
import streamlit as st
from pathlib import Path
from langgraph.types import Command
from graph.graph import build_graph, make_config, new_incident_id, build_initial_state
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).parent / ".env", override=True)
# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="IncidentIQ",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Root palette ── */
:root {
  --bg0:      #0D1117;
  --bg1:      #161B22;
  --bg2:      #1C2128;
  --border:   #30363D;
  --amber:    #F0B429;
  --amber-dim:#7A5C12;
  --green:    #3DD68C;
  --red:      #FF4757;
  --orange:   #FF6B2B;
  --blue:     #58A6FF;
  --txt:      #E6EDF3;
  --muted:    #8B949E;
  --mono:     'JetBrains Mono', 'Fira Code', monospace;
  --sans:     'Inter', system-ui, sans-serif;
}

/* ── Global reset ── */
.stApp { background: var(--bg0) !important; color: var(--txt) !important; font-family: var(--sans); }
.stApp > header { background: transparent !important; }
[data-testid="stSidebar"] { background: var(--bg1) !important; border-right: 1px solid var(--border); }

/* ── Hide Streamlit branding ── */
#MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; }

/* ── Typography ── */
h1, h2, h3 { font-family: var(--sans); color: var(--txt) !important; }
p, li, span, label { color: var(--txt) !important; }

/* ── Cards ── */
.iq-card {
  background: var(--bg1);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px 24px;
  margin-bottom: 16px;
}
.iq-card-accent { border-left: 3px solid var(--amber); }
.iq-card-danger { border-left: 3px solid var(--red); }
.iq-card-success { border-left: 3px solid var(--green); }

/* ── Metric tiles ── */
.metric-row { display: flex; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }
.metric-tile {
  flex: 1; min-width: 140px;
  background: var(--bg1);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px 18px;
}
.metric-tile .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 6px; font-family: var(--mono); }
.metric-tile .value { font-size: 22px; font-weight: 700; color: var(--txt); font-family: var(--sans); }
.metric-tile.amber .value { color: var(--amber); }
.metric-tile.red   .value { color: var(--red); }
.metric-tile.green .value { color: var(--green); }

/* ── Severity pill ── */
.sev-high   { background: rgba(255,71,87,0.15);  color: var(--red);    border: 1px solid rgba(255,71,87,0.4);  border-radius: 4px; padding: 2px 10px; font-size: 12px; font-weight: 600; font-family: var(--mono); }
.sev-medium { background: rgba(255,107,43,0.15); color: var(--orange); border: 1px solid rgba(255,107,43,0.4); border-radius: 4px; padding: 2px 10px; font-size: 12px; font-weight: 600; font-family: var(--mono); }
.sev-low    { background: rgba(61,214,140,0.15); color: var(--green);  border: 1px solid rgba(61,214,140,0.4); border-radius: 4px; padding: 2px 10px; font-size: 12px; font-weight: 600; font-family: var(--mono); }

/* ── Pipeline flow strip ── */
.pipeline-strip {
  display: flex; align-items: center; gap: 0;
  background: var(--bg1); border: 1px solid var(--border);
  border-radius: 10px; padding: 14px 20px; margin-bottom: 24px;
  overflow-x: auto;
}
.pipe-node {
  display: flex; flex-direction: column; align-items: center;
  min-width: 90px; position: relative;
}
.pipe-dot {
  width: 32px; height: 32px; border-radius: 50%;
  border: 2px solid var(--border);
  background: var(--bg2);
  display: flex; align-items: center; justify-content: center;
  font-size: 13px; margin-bottom: 5px;
  transition: all 0.3s ease;
}
.pipe-dot.done   { border-color: var(--green);  background: rgba(61,214,140,0.12); }
.pipe-dot.active { border-color: var(--amber);  background: rgba(240,180,41,0.15);
                   box-shadow: 0 0 12px rgba(240,180,41,0.4); animation: pulse 1.5s infinite; }
.pipe-dot.pending { border-color: var(--border); opacity: 0.45; }
.pipe-label { font-size: 9px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted);
              font-family: var(--mono); text-align: center; max-width: 80px; line-height: 1.3; }
.pipe-arrow { color: var(--border); font-size: 16px; margin: 0 4px; margin-bottom: 18px; flex-shrink: 0; }
@keyframes pulse { 0%,100% { box-shadow: 0 0 8px rgba(240,180,41,0.4); } 50% { box-shadow: 0 0 18px rgba(240,180,41,0.7); } }

/* ── Cause confidence bar ── */
.cause-card { background: var(--bg2); border: 1px solid var(--border); border-radius: 8px; padding: 14px 18px; margin-bottom: 10px; }
.cause-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.cause-title { font-weight: 600; font-size: 14px; color: var(--txt); }
.cause-conf { font-family: var(--mono); font-size: 12px; }
.conf-bar-bg { background: var(--border); border-radius: 3px; height: 4px; margin-bottom: 10px; }
.conf-bar { height: 4px; border-radius: 3px; transition: width 0.5s ease; }
.cause-explain { font-size: 13px; color: var(--muted); line-height: 1.5; }

/* ── Log viewer ── */
.log-viewer {
  background: #010409; border: 1px solid var(--border); border-radius: 8px;
  padding: 16px; font-family: var(--mono); font-size: 12px;
  color: #7EE787; line-height: 1.6; max-height: 280px; overflow-y: auto;
  white-space: pre-wrap; word-break: break-all;
}

/* ── File selector cards ── */
.file-card {
  background: var(--bg1); border: 1px solid var(--border); border-radius: 8px;
  padding: 14px 18px; cursor: pointer; transition: all 0.2s;
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 8px;
}
.file-card:hover { border-color: var(--amber); background: rgba(240,180,41,0.06); }
.file-card .fname { font-family: var(--mono); font-size: 13px; color: var(--txt); }
.file-card .fmeta { font-size: 11px; color: var(--muted); font-family: var(--mono); }

/* ── Code blocks ── */
.stCode, code { font-family: var(--mono) !important; background: #010409 !important; }
pre { background: #010409 !important; border: 1px solid var(--border) !important;
      border-radius: 8px !important; }

/* ── Streamlit widget overrides ── */
.stSelectbox > div > div { background: var(--bg1) !important; border-color: var(--border) !important; color: var(--txt) !important; }
.stTextArea textarea { background: var(--bg1) !important; border-color: var(--border) !important;
                        color: var(--txt) !important; font-family: var(--mono) !important; font-size: 12px !important; }
.stButton > button {
  background: var(--bg1) !important; border: 1px solid var(--border) !important;
  color: var(--txt) !important; border-radius: 7px !important; font-family: var(--sans) !important;
  font-weight: 500 !important; transition: all 0.2s !important;
}
.stButton > button:hover { border-color: var(--amber) !important; color: var(--amber) !important; }
.stButton > button[kind="primary"] {
  background: var(--amber) !important; border-color: var(--amber) !important;
  color: #0D1117 !important; font-weight: 700 !important;
}
.stButton > button[kind="primary"]:hover { background: #D4A017 !important; }
div[data-testid="stTabs"] button { color: var(--muted) !important; font-family: var(--mono) !important; font-size: 12px !important; }
div[data-testid="stTabs"] button[aria-selected="true"] { color: var(--amber) !important; border-bottom-color: var(--amber) !important; }
.stStatusWidget { background: var(--bg1) !important; border: 1px solid var(--border) !important; border-radius: 8px !important; }
[data-testid="stExpander"] { background: var(--bg1) !important; border-color: var(--border) !important; border-radius: 8px !important; }
[data-testid="stMetricValue"] { color: var(--amber) !important; font-family: var(--mono) !important; }
.stAlert { background: var(--bg1) !important; border-radius: 8px !important; }
hr { border-color: var(--border) !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
DEFAULTS = {
    "graph": None, "config": None, "incident_id": None,
    "phase": "upload", "state_snapshot": None,
    "final_state": None, "raw_logs": "", "decision": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ───────────────────────────────────────────────────────────────────
LOGS_DIR = Path("data/logs")

def list_log_files():
    if not LOGS_DIR.exists(): return []
    files = sorted(LOGS_DIR.glob("*.log")) + sorted(LOGS_DIR.glob("*.txt"))
    return files

def format_bytes(n):
    return f"{n/1024:.1f} KB" if n > 1024 else f"{n} B"

def severity_pill(sev):
    cls = {"HIGH": "sev-high", "MEDIUM": "sev-medium", "LOW": "sev-low"}.get(sev, "sev-low")
    return f'<span class="{cls}">{sev}</span>'

def conf_color(c):
    if c >= 70: return "var(--red)"
    if c >= 40: return "var(--orange)"
    return "var(--green)"

def pipeline_strip(active_node_idx: int, done_up_to: int):
    nodes = [
        ("🔍", "Log\nAnalysis"),
        ("🌐", "History\nSearch"),
        ("📖", "Runbook\nRAG"),
        ("🧠", "Root\nCause"),
        ("✍️", "Human\nReview"),
        ("🔧", "Remedi-\nation"),
        ("📝", "Post\nMortem"),
    ]
    html = '<div class="pipeline-strip">'
    for i, (icon, label) in enumerate(nodes):
        if i > 0: html += '<div class="pipe-arrow">›</div>'
        if i < done_up_to:    state_cls = "done"
        elif i == active_node_idx: state_cls = "active"
        else:                  state_cls = "pending"
        html += f'''
        <div class="pipe-node">
          <div class="pipe-dot {state_cls}">{icon}</div>
          <div class="pipe-label">{label}</div>
        </div>'''
    html += '</div>'
    return html

def cause_cards_html(causes):
    html = ""
    for i, c in enumerate(causes[:3]):
        conf  = c.get("confidence", 0)
        color = conf_color(conf)
        title = c.get("cause", "")
        expl  = c.get("explanation", "")
        rank  = ["Primary suspect", "Secondary suspect", "Worth checking"][i]
        html += f"""
        <div class="cause-card">
          <div class="cause-header">
            <span class="cause-title">{rank}: {title}</span>
            <span class="cause-conf" style="color:{color}">{conf}%</span>
          </div>
          <div class="conf-bar-bg"><div class="conf-bar" style="width:{conf}%; background:{color}"></div></div>
          <div class="cause-explain">{expl}</div>
        </div>"""
    return html

def reset():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


# ═══════════════════════════════════════════════════════════════════════════════
#  HEADER
# ═══════════════════════════════════════════════════════════════════════════════
c1, c2 = st.columns([5, 1])
with c1:
    st.markdown("""
    <div style="padding: 8px 0 4px 0;">
      <span style="font-family:var(--mono);font-size:11px;color:var(--amber);letter-spacing:0.12em;text-transform:uppercase">⬡ IncidentIQ</span><br>
      <span style="font-size:28px;font-weight:700;color:var(--txt);letter-spacing:-0.5px">Autonomous Incident Triage</span><br>
      <span style="font-size:12px;color:var(--muted);font-family:var(--mono)">LangGraph · Groq LLaMA 3.3 · ChromaDB · LangFuse</span>
    </div>
    """, unsafe_allow_html=True)
with c2:
    st.write("")
    st.write("")
    if st.button("↺  New Incident", use_container_width=True):
        reset(); st.rerun()

st.markdown("<hr style='margin:8px 0 20px 0'>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PHASE 1 — UPLOAD / SELECT LOGS
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state["phase"] == "upload":

    st.markdown(pipeline_strip(-1, 0), unsafe_allow_html=True)

    st.markdown("### Select Log File")
    st.markdown(
        '<span style="color:var(--muted);font-size:13px">Choose a file from <code>data/logs/</code> '
        'or paste raw log content below.</span>', unsafe_allow_html=True
    )
    st.write("")

    log_files = list_log_files()

    if log_files:
        col_files, col_preview = st.columns([2, 3])

        with col_files:
            st.markdown('<span style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono)">📁 data/logs/</span>', unsafe_allow_html=True)
            st.write("")

            selected_file = st.radio(
                "log_files",
                options=log_files,
                format_func=lambda p: p.name,
                label_visibility="collapsed"
            )

            if selected_file:
                content = selected_file.read_text(errors="ignore")
                size    = format_bytes(selected_file.stat().st_size)
                lines   = content.count('\n')
                st.markdown(f"""
                <div style="font-family:var(--mono);font-size:11px;color:var(--muted);margin-top:8px">
                  {size} · {lines} lines
                </div>""", unsafe_allow_html=True)
                st.session_state["raw_logs"] = content

        with col_preview:
            if selected_file:
                st.markdown('<span style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono)">Preview</span>', unsafe_allow_html=True)
                preview = content[:1800] + ("\n..." if len(content) > 1800 else "")
                st.markdown(f'<div class="log-viewer">{preview}</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown('<span style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono)">Or paste logs directly</span>', unsafe_allow_html=True)
    pasted = st.text_area(" ", height=130, placeholder="Jun 5 06:00:11 combo kernel: Out of memory: Kill process 21403...", label_visibility="collapsed")
    if pasted.strip():
        st.session_state["raw_logs"] = pasted

    st.write("")
    col_btn, col_info = st.columns([2, 3])
    with col_btn:
        ready = bool(st.session_state.get("raw_logs", "").strip())
        if st.button("🚀  Start Triage", type="primary", use_container_width=True, disabled=not ready):
            st.session_state["incident_id"] = new_incident_id()
            st.session_state["graph"]  = build_graph()
            st.session_state["config"] = make_config(st.session_state["incident_id"])
            st.session_state["phase"]  = "running"
            st.rerun()
    with col_info:
        if not ready:
            st.markdown('<span style="color:var(--muted);font-size:12px;font-family:var(--mono)">← Select a log file or paste content to continue</span>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PHASE 2 — RUNNING
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state["phase"] == "running":

    st.markdown(pipeline_strip(0, 0), unsafe_allow_html=True)

    st.markdown(f"""
    <div class="iq-card iq-card-accent">
      <span style="font-family:var(--mono);font-size:11px;color:var(--muted)">INCIDENT ID</span><br>
      <span style="font-size:18px;font-weight:700;font-family:var(--mono);color:var(--amber)">{st.session_state['incident_id']}</span>
    </div>""", unsafe_allow_html=True)

    graph  = st.session_state["graph"]
    config = st.session_state["config"]
    logs   = st.session_state["raw_logs"]
    init   = build_initial_state(st.session_state["incident_id"], logs)

    with st.status("Running triage agents...", expanded=True) as status:
        st.write("🔍 **Node 1** — Analysing logs with Groq LLaMA 3.3...")
        st.write("🌐 **Node 2** — Searching web + ChromaDB past incidents...")
        st.write("📖 **Node 3** — Querying runbook knowledge base...")
        st.write("🧠 **Node 4** — Root cause reasoning across all evidence...")
        st.write("✍️ **Node 5** — Sending Telegram alert, awaiting engineer approval...")
        try:
            graph.invoke(init, config=config)
            snapshot = graph.get_state(config)
            st.session_state["state_snapshot"] = snapshot
            if snapshot.tasks:
                status.update(label="✅ Analysis complete — your review is needed", state="complete")
                st.session_state["phase"] = "hitl"
            else:
                status.update(label="Pipeline complete", state="complete")
                st.session_state["phase"] = "complete"
        except Exception as e:
            status.update(label=f"Pipeline error", state="error")
            st.error(f"```\n{e}\n```")

    st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
#  PHASE 3 — HUMAN IN THE LOOP
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state["phase"] == "hitl":

    snapshot = st.session_state["state_snapshot"]
    s        = snapshot.values

    sev      = s.get("severity", "UNKNOWN")
    anomaly  = s.get("anomaly_pattern", "")
    summary  = s.get("error_summary", "")
    causes   = s.get("probable_causes", [])
    fix      = s.get("recommended_fix", "")
    service  = s.get("affected_service", "")
    source   = s.get("runbook_source", "none")
    inc_id   = s.get("incident_id", "")

    sev_idx  = {"HIGH": 4, "MEDIUM": 4, "LOW": 4}.get(sev, 4)
    st.markdown(pipeline_strip(sev_idx, 4), unsafe_allow_html=True)

    # ── Incident banner ───────────────────────────────────────────
    st.markdown(f"""
    <div class="iq-card iq-card-danger" style="display:flex;justify-content:space-between;align-items:center">
      <div>
        <span style="font-family:var(--mono);font-size:11px;color:var(--muted)">INCIDENT</span><br>
        <span style="font-size:20px;font-weight:700;font-family:var(--mono);color:var(--txt)">{inc_id}</span>
      </div>
      <div style="text-align:right">
        <span style="font-family:var(--mono);font-size:11px;color:var(--muted)">SEVERITY</span><br>
        {severity_pill(sev)}
      </div>
    </div>""", unsafe_allow_html=True)

    # ── Metric tiles ──────────────────────────────────────────────
    top_conf = causes[0].get("confidence", 0) if causes else 0
    st.markdown(f"""
    <div class="metric-row">
      <div class="metric-tile {'red' if sev=='HIGH' else 'amber'}">
        <div class="label">Severity</div><div class="value">{sev}</div>
      </div>
      <div class="metric-tile">
        <div class="label">Service</div><div class="value" style="font-size:16px;font-family:var(--mono)">{service}</div>
      </div>
      <div class="metric-tile amber">
        <div class="label">Top Confidence</div><div class="value">{top_conf}%</div>
      </div>
      <div class="metric-tile">
        <div class="label">Runbook</div><div class="value" style="font-size:14px;font-family:var(--mono)">{source}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # ── Anomaly + Summary ─────────────────────────────────────
        st.markdown(f"""
        <div class="iq-card">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:8px">Anomaly Pattern</div>
          <div style="font-family:var(--mono);font-size:14px;color:var(--amber);margin-bottom:12px">{anomaly}</div>
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:8px">Summary</div>
          <div style="font-size:14px;color:var(--txt);line-height:1.6">{summary}</div>
        </div>""", unsafe_allow_html=True)

        # ── Root causes ───────────────────────────────────────────
        st.markdown('<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:10px">Probable Causes</div>', unsafe_allow_html=True)
        st.markdown(cause_cards_html(causes), unsafe_allow_html=True)

        # ── Context tabs ──────────────────────────────────────────
        tab1, tab2, tab3 = st.tabs(["🌐 Web Results", "📖 Runbook", "🕰 Past Incidents"])
        with tab1:
            for r in s.get("web_search_results", []):
                st.markdown(f'<div style="font-size:13px;color:var(--muted);border-left:2px solid var(--border);padding-left:12px;margin-bottom:10px">{r}</div>', unsafe_allow_html=True)
        with tab2:
            for chunk in s.get("relevant_runbook_sections", []):
                st.markdown(f'<div style="font-family:var(--mono);font-size:12px;color:var(--txt);line-height:1.7;margin-bottom:12px">{chunk}</div>', unsafe_allow_html=True)
        with tab3:
            past = s.get("similar_past_incidents", [])
            if past and past[0] != "No similar past incidents found.":
                for p in past:
                    st.markdown(f'<div style="font-size:13px;color:var(--muted);line-height:1.6">{p}</div>', unsafe_allow_html=True)
            else:
                st.markdown('<span style="color:var(--muted);font-family:var(--mono);font-size:12px">No past incidents on record — this is the first run.</span>', unsafe_allow_html=True)

    with col_right:
        # ── Recommended fix ───────────────────────────────────────
        st.markdown(f"""
        <div class="iq-card iq-card-accent">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:10px">🔧 Recommended Fix</div>
          <div style="font-family:var(--mono);font-size:12px;color:var(--green);background:#010409;border-radius:6px;padding:12px;line-height:1.8;word-break:break-all">{fix}</div>
        </div>""", unsafe_allow_html=True)

        # ── HITL decision ─────────────────────────────────────────
        st.markdown(f"""
        <div class="iq-card" style="border-color:var(--amber)">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--amber);font-family:var(--mono);margin-bottom:12px">⏸ Awaiting Your Decision</div>
          <div style="font-size:13px;color:var(--muted);margin-bottom:16px">
            Review the analysis above. Approving will execute the simulated remediation command and generate the post-mortem report.
          </div>
        </div>""", unsafe_allow_html=True)

        feedback = st.text_area(
            "Engineer notes (optional)",
            placeholder="e.g. Confirmed memory leak in v2.3.1. Approved.",
            height=100
        )

        st.write("")
        if st.button("✅  Approve Remediation", type="primary", use_container_width=True):
            st.session_state["decision"] = {"approved": True, "feedback": feedback}
            st.session_state["phase"]    = "complete"
            st.rerun()

        if st.button("❌  Reject — Manual Fix", use_container_width=True):
            st.session_state["decision"] = {"approved": False, "feedback": feedback}
            st.session_state["phase"]    = "complete"
            st.rerun()

        st.markdown(f"""
        <div style="margin-top:16px;padding:12px;background:rgba(240,180,41,0.06);border-radius:8px;border:1px solid rgba(240,180,41,0.2)">
          <span style="font-size:11px;color:var(--muted);font-family:var(--mono)">📬 Telegram alert sent to your engineer account</span>
        </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PHASE 4 — COMPLETE
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state["phase"] == "complete":

    graph    = st.session_state["graph"]
    config   = st.session_state["config"]
    decision = st.session_state.get("decision")

    if decision and not st.session_state.get("final_state"):
        with st.status("Finalising...", expanded=True) as status:
            st.write("🔧 **Node 6** — Executing simulated remediation...")
            st.write("📝 **Node 7** — Writing post-mortem, storing in ChromaDB...")
            try:
                final = graph.invoke(Command(resume=decision), config=config)
                st.session_state["final_state"] = final
                status.update(label="✅ Incident closed", state="complete")
            except Exception as e:
                status.update(label="Error during finalisation", state="error")
                st.error(str(e)); st.stop()
        st.rerun()

    final  = st.session_state.get("final_state", {})
    if not final: st.warning("No final state."); st.stop()

    rem_status = final.get("remediation_status", "UNKNOWN")
    inc_id     = final.get("incident_id", "")
    approved   = st.session_state.get("decision", {}).get("approved", False)

    st.markdown(pipeline_strip(7, 7), unsafe_allow_html=True)

    # ── Resolution banner ─────────────────────────────────────────
    banner_color = "var(--green)" if rem_status == "SUCCESS" else "var(--muted)"
    banner_border = "iq-card-success" if rem_status == "SUCCESS" else "iq-card"
    st.markdown(f"""
    <div class="iq-card {banner_border}" style="display:flex;justify-content:space-between;align-items:center">
      <div>
        <span style="font-family:var(--mono);font-size:11px;color:var(--muted)">INCIDENT CLOSED</span><br>
        <span style="font-size:20px;font-weight:700;font-family:var(--mono);color:{banner_color}">{inc_id}</span>
      </div>
      <div>
        <span style="font-family:var(--mono);font-size:18px;font-weight:700;color:{banner_color}">
          {'✅ RESOLVED' if rem_status == 'SUCCESS' else '⏭ SKIPPED'}
        </span>
      </div>
    </div>""", unsafe_allow_html=True)

    col_a, col_b = st.columns([3, 2])

    with col_a:
        # ── Post-mortem ───────────────────────────────────────────
        st.markdown('<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:12px">📝 Post-Mortem Report</div>', unsafe_allow_html=True)
        report = final.get("post_mortem_report", "")
        with st.container():
            st.markdown(report)

        st.write("")
        st.download_button(
            label="⬇️  Download Post-Mortem (.md)",
            data=report,
            file_name=f"postmortem_{inc_id}.md",
            mime="text/markdown",
            use_container_width=True
        )

    with col_b:
        # ── Action taken ──────────────────────────────────────────
        st.markdown(f"""
        <div class="iq-card iq-card-{'success' if approved else 'accent'}">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:10px">Action Taken</div>
          <div style="font-family:var(--mono);font-size:11px;color:var(--green);background:#010409;border-radius:6px;padding:12px;line-height:1.8;word-break:break-all">
            {final.get('remediation_action', 'None')}
          </div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="iq-card">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);font-family:var(--mono);margin-bottom:12px">📊 Incident Stats</div>
          <div style="font-family:var(--mono);font-size:12px;line-height:2">
            <span style="color:var(--muted)">Severity     </span><span style="color:var(--txt)">{final.get('severity','')}</span><br>
            <span style="color:var(--muted)">Service      </span><span style="color:var(--txt)">{final.get('affected_service','')}</span><br>
            <span style="color:var(--muted)">Runbook      </span><span style="color:var(--amber)">{final.get('runbook_source','none')}</span><br>
            <span style="color:var(--muted)">Decision     </span><span style="color:{'var(--green)' if approved else 'var(--muted)'}">{'Approved' if approved else 'Rejected'}</span><br>
            <span style="color:var(--muted)">Status       </span><span style="color:{'var(--green)' if rem_status=='SUCCESS' else 'var(--muted)'}">{rem_status}</span>
          </div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""
        <div style="padding:12px;background:rgba(61,214,140,0.06);border-radius:8px;border:1px solid rgba(61,214,140,0.2)">
          <span style="font-size:11px;color:var(--muted);font-family:var(--mono)">
            💾 Incident stored in ChromaDB — future similar incidents will benefit from this resolution.
          </span>
        </div>""", unsafe_allow_html=True)