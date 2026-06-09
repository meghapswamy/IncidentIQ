# 🚨 IncidentIQ — Autonomous Production Incident Triage Agent

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.2+-green?style=flat)
![Groq](https://img.shields.io/badge/Groq-LLaMA%203.3%2070B-orange?style=flat)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-blue?style=flat)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![LangFuse](https://img.shields.io/badge/LangFuse-Observability-purple?style=flat)

**A 7-agent LangGraph pipeline that triages production incidents autonomously in under 90 seconds.**

[Demo Video](#) · [Architecture](#architecture) · [Setup](#setup) · [Usage](#usage)

</div>

---

## The Problem

On-call engineers spend **30–45 minutes per incident** doing the same manual work every time:

- Scanning thousands of log lines for the root cause
- Searching Stack Overflow and runbooks for known fixes
- Writing up a Slack war-room message with initial findings
- Waiting for a senior engineer to approve before taking action
- Writing a post-mortem after resolution

IncidentIQ automates the entire triage flow. The engineer makes **one decision** — approve or reject. Everything else is handled by the agent pipeline.

---

## Demo

> **Select a log file → Start Triage → Review analysis → Approve/Reject → Download post-mortem**

The pipeline pauses at the Human-in-the-Loop node and sends a **real Telegram notification** before executing any remediation. No agent touches production without engineer approval.

---

## Architecture

```
Raw Logs (uploaded or selected from data/logs/)
         │
         ▼
┌─────────────────┐
│  Log Analysis   │  ← Groq LLaMA 3.3: extracts anomaly, severity,
│     Agent       │    affected service, keywords
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ History Search  │  ← Tavily web search for known fixes
│     Agent       │    ChromaDB semantic search over past incidents
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Runbook RAG    │  ← HuggingFace embeddings + ChromaDB
│     Agent       │    Retrieves relevant runbook sections
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Root Cause    │  ← Synthesises all evidence: logs + web +
│     Agent       │    runbook + history → top 3 causes + fix
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Human Review   │  ← LangGraph interrupt() pauses graph
│  (HITL Node)    │    Telegram alert sent to engineer
│                 │    Graph resumes on Approve / Reject
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Remediation    │  ← Executes fix only if approved
│     Agent       │    Maps runbook source → action command
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Post-Mortem    │  ← Generates full markdown incident report
│     Agent       │    Stores resolved incident in ChromaDB
│                 │    (self-improving loop for future incidents)
└─────────────────┘
```

### Key Design Decisions

**LangGraph interrupt() for HITL** — The graph genuinely suspends mid-execution using `MemorySaver` as checkpointer. State is serialised to memory, a Telegram notification fires, and the graph resumes only when the Streamlit UI submits `Command(resume={"approved": True})`. This is not a simulated pause — it's real graph suspension.

**Self-improving memory loop** — Every resolved incident is embedded and stored in ChromaDB. Node 2's history search gets smarter with each run — future incidents with similar patterns surface their own resolution automatically.

**Conditional edge routing** — Two conditional edges handle failure gracefully: log analysis failure routes to END (no point continuing), root cause failure routes directly to post-mortem (partial report is better than nothing).

**Context budgeting in root cause prompt** — Runbook context capped at 1200 chars, past incidents at 600, web results at 800. Tighter budgets produce sharper LLM reasoning than flooding the context window.

---

## Tech Stack

| Component | Technology |
|---|---|
| Agent Orchestration | LangGraph 1.2 |
| LLM | Groq — LLaMA 3.3 70B (free tier) |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` (local, no API cost) |
| Vector Store | ChromaDB (local persistent) |
| Web Search | Tavily API (free tier) |
| Observability | LangFuse (free tier) |
| Notifications | Telegram Bot API (free) |
| Dashboard | Streamlit |

**Total external API cost to run: $0** — Groq free tier, Tavily free tier, LangFuse free tier, Telegram free.

---

## Project Structure

```
incidentiq/
├── graph/
│   ├── state.py          # IncidentState TypedDict — shared contract across all nodes
│   ├── nodes.py          # All 7 agent node functions
│   ├── edges.py          # Conditional routing logic
│   └── graph.py          # LangGraph StateGraph + MemorySaver checkpointer
├── tools/
│   ├── chromadb_store.py # ChromaDB read/write for runbooks + past incidents
│   ├── tavily_search.py  # Web search wrapper
│   └── telegram_notify.py# HITL notification + resolution update
├── data/
│   ├── logs/             # Sample production log files (5 incident types)
│   └── runbooks/         # Runbook markdown files embedded into ChromaDB
├── scripts/
│   └── ingest_runbooks.py# One-time script: embed runbooks into ChromaDB
├── app.py                # Streamlit dashboard (4-phase UI)
├── config.py             # Centralised config with dotenv
└── requirements.txt
```

---

## Setup

### Prerequisites
- Python 3.11+
- Virtual environment (recommended)

### 1. Clone and install

```bash
git clone https://github.com/meghapswamy/incidentiq.git
cd incidentiq
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
# Groq — free at groq.com
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile

# Tavily — free at tavily.com
TAVILY_API_KEY=tvly-...

# LangFuse — free at cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com

# Telegram — create bot via @BotFather
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

**Getting your Telegram Chat ID:**
1. Message `@BotFather` on Telegram → `/newbot`
2. Send any message to your new bot
3. Visit `https://api.telegram.org/bot<TOKEN>/getUpdates`
4. Copy the `"id"` value from `"chat"` in the response

### 3. Embed runbooks into ChromaDB (run once)

```bash
python scripts/ingest_runbooks.py
```

Output:
```
high_cpu.md → 5 chunks
connection_failure.md → 6 chunks
disk_full.md → 5 chunks
db_connection_pool.md → 6 chunks
oom_memory.md → 5 chunks
Total chunks: 27
✅ Ingestion complete. ChromaDB is ready.
```

### 4. Launch the dashboard

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

---

## Usage

1. **Select a log file** from `data/logs/` — five realistic incident types included
2. **Click Start Triage** — all 7 agents run automatically
3. **Check Telegram** — approval request arrives with full analysis summary
4. **Review the HITL screen** — root causes with confidence scores, runbook context, web findings
5. **Approve or Reject** — single click decision
6. **Download post-mortem** — full markdown report ready immediately

### Sample Log Files Included

| File | Incident Type | Runbook Matched |
|---|---|---|
| `linux_oom_sample.log` | OOM kill — httpd memory exhaustion | `oom_memory` |
| `linux_disk_full_sample.log` | ENOSPC — MySQL + Nginx cascade failure | `disk_full` |
| `linux_connection_refused_sample.log` | PostgreSQL down — ECONNREFUSED | `connection_failure` |
| `linux_high_cpu_sample.log` | CPU throttle — regex catastrophe post-deploy | `high_cpu` |
| `linux_db_pool_exhausted_sample.log` | DB pool exhausted — deadlock cascade | `db_connection_pool` |

---

## Observability

Every agent call is traced in LangFuse. After running a triage, open your LangFuse project dashboard to see:

- Full trace per incident (all 7 nodes)
- Token usage per node
- Latency breakdown
- LLM input/output for every agent call

This is what production-grade agent monitoring looks like.

---

## Adding Your Own Runbooks

Drop any `.md` file into `data/runbooks/` and re-run the ingestion script:

```bash
python scripts/ingest_runbooks.py
```

The Runbook RAG Agent will automatically pick it up for future incidents.

---

## Adding Real Log Sources

The `data/logs/` folder accepts any `.log` or `.txt` file. For real-world testing, download sample logs from [Loghub](https://github.com/logpai/loghub) — a public dataset of production system logs from Hadoop, Linux, Apache, Spark, and more.

---

## Roadmap

- [ ] LangFuse integration for full agent observability
- [ ] PagerDuty / Azure Monitor webhook trigger (replace manual upload)
- [ ] Slack notification alongside Telegram
- [ ] `SqliteSaver` checkpointer for persistent incident history across restarts
- [ ] RAGAS evaluation suite for RAG pipeline quality measurement

---

## License

MIT — free to use, modify, and build on.

---

<div align="center">
Built with LangGraph · Groq · ChromaDB · LangFuse · Streamlit
</div>
