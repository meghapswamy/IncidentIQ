# data/runbooks/

Runbook markdown files embedded into ChromaDB for the Runbook RAG Agent.

## Included Runbooks

| File | Covers |
|---|---|
| `oom_memory.md` | OOMKilled, memory exhaustion, kernel oom-killer |
| `high_cpu.md` | CPU throttling, load spikes, runaway processes |
| `disk_full.md` | ENOSPC, disk full, log rotation, cleanup |
| `connection_failure.md` | ECONNREFUSED, service down, port conflicts, DNS |
| `db_connection_pool.md` | PostgreSQL pool exhausted, deadlocks, PgBouncer |

## Adding Your Own Runbooks

1. Create a `.md` file in this folder following the structure:
   - Symptoms
   - Immediate Actions
   - Root Cause Investigation
   - Resolution Steps
   - Prevention
   - Escalation

2. Re-run the ingestion script:
   ```bash
   python scripts/ingest_runbooks.py
   ```

The Runbook RAG Agent will pick it up automatically for future incidents.
